"""Dedicated API request logger with rotating file handler."""

import json
import logging
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from typing import Any

from intunemcp.config import LOG_FILE_PATH

# Separate logger that writes only to a log file, not stderr
api_logger = logging.getLogger("api_requests")
api_logger.setLevel(logging.INFO)
api_logger.propagate = False

# Rotating file handler: 5MB max, keep 3 backups
_handler = RotatingFileHandler(
    LOG_FILE_PATH,
    maxBytes=5 * 1024 * 1024,
    backupCount=3,
    encoding="utf-8",
)
_handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
api_logger.addHandler(_handler)


def log_api_request(
    operation: str,
    endpoint: str,
    parameters: dict[str, Any] | None = None,
    response_summary: str | None = None,
    error: str | None = None,
    duration_ms: float | None = None,
) -> None:
    """Log an API request to the dedicated log file."""
    log_entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "operation": operation,
        "endpoint": endpoint,
        "parameters": parameters or {},
        "duration_ms": duration_ms,
    }

    if error:
        log_entry["status"] = "error"
        log_entry["error"] = error
        api_logger.error(json.dumps(log_entry))
    else:
        log_entry["status"] = "success"
        log_entry["response_summary"] = response_summary
        api_logger.info(json.dumps(log_entry))
