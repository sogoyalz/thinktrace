"""Structured JSON logs, one object per line.

Logs carry the request ID and request metadata only. Never log request or response bodies,
passwords, tokens, answers, transcripts or code (docs/WEBSITE_BUILD_PLAN.md, section 6).
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import UTC, datetime
from typing import Any

from thinktrace_api.request_context import current_request_id

# Attributes every LogRecord has (plus uvicorn's ANSI-coloured copy of the message); anything
# else passed via `extra=` is emitted as a field.
_STANDARD_ATTRS = frozenset(vars(logging.LogRecord("", 0, "", 0, "", None, None))) | {
    "message",
    "asctime",
    "taskName",
    "color_message",
}


class JsonFormatter(logging.Formatter):
    def __init__(self, *, include_tracebacks: bool) -> None:
        super().__init__()
        self.include_tracebacks = include_tracebacks

    def format(self, record: logging.LogRecord) -> str:
        entry: dict[str, Any] = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": current_request_id(),
        }
        for key, value in vars(record).items():
            if key not in _STANDARD_ATTRS and not key.startswith("_"):
                entry[key] = value
        if record.exc_info and record.exc_info[0] is not None:
            entry["error_type"] = record.exc_info[0].__name__
            if self.include_tracebacks:
                entry["traceback"] = self.formatException(record.exc_info)
        return json.dumps(entry, default=str, ensure_ascii=False)


def configure_logging(level: str, *, include_tracebacks: bool, alerts: logging.Handler | None = None) -> None:
    """Send the app's and uvicorn's logs to stdout as JSON, and errors to `alerts` as well. Safe
    to call more than once."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter(include_tracebacks=include_tracebacks))
    for name in ("thinktrace_api", "uvicorn", "uvicorn.error"):
        logger = logging.getLogger(name)
        # uvicorn.error is under uvicorn, but does not pass its entries on: each has both handlers.
        logger.handlers[:] = [handler] if alerts is None else [handler, alerts]
        logger.setLevel(level)
        logger.propagate = False
    # The request middleware writes one access line per request; uvicorn's own access log
    # would duplicate it and include query strings.
    logging.getLogger("uvicorn.access").disabled = True
