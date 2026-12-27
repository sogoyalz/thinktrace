"""Sending e-mail: verification and password-reset links.

- `console` (development): each e-mail is written as a text file to EMAIL_OUTBOX_DIR
  (.local/outbox, gitignored). Open the newest file to follow the link. Nothing with a token is
  written to the log.
- `none`: nothing is sent. The routes that would send something refuse (`need_email`), and the
  website says so.
- `provider` (staging and production): over SMTP, so any e-mail service will do (decision D6).
  The connection is always encrypted and the server's certificate checked. Without SMTP settings
  sending fails with a clear error; the request that triggered it still succeeds.
"""

from __future__ import annotations

import logging
import re
import smtplib
import ssl
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from email.message import EmailMessage
from email.utils import formatdate, make_msgid, parseaddr
from pathlib import Path
from typing import Protocol

from thinktrace_api.config import Settings
from thinktrace_api.errors import AppError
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


SMTP_TIMEOUT_SECONDS = 15
IMPLICIT_TLS_PORT = 465


class SmtpMailer:
    def __init__(self, *, host: str, port: int, username: str, password: str, sender: str) -> None:
        self.host = host
        self.port = port
        self.username = username
        self._password = password
        self.sender = sender

    @contextmanager
    def _connection(self) -> Iterator[smtplib.SMTP]:
        """Signed in over an encrypted connection. The password is never sent without one."""
        context = ssl.create_default_context()
        server: smtplib.SMTP
        if self.port == IMPLICIT_TLS_PORT:
            server = smtplib.SMTP_SSL(self.host, self.port, timeout=SMTP_TIMEOUT_SECONDS, context=context)
        else:
            server = smtplib.SMTP(self.host, self.port, timeout=SMTP_TIMEOUT_SECONDS)
        with server:
            if self.port != IMPLICIT_TLS_PORT:
                server.starttls(context=context)  # raises when the server does not offer it
            server.login(self.username, self._password)
            yield server

    def check(self) -> None:
        """Sign in and leave, sending nothing."""
        try:
            with self._connection():
                pass
        except (OSError, smtplib.SMTPException) as error:
            raise MailError(_reason(error)) from None

    def send(self, email: Email) -> None:
        message = EmailMessage()
        message["From"] = self.sender
        message["To"] = email.to
        message["Subject"] = email.subject
        message["Date"] = formatdate()
        message["Message-ID"] = make_msgid(domain=parseaddr(self.sender)[1].rpartition("@")[2] or None)
        # Tells other mail programs not to answer with "out of office".
        message["Auto-Submitted"] = "auto-generated"
        message.set_content(email.text)
        try:
            with self._connection() as server:
                server.send_message(message)
        except (OSError, smtplib.SMTPException) as error:
            raise MailError(_reason(error)) from None


def _reason(error: Exception) -> str:
    """The kind of error and the server's code. Its text may repeat the address, so it is left out."""
    code = getattr(error, "smtp_code", None)
    return f"the e-mail server could not be used: {type(error).__name__}" + (f" ({code})" if code else "")


class NoMailer:
    """For a site without e-mail. Notices are dropped; routes that need a link refuse (`need_email`)."""

    def send(self, email: Email) -> None:
        pass


def need_email(settings: Settings) -> None:
    if not settings.sends_email:
        raise AppError(404, "email_off", "This site does not send e-mail.")


class NoProviderMailer:
    def send(self, email: Email) -> None:
        raise MailError(
            "no e-mail provider is configured (decision D6): set SMTP_HOST, SMTP_USERNAME and SMTP_PASSWORD"
        )


def mailer_from_settings(settings: Settings) -> Mailer:
    if settings.email_backend == "console":
        return OutboxMailer(settings.outbox_root(), settings.email_from)
    if settings.email_backend == "none":
        return NoMailer()
    if not (settings.smtp_host and settings.smtp_username and settings.smtp_password):
        return NoProviderMailer()
    return SmtpMailer(
        host=settings.smtp_host,
        port=settings.smtp_port,
        username=settings.smtp_username,
        password=settings.smtp_password.get_secret_value(),
        sender=settings.email_from,
    )


def send_quietly(mailer: Mailer, email: Email) -> None:
    """For background tasks: a failure is logged (without the address or body), never raised."""
    try:
        mailer.send(email)
    except Exception as error:
        logger.error("email could not be sent", extra={"subject": email.subject, "error_type": type(error).__name__})
