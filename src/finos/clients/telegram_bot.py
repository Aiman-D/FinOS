"""FinOS Telegram bot: a chat front-end for the companion REST API.

Every message is forwarded to ``POST /companion/message``, so the bot supports
exactly what the web and Apple Watch clients do: natural-language reminders,
expense logging, habit tracking and full multi-agent financial questions.

Run:
    FINOS_API_URL=http://localhost:8000 \
    FINOS_API_TOKEN=<token from POST /auth/device-token> \
    TELEGRAM_BOT_TOKEN=<from @BotFather> \
    TELEGRAM_CHAT_ID=<your chat id> \
    python -m finos.clients.telegram_bot

Only TELEGRAM_CHAT_ID is served; messages from any other chat are ignored.
Uses Telegram long polling over httpx, so no webhook or public URL is needed.
"""

from __future__ import annotations

import logging
import os
import time

import httpx

logger = logging.getLogger("finos.telegram_bot")

API_URL = os.getenv("FINOS_API_URL", "http://localhost:8000").rstrip("/")
API_TOKEN = os.getenv("FINOS_API_TOKEN", "")
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
ALLOWED_CHAT = os.getenv("TELEGRAM_CHAT_ID", "")

HELP = (
    "FinOS on Telegram. Just type naturally:\n"
    "• remind me to pay rent tomorrow at 9am\n"
    "• spent 450 on swiggy\n"
    "• did gym\n"
    "• can I afford a ₹80k laptop next month?\n\n"
    "/today – spend, reminders and habit streaks\n"
    "/reminders – upcoming reminders\n"
    "/habits – habit streaks"
)


class FinOSClient:
    def __init__(self, base_url: str = API_URL, token: str = API_TOKEN, timeout: float = 120.0):
        self.http = httpx.Client(base_url=base_url, headers={"Authorization": f"Bearer {token}"}, timeout=timeout)

    def message(self, text: str) -> str:
        r = self.http.post("/companion/message", json={"text": text, "source": "telegram"})
        r.raise_for_status()
        return r.json()["reply"]

    def summary(self) -> dict:
        r = self.http.get("/companion/summary")
        r.raise_for_status()
        return r.json()

    def reminders(self) -> list[dict]:
        r = self.http.get("/companion/reminders")
        r.raise_for_status()
        return r.json()

    def habits(self) -> list[dict]:
        r = self.http.get("/companion/habits")
        r.raise_for_status()
        return r.json()


def format_summary(s: dict) -> str:
    lines = [f"📅 {s['date']}", f"💸 Today: ₹{s['spent_today']:,.0f} · Month: ₹{s['spent_this_month']:,.0f}"]
    if s["upcoming_reminders"]:
        lines.append("⏰ Next: " + "; ".join(r["text"] for r in s["upcoming_reminders"][:3]))
    if s["habits"]:
        lines.append("✅ " + ", ".join(f"{h['name']} {'✔' if h['done_today'] else '·'} {h['streak']}d" for h in s["habits"]))
    return "\n".join(lines)


def handle_text(client: FinOSClient, text: str) -> str:
    cmd = text.strip().split()[0].lower() if text.strip() else ""
    if cmd in ("/start", "/help"):
        return HELP
    if cmd == "/today":
        return format_summary(client.summary())
    if cmd == "/reminders":
        items = client.reminders()
        return "\n".join(f"• {r['text']} ({r['due_at'][:16].replace('T', ' ')} UTC)" for r in items) or "No upcoming reminders."
    if cmd == "/habits":
        items = client.habits()
        return "\n".join(f"• {h['name']}: {h['streak']}-day streak{' ✔ today' if h['done_today'] else ''}" for h in items) or "No habits yet. Try 'did gym'."
    return client.message(text)


def run() -> None:
    if not (BOT_TOKEN and API_TOKEN and ALLOWED_CHAT):
        raise SystemExit("Set TELEGRAM_BOT_TOKEN, FINOS_API_TOKEN and TELEGRAM_CHAT_ID.")

    tg = httpx.Client(base_url=f"https://api.telegram.org/bot{BOT_TOKEN}", timeout=40.0)
    client = FinOSClient()
    offset = 0
    logger.info("FinOS Telegram bot polling…")

    while True:
        try:
            updates = tg.get("/getUpdates", params={"timeout": 30, "offset": offset}).json().get("result", [])
        except httpx.HTTPError as e:
            logger.warning("Telegram poll failed: %s", e)
            time.sleep(5)
            continue

        for upd in updates:
            offset = upd["update_id"] + 1
            msg = upd.get("message") or {}
            chat_id = str(msg.get("chat", {}).get("id", ""))
            text = msg.get("text")
            if not text or chat_id != ALLOWED_CHAT:
                continue
            tg.post("/sendChatAction", json={"chat_id": chat_id, "action": "typing"})
            try:
                reply = handle_text(client, text)
            except httpx.HTTPStatusError as e:
                reply = "Session expired – mint a new device token." if e.response.status_code == 401 else f"FinOS API error ({e.response.status_code})."
            except httpx.HTTPError:
                reply = "Can't reach the FinOS API right now."
            tg.post("/sendMessage", json={"chat_id": chat_id, "text": reply[:4000]})


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run()
