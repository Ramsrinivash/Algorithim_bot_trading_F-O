import os
import httpx
from app.core.logging import get_logger

logger = get_logger(__name__)


def send_telegram_alert(message: str) -> bool:
    """Sends an alert via Telegram Bot API if TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID are set."""
    token = os.getenv("TELEGRAM_BOT_TOKEN", "")
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "")
    if not token or not chat_id:
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    try:
        resp = httpx.post(url, json={"chat_id": chat_id, "text": message}, timeout=5.0)
        return resp.status_code == 200
    except Exception as exc:
        logger.warning("Telegram alert failed: %s", exc)
        return False
