"""Structured JSON application logging with automatic secret/URL redaction."""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any, Dict

_REDACTED_FIELDS = frozenset(
    {
        "authorization",
        "fk-affiliate-id",
        "fk-affiliate-token",
        "api_key",
        "token",
        "secret",
        "password",
        "raw_url",
        "submitted_url",
        "url",
    }
)


class StructuredJsonFormatter(logging.Formatter):
    """Format log records as single-line JSON without leaking secrets or raw URLs."""

    def format(self, record: logging.LogRecord) -> str:
        payload: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        extra_fields = getattr(record, "extra_fields", None)
        if isinstance(extra_fields, dict):
            for key, value in extra_fields.items():
                if key.lower() in _REDACTED_FIELDS:
                    payload[key] = "[REDACTED]"
                else:
                    payload[key] = value

        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        return json.dumps(payload, default=str)


def configure_logging(log_level: str = "INFO") -> None:
    """Configure root BuySure application logger with structured JSON output."""
    level_name = (log_level or "INFO").strip().upper()
    level = getattr(logging, level_name, logging.INFO)

    logger = logging.getLogger("buysure")
    logger.setLevel(level)
    logger.propagate = False

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(StructuredJsonFormatter())
        logger.addHandler(handler)
    else:
        for handler in logger.handlers:
            handler.setLevel(level)
            handler.setFormatter(StructuredJsonFormatter())


def get_logger(name: str = "buysure") -> logging.Logger:
    """Return a child logger under the configured 'buysure' namespace."""
    if name.startswith("buysure"):
        return logging.getLogger(name)
    return logging.getLogger(f"buysure.{name}")
