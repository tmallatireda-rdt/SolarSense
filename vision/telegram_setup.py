#!/usr/bin/env python3
"""SolarSense – Telegram bot setup and test.

1. In Telegram, talk to @BotFather: /newbot -> give it a name -> copy the TOKEN it gives you.
2. Every person who should get the alarms opens the bot (t.me/<bot name>) and presses START
   (or: add the bot to a group and write any message in the group).
3. Run:   .venv/bin/python vision/telegram_setup.py <TOKEN>
   It finds the chats that pressed START and writes TELEGRAM_TOKEN + TELEGRAM_CHAT_IDS into server/.env.
4. Test:  .venv/bin/python vision/telegram_setup.py --test
   Sends a test alarm (with the newest dashboard snapshot, if any) to every saved chat.
Then restart the dashboard (vision_service.py): real alarms are sent with their photo.
"""
import sys
import time
from datetime import datetime
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
ENV = ROOT / "server" / ".env"
SNAP_DIR = ROOT / "vision" / "snapshots"


def read_env() -> dict:
    out = {}
    if ENV.exists():
        for line in ENV.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip()
    return out


def write_env(updates: dict) -> None:
    lines = ENV.read_text(encoding="utf-8").splitlines() if ENV.exists() else []
    done = set()
    for i, line in enumerate(lines):
        k = line.split("=", 1)[0].strip()
        if k in updates:
            lines[i] = f"{k}={updates[k]}"
            done.add(k)
    lines += [f"{k}={v}" for k, v in updates.items() if k not in done]
    ENV.write_text("\n".join(lines) + "\n", encoding="utf-8")


def setup(token: str) -> None:
    api = f"https://api.telegram.org/bot{token}"
    me = requests.get(f"{api}/getMe", timeout=10).json()
    if not me.get("ok"):
        sys.exit(f"Token refused by Telegram: {me.get('description')}")
    bot = me["result"]["username"]
    print(f"Bot OK: @{bot}  ->  everyone who should get alarms: open https://t.me/{bot} and press START")
    print("Waiting up to 2 minutes for START messages (Ctrl+C to stop early)…")
    chats, offset, end = {}, None, time.time() + 120
    try:
        while time.time() < end:
            r = requests.get(f"{api}/getUpdates", params={"timeout": 20, **({"offset": offset} if offset else {})},
                             timeout=30).json()
            for u in r.get("result", []):
                offset = u["update_id"] + 1
                msg = u.get("message") or u.get("my_chat_member") or {}
                chat = msg.get("chat")
                if chat and chat["id"] not in chats:
                    name = chat.get("title") or " ".join(filter(None, [chat.get("first_name"), chat.get("last_name")]))
                    chats[chat["id"]] = name
                    print(f"  + {name} (chat id {chat['id']})")
                    requests.post(f"{api}/sendMessage", data={"chat_id": chat["id"],
                                  "text": "✅ SolarSense: this chat will receive the intrusion alarms."}, timeout=10)
    except KeyboardInterrupt:
        pass
    if not chats:
        sys.exit("No chat found. Press START in the bot, then run this again.")
    old = [c for c in read_env().get("TELEGRAM_CHAT_IDS", "").split(",") if c.strip()]
    ids = list(dict.fromkeys(old + [str(c) for c in chats]))
    write_env({"TELEGRAM_TOKEN": token, "TELEGRAM_CHAT_IDS": ",".join(ids)})
    print(f"Saved in server/.env: {len(ids)} chat(s). Now test:  .venv/bin/python vision/telegram_setup.py --test")


def test() -> None:
    env = read_env()
    token, chats = env.get("TELEGRAM_TOKEN"), [c for c in env.get("TELEGRAM_CHAT_IDS", "").split(",") if c.strip()]
    if not token or not chats:
        sys.exit("Not configured yet: run  vision/telegram_setup.py <TOKEN>  first.")
    api = f"https://api.telegram.org/bot{token}"
    caption = f"🚨 SolarSense: TEST alarm (this is only a test)\n{datetime.now():%d/%m %H:%M:%S}"
    snaps = sorted(SNAP_DIR.glob("*.jpg"), key=lambda p: p.stat().st_mtime) if SNAP_DIR.exists() else []
    for chat in chats:
        if snaps:
            with open(snaps[-1], "rb") as f:
                r = requests.post(f"{api}/sendPhoto", data={"chat_id": chat, "caption": caption},
                                  files={"photo": f}, timeout=20)
        else:
            r = requests.post(f"{api}/sendMessage", data={"chat_id": chat, "text": caption}, timeout=15)
        print(f"chat {chat}: {'sent' if r.ok else 'FAILED ' + r.text[:120]}")


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "--test":
        test()
    elif len(sys.argv) == 2:
        setup(sys.argv[1])
    else:
        print(__doc__)
