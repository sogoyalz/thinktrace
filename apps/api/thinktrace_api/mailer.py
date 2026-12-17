"""Sending e-mail: verification and password-reset links.

- `console` (development): each e-mail is written as a text file to EMAIL_OUTBOX_DIR
  (.local/outbox, gitignored). Open the newest file to follow the link. Nothing with a token is
  written to the log.
- `provider`: chosen with decision D6 before launch; until then sending fails with a clear
  error and the request that triggered it still succeeds.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

from thinktrace_api.config import Settings
from thinktrace_api.security import new_token

logger = logging.getLogger("thinktrace_api.mailer")


@dataclass(frozen=True)
class Email:
    to: str
    subject: str
    text: str


class MailError(Exception):
    pass


class Mailer(Protocol):
    def send(self, email: Email) -> None: ...


class OutboxMailer:
    def __init__(self, folder: Path, sender: str) -> None:
        self.folder = folder
        self.sender = sender

    def send(self, email: Email) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
        slug = re.sub(r"[^a-z0-9]+", "-", email.subject.lower()).strip("-")[:40]
        path = self.folder / f"{stamp}-{slug}-{new_token(4)}.txt"
        path.write_text(f"From: {self.sender}\nTo: {email.to}\nSubject: {email.subject}\n\n{email.text}\n")
        logger.info("email written to the outbox", extra={"file": path.name})


@dataclass
class MemoryMailer:
    """Keeps e-mails in a list (tests)."""

    sent: list[Email] = field(default_factory=list)

    def send(self, email: Email) -> None:
        self.sent.append(email)


class NoProviderMailer:
    def send(self, email: Email) -> None:
        raise MailError("no e-mail provider is configured yet (decision D6)")


def mailer_from_settings(settings: Settings) -> Mailer:
    if settings.email_backend == "console":
        return OutboxMailer(settings.outbox_root(), settings.email_from)
    return NoProviderMailer()


def send_quietly(mailer: Mailer, email: Email) -> None:
    """For background tasks: a failure is logged (without the address or body), never raised."""
    try:
        mailer.send(email)
    except Exception as error:
        logger.error("email could not be sent", extra={"subject": email.subject, "error_type": type(error).__name__})
