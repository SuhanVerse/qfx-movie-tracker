"""Offline tests. Every movie, venue and show is synthetic."""

from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta
from io import StringIO
import os
import unittest
from unittest.mock import Mock, patch

import qfx


NOW = datetime(2030, 2, 1, 10, tzinfo=qfx.NEPAL)
MOVIE = qfx.Movie(9, "Paper Boats")
SHOW = dict(movie_id=9, ss_id=2, showType=1, ss_is_active="Y", is_private_event="N",
            is_sch_disable="N", cine_name="Cloud Mall", cine_location="Pokhara",
            ss_start_date_time=int((NOW + timedelta(hours=1)).timestamp() * 1000),
            screen_total_seats=100, booked_seats=77, reserved_seats=12)
TITLE = dict(movie_id=9, movie_title=MOVIE.title)


def payload(*rows, last=1):
    return {"status": True, "Records": {"data": list(rows), "pagination": {"lastPage": last}}}


class Matching(unittest.TestCase):
    def test_exact_beats_partial(self):
        movies = [MOVIE, qfx.Movie(11, "Paper Boats II")]
        self.assertEqual(qfx.choose(movies, "PAPER: boats"), [MOVIE])
        self.assertEqual(len(qfx.choose(movies, "paper")), 2)

    def test_nepali(self):
        self.assertEqual(qfx.choose([qfx.Movie(2, "उज्यालो घर")], "उज्यालो")[0].id, 2)

    def test_venue_date_and_deduplication(self):
        self.assertEqual(qfx.openings([SHOW, SHOW], MOVIE, NOW, "pok", NOW.date()),
                         ["2030-02-01 11:00  Cloud Mall · Pokhara"])
        self.assertFalse(qfx.openings([SHOW], MOVIE, NOW, "Lake"))
        self.assertFalse(qfx.openings([SHOW], MOVIE, NOW, day=(NOW + timedelta(days=1)).date()))

    def test_unavailable(self):
        for change in [dict(showType=2), dict(showType=3), dict(showType=True),
                       dict(ss_is_active="N"), dict(is_private_event="Y"),
                       dict(is_sch_disable="Y"), dict(booked_seats=88),
                       dict(website_cutoff_time_in_mins=60), dict(ss_is_active=None)]:
            with self.subTest(change=change):
                self.assertFalse(qfx.openings([SHOW | change], MOVIE, NOW))

    def test_past(self):
        self.assertFalse(qfx.openings([SHOW], MOVIE, NOW + timedelta(hours=2)))

    def test_invalid_data(self):
        for change in [dict(movie_id=5), dict(ss_start_date_time=False),
                       dict(reserved_seats=None), dict(booked_seats=-1), dict(ss_id=True)]:
            with self.subTest(change=change), self.assertRaises(qfx.Problem):
                qfx.openings([SHOW | change], MOVIE, NOW)

    def test_time_formats(self):
        row = dict(ss_actual_start_date="2030-02-01", ss_start_show_time="11:00")
        self.assertEqual(qfx.start_time(row), qfx.start_time(SHOW))
        self.assertEqual(qfx.start_time({"ss_start_date_time": SHOW["ss_start_date_time"] // 1000}),
                         qfx.start_time(SHOW))


class Transport(unittest.TestCase):
    def test_redirect_refused(self):
        with patch.object(qfx, "HTTPSConnection") as conn:
            conn.return_value.getresponse.return_value.status = 302
            with self.assertRaises(qfx.Problem):
                list(qfx.QFX("test").rows(qfx.LISTS[0]))
            conn.assert_called_once_with(qfx.API, timeout=15)
            self.assertEqual(conn.return_value.request.call_count, 1)

    def test_access_errors_are_actionable(self):
        for status in (401, 403):
            with patch.object(qfx, "HTTPSConnection") as conn:
                conn.return_value.getresponse.return_value.status = status
                with self.assertRaises(qfx.Problem) as error:
                    list(qfx.QFX("example").rows(qfx.LISTS[0]))
                self.assertIn(qfx.GUIDE, str(error.exception))
                self.assertNotIn("example", str(error.exception))
                self.assertEqual(conn.return_value.request.call_count, 1)

    def test_invalid_header(self):
        for value in ["", "x\nInjected: header"]:
            with self.assertRaises(qfx.Problem):
                qfx.QFX(value)

    def test_pagination(self):
        pages = [payload(TITLE, last=2), payload(TITLE, last=2), payload()]
        with patch.object(qfx, "request", side_effect=pages) as http, patch("time.sleep") as sleep:
            self.assertEqual(qfx.catalogue(qfx.QFX("test")), [MOVIE])
            self.assertIn("currentPage=2", http.call_args_list[1].args[1])
            self.assertEqual(sleep.call_count, 2)

    def test_malformed_response(self):
        for data in [payload(SHOW, last=2), {"status": False}, payload({"movie_id": True})]:
            with patch.object(qfx, "request", return_value=data), self.assertRaises(qfx.Problem):
                list(qfx.QFX("test").rows("movie-shows/9"))

    def test_no_secret_in_error(self):
        with patch.object(qfx, "HTTPSConnection") as conn:
            conn.return_value.request.side_effect = OSError("private example")
            with self.assertRaises(qfx.Problem) as error:
                qfx.notify(("private example", "1"), "example")
            self.assertNotIn("private example", str(error.exception))


class GuestListings(unittest.TestCase):
    def setUp(self):
        self.page = Mock(url=qfx.SITE + "/")
        self.page.goto.return_value.status = 200
        self.guest = qfx.Guest(self.page)
        self.enterContext(patch("time.sleep"))

    def response(self, path, *rows):
        response = Mock(url=f"https://{qfx.API}/api/v3/external/{path}", status=200)
        response.request.method = "GET"
        response.request.frame = self.page.main_frame
        response.json.return_value = payload(*rows)
        return response

    def send(self, *responses):
        def emit(url, **kwargs):
            self.page.url = url
            for response in responses:
                self.page.on.call_args.args[1](response)
            return Mock(status=200)
        self.page.goto.side_effect = emit

    def test_catalogue_from_single_homepage(self):
        self.send(self.response("now-showing-movies", TITLE),
                  self.response("coming-soon-movies", TITLE))
        self.assertEqual(qfx.catalogue(self.guest), [MOVIE])
        self.page.goto.assert_called_once()
        self.assertEqual(self.page.goto.call_args.args[0], qfx.SITE + "/")
        self.page.remove_listener.assert_called_once()

    def test_only_matching_public_listing_is_read(self):
        show = self.response("movie-shows/9", SHOW)
        other = self.response("movie-shows/8")
        foreign = self.response("movie-shows/9")
        foreign.url = foreign.url.replace(qfx.API, "example.org")
        post = self.response("movie-shows/9")
        post.request.method = "POST"
        iframe = self.response("movie-shows/9")
        iframe.request.frame = Mock()
        filtered = self.response("movie-shows/9")
        filtered.url += "?fromDate=2030-02-01"
        self.send(other, foreign, post, iframe, filtered, show)
        self.assertEqual(self.guest.rows("movie-shows/9"), [SHOW])
        self.assertEqual(self.page.url, qfx.SITE + "/now-showing-booking/9/1")
        for ignored in (other, foreign, post, iframe, filtered):
            ignored.json.assert_not_called()

    def test_refusal_stops(self):
        response = self.response("movie-shows/9")
        response.status = 403
        self.send(response)
        with self.assertRaises(qfx.Problem):
            self.guest.rows("movie-shows/9")
        response.json.assert_not_called()
        self.page.remove_listener.assert_called_once()

    def test_partial_catalogue_stops(self):
        current = self.response("now-showing-movies", TITLE)
        current.json.return_value = payload(TITLE, last=2)
        self.send(current, self.response("coming-soon-movies"))
        with self.assertRaises(qfx.Problem):
            qfx.catalogue(self.guest)

    def test_unknown_route_stops(self):
        with self.assertRaises(qfx.Problem):
            self.guest.rows("movie-shows/../other")
        self.page.goto.assert_not_called()


class Cli(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {"QFX_PUBLIC_AUTH_TOKEN": "example",
                                     "QFX_TELEGRAM_TOKEN": "1:example",
                                     "QFX_TELEGRAM_CHAT": "1"}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        self.http = self.enterContext(patch.object(qfx, "request"))
        self.sleep = self.enterContext(patch("time.sleep"))
        self.output = self.enterContext(redirect_stdout(StringIO()))
        self.errors = self.enterContext(redirect_stderr(StringIO()))
        self.show = SHOW | {"ss_start_date_time": int(datetime.now(qfx.NEPAL).timestamp()) + 3600}

    def test_demo_never_uses_network(self):
        self.assertEqual(qfx.main(["demo"]), 0)
        self.assertIn("Avengers: Doomsday", self.output.getvalue())
        self.assertIn("simulated show", self.output.getvalue())
        self.http.assert_not_called()

    def test_guest_is_default_even_with_env(self):
        with patch("qfx.guest_browser") as browser, patch("qfx.getpass") as prompt:
            guest = browser.return_value.__enter__.return_value
            guest.rows.side_effect = [[TITLE], []]
            self.assertEqual(qfx.main(["setup"]), 0)
            self.assertIn("Guest catalogue verified", self.output.getvalue())
            prompt.assert_not_called()
            self.http.assert_not_called()

    def test_guest_watch_without_credentials(self):
        os.environ.clear()
        with patch("qfx.guest_browser") as browser:
            guest = browser.return_value.__enter__.return_value
            guest.rows.side_effect = [[TITLE], [], [], [self.show]]
            self.assertEqual(qfx.main(["watch", MOVIE.title]), 0)
            self.assertIn("Booking open", self.output.getvalue())
            self.http.assert_not_called()
            self.sleep.assert_called_once_with(60)

    def test_setup_reads_only_catalogue(self):
        self.http.side_effect = [payload(TITLE), payload()]
        self.assertEqual(qfx.main(["setup", "--api"]), 0)
        self.assertIn("Catalogue access verified", self.output.getvalue())
        self.assertEqual(self.http.call_count, 2)
        for call, endpoint in zip(self.http.call_args_list, qfx.LISTS):
            self.assertEqual(call.args[0], qfx.API)
            self.assertIn(endpoint, call.args[1])
            self.assertEqual(len(call.args), 3)
        self.assertNotIn("example", self.output.getvalue())

    def test_setup_can_skip(self):
        os.environ.clear()
        with patch("sys.stdin.isatty", return_value=True), patch("qfx.getpass", return_value=""):
            self.assertEqual(qfx.main(["setup", "--api"]), 0)
        self.assertIn("Live access unchecked", self.output.getvalue())
        self.http.assert_not_called()

    def test_setup_rejects_whole_header(self):
        os.environ["QFX_PUBLIC_AUTH_TOKEN"] = "Authorization: example"
        self.assertEqual(qfx.main(["setup", "--api"]), 2)
        self.assertNotIn("example", self.errors.getvalue())
        self.http.assert_not_called()

    def test_setup_hidden_input(self):
        os.environ.clear()
        self.http.side_effect = [payload(TITLE), payload()]
        with patch("sys.stdin.isatty", return_value=True), patch("qfx.getpass", return_value="sample"):
            self.assertEqual(qfx.main(["setup", "--api"]), 0)
        self.assertEqual(self.http.call_args.args[2]["Authorization"], "sample")
        self.assertNotIn("sample", self.output.getvalue() + self.errors.getvalue())

    def test_setup_rejects_telegram(self):
        with self.assertRaises(SystemExit):
            qfx.main(["setup", "--telegram"])
        self.http.assert_not_called()

    def test_interactive(self):
        self.http.side_effect = [payload(TITLE), payload(), payload(self.show)]
        with patch("builtins.input", return_value="9"):
            self.assertEqual(qfx.main(["--api"]), 0)
        self.assertIn("Booking open", self.output.getvalue())
        self.assertEqual(self.http.call_count, 3)

    def test_ambiguous(self):
        self.http.side_effect = [payload(TITLE, TITLE | dict(movie_id=4)), payload()]
        self.assertEqual(qfx.main(["--api", "watch", "boats"]), 2)
        self.assertIn("--id", self.errors.getvalue())

    def test_catalogue_recovers(self):
        self.http.side_effect = [qfx.Retry("offline"), payload(TITLE), payload(), payload(self.show)]
        self.assertEqual(qfx.main(["--api", "watch", MOVIE.title, "--wait"]), 0)
        self.sleep.assert_any_call(60)

    def test_wait_for_listing(self):
        self.http.side_effect = [payload(), payload(), payload(TITLE), payload(), payload(self.show)]
        self.assertEqual(qfx.main(["--api", "watch", MOVIE.title, "--wait"]), 0)
        self.sleep.assert_any_call(300)

    def test_retry_and_notify_once(self):
        self.http.side_effect = [qfx.Retry("offline"), payload(), payload(self.show), {"ok": True}]
        self.assertEqual(qfx.main(["--api", "watch", "--id", "9", "--telegram"]), 0)
        self.assertEqual(self.http.call_count, 4)
        self.assertEqual(self.http.call_args.args[0], "api.telegram.org")
        self.assertNotIn("Authorization", self.http.call_args.args[2])

    def test_closed(self):
        self.http.return_value = payload()
        self.assertEqual(qfx.main(["--api", "check", "--id", "9", "--telegram"]), 1)
        self.assertEqual(self.http.call_count, 1)

    def test_no_token_in_errors(self):
        self.http.side_effect = qfx.Problem("Access denied")
        self.assertEqual(qfx.main(["--api", "watch", "--id", "9"]), 2)
        self.assertNotIn("example", self.errors.getvalue())

    def test_no_infinite_retry(self):
        self.http.side_effect = qfx.Retry("offline")
        self.assertEqual(qfx.main(["--api", "watch", "--id", "9"]), 2)
        self.assertEqual(self.http.call_count, 4)

    def test_no_accidental_opt_in(self):
        for flag in ("--a", "--t"):
            with self.assertRaises(SystemExit):
                qfx.main(["watch", "example", flag])
        self.http.assert_not_called()

    def test_invalid_interval(self):
        with self.assertRaises(SystemExit):
            qfx.main(["--api", "watch", "--id", "9", "--interval", "1"])
        self.http.assert_not_called()


if __name__ == "__main__":
    unittest.main()
