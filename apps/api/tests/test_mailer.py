"""The e-mail adapters: the development outbox, the e-mail service and quiet sending."""

from __future__ import annotations

import logging
import ssl
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from email import message_from_bytes, policy
from pathlib import Path
from typing import Any

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

from tests.conftest import make_settings
from tests.smtp_server import SmtpServer
from thinktrace_api.mailer import (
    Email,
    MailError,
    NoMailer,
    NoProviderMailer,
    OutboxMailer,
    SmtpMailer,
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


def test_a_site_without_e_mail_drops_notices_in_silence(caplog: pytest.LogCaptureFixture) -> None:
    mailer = mailer_from_settings(make_settings(email_backend="none"))
    assert isinstance(mailer, NoMailer)
    send_quietly(mailer, EMAIL)
    assert caplog.text == ""


def test_send_quietly_logs_failures_without_the_address_or_body(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.ERROR):
        send_quietly(NoProviderMailer(), EMAIL)
    assert "could not be sent" in caplog.text
    assert "ada@example.com" not in caplog.text
    assert "token=abc" not in caplog.text


# --- the provider backend, against a real (small) server ------------------------------------


@pytest.fixture(scope="module")
def certificate(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Path]:
    """A certificate for localhost that only these tests trust, and its key."""
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")])
    today = datetime.now(UTC)
    made = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(today - timedelta(days=1))
        .not_valid_after(today + timedelta(days=1))
        .add_extension(x509.SubjectAlternativeName([x509.DNSName("localhost")]), critical=False)
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .sign(key, hashes.SHA256())
    )
    folder = tmp_path_factory.mktemp("certificate")
    cert_file, key_file = folder / "cert", folder / "key"
    cert_file.write_bytes(made.public_bytes(serialization.Encoding.PEM))
    key_file.write_bytes(
        key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    )
    return cert_file, key_file


@contextmanager
def running(certificate: tuple[Path, Path], **options: Any) -> Iterator[SmtpServer]:
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(*certificate)
    with SmtpServer(("127.0.0.1", 0), username="site", password="right", context=context, **options) as server:
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        try:
            yield server
        finally:
            server.shutdown()
            thread.join()


def smtp_mailer(server: SmtpServer, *, password: str = "right") -> SmtpMailer:
    mailer = mailer_from_settings(
        make_settings(
            email_backend="provider",
            email_from="ThinkTrace <no-reply@thinktrace.example>",
            smtp_host="localhost",
            smtp_port=server.server_address[1],
            smtp_username="site",
            smtp_password=password,
        )
    )
    assert isinstance(mailer, SmtpMailer)
    return mailer


@pytest.mark.parametrize("from_start", [False, True])
def test_sends_over_an_encrypted_connection(
    certificate: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch, from_start: bool
) -> None:
    monkeypatch.setenv("SSL_CERT_FILE", str(certificate[0]))
    with running(certificate, encrypted_from_start=from_start) as server:
        mailer = smtp_mailer(server)
        if from_start:
            monkeypatch.setattr("thinktrace_api.mailer.IMPLICIT_TLS_PORT", mailer.port)
        mailer.check()
        assert server.messages == []
        mailer.send(Email(to="ada@example.com", subject="Grüße", text="Open https://x/#token=abc\n\nBye – T"))
    assert server.passwords_seen_unencrypted == 0
    message = message_from_bytes(server.messages[0], policy=policy.default)
    assert message["From"] == "ThinkTrace <no-reply@thinktrace.example>"
    assert message["To"] == "ada@example.com"
    assert message["Subject"] == "Grüße"
    assert message["Message-ID"].endswith("@thinktrace.example>")
    assert message["Date"]
    assert message.get_content().replace("\r\n", "\n").strip() == "Open https://x/#token=abc\n\nBye – T"


def test_never_gives_the_password_without_encryption(
    certificate: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SSL_CERT_FILE", str(certificate[0]))
    with running(certificate, offer_starttls=False) as server:
        with pytest.raises(MailError, match="SMTPNotSupportedError"):
            smtp_mailer(server).send(EMAIL)
    assert server.passwords_seen_unencrypted == 0
    assert server.messages == []


def test_refuses_a_server_it_cannot_identify(certificate: tuple[Path, Path]) -> None:
    with running(certificate) as server:  # its certificate is not trusted here
        with pytest.raises(MailError, match="SSLCertVerificationError"):
            smtp_mailer(server).send(EMAIL)
    assert server.messages == []


def test_failures_do_not_repeat_the_address(certificate: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SSL_CERT_FILE", str(certificate[0]))
    with running(certificate) as server:
        with pytest.raises(MailError, match=r"SMTPAuthenticationError \(535\)$") as caught:
            smtp_mailer(server, password="wrong").send(EMAIL)
    assert caught.value.__cause__ is None
    with pytest.raises(MailError, match="could not be used"):  # nothing listens there any more
        smtp_mailer(server).check()
