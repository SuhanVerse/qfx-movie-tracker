# QFX Movie Tracker

[Download the latest ZIP](https://github.com/SuhanVerse/qfx-movie-tracker/releases/latest/download/qfx-movie-tracker.zip) · [Setup guide](SETUP.md) · [Release notes](https://github.com/SuhanVerse/qfx-movie-tracker/releases) · [Tests](https://github.com/SuhanVerse/qfx-movie-tracker/actions/workflows/ci.yml)

I built this tracker because I wanted to know when **Avengers: Doomsday** tickets went on sale at QFX in Nepal. Now you can pick any movie, narrow it down to a cinema and date, and get a booking link when a matching show opens.

**Live checks need read-only access from QFX.** I couldn't find a public API signup. The [access guide](SETUP.md#request-access) includes a message you can send to QFX. Anyone can run the offline demo.

## Try the original movie

Download and extract the ZIP. Open a terminal in the folder containing `qfx.py`. Use Python 3.12 or newer. No extra packages are needed.

| Task | Windows | macOS or Linux |
| --- | --- | --- |
| Try the demo | `py qfx.py demo` | `python3 qfx.py demo` |
| Check API access | `py qfx.py setup` | `python3 qfx.py setup` |
| Pick a movie | `py qfx.py` | `python3 qfx.py` |

The demo uses a made-up cinema and time.

```text
Offline demo · simulated show · Nepal time
Booking open · Avengers: Doomsday
2030-10-05 19:00  Example Cinema · Kathmandu
```

## Track a movie

With access, run the tracker without arguments and enter a title or ID from the list. You can also use commands directly. Replace the title, venue and date with your own.

```sh
# Find matching titles and IDs
python3 qfx.py list "Avengers"

# Check once
python3 qfx.py check "Avengers: Doomsday"

# Watch a venue on a particular day in Nepal
python3 qfx.py watch "Avengers: Doomsday" --cinema "Example Cinema" --date 2030-10-05

# Wait for a title that hasn't appeared in the catalogue yet
python3 qfx.py watch "Avengers: Doomsday" --wait
```

The tracker checks a listed movie every 60 seconds by default. Leave your terminal open and computer awake. It rings the terminal bell, prints matching shows and a booking link, then exits. [Telegram alerts](SETUP.md#optional-telegram-alerts) are optional. Press **Ctrl+C** to stop early.

The tracker skips private, disabled, unconfirmed, full and past-cutoff shows. Seats can change before checkout. You complete the purchase on QFX.

## Development

Run `python3 -I -B -m unittest discover -v` for the offline tests. See the [changelog](CHANGELOG.md) for version history. When reporting a problem, share the command with private values removed, your Python version and the error text. Keep tokens, cookies and booking details out of issues.

Independent project, unaffiliated with QFX Cinemas or the film's creators. [MIT license](LICENSE).
