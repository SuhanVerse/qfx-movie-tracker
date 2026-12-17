# Set up QFX Movie Tracker

**First time here?** Start with the demo. Live tracking needs permission and an API authorization value from QFX. A regular ticketing login alone won't configure this tool.

## 1. Download and run the demo

1. Download [qfx-movie-tracker.zip](https://github.com/SuhanVerse/qfx-movie-tracker/releases/latest/download/qfx-movie-tracker.zip) from the [latest release](https://github.com/SuhanVerse/qfx-movie-tracker/releases/latest) and extract it. You don't need Git or a GitHub account.
2. Open the extracted folder containing `qfx.py`. On Windows, right-click inside the folder and select **Open in Terminal**. On macOS or Linux, open Terminal, type `cd ` with a space, drag the folder into the window and press Enter.
3. Check your Python version and run the demo using the commands for your system.

| System | Check Python | Run the demo |
| --- | --- | --- |
| Windows | `py --version` | `py qfx.py demo` |
| macOS or Linux | `python3 --version` | `python3 qfx.py demo` |

If the command is missing or the version is below 3.12, [install a current Python release](https://www.python.org/downloads/) and reopen your terminal. On Windows, `python` also works if it points to Python 3.12 or newer.

Look for **Offline demo** and **Booking open · Avengers: Doomsday**. This uses simulated data and sends no requests. If the demo works, installation is complete.

## Request access

I couldn't find a public developer signup or a documented way to generate your own QFX API key. QFX decides whether it can offer this access.

1. Open [QFX Cinemas' official links](https://linktr.ee/qfxcinemas) and choose **Customer Services**. You can also check [How can I contact QFX Cinemas?](https://www.qfxcinemas.com/faqs).
2. Ask whether QFX permits automated read-only checks. You can adapt this message.

> Hello QFX team, I'd like to use an independent Python tracker for personal movie alerts in Nepal. It reads your current and upcoming movie lists and checks showtimes for one movie every 60 seconds. It never books or holds seats. Do you allow this use? If so, could you provide the approved way to access the catalogue and showtimes, the required Authorization value format, and your rate limits? The project is https://github.com/SuhanVerse/qfx-movie-tracker.

3. Wait for QFX to confirm permission and a compatible access method. The tracker accepts a single HTTP `Authorization` value for `website-api.qfxcinemas.com`. If QFX offers a different API or authentication method, this version may need an update.

If QFX doesn't offer access, you can still use the demo and [check shows manually on QFX](https://www.qfxcinemas.com/). The project cannot issue credentials. Never paste a password, browser cookie, session token or another person's key.

## 2. Verify access privately

Run the command for your system.

| Windows | macOS or Linux |
| --- | --- |
| `py qfx.py setup` | `python3 qfx.py setup` |

At the hidden prompt, paste **only the value** QFX approved. Include any prefix QFX requires and omit the literal header name `Authorization:`. Nothing appears as you paste. Press Enter.

- **Catalogue access verified** means the tracker could read the movie lists. Showtimes are checked separately when you pick a movie.
- **Live access unchecked** means you skipped the prompt. Pressing Enter with an empty prompt lets you do this.
- **HTTP 401 or 403** means QFX refused the request. Stop and confirm permission, expiry and the required value format with QFX.

Setup never starts a watch, sends an alert or saves a key. Each new run prompts again unless a local secret manager supplies `QFX_PUBLIC_AUTH_TOKEN` in the process environment. Despite the name, treat the value as private. Keep it out of shell commands, source files, screenshots and GitHub.

## 3. Pick a movie

Run `py qfx.py` on Windows or `python3 qfx.py` on macOS or Linux. Enter the approved value when prompted. Choose a movie ID from the list and press Enter. Watching starts immediately.

To check once instead, use `python3 qfx.py check "Avengers: Doomsday"`. Substitute your title. On Windows use `py` in place of `python3` throughout.

| I want to… | Example |
| --- | --- |
| Search by part of a name | `python3 qfx.py list "Avengers"` |
| Pick an ID from the results | `python3 qfx.py watch --id 123` |
| Filter by venue or location | `python3 qfx.py watch --id 123 --cinema "Pokhara"` |
| Limit shows to one date | `python3 qfx.py watch --id 123 --date 2030-10-05` |
| Check every five minutes | `python3 qfx.py watch --id 123 --interval 300` |
| Wait for an unlisted movie | `python3 qfx.py watch "Avengers: Doomsday" --wait` |

Replace `123` with an ID from your results. All dates and times use Nepal time. A unique partial title works for a listed movie. With `--wait`, use the full title. The tracker looks for it every five minutes or longer, then checks its shows at your chosen interval. Use QFX's permitted frequency. The tracker accepts intervals from 30 to 86400 seconds.

Keep your computer awake and the terminal open. The tracker exits on the first match. If you see **No matching opening** while watching, it will check again. Press **Ctrl+C** to stop. When a show appears, open the printed link and confirm the venue, date, price and seats on QFX before paying.

## Optional Telegram alerts

Terminal alerts work on their own. To add Telegram, [create your own bot through BotFather](https://core.telegram.org/bots/tutorial), start a private chat with it, and send it a message. Use the numeric `message.chat.id` for that conversation from your own bot's [incoming updates](https://core.telegram.org/bots/api#getupdates). Avoid pasting your bot token into a browser address bar or a third-party lookup site.

Use your local secret manager to provide `QFX_TELEGRAM_TOKEN` and `QFX_TELEGRAM_CHAT` to the tracker. Add `--telegram` to a check or watch, for example `python3 qfx.py watch --id 123 --telegram`. The first opening sends the movie title, show details and booking link to that chat. The QFX authorization value goes only to QFX. If delivery fails, the opening is still printed in the terminal.

## Troubleshooting

| What happened | What to do |
| --- | --- |
| Python can't find qfx.py | Extract the ZIP and open the folder that contains the script. |
| Hidden input unavailable | Run from a regular interactive terminal. |
| Multiple titles match | Use `list` and choose a numeric ID. |
| No opening despite a listing | Check the cinema spelling, date and seat availability. An upcoming listing can have no bookable shows. |
| Rate limited | Stop. Check QFX's limits before running again. |
| The show data format changed | Use QFX directly and report the error without any credentials. |
| No sound | Check your terminal bell settings. A visible alert still appears. |

Run `python3 qfx.py --version` to check your release and `python3 qfx.py --help` to see the options. To update, download the next release into a fresh folder.
