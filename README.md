# QFX Movie Tracker

[Download the ZIP](https://github.com/SuhanVerse/qfx-movie-tracker/releases/latest/download/qfx-movie-tracker.zip) · [Setup guide](SETUP.md) · [Releases](https://github.com/SuhanVerse/qfx-movie-tracker/releases) · [Tests](https://github.com/SuhanVerse/qfx-movie-tracker/actions/workflows/ci.yml)

I built this tracker to find out when **Avengers: Doomsday** tickets went on sale at QFX in Nepal. Now you can follow any movie, filter by cinema or date, and get a booking link when a show opens.

**No QFX login or API key is needed for guest mode.** The tracker opens QFX in a temporary Chromium browser on your computer. The website handles its own requests. The tracker reads the movie lists and showtimes the site returns. You can use it without a cloud server or Telegram account.

## Get started

Install [Python 3.12 or newer](https://www.python.org/downloads/), extract the [latest ZIP](https://github.com/SuhanVerse/qfx-movie-tracker/releases/latest/download/qfx-movie-tracker.zip) and open a terminal in the folder containing `qfx.py`. Run the block for your system once.

**Windows PowerShell**

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe qfx.py setup
```

**macOS or Linux**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m playwright install chromium
.venv/bin/python qfx.py setup
```

When you see **Guest catalogue verified**, run the command below and pick a movie ID. Use the same command next time.

| Windows | macOS or Linux |
| --- | --- |
| `.\.venv\Scripts\python.exe qfx.py` | `.venv/bin/python qfx.py` |

Keep the terminal open and your computer awake. The tracker checks a listed movie every 60 seconds by default. It rings the terminal bell, prints matching shows and a booking link, then exits. Press **Ctrl+C** to stop early.

## Try the original movie

Run `python3 qfx.py demo` or `py qfx.py demo` before installation to see an offline example. The time and cinema are made up.

```text
Offline demo · simulated show · Nepal time
Booking open · Avengers: Doomsday
2030-10-05 19:00  Example Cinema · Kathmandu
```

## More ways to watch

Replace the movie, venue and date with your choices. On Windows, replace `.venv/bin/python` with `.\.venv\Scripts\python.exe`.

```sh
.venv/bin/python qfx.py list "Avengers"
.venv/bin/python qfx.py check "Avengers: Doomsday"
.venv/bin/python qfx.py watch "Avengers: Doomsday" --cinema "Pokhara" --date 2030-10-05
.venv/bin/python qfx.py watch "Avengers: Doomsday" --wait
```

The tracker skips private, disabled, unconfirmed, full and past-cutoff shows. Seats can change before checkout. Complete your purchase on QFX.

Read the [setup guide](SETUP.md) for optional Telegram alerts, direct API access and troubleshooting. Guest mode depends on the public QFX website. Use it only where permitted and respect the site's limits.

## Development

Run `python3 -I -B -m unittest discover -v` for the offline tests. See the [changelog](CHANGELOG.md) for version history. Keep tokens, cookies and booking details out of issues.

Independent project, unaffiliated with QFX Cinemas or the film's creators. [MIT license](LICENSE).
