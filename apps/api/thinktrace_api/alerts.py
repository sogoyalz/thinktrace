"""E-mails the owner when something breaks (ALERT_EMAIL).

Every log entry of level ERROR counts. The first is sent at once; those that follow within the
hour are gathered into one e-mail, so a site that is down does not fill the inbox. An e-mail says
what the log says: the message and the kind of error, never a learner's data.
"""

from __future__ import annotations

import logging
import threading
from collections import Counter

from thinktrace_api.config import Settings
from thinktrace_api.mailer import Email, Mailer

logger = logging.getLogger("thinktrace_api.alerts")

QUIET_SECONDS = 3600.0
MOST_LINES = 20


class AlertHandler(logging.Handler):
    def __init__(self, mailer: Mailer, to: str, site: str, *, quiet_seconds: float = QUIET_SECONDS) -> None:
        super().__init__(logging.ERROR)
        self.mailer = mailer
        self.to = to
        self.site = site
        self.quiet_seconds = quiet_seconds
        self._found: Counter[str] = Counter()
        self._quiet = False
        self._guard = threading.Lock()

    def emit(self, record: logging.LogRecord) -> None:
        try:
            line = _line(record)
        except Exception:
            self.handleError(record)
            return
        with self._guard:
            self._found[line] += 1
            if self._quiet:
                return
            self._quiet = True
        self._after(0)

    def _after(self, seconds: float) -> None:
        # A thread of its own: sending takes a while, and the code that failed must not wait.
        timer = threading.Timer(seconds, self._send)
        timer.daemon = True
        timer.start()

    def _send(self) -> None:
        with self._guard:
            found, self._found = self._found, Counter()
            self._quiet = bool(found)
        if not found:
            return
        try:
            self.mailer.send(Email(to=self.to, subject=f"ThinkTrace: {_errors(found.total())}", text=self._text(found)))
        except Exception as error:
            # A warning: an error would ask for another e-mail.
            logger.warning("the alert could not be sent", extra={"error_type": type(error).__name__})
        self._after(self.quiet_seconds)

    def _text(self, found: Counter[str]) -> str:
        lines = [f"{count} x {line}" for line, count in found.most_common(MOST_LINES)]
        if len(found) > MOST_LINES:
            lines.append(f"and {len(found) - MOST_LINES} other kinds")
        return (
            f"{self.site} logged {_errors(found.total())}:\n\n"
            + "\n".join(lines)
            + "\n\nThe host's log has the details. The next e-mail comes in an hour at the earliest."
        )


def _errors(count: int) -> str:
    return "1 error" if count == 1 else f"{count} errors"


def _line(record: logging.LogRecord) -> str:
    kind = getattr(record, "error_type", None) or getattr(record, "code", None)
    if record.exc_info and record.exc_info[0] is not None:
        kind = record.exc_info[0].__name__
    job = getattr(record, "kind", None)
    details = ", ".join(str(part) for part in (kind, f"job {job}" if job else None) if part)
    return f"{record.getMessage()} ({details})" if details else record.getMessage()


def alerts_from_settings(settings: Settings, mailer: Mailer) -> AlertHandler | None:
    if settings.alert_email is None or not settings.sends_email:
        return None
    return AlertHandler(mailer, settings.alert_email, settings.web_origin)
