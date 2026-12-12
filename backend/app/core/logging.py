import logging
import re


EMAIL_PATTERN = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
PHONE_PATTERN = re.compile(r"(?:\+?\d{1,3}[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}")


class PiiRedactingFilter(logging.Filter):
    """Mask email addresses and phone numbers in log messages to protect candidate PII."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            msg = EMAIL_PATTERN.sub("[REDACTED_EMAIL]", record.msg)
            msg = PHONE_PATTERN.sub("[REDACTED_PHONE]", msg)
            record.msg = msg
        return True


def configure_logging(level: int = logging.INFO) -> None:
    root_logger = logging.getLogger("ai_careermatch")
    root_logger.setLevel(level)
    if not root_logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
        )
        handler.setFormatter(formatter)
        handler.addFilter(PiiRedactingFilter())
        root_logger.addHandler(handler)


def get_logger(name: str) -> logging.Logger:
    configure_logging()
    return logging.getLogger(f"ai_careermatch.{name}")
