"""Check or watch QFX showtimes from a terminal. Requires Python 3.12+."""

import argparse
from contextlib import ExitStack, contextmanager
from urllib.parse import urlsplit
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from getpass import GetPassWarning, getpass
from http.client import HTTPSConnection, HTTPException
import json
import os
import re
import sys
import time
import unicodedata
import warnings

VERSION = "1.2.0"
GUIDE = "https://github.com/SuhanVerse/qfx-movie-tracker/blob/main/SETUP.md"
NEPAL = timezone(timedelta(hours=5, minutes=45))
SITE = "https://www.qfxcinemas.com"
API = "website-api.qfxcinemas.com"
LISTS = ("now-showing-confirmed-movies-list", "coming-soon-movies")


class Problem(Exception):
    """An error that is safe to display."""


class Retry(Problem):
    """A temporary failure during a watch."""


def clean(value):
    if not isinstance(value, str):
        return ""
    return " ".join("".join(c if c.isprintable() else " " for c in value).split())


def normalize(text):
    text = unicodedata.normalize("NFC", clean(text)).casefold()
    return " ".join("".join(" " if unicodedata.category(c)[0] in "PS" else c
                           for c in text).split())


def positive(n):
    return type(n) is int and n > 0


def request(host, path, headers, body=None):
    # Direct HTTPS only. Never follow redirects with a credential.
    conn = HTTPSConnection(host, timeout=15)
    try:
        conn.request("GET" if body is None else "POST", path, body, headers)
        res = conn.getresponse()
        if host == API and res.status in (401, 403):
            raise Problem(f"QFX refused access (HTTP {res.status}). Check your permission and "
                          f"read-only header before retrying. See {GUIDE}")
        if res.status == 429:
            raise Problem("Rate limited. Stop and try again later.")
        if res.status >= 500:
            raise Retry("Temporary server error.")
        if res.status != 200:
            raise Problem(f"Request refused (HTTP {res.status}). Check access before retrying.")
        limit = 8 * 1024 * 1024
        raw = res.read(limit + 1)
        if len(raw) > limit:
            raise Problem("Response too large.")
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise Problem("Unexpected response format.")
        return data
    except (OSError, HTTPException):
        raise Retry("Could not reach the server.") from None
    except (ValueError, RecursionError):
        raise Problem("Invalid request or response format.") from None
    finally:
        conn.close()


def listing(payload, page=1, allow_multiple=False):
    if not isinstance(payload, dict):
        raise Problem("Unexpected QFX response.")
    records = payload.get("Records")
    if payload.get("status") is not True or not isinstance(records, dict):
        raise Problem("QFX rejected the request or changed the listing format.")
    rows = records.get("data")
    pages = records.get("pagination", {})
    if not isinstance(rows, list) or not isinstance(pages, dict):
        raise Problem("Unexpected QFX listing format.")
    last = pages.get("lastPage", 1)
    if (type(last) is not int or not 0 <= last <= 20
            or pages.get("currentPage", page) != page
            or (not allow_multiple and last > 1)):
        raise Problem("Unsupported pagination. Check QFX directly.")
    for row in rows:
        if not isinstance(row, dict) or not positive(row.get("movie_id")):
            raise Problem("Invalid movie record.")
    return rows, last


class QFX:
    def __init__(self, token):
        if not token or not token.isascii() or not token.isprintable():
            raise Problem(f"Live tracking requires QFX read-only access. Run the demo or see {GUIDE}")
        self.token = token
        self.next_request = 0

    def rows(self, endpoint):
        page = 1
        while True:
            delay = self.next_request - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            self.next_request = time.monotonic() + 1.1
            path = "/api/v3/external/" + endpoint
            if endpoint in LISTS:
                path += f"?limit=100&currentPage={page}"
            payload = request(API, path, {
                "Accept": "application/json", "Authorization": self.token,
                "Origin": SITE, "Referer": SITE + "/", "User-Agent": "QFXMovieTracker/1.0",
            })
            rows, last = listing(payload, page, allow_multiple=endpoint in LISTS)
            yield from rows
            if page >= last:
                return
            page += 1


class Guest:
    """Read only the public listings loaded by the QFX website in a fresh browser."""

    def __init__(self, page):
        self.page = page
        self.upcoming = None
        self.next_visit = 0

    def visit(self, url, endpoints):
        delay = self.next_visit - time.monotonic()
        if delay > 0:
            time.sleep(delay)
        self.next_visit = time.monotonic() + 2
        responses = {}
        expected = {f"/api/v3/external/{name}": name for name in endpoints}

        def collect(response):
            parts = urlsplit(response.url)
            if parts.scheme != "https" or parts.netloc != API or parts.path not in expected:
                return
            # The movie page also loads a date-filtered subset. Never use that for an all-dates watch.
            if expected[parts.path].startswith("movie-shows/") and parts.query:
                return
            if response.request.method == "GET" and response.request.frame == self.page.main_frame:
                responses.setdefault(expected[parts.path], response)

        self.page.on("response", collect)
        try:
            doc = self.page.goto(url, wait_until="domcontentloaded", timeout=30000)
            if not doc or doc.status != 200 or not self.page.url.startswith(SITE + "/"):
                raise Problem("QFX guest page unavailable. Check the official website.")
            deadline = time.monotonic() + 15
            while len(responses) < len(expected) and time.monotonic() < deadline:
                if any(r.status >= 400 for r in responses.values()):
                    break
                self.page.wait_for_timeout(150)
            result = {}
            for name in endpoints:
                response = responses.get(name)
                if not response:
                    raise Problem("QFX did not show the expected guest listings. Check QFX directly.")
                if response.status != 200:
                    raise Problem(f"QFX guest listings unavailable (HTTP {response.status}). "
                                  "Stop and check QFX directly.")
                try:
                    result[name], _ = listing(response.json())
                except (ValueError, RecursionError):
                    raise Problem("QFX did not return a readable listing.") from None
            return result
        finally:
            self.page.remove_listener("response", collect)

    def rows(self, endpoint):
        if endpoint == LISTS[0]:
            # The guest homepage uses a different current-movies list from the API client.
            current = "now-showing-movies"
            data = self.visit(SITE + "/", (current, LISTS[1]))
            self.upcoming = data[LISTS[1]]
            return data[current]
        if endpoint == LISTS[1] and self.upcoming is not None:
            rows, self.upcoming = self.upcoming, None
            return rows
        if re.fullmatch(r"movie-shows/[1-9][0-9]*", endpoint):
            movie_id = endpoint.split("/")[1]
            return self.visit(f"{SITE}/now-showing-booking/{movie_id}/1", [endpoint])[endpoint]
        raise Problem("Unexpected guest listing request.")


@contextmanager
def guest_browser(executable=None):
    try:
        from playwright.sync_api import Error, sync_playwright
    except ImportError:
        raise Problem(f"Install Playwright and Chromium for guest mode. See {GUIDE}") from None
    try:
        with ExitStack() as stack:
            # The driver is its own subprocess. Start it without tracker settings or debug logging.
            hidden = {k: os.environ.pop(k) for k in list(os.environ)
                      if k.startswith("QFX_") or k in ("DEBUG", "PWDEBUG")}
            try:
                driver = stack.enter_context(sync_playwright())
            finally:
                os.environ.update(hidden)
            # Keep unrelated application credentials out of the browser process.
            allowed = {"PATH", "HOME", "LANG", "TMPDIR", "TMP", "TEMP", "USERPROFILE",
                       "SYSTEMROOT", "WINDIR", "LOCALAPPDATA", "APPDATA", "PROGRAMFILES",
                       "PROGRAMFILES(X86)", "COMSPEC", "PATHEXT", "XDG_RUNTIME_DIR"}
            environment = {k: v for k, v in os.environ.items() if k.upper() in allowed}
            browser = driver.chromium.launch(
                executable_path=executable, headless=True, chromium_sandbox=True, env=environment)
            try:
                context = browser.new_context(accept_downloads=False)
                yield Guest(context.new_page())
            finally:
                browser.close()
    except Error:
        raise Problem(f"Guest browser could not load QFX. Check Chromium and network access. See {GUIDE}") from None


@dataclass(frozen=True)
class Movie:
    id: int
    title: str
    language: int = 1

    @property
    def url(self):
        return f"{SITE}/now-showing-booking/{self.id}/{self.language}"


def catalogue(api):
    movies = {}
    for endpoint in LISTS:
        for row in api.rows(endpoint):
            title = clean(row.get("movie_title"))
            if not title:
                raise Problem("Movie title missing from QFX.")
            lang = row.get("content_lang_id")
            movie = Movie(row["movie_id"], title, lang if positive(lang) else 1)
            movies.setdefault(movie.id, movie)
    return sorted(movies.values(), key=lambda m: m.title.casefold())


def load_movies(api, watch):
    for delay in (60, 120, 240, None):
        try:
            return catalogue(api)
        except Retry as exc:
            if not watch or delay is None:
                raise
            print(f"{exc} Retrying catalogue in {delay}s.", file=sys.stderr)
            time.sleep(delay)


def choose(movies, query):
    key = normalize(query)
    if query and not key:
        raise Problem("Enter a movie title or use --id.")
    matches = [m for m in movies if key in normalize(m.title)]
    exact = [m for m in matches if key == normalize(m.title)]
    return exact or matches


def start_time(row):
    stamp = row.get("ss_start_date_time")
    if stamp is not None:
        if not re.fullmatch(r"[0-9]{10}([0-9]{3})?", str(stamp)):
            raise ValueError
        return datetime.fromtimestamp(int(stamp) / (1000 if len(str(stamp)) == 13 else 1), NEPAL)
    day = row.get("ss_actual_start_date") or row.get("ss_start_date")
    clock = row.get("ss_start_show_time")
    return datetime.strptime(f"{str(day)[:10]} {clock}", "%Y-%m-%d %H:%M").replace(tzinfo=NEPAL)


def openings(rows, movie, now, cinema="", day=None):
    found = {}
    for row in rows:
        if row.get("movie_id") != movie.id or not positive(row.get("movie_id")):
            raise Problem("QFX returned a different movie.")
        if (type(row.get("showType")) is not int or row["showType"] != 1
                or row.get("ss_is_active") != "Y" or row.get("is_sch_disable") != "N"
                or row.get("is_private_event") != "N"):
            continue
        venue = clean(row.get("cine_name"))
        location = clean(row.get("cine_location"))
        if normalize(cinema) not in normalize(f"{venue} {location}"):
            continue
        try:
            when = start_time(row)
        except (ValueError, OverflowError, OSError):
            raise Problem("Unrecognized QFX show time.") from None
        if day and when.date() != day:
            continue
        cutoff = row.get("website_cutoff_time_in_mins")
        cutoff = 5 if cutoff is None else cutoff
        if type(cutoff) is not int or not 0 <= cutoff <= 1440:
            raise Problem("Invalid QFX booking cutoff.")
        if now >= when - timedelta(minutes=cutoff):
            continue
        counts = [row.get(k) for k in ("screen_total_seats", "booked_seats", "reserved_seats")]
        if any(type(n) is not int or n < 0 for n in counts):
            raise Problem("Missing or invalid seat data. Check QFX directly.")
        total, booked, reserved = counts
        if total <= booked + reserved:
            continue
        if not venue or not positive(row.get("ss_id")):
            raise Problem("Missing show details.")
        desc = " · ".join(filter(None, (venue, location, clean(row.get("lang_name")),
                                        clean(row.get("mf_name")))))
        found[row["ss_id"]] = (when, desc)
    return [f"{when:%Y-%m-%d %H:%M}  {desc}" for when, desc in sorted(found.values())]


def telegram_settings():
    token = os.environ.get("QFX_TELEGRAM_TOKEN", "")
    chat = os.environ.get("QFX_TELEGRAM_CHAT", "")
    if not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]+", token) or not re.fullmatch(r"-?[0-9]+", chat):
        raise Problem("Set QFX_TELEGRAM_TOKEN and QFX_TELEGRAM_CHAT to use --telegram.")
    return token, chat


def notify(settings, text):
    token, chat = settings
    try:
        data = request("api.telegram.org", f"/bot{token}/sendMessage",
                       {"Content-Type": "application/json"},
                       json.dumps({"chat_id": chat, "text": text[:3500],
                                   "disable_web_page_preview": True}).encode())
        if data.get("ok") is True:
            return
    except Problem:
        pass
    raise Problem("Opening found, but Telegram delivery was not confirmed. Check the terminal.")


def run(api, args):
    watch = args.command in (None, "watch")
    telegram = telegram_settings() if args.telegram else None
    if args.wait:
        print(f"Waiting for an exact listing of {args.title}. Press Ctrl+C to stop.", flush=True)
        while True:
            matches = [m for m in load_movies(api, watch) if normalize(m.title) == normalize(args.title)]
            if matches:
                if len(matches) != 1:
                    raise Problem("Multiple listings match. Run list and select one with --id.")
                movie = matches[0]
                break
            if args.date and args.date < datetime.now(NEPAL).date():
                raise Problem("The selected date has passed in Nepal.")
            time.sleep(max(args.interval, 300))
    elif args.movie_id:
        movie = Movie(args.movie_id, f"QFX movie #{args.movie_id}")
    else:
        movies = load_movies(api, watch)
        if args.command == "list":
            results = [m for m in movies if normalize(args.title) in normalize(m.title)]
            for m in results:
                print(f"{m.id:>5}  {m.title}")
            if not results:
                print("No matching movies listed.")
                return 1
            return 0
        if not args.title:
            for m in movies:
                print(f"{m.id:>5}  {m.title}")
            query = input("Movie title or ID: ").strip()
            if not query:
                raise Problem("Enter a title or ID.")
            matches = [m for m in movies if str(m.id) == query] or choose(movies, query)
        else:
            matches = choose(movies, args.title)
        if not matches:
            raise Problem("No matching movie listed. Check the spelling or try watch with --wait.")
        if len(matches) > 1:
            for m in matches:
                print(f"{m.id:>5}  {m.title}")
            raise Problem("Multiple titles match. Select one with --id.")
        movie = matches[0]
    if watch:
        print(f"Watching {movie.title} every {args.interval}s. Press Ctrl+C to stop.", flush=True)
    failures = 0
    while True:
        now = datetime.now(NEPAL)
        if args.date and args.date < now.date():
            raise Problem("The selected date has passed in Nepal.")
        try:
            rows = list(api.rows(f"movie-shows/{movie.id}"))
            if args.movie_id and rows and clean(rows[0].get("movie_title")):
                movie = Movie(movie.id, clean(rows[0]["movie_title"]))
            shows = openings(rows, movie, datetime.now(NEPAL), args.cinema, args.date)
        except Retry as exc:
            failures += 1
            if not watch or failures >= 4:
                raise
            wait = max(args.interval, 60 * 2 ** (failures - 1))
            print(f"{exc} Retrying in {wait}s.", file=sys.stderr)
            time.sleep(wait)
            continue
        failures = 0
        if shows:
            lines = [f"Booking open · {movie.title}", *shows[:8]]
            if len(shows) > 8:
                lines.append(f"Plus {len(shows) - 8} more shows")
            message = "\n".join([*lines, movie.url])
            print(("\a" if watch else "") + message, flush=True)
            if telegram:
                notify(telegram, message)
            return 0
        print(f"{now:%H:%M:%S} NPT  No matching opening for {movie.title}.", flush=True)
        if not watch:
            return 1
        time.sleep(args.interval)


def read_access(setup):
    if setup:
        print("QFX Movie Tracker · Access check")
        print("Direct API mode requires your own approved access. Ask Customer Services at")
        print("https://linktr.ee/qfxcinemas for read-only catalogue and showtime access.")
        print(f"Request template and setup instructions · {GUIDE}")
        print("This check reads the catalogue once. It sends no alerts and saves no credentials.")
    token = os.environ.get("QFX_PUBLIC_AUTH_TOKEN", "").strip()
    if not token and sys.stdin.isatty():
        print("Enter only a QFX-approved API value. Never enter a password or browser cookie.")
        if setup:
            print("Press Enter to skip the live check if you do not have access.")
        with warnings.catch_warnings():
            warnings.simplefilter("error", GetPassWarning)
            token = getpass("QFX Authorization value (hidden): ").strip()
    if token.casefold().startswith(("authorization:", "cookie:")):
        raise Problem("Enter only the approved value, without a header name.")
    return token


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, allow_abbrev=False, epilog="Run without arguments to pick a movie as a guest.")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--guest", action="store_true", help="use an isolated QFX guest browser (default)")
    modes.add_argument("--api", action="store_true", help="use your own read-only API authorization")
    parser.add_argument("--version", action="version", version=f"QFX Movie Tracker {VERSION}")
    parser.add_argument("command", choices=("demo", "setup", "list", "check", "watch"), nargs="?",
                        help="demo offline, setup to check access, list movies, check once or watch")
    parser.add_argument("title", nargs="?", default="", help="movie title or part of it")
    parser.add_argument("--id", type=int, dest="movie_id", help="QFX movie ID instead of a title")
    parser.add_argument("--cinema", default="", help="part of a venue name or location")
    parser.add_argument("--date", type=date.fromisoformat, help="show date in Nepal (YYYY-MM-DD)")
    parser.add_argument("--interval", type=int, default=60, help="seconds between checks (min 30)")
    parser.add_argument("--wait", action="store_true", help="wait for an exact title before watching")
    parser.add_argument("--telegram", action="store_true", help="send one Telegram alert on opening")
    args = parser.parse_args(argv)
    if args.command in ("demo", "setup") and (
            args.title or args.telegram or args.movie_id is not None or args.cinema or args.date or args.wait):
        parser.error(f"{args.command} does not accept filters or notifications")
    if args.command == "demo":
        print("Offline demo · simulated show · Nepal time")
        movie = Movie(1, "Avengers: Doomsday")
        row = dict(movie_id=1, ss_id=1, cine_name="Example Cinema", cine_location="Kathmandu",
                   showType=1, ss_is_active="Y", is_sch_disable="N", is_private_event="N",
                   ss_actual_start_date="2030-10-05", ss_start_show_time="19:00",
                   screen_total_seats=100, booked_seats=50, reserved_seats=2)
        shows = openings([row], movie, datetime(2030, 10, 1, tzinfo=NEPAL))
        print(f"Booking open · {movie.title}", *shows, sep="\n")
        return 0
    if args.wait and (args.command != "watch" or not normalize(args.title)):
        parser.error("--wait requires watch and a full title")
    if args.title and not normalize(args.title):
        parser.error("enter a movie title or use --id")
    if args.movie_id is not None and (args.title or args.movie_id <= 0):
        parser.error("use a positive --id without a title")
    if args.date and args.date < datetime.now(NEPAL).date():
        parser.error("the selected date has passed in Nepal")
    if args.interval < 30 or args.interval > 86400:
        parser.error("choose an interval between 30 and 86400 seconds")
    if args.cinema and not normalize(args.cinema):
        parser.error("enter a cinema or location")
    if args.command == "list" and (args.movie_id or args.date or args.cinema or args.telegram):
        parser.error("list accepts only a title filter")
    try:
        setup = args.command == "setup"
        if not args.api:
            with guest_browser() as guest:
                if setup:
                    movies = catalogue(guest)
                    print(f"Guest catalogue verified · {len(movies)} movies")
                    print("Run the tracker without arguments to choose a movie.")
                    return 0
                return run(guest, args)
        token = read_access(setup)
        if setup:
            if not token:
                print("Live access unchecked. Omit --api to use the guest browser.")
                return 0
            movies = catalogue(QFX(token))
            print(f"Catalogue access verified · {len(movies)} movies")
            print("Run the tracker with --api to choose a movie in direct API mode.")
            return 0
        return run(QFX(token), args)
    except Problem as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except GetPassWarning:
        print("Hidden input unavailable. Use an interactive terminal.", file=sys.stderr)
        return 2
    except (EOFError, KeyboardInterrupt):
        print("Stopped.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
