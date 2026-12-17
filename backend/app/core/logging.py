import logging
import re
from datetime import datetime
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")

_SECRET_PATTERNS = [
    re.compile(r"(Bearer\s+)[A-Za-z0-9\-_\.]+", re.IGNORECASE),
    re.compile(r"(api_key|apikey|pin|totp|secret|password|token)\s*[:=]\s*['\"]?([^\s,'\"]+)", re.IGNORECASE),
]


def mask_secrets(text: str) -> str:
    masked = _SECRET_PATTERNS[0].sub(r"\1***", text)
    masked = _SECRET_PATTERNS[1].sub(r"\1=***", masked)
    return masked


class MaskedISTFormatter(logging.Formatter):
    def formatTime(self, record, datefmt=None):
        dt = datetime.fromtimestamp(record.created, tz=IST)
        return dt.strftime(datefmt or "%Y-%m-%d %H:%M:%S %Z")

    def format(self, record):
        original = super().format(record)
        return mask_secrets(original)


def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            MaskedISTFormatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
        )
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger
