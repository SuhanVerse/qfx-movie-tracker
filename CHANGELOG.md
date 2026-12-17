# Changelog

## [1.2.0](https://github.com/SuhanVerse/qfx-movie-tracker/releases/tag/v1.2.0)

- Open a desktop app on Windows x64, Linux x64 or Apple silicon Macs. Python is included. Use a local browser or download Chromium from the window.
- Choose a movie, wait for an upcoming title, filter by venue and date, and open QFX when a match appears.
- Use the [always-on guide](ALWAYS_ON.md) to set up a personal Ubuntu watch with Telegram, a private chat ID helper and a systemd service.
- The command-line interface remains available with optional Telegram and direct API modes.

## [1.1.0](https://github.com/SuhanVerse/qfx-movie-tracker/releases/tag/v1.1.0)

- Guest mode is the default. Follow [the setup guide](SETUP.md) to install Playwright and Chromium locally. No personal QFX key or login is needed.
- Run `setup` to check the guest catalogue once. The demo and offline tests still work with just Python.
- For existing direct API setups, add `--api` explicitly. Telegram alerts still require `--telegram` and your own settings.
- The tracker reads the full schedule and ignores date-filtered copies. It stops on unsupported pagination or denied access.

## [1.0.0](https://github.com/SuhanVerse/qfx-movie-tracker/releases/tag/v1.0.0)

First packaged release. The original use case was tracking the opening of **Avengers: Doomsday** bookings at QFX.

- Try a simulated opening offline or check your approved QFX catalogue access with `setup`.
- Choose a movie by title or ID, filter by venue and date, or wait for an upcoming listing.
- Get one terminal alert with the booking link and optionally send it to your own Telegram chat.
- Follow the [setup guide](SETUP.md) on Windows, macOS or Linux. Python 3.12 or newer is required.
