"""Find your own private Telegram chat with a new bot. Sends no messages."""
from getpass import getpass, GetPassWarning
from http.client import HTTPSConnection, HTTPException
import json
import re
import secrets
import sys
import warnings


def lookup(token, code):
    if not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]+", token):
        return None
    conn = HTTPSConnection("api.telegram.org", timeout=15)
    try:
        conn.request("GET", f"/bot{token}/getUpdates")
        response = conn.getresponse()
        if response.status != 200:
            return None
        data = json.loads(response.read(1024 * 1024))
        if data.get("ok") is not True:
            return None
        ids = set()
        for update in data["result"]:
            message = update.get("message", {})
            chat = message.get("chat", {})
            number = chat.get("id")
            if (message.get("text") == code and chat.get("type") == "private"
                    and type(number) is int and number > 0):
                ids.add(number)
        return ids.pop() if len(ids) == 1 else None
    finally:
        conn.close()


def main():
    if not sys.stdin.isatty():
        return "Use an interactive terminal."
    warnings.simplefilter("error", GetPassWarning)
    try:
        token = getpass("Your new bot token (hidden): ").strip()
        code = secrets.token_hex(8)
        print("Send only this code to your bot in a private chat:", code)
        input("Press Enter after sending it. ")
        number = lookup(token, code)
    except (GetPassWarning, KeyboardInterrupt, EOFError):
        return "Stopped."
    except (HTTPException, OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
        number = None
    if number is None:
        return "No unique match. Verify the token and use a new bot without a webhook."
    print("Your private chat ID:", number)


if __name__ == "__main__":
    sys.exit(main())
