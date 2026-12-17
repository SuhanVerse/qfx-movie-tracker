# QFX Movie Tracker

I built this to catch the moment **Avengers: Doomsday** tickets went on sale at QFX in Nepal. Now you can follow any movie and get a booking link when a matching show opens.

## Download and open

**No Python installation, terminal commands or QFX login needed.** Pick your computer below. Each desktop download includes the Python runtime.

| Computer | Download | How to open |
| --- | --- | --- |
| Windows 10 or 11 · x64 | [Windows app](https://github.com/SuhanVerse/qfx-movie-tracker/releases/latest/download/qfx-windows-x64.exe) | Double-click the EXE. |
| Linux · x64, built on Ubuntu 24.04 | [Linux archive](https://github.com/SuhanVerse/qfx-movie-tracker/releases/latest/download/qfx-linux-x64.tar.gz) | Extract, then open **QFX Movie Tracker**. If needed, allow execution in the file's Properties → Permissions. |
| macOS · Apple silicon | [Mac app](https://github.com/SuhanVerse/qfx-movie-tracker/releases/latest/download/qfx-macos-arm64.zip) | Extract the ZIP and open **QFX Movie Tracker**. |

The builds have no verified publisher signature or Apple notarization. Your OS may warn or block them. Keep security controls enabled. If blocked, use the [source setup](SETUP.md). [Release notes and SHA256SUMS](https://github.com/SuhanVerse/qfx-movie-tracker/releases/latest) are available for each version.

## Watch a movie

1. Open the app with an internet connection. It uses a fresh guest session in Edge or Chrome. If prompted, click **Download browser** to let Playwright install a local copy of Chromium.
2. Pick a title from the list. To watch an upcoming movie that isn't listed yet, type its full title and confirm the wait when prompted.
3. Leave the filters blank for all shows, or enter a cinema or city and a date in `YYYY-MM-DD` format. Times are in Nepal time.
4. Click **Start watching** and keep the window open and your computer awake. Use **Check once** for a single lookup or **Stop** to end a watch.
5. When a show opens, the tracker stops checking, sounds a bell if enabled and lists the matching times. Click **Book on QFX** to choose seats and pay. Availability can change before checkout.

![Desktop app showing a simulated Avengers: Doomsday opening at Example Cinema](docs/desktop.png)

*Simulated opening. The venue, time and movie ID are examples.*

Listed movies are checked every minute. Unlisted titles are checked every five minutes. If the list fails to load, check your connection and click **Reload**. For an incompatible local browser, choose **Browser → Download managed Chromium**. If QFX restricts access or asks for verification, stop and [check QFX directly](https://www.qfxcinemas.com/).

## Run it your way

- [Always-on server guide](ALWAYS_ON.md) — use your own Ubuntu VM and Telegram bot to get a phone message while your computer is off. Includes the original tech stack, startup, troubleshooting and shutdown.
- [Source setup and command reference](SETUP.md) — install the [source ZIP](https://github.com/SuhanVerse/qfx-movie-tracker/releases/latest/download/qfx-movie-tracker.zip) for terminal use, offline demo, optional Telegram alerts and approved direct API access.
- [Changelog](CHANGELOG.md) · [Offline tests](https://github.com/SuhanVerse/qfx-movie-tracker/actions/workflows/ci.yml) · [Desktop builds](https://github.com/SuhanVerse/qfx-movie-tracker/actions/workflows/desktop.yml)

Guest mode reads public movie and showtime responses on your device. It does not use your signed-in browser profile or a shared tracker account. Use it only where permitted. Keep tokens, cookies and booking details out of issues.

Independent project, unaffiliated with QFX Cinemas or the film's creators. [MIT license](LICENSE).
