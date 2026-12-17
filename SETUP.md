# Run QFX Movie Tracker from source

**Just want to open the app?** Use the [desktop downloads](https://github.com/SuhanVerse/qfx-movie-tracker#download-and-open). For alerts while your computer is off, follow the [server guide](ALWAYS_ON.md). The steps below are for the command-line edition.

**Start with guest mode.** You don't need to contact QFX for a key, sign in or copy anything from your browser. You need Python, a local browser installation managed by Playwright, and internet access for live checks.

## 1. Download the tracker

1. Get [qfx-movie-tracker.zip](https://github.com/SuhanVerse/qfx-movie-tracker/releases/latest/download/qfx-movie-tracker.zip) from the [latest release](https://github.com/SuhanVerse/qfx-movie-tracker/releases/latest). Extract the ZIP.
2. Open the folder containing `qfx.py` and `requirements.txt`. On Windows, right-click inside it and choose **Open in Terminal**. On macOS or Linux, open Terminal, type `cd ` with a space, drag the folder into the window and press Enter.
3. Check your Python version with `py --version` on Windows or `python3 --version` on macOS and Linux. If it's missing or below 3.12, [install a current Python release](https://www.python.org/downloads/) and reopen your terminal.

Want to try it before installing the browser? Run `py qfx.py demo` on Windows or `python3 qfx.py demo` on macOS or Linux. It shows a simulated **Avengers: Doomsday** alert without going online.

## 2. Install the guest browser

Run one block from the extracted folder. The first command makes a local Python environment called `.venv`. The next two install the pinned Python packages and the Chromium browser used by [Playwright](https://playwright.dev/python/docs/intro). The final command checks the live QFX catalogue once. It sends no alerts.

### Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe qfx.py setup
```

If your Python installation uses `python` instead of `py`, use `python -m venv .venv` for the first line.

### macOS or Linux

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m playwright install chromium
.venv/bin/python qfx.py setup
```

**Guest catalogue verified** means the tracker could read the current and upcoming lists. The movie count changes throughout the week. Showtimes are checked separately when you pick a title.

## 3. Choose a movie

| Task | Windows | macOS or Linux |
| --- | --- | --- |
| Start the picker | `.\.venv\Scripts\python.exe qfx.py` | `.venv/bin/python qfx.py` |
| Check once | `.\.venv\Scripts\python.exe qfx.py check "Avengers: Doomsday"` | `.venv/bin/python qfx.py check "Avengers: Doomsday"` |

Start the picker and enter a movie ID from the list. A unique partial title also works. Keep the computer awake and the terminal open. You can reuse the picker command any time from this folder.

For more control, add one of these to the picker command. Replace the example ID with an ID from your results.

| Goal | Arguments to add |
| --- | --- |
| Find matching titles | `list "Avengers"` |
| Watch a venue or location | `watch --id 123 --cinema "Pokhara"` |
| Filter by date in Nepal | `watch --id 123 --date 2030-10-05` |
| Check every five minutes | `watch --id 123 --interval 300` |
| Wait for a movie that isn't listed yet | `watch "Avengers: Doomsday" --wait` |

With `--wait`, use the full movie title. The tracker checks the catalogue every five minutes or longer. Once it finds the movie, it checks shows at the selected interval. The default is 60 seconds. Use a slower interval if needed to respect QFX's limits.

When a show opens, the tracker prints a booking link and exits. It never reserves seats or pays for tickets. Confirm the venue, date and seats on QFX. Press **Ctrl+C** to stop watching at any time.

## How guest access works

QFX's public website handles its own access to movie listings. Each run launches a temporary browser on your machine without your regular browser profile. The tracker reads only the public movie lists and matching showtime responses. It never extracts or replays the website's authorization header. The browser closes when the tracker exits.

Your computer contacts QFX and the services its website loads. There is no shared tracker server, central account or relay. The tracker doesn't write your choices to a database. The website may use cookies within the temporary session. Use it only where permitted.

## Optional Telegram alerts

Skip this section for terminal alerts. To add Telegram, [create your own bot through BotFather](https://core.telegram.org/bots/tutorial), start a private chat with it and send it a message. From the extracted folder run `python3 -I deploy/chat_id.py` (Windows uses `py -I deploy/chat_id.py`) and follow the private chat prompts. The helper finds the numeric `message.chat.id` for that conversation in your own bot's [incoming updates](https://core.telegram.org/bots/api#getupdates). Keep the token out of your browser address bar and third-party lookup sites.

Use your local secret manager to provide `QFX_TELEGRAM_TOKEN` and `QFX_TELEGRAM_CHAT` to the tracker. Add `--telegram` to a check or watch. The first opening sends the movie title, show details and booking link to that chat. If delivery fails, the opening is still printed in the terminal.

## Optional direct API mode

If you already have QFX-approved read-only access, add `--api` to use the direct client without Playwright. **Upgrading from 1.0?** The tracker now ignores `QFX_PUBLIC_AUTH_TOKEN` unless you include `--api`.

Run `python3 qfx.py setup --api` or `py qfx.py setup --api`. At the hidden prompt enter only the approved Authorization value, including any required prefix. Omit the header name. You may also supply the value through a local secret manager as `QFX_PUBLIC_AUTH_TOKEN`. It goes only to the QFX API over HTTPS. Never use your password, browser cookies or someone else's key.

I couldn't verify a public developer signup. For direct API permission, ask [QFX Customer Services](https://linktr.ee/qfxcinemas) whether automated read-only access to the movie catalogue and showtimes is available and what limits apply. You can skip this step for guest mode.

## Troubleshooting

| What happened | What to do |
| --- | --- |
| Python can't find qfx.py | Extract the ZIP and open the folder containing the script. |
| No module named venv or ensurepip | On Ubuntu, install the Python venv package for your Python version. Then repeat step 2. |
| Playwright or Chromium missing | Repeat step 2. Use the same `.venv` Python for installation and tracking. |
| Guest browser cannot start | Check your connection and [Playwright system requirements](https://playwright.dev/python/docs/intro). Keep browser sandboxing enabled. |
| QFX refuses access, asks for verification or limits requests | Stop the tracker. Check [QFX directly](https://www.qfxcinemas.com/) and respect any restrictions. |
| Incomplete listings or unsupported pagination | Guest mode needs a single page per list. If QFX changes its layout or splits results across pages, check QFX directly. |
| No matching opening | Check the spelling, date and seat availability. An upcoming title can have no bookable shows. |
| No sound | Check your terminal bell settings. The printed alert still appears. |

Run `python3 qfx.py --version` to check your release. To update, extract the next release into a fresh folder and repeat step 2. Keep passwords, tokens, cookies and booking details out of screenshots and issue reports.

## Development

Run `python3 -I -B -m unittest discover -v` for offline tests with Tkinter installed. The command-line tests alone use `python3 -I -B -m unittest discover -p test_qfx.py`. Start the desktop interface with `.venv/bin/python desktop.py` or `.\.venv\Scripts\python.exe desktop.py` on Windows.

To build a native app, use a clean checkout on the target operating system with Python 3.13 and Tkinter. Install `requirements-build.txt` in a fresh virtual environment and run `python scripts/package_desktop.py` from that environment. Use a graphical session or Xvfb on Linux. The packaging script replaces previous build output, checks the window and browser with a local test page, then writes to `release/`. This check can download Chromium if there's no compatible local browser. See the [desktop workflow](https://github.com/SuhanVerse/qfx-movie-tracker/blob/main/.github/workflows/desktop.yml) for exact build steps.
