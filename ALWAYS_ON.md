# Run a QFX watch while your laptop is off

Use this guide if you want a message on your phone when a show opens. Your own Linux server checks QFX every two minutes and sends one Telegram message on the first match. You can then open QFX to choose seats and pay. If you can leave your computer awake, the [desktop app](https://github.com/SuhanVerse/qfx-movie-tracker/releases/latest) is simpler.

## What runs where

| Job | Original Avengers: Doomsday setup | What you get here |
| --- | --- | --- |
| Stay online | Oracle Cloud VM running Ubuntu and systemd | Your own Ubuntu VM on Oracle Cloud or another host |
| Read showtimes | Python tracker with direct access | Python 3.12, Playwright and headless Chromium reading guest listings |
| Remember alerts | SQLite event history and separate delivery workers | A local file called `sent` marks one successful watch |
| Notify | Telegram, SMTP email and separate phone workers | Telegram Bot API and the system journal |
| Notice outages | External heartbeat monitor | Manual status checks. Add your own monitor if needed. |

This guide recreates the core watch using only public release files. It needs no QFX login, API key, saved browser session, shared server or maintainer account. You control the VM, bot and recipient. Use the site only where permitted. Stop if it asks for verification or limits access.

## 1. Prepare a server

Create a fresh **Ubuntu 24.04 LTS x86-64** VM. For [Oracle Cloud](https://docs.oracle.com/en-us/iaas/Content/Compute/Tasks/launchinginstance.htm), choose Compute → Instances → Create instance, select the Ubuntu image and a compatible shape, and add your SSH public key. Check compute, storage and networking charges before creating it. Keep the private key on your computer.

Allow SSH from your own address and outbound internet access. The tracker needs no inbound web port. Connect as the Ubuntu administrator using the SSH instructions for your instance. Run the following commands on that server. They assume a clean installation.

## 2. Install the public release

The download below pins version 1.2.0 so the commands match the files. Compare the checksum with the release before installing. Stop if verification fails.

```sh
sudo apt update
sudo apt install -y python3-venv unzip curl ca-certificates
mkdir -p ~/qfx-install
cd ~/qfx-install
base=https://github.com/SuhanVerse/qfx-movie-tracker/releases/download/v1.2.0
curl -fLO "$base/qfx-movie-tracker.zip"
curl -fLO "$base/SHA256SUMS"
grep '  qfx-movie-tracker\.zip$' SHA256SUMS | sha256sum -c -
```

After you see `qfx-movie-tracker.zip: OK`, install the tracker and create a separate user to run the browser.

```sh
unzip qfx-movie-tracker.zip
cd qfx-movie-tracker
sudo useradd --system --create-home --home-dir /var/lib/qfx-watch --shell /usr/sbin/nologin qfxwatch
sudo install -d -m 755 /opt/qfx-watch
sudo install -m 644 qfx.py requirements.txt deploy/watch.sh /opt/qfx-watch/
sudo install -m 644 deploy/qfx-watch.service /etc/systemd/system/
sudo python3 -m venv /opt/qfx-watch/.venv
PY=/opt/qfx-watch/.venv/bin/python
sudo "$PY" -m pip install -r /opt/qfx-watch/requirements.txt
sudo "$PY" -m playwright install-deps chromium
sudo -u qfxwatch -H "$PY" -m playwright install chromium --only-shell
```

The [browser and its Linux libraries](https://playwright.dev/python/docs/browsers) take extra disk space. The browser runs under the dedicated user. Keep its sandbox enabled. If your host restricts Chromium, use a compatible host or the desktop download.

## 3. Check access and pick a movie

```sh
sudo -u qfxwatch -H "$PY" /opt/qfx-watch/qfx.py setup
sudo -u qfxwatch -H "$PY" /opt/qfx-watch/qfx.py list
```

Look for **Guest catalogue verified** and copy the numeric movie ID next to the title you want. These checks send no messages. If you reconnect over SSH, set `PY=/opt/qfx-watch/.venv/bin/python` again. This service template expects a listed movie. For a film that has yet to appear, use the desktop title field or the [command-line wait option](https://github.com/SuhanVerse/qfx-movie-tracker/blob/v1.2.0/SETUP.md).

## 4. Connect a private Telegram chat

1. [Create your own bot with BotFather](https://core.telegram.org/bots/tutorial) using `/newbot`. Start a private chat with the new bot. Use a dedicated bot so you won't interfere with another app reading messages.
2. Run the helper below. Paste the bot token at its hidden prompt. Send the short random code it prints to your new bot, then press Enter in the terminal. The helper reads [incoming updates](https://core.telegram.org/bots/api#getupdates) and prints the ID of the private chat that sent the code. It sends no message and saves no token.
3. Create the settings file once and open it for editing.

```sh
cd ~/qfx-install/qfx-movie-tracker
python3 -I deploy/chat_id.py
sudo install -m 600 /dev/null /etc/qfx-watch.env
sudoedit /etc/qfx-watch.env
```

Fill in the three lines below with your movie ID, bot token and private chat ID. Save and close the editor. Keep the file on the server, outside Git. For later changes use only `sudoedit /etc/qfx-watch.env`. Running the install command again would empty the file.

```ini
MOVIE_ID=
QFX_TELEGRAM_TOKEN=
QFX_TELEGRAM_CHAT=
```

Only administrators should read the file. The dedicated tracker process receives the values in its environment. Never put a token in a command, URL, issue, screenshot or chat with another person. Revoke exposed bot tokens through BotFather.

## 5. Start and verify

**Starting the watch can message your chat immediately** if the movie already has a bookable show. It checks all venues and dates. For a narrower watch, edit the unit with `sudoedit /etc/systemd/system/qfx-watch.service` first. Append `--cinema "Pokhara" --date 2030-10-05` to the line ending in `--telegram`, replacing the examples with your cinema or city and future Nepal date.

```sh
sudo systemctl daemon-reload
sudo systemctl enable --now --no-block qfx-watch.service
sudo journalctl -u qfx-watch.service -n 20 --no-pager
sudo systemctl status qfx-watch.service --no-pager
```

| Status | Meaning and next action |
| --- | --- |
| active (running) | The [systemd service](https://manpages.ubuntu.com/manpages/noble/en/man5/systemd.service.5.html) is waiting for a match. Look for `Watching` and a title in the journal. You can disconnect SSH. |
| active (exited) | Telegram accepted the message. Check your chat. The watch has finished. |
| skipped after reboot | A completed watch has a marker in `/var/lib/qfx-watch/sent`. |
| failed | Check the journal and your chat before restarting. Fix the cause, then use `sudo systemctl restart --no-block qfx-watch.service`. |

A reboot resumes an unfinished watch. Persistent errors stop it so you can investigate. Delivery can be uncertain if the network fails or the VM shuts down between sending and writing the marker. Check Telegram before retrying. The movie and show details appear in the server journal. Keep logs private.

## 6. Stop or change movies

After booking, stop the service and prevent it from starting at boot.

```sh
sudo systemctl disable --now qfx-watch.service
systemctl is-active qfx-watch.service
systemctl is-enabled qfx-watch.service
```

Expect `inactive` and `disabled`. This leaves the VM running. Review or remove unused cloud resources separately to control costs.

For a new movie, stop the old watch first. Edit the movie ID, update any venue or date filter, then move the old marker aside and start again.

```sh
sudoedit /etc/qfx-watch.env
if sudo test -f /var/lib/qfx-watch/sent; then
  sudo mv /var/lib/qfx-watch/sent "/var/lib/qfx-watch/sent-$(date +%s)"
fi
sudo systemctl daemon-reload
sudo systemctl enable --now --no-block qfx-watch.service
```

## Extra channels used in the original setup

The original installation used additional custom code. This release includes no phone or email workers. Setting up a provider alone won't connect it to this tracker.

- **Multiple alerts.** To extend the code, store each opening once in SQLite with a unique movie and show identifier. Track delivery independently per channel. Retry only failed deliveries.
- **Email.** A separate worker can use your own SMTP account with TLS and an opt-in recipient list.
- **Phone.** The original setup experimented with CallMeBot and a separate PagerDuty Events API v2 integration. For your own implementation, use a dedicated service, your own routing key, a single on-call user and only verified, consenting numbers. Check plan limits and costs. Test with a simulated event and resolve test incidents.
- **Outages.** A separate monitor such as Healthchecks.io can watch for a heartbeat after successful polls. Configure a grace period longer than the poll and retry window. Pause the monitor when you intentionally stop.

Keep all integrations optional and private. Test each channel in isolation before using it for a real watch.
