import logging
import re

from app.settings import Settings

_SENSITIVE_KEYS = {
    "password",
    "password_hash",
    "token",
    "token_hash",
    "public_url",
    "csrf",
    "csrf_token",
    "session",
    "authorization",
    "telegram_bot_token",
    "telegram_webhook_secret",
}

_SECRET_PATTERNS = (
    re.compile(r"bot\d+:[A-Za-z0-9_-]{20,}"),
    re.compile(r"/c/[A-Za-z0-9_-]{20,}"),
    re.compile(r"https://t\.me/[A-Za-z0-9_?=&%-]{20,}"),
)


class SecretRedactingFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        for pattern in _SECRET_PATTERNS:
            message = pattern.sub("***", message)
        message = re.sub(
            r"(?i)\b(" + "|".join(sorted(_SENSITIVE_KEYS)) + r")\s*[=:]\s*\S+",
            r"\1=***",
            message,
        )
        record.msg = message
        record.args = ()
        return True


def configure_logging(settings: Settings) -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    handler.addFilter(SecretRedactingFilter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(settings.log_level.upper())
