# QFX Movie Tracker

Pick a movie and get a terminal alert when QFX Cinemas Nepal lists a bookable show. Watch all venues or narrow the search to a cinema, location and date. The tracker prints a booking link and exits after the first match.

## Try it offline

Use Python 3.12 or newer. There are no packages to install.

```sh
git clone https://github.com/SuhanVerse/qfx-movie-tracker.git
cd qfx-movie-tracker
python3 qfx.py demo
```

```text
Offline demo · fictional show · Nepal time
Booking open · Midnight Lanterns
2030-10-05 19:00  Example Cinema · Kathmandu
```

## Watch a movie

Live checks require an authorized read-only QFX API header value. Ask QFX for access if you need it. Keep your account password and browser cookies private. Without API access you can still run the demo and tests.

```sh
python3 qfx.py
```

Enter the header value at the hidden prompt, then type a movie title or ID from the list. Leave the terminal open and your computer awake. Press **Ctrl+C** to stop. The terminal bell may be muted on your system.

For repeat use, a local secret manager can supply `QFX_PUBLIC_AUTH_TOKEN` to the process. The script sends this value only to the QFX API over HTTPS. It never writes it to a file. Keep credentials out of commands, screenshots and Git.

### Examples

Replace the fictional titles, venue and ID with your own choices.

```sh
# Find a title or its numeric ID
python3 qfx.py list "Lanterns"

# Check once
python3 qfx.py check "Midnight Lanterns"

# Watch one venue on a specific date
python3 qfx.py watch --id 123 --cinema "Example Cinema" --date 2030-10-05

# Wait for a movie that has yet to appear in the catalogue
python3 qfx.py watch "Midnight Lanterns" --wait
```

A unique partial title works. When several titles match, choose an ID. With `--wait`, the tracker checks the catalogue every five minutes or longer for the full title. Once selected, it polls that movie every 60 seconds. Use `--interval 120` for slower checks. The minimum is 30 seconds.

All times use Nepal time. The tracker skips private, disabled, unconfirmed, full and past-cutoff shows. Seats may change between the alert and checkout. Complete your purchase on QFX.

### Optional Telegram alert

To receive one message, supply your own `QFX_TELEGRAM_TOKEN` and numeric `QFX_TELEGRAM_CHAT` through your local environment and add `--telegram` to `check` or `watch`. Start a chat with your bot first. Telegram receives the movie title, matching shows and booking link only when you enable this option and a show matches.

## Troubleshooting

- HTTP 401 or 403 means access was refused. Verify your authorization before trying again.
- If QFX limits requests or returns an unsupported format, the tracker stops. Check QFX directly.
- A single check exits with code 0 for an opening, 1 for no match and 2 for an error.

Run the offline tests with `python3 -I -B -m unittest discover -v`.

Independent project, unaffiliated with QFX Cinemas. Use only with permission and respect the site's limits. [MIT license](LICENSE).
