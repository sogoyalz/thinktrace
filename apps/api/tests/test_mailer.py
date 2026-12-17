"""The e-mail adapters: the development outbox, the provider placeholder and quiet sending."""

from __future__ import annotations

import logging
from pathlib import Path

import pytest

from tests.conftest import make_settings
from thinktrace_api.mailer import (
    Email,
    MailError,
    NoProviderMailer,
    OutboxMailer,
    mailer_from_settings,
    send_quietly,
)

EMAIL = Email(to="ada@example.com", subject="Reset your ThinkTrace password", text="Open https://x/#token=abc")


def test_console_backend_writes_each_email_to_the_outbox(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    mailer = mailer_from_settings(make_settings(email_outbox_dir=tmp_path / "outbox"))
    assert isinstance(mailer, OutboxMailer)
    with caplog.at_level(logging.INFO):
        mailer.send(EMAIL)
        mailer.send(EMAIL)
    files = sorted((tmp_path / "outbox").iterdir())
    assert len(files) == 2
    text = files[0].read_text()
    assert "To: ada@example.com" in text
    assert "Subject: Reset your ThinkTrace password" in text
    assert "#token=abc" in text
    assert "token=abc" not in caplog.text  # the log names the file, never the link


def test_provider_backend_fails_clearly_until_one_is_chosen() -> None:
    mailer = mailer_from_settings(make_settings(email_backend="provider"))
    assert isinstance(mailer, NoProviderMailer)
    with pytest.raises(MailError, match="D6"):
        mailer.send(EMAIL)


def test_send_quietly_logs_failures_without_the_address_or_body(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.ERROR):
        send_quietly(NoProviderMailer(), EMAIL)
    assert "could not be sent" in caplog.text
    assert "ada@example.com" not in caplog.text
    assert "token=abc" not in caplog.text
