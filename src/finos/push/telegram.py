"""Telegram push notification module."""

import logging

import httpx
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)


class TelegramConfig(BaseSettings):
    telegram_bot_token: str | None = None
    telegram_chat_id: str | None = None

    model_config = SettingsConfigDict(env_file=".env.local", env_file_encoding="utf-8", extra="ignore")


config = TelegramConfig()


def send_telegram_message(text: str, chat_id: str | None = None) -> bool:
    """Send a message via Telegram Bot API."""
    bot_token = config.telegram_bot_token
    target_chat_id = chat_id or config.telegram_chat_id

    if not bot_token or not target_chat_id:
        logger.error("Missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID. Cannot send message.")
        return False

    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = {"chat_id": target_chat_id, "text": text, "parse_mode": "Markdown"}

    try:
        response = httpx.post(url, json=payload, timeout=10.0)
        response.raise_for_status()
        logger.info(f"Successfully sent Telegram message to {target_chat_id}")
        return True
    except Exception as e:
        logger.error(f"Failed to send Telegram message: {e}")
        return False


def send_telegram(user_id: str, agent: str, message: str) -> bool:
    """Send a telegram message and log the event."""
    from finos.push.whatsapp import log_push

    success = send_telegram_message(message)
    log_push(user_id, "telegram", agent, message)
    return success
