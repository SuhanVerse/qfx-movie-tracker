"""Local QFX desktop app. The GUI uses guest listings only."""

from contextlib import contextmanager
from datetime import datetime, date
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox
import webbrowser

import qfx

INK, TEAL, PAPER = "#142638", "#007367", "#f5f6f1"
GRAY, BORDER, GOLD = "#506371", "#cad3d3", "#ffcb68"
APP = "QFX Movie Tracker"


def local_browser():
    if sys.platform == "win32":
        roots = [Path(os.environ[k]) for k in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA")
                 if os.environ.get(k)]
        paths = [root / child for child in ("Microsoft/Edge/Application/msedge.exe",
                                            "Google/Chrome/Application/chrome.exe") for root in roots]
    elif sys.platform == "darwin":
        paths = [root / f"{name}.app/Contents/MacOS/{name}"
                 for root in (Path("/Applications"), Path.home() / "Applications")
                 for name in ("Google Chrome", "Microsoft Edge", "Chromium")]
    else:
        paths = map(Path, ("/opt/google/chrome/chrome", "/usr/bin/google-chrome",
                           "/usr/bin/microsoft-edge", "/usr/lib/chromium/chromium", "/usr/bin/chromium"))
    return next((str(p) for p in paths if p.is_file() and os.access(p, os.X_OK)), None)


def cache():
    if sys.platform == "win32":
        root = Path(os.environ["LOCALAPPDATA"])
    elif sys.platform == "darwin":
        root = Path.home() / "Library/Caches"
    else:
        root = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    return root / "qfx-movie-tracker" / "browsers"


def installed():
    return (cache() / "ready-" / "1.65.3").is_file()


def install_browser():
    import playwright
    driver = Path(playwright.__file__).parent / "driver"
    node = driver / ("node.exe" if sys.platform == "win32" else "node")
    cmd = [str(node), str(driver / "package/cli.js"), "install", "chromium", "--only-shell"]
    env = {k: v for k, v in os.environ.items() if not k.startswith(("QFX_", "PLAYWRIGHT_"))}
    env["PLAYWRIGHT_BROWSERS_PATH"] = str(cache())
    subprocess.run(cmd, check=True, timeout=600, env=env, stdin=subprocess.DEVNULL,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    marker = cache() / "ready-" / "1.65.3"
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.touch()


@contextmanager
def session():
    # Use the managed cache only after the person chooses the browser download.
    os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(cache())
    os.environ.pop("PLAYWRIGHT_NODEJS_PATH", None)
    with qfx.guest_browser(None if installed() else local_browser()) as guest:
        yield guest


def track(guest, movie, title, venue, day, watch, stop, emit):
    while not stop.is_set():
        now = datetime.now(qfx.NEPAL)
        if day and day < now.date():
            raise qfx.Problem("The show date has passed in Nepal. Choose another date.")
        if movie is None:
            matches = [item for item in qfx.catalogue(guest)
                       if qfx.normalize(item.title) == qfx.normalize(title)]
            if len(matches) > 1:
                raise qfx.Problem("Several listings have this title. Reload and choose a movie ID.")
            if not matches:
                emit("waiting", "Waiting for the full title to appear. Checking every 5 minutes.")
                stop.wait(300)
                continue
            movie = matches[0]
        if stop.is_set():
            break
        shows = qfx.openings(guest.rows(f"movie-shows/{movie.id}"), movie,
                             datetime.now(qfx.NEPAL), venue, day)
        if stop.is_set():
            break
        if shows:
            emit("found", (movie, shows))
            return
        if not watch:
            emit("empty", "No matching openings yet. Start watching to check every minute.")
            return
        emit("waiting", f"Checked at {now:%H:%M:%S} Nepal time. No opening yet. Checking every minute.")
        stop.wait(60)


def ticket(parent):
    canvas = tk.Canvas(parent, bg=INK, width=100, height=65, highlightthickness=0)
    canvas.pack(side="right", padx=(10, 0))
    canvas.create_polygon(4, 18, 88, 3, 96, 48, 12, 63, fill=GOLD)
    for x, y in [(8, 40), (92, 26)]:
        canvas.create_oval(x-6, y-6, x+6, y+6, fill=INK, outline="")
    canvas.create_line(66, 7, 74, 52, dash=(3, 3), fill=INK, width=2)
    canvas.create_polygon(39, 20, 45, 30, 56, 30, 48, 38, 52, 49, 41, 43,
                          32, 50, 34, 39, 25, 33, 36, 31, fill=INK)
    for i in range(4):
        canvas.create_line(76+3*i, 18, 80+3*i, 38, width=i%2+1, fill=INK)


def label(parent, text, size=11, color=INK, bold=False, **opts):
    return tk.Label(parent, text=text, bg=parent["bg"], fg=color, anchor="w",
                    font=("TkDefaultFont", size, "bold" if bold else "normal"), **opts)


class Window:
    def __init__(self, root, start=True):
        self.root = root
        self.events = queue.Queue()
        self.stop = threading.Event()
        self.movies = {}
        self.busy = self.closing = False
        self.url = None
        root.title(APP)
        root.configure(bg=PAPER)
        root.minsize(615, 620)
        root.geometry("710x680")
        root.protocol("WM_DELETE_WINDOW", self.close)
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(".", font=("TkDefaultFont", 11))
        style.configure("TButton", padding=(12, 9), background="white", foreground=INK,
                        bordercolor=BORDER, lightcolor="white", darkcolor="white")
        style.map("TButton", background=[("active", "#e4ecea")])
        style.configure("Primary.TButton", background=TEAL, foreground="white",
                        lightcolor=TEAL, darkcolor=TEAL, bordercolor=TEAL,
                        font=("TkDefaultFont", 11, "bold"))
        style.map("Primary.TButton", background=[("disabled", "#63767c"), ("active", "#00554c")],
                  foreground=[("disabled", "white")])
        for name in ("TCombobox", "TEntry"):
            style.configure(name, padding=8, fieldbackground="white", bordercolor=BORDER)
        header = tk.Frame(root, bg=INK, padx=28, pady=17)
        header.pack(fill="x")
        ticket(header)
        label(header, "NEPAL    /    SHOWTIME ALERTS", 9, GOLD, True).pack(anchor="w")
        label(header, APP, 23, "white", True).pack(anchor="w", pady=(3, 0))
        body = tk.Frame(root, bg=PAPER, padx=28, pady=18)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=1)
        body.rowconfigure(7, weight=1)
        label(body, "Choose a movie or type its full title", 11, bold=True).grid(row=0, sticky="w")
        pick = tk.Frame(body, bg=PAPER)
        pick.grid(row=1, sticky="ew", pady=(5, 14))
        self.reload = ttk.Button(pick, text="Reload", command=self.load)
        self.reload.pack(side="right", padx=(8, 0))
        self.title = ttk.Combobox(pick, font=("TkDefaultFont", 12), height=12)
        self.title.pack(fill="x", expand=True)
        filters = tk.Frame(body, bg=PAPER)
        filters.grid(row=2, sticky="ew")
        filters.columnconfigure(0, weight=3)
        filters.columnconfigure(1, weight=2)
        label(filters, "Cinema or city", bold=True).grid(row=0, column=0, sticky="w")
        label(filters, "Date  ·  YYYY-MM-DD", bold=True).grid(row=0, column=1, sticky="w")
        self.venue = ttk.Entry(filters, width=20, font=("TkDefaultFont", 11))
        self.venue.grid(row=1, column=0, sticky="ew", padx=(0, 16), pady=5)
        self.day = ttk.Entry(filters, width=16, font=("TkDefaultFont", 11))
        self.day.grid(row=1, column=1, sticky="ew", pady=5)
        label(body, "Leave both blank for all venues and dates. Times are local to Nepal.", 10, GRAY).grid(
            row=3, sticky="w")
        actions = tk.Frame(body, bg=PAPER)
        actions.grid(row=4, sticky="ew", pady=(18, 18))
        self.main = ttk.Button(actions, text="Start watching", style="Primary.TButton",
                               command=self.primary)
        self.main.pack(side="left", fill="x", expand=True)
        self.check = ttk.Button(actions, text="Check once", command=lambda: self.begin(False))
        self.check.pack(side="left", padx=(10, 0))
        self.status = label(body, "Ready", 13, TEAL, True)
        self.status.grid(row=5, sticky="w")
        self.detail = label(body, "Select a movie to begin.", 10, GRAY, justify="left")
        self.detail.grid(row=6, sticky="ew", pady=(4, 9))
        self.results = tk.Text(body, wrap="word", bg="white", fg=INK, height=5, width=30,
                               relief="flat", borderwidth=0, highlightthickness=1, highlightbackground=BORDER,
                               padx=12, pady=9, spacing3=4, font=("TkDefaultFont", 11), state="disabled")
        self.results.grid(row=7, sticky="nsew")
        self.display("Matching showtimes will appear here.")
        footer = tk.Frame(body, bg=PAPER)
        footer.grid(row=8, sticky="ew", pady=(12, 0))
        self.book = ttk.Button(footer, text="Open QFX", command=self.open_link)
        self.book.pack(side="right")
        label(footer, "Keep this window open while watching.", 10, GRAY).pack(side="left")
        body.bind("<Configure>", lambda event: self.detail.configure(wraplength=max(250, event.width-65)))
        self.title.bind("<Return>", lambda _: self.begin(True))
        self.advanced = tk.Menu(root, tearoff=False)
        tools = tk.Menu(self.advanced, tearoff=False)
        tools.add_command(label="Download managed Chromium", command=self.download)
        self.advanced.add_cascade(label="Browser", menu=tools)
        root.configure(menu=self.advanced)
        root.after(100, self.poll)
        self.needs_browser = not installed() and local_browser() is None
        if start:
            self.load()

    def open_link(self):
        url = self.url or qfx.SITE
        if sys.platform.startswith("linux") and getattr(sys, "frozen", False):
            env = os.environ.copy()
            env["LD_LIBRARY_PATH"] = env.get("LD_LIBRARY_PATH_ORIG", "")
            subprocess.Popen(["/usr/bin/xdg-open", url], env=env)
        else:
            webbrowser.open(url)

    def set_status(self, title, detail, error=False):
        self.status.configure(text=title, fg="#ae3c2c" if error else TEAL)
        self.detail.configure(text=detail)

    def display(self, text):
        self.results.configure(state="normal")
        self.results.delete("1.0", "end")
        self.results.insert("end", text)
        self.results.configure(state="disabled")

    def controls(self, busy):
        self.busy = busy
        for widget in (self.title, self.day, self.venue, self.check, self.reload):
            widget.configure(state="disabled" if busy or self.needs_browser else "normal")
        self.main.configure(text="Stop" if busy else
                            ("Download browser" if self.needs_browser else "Start watching"),
                            state="normal")

    def load(self):
        if self.needs_browser:
            self.controls(False)
            self.set_status("Browser needed", "Download a local copy of Chromium to read public showtimes.")
            return
        self.set_status("Loading movies", "Getting current and upcoming titles from QFX…")
        self.launch("load")

    def download(self):
        if not self.busy and messagebox.askyesno(
                APP, "Download a local Chromium browser for the tracker? This may take several minutes."):
            self.needs_browser = True
            self.primary()

    def primary(self):
        if self.busy:
            self.stop.set()
            self.main.configure(state="disabled")
            self.set_status("Stopping", "Finishing the current request…")
        elif self.needs_browser:
            self.set_status("Downloading Chromium", "This one-time download may take several minutes.")
            self.launch("install")
            self.main.configure(state="disabled", text="Downloading…")
        else:
            self.begin(True)

    def begin(self, watch):
        if self.busy or self.needs_browser:
            return
        title, venue, raw = (w.get().strip() for w in (self.title, self.venue, self.day))
        movie = self.movies.get(title)
        if not qfx.normalize(title):
            return self.set_status("Choose a movie", "Select a title or type a movie name.", True)
        if venue and not qfx.normalize(venue):
            return self.set_status("Check the venue", "Enter a cinema name or city.", True)
        try:
            day = date.fromisoformat(raw) if raw else None
            if day and day < datetime.now(qfx.NEPAL).date():
                raise ValueError
        except ValueError:
            return self.set_status("Check the date", "Use today or a future date in YYYY-MM-DD format.", True)
        if not movie:
            matches = qfx.choose(list(self.movies.values()), title)
            if len(matches) > 1:
                return self.set_status("Choose a listing", "Several movies match. Pick a title from the list.", True)
            if matches:
                movie = matches[0]
            elif not watch or not messagebox.askyesno(
                    APP, f"Wait for “{title}” to appear in the catalogue? It will be checked every 5 minutes."):
                return self.set_status("Movie not listed", "Check the spelling or reload the list.", True)
        self.url = None
        self.book.configure(text="Open QFX")
        self.display("")
        self.set_status("Checking showtimes", movie.title if movie else title)
        self.launch("track", movie, title, venue, day, watch)

    def launch(self, job, *args):
        self.controls(True)
        self.stop.clear()
        threading.Thread(target=self.worker, args=(job, *args), daemon=True).start()

    def worker(self, job, *args):
        def emit(kind, value):
            self.events.put((kind, value))
        try:
            if job == "install":
                install_browser()
                emit("installed", None)
            if not self.stop.is_set():
                with session() as guest:
                    if job == "track":
                        track(guest, *args, self.stop, emit)
                    else:
                        emit("movies", qfx.catalogue(guest))
        except qfx.Problem as exc:
            emit("error", str(exc).split(" See https:")[0])
        except Exception:
            emit("error", "Check the network and browser installation, then try again.")
        finally:
            emit("done", None)

    def poll(self):
        while not self.events.empty():
            kind, value = self.events.get_nowait()
            if kind == "done":
                self.controls(False)
                if self.closing:
                    return self.root.destroy()
                if self.stop.is_set():
                    self.set_status("Stopped", "No more checks are running.")
                continue
            if self.stop.is_set():
                continue
            if kind == "installed":
                self.needs_browser = False
            if kind == "movies":
                self.url = None
                self.book.configure(text="Open QFX")
                self.display("Matching showtimes will appear here.")
                self.title.set("")
                self.movies = {f"{m.title}   ·   #{m.id}": m for m in value}
                self.title.configure(values=list(self.movies))
                self.title.focus_set()
                amount = "1 movie" if len(value) == 1 else f"{len(value)} movies"
                self.set_status("Ready", f"{amount} loaded. Choose a title to get started.")
            if kind == "waiting":
                self.set_status("Watching", value)
            if kind == "empty":
                self.set_status("Checked", value)
            if kind == "error":
                self.set_status("Could not complete the check", value, True)
            if kind == "found":
                self.url = value[0].url
                self.display("\n".join(value[1]))
                count = len(value[1])
                self.set_status("Booking open", f"{value[0].title}  ·  {count} matching show" + ("s" if count != 1 else ""))
                self.book.configure(text="Book on QFX")
                self.root.bell()
                self.root.deiconify()
                self.root.lift()
        self.root.after(100, self.poll)

    def close(self):
        if self.busy:
            self.closing = True
            self.primary()
        else:
            self.root.destroy()


def main():
    root = tk.Tk()
    if sys.argv[1:] == ["--self-test"]:
        root.withdraw()
        Window(root, start=False)
        root.update_idletasks()
        if not local_browser() and not installed():
            install_browser()
        with session() as guest:
            guest.page.set_content("<title>Local check</title>")
            if guest.page.title() != "Local check":
                raise RuntimeError("Browser startup failed")
        root.destroy()
        return
    Window(root)
    root.mainloop()


if __name__ == "__main__":
    main()
