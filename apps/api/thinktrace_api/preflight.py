"""Checks for a deployment, run with `thinktrace-api preflight` inside the API's container.

Starting the API already refuses unsafe settings (config.py). This goes further and uses what
they point at: it signs in to the e-mail server, stores and deletes a test file in the bucket,
and makes sure that a stranger cannot read it. What it prints names no secret.
"""

from __future__ import annotations

import asyncio
import hashlib
import shutil
import tempfile
import urllib.error
import urllib.request
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError

from thinktrace_api import migrate
from thinktrace_api.config import Settings
from thinktrace_api.db import Database
from thinktrace_api.flags import load_flags_or_defaults
from thinktrace_api.mailer import MailError, SmtpMailer, mailer_from_settings
from thinktrace_api.models import ContentRelease, SecondStep, User
from thinktrace_api.speech.engine import SpeechUnavailable, Whisper
from thinktrace_api.storage import StorageError, storage_from_settings

TIMEOUT_SECONDS = 15
# Hosts that give each customer a name of their own. Browsers treat two such names as two sites.
SHARED_DOMAINS = frozenset(
    {"fly.dev", "herokuapp.com", "netlify.app", "onrender.com", "pages.dev", "vercel.app", "workers.dev"}
)


@dataclass(frozen=True)
class Result:
    name: str
    outcome: Literal["ok", "note", "FAIL"]
    detail: str


def same_site(one: str, other: str) -> bool:
    """Whether a browser will send the API's cookies from the website. It does when both are under
    one domain that somebody registered, such as example.com and api.example.com."""
    shared: list[str] = []
    for a, b in zip(reversed(one.lower().split(".")), reversed(other.lower().split(".")), strict=False):
        if a != b:
            break
        shared.insert(0, a)
    return len(shared) > 2 or (len(shared) == 2 and ".".join(shared) not in SHARED_DOMAINS)


def check_addresses(settings: Settings) -> Result:
    site = urlsplit(settings.web_origin).hostname or ""
    apart = [host for host in settings.allowed_hosts if not same_site(site, host.removeprefix("*."))]
    if apart:
        return Result(
            "addresses",
            "FAIL",
            f"{', '.join(apart)} and {site} are different sites to a browser, so nobody could stay signed in. "
            "Put both under one domain.",
        )
    return Result("addresses", "ok", f"{site} and {', '.join(settings.allowed_hosts)} are one site")


async def check_database(settings: Settings) -> list[Result]:
    if settings.database_url is None:
        return [Result("database", "FAIL", "DATABASE_URL is not set")]
    url = settings.database_url.get_secret_value()
    database = Database.from_url(url)
    try:
        if not await database.ping():
            return [Result("database", "FAIL", "it does not answer")]
        current = await asyncio.to_thread(migrate.current_revision, url)
        head = migrate.head_revision()
        if current != head:
            detail = f"it is at revision {current or 'none'} and needs {head}: run `thinktrace-api db upgrade`"
            return [Result("database", "FAIL", detail)]
        results = [Result("database", "ok", f"answers, at revision {current}")]
        async with database.sessions() as session:
            active = await session.scalar(select(ContentRelease.id).where(ContentRelease.status == "active"))
            admins = await session.scalar(
                select(func.count()).select_from(User).where(User.role == "admin", User.status == "active")
            )
            without = await session.scalar(
                select(func.count())
                .select_from(User)
                .outerjoin(SecondStep, SecondStep.user_id == User.id)
                .where(User.role == "admin", User.status == "active", SecondStep.turned_on_at.is_(None))
            )
        results.append(
            Result("content", "ok", f"release {active} is active")
            if active
            else Result("content", "FAIL", "no release is active: run `thinktrace-api import-content --activate`")
        )
        results.append(
            Result("admin", "ok", f"{admins} admin account(s)")
            if admins
            else Result("admin", "note", "there is no admin account yet: run `thinktrace-api create-admin`")
        )
        if without and settings.admins_need_second_step:
            who = f"{without} admin account(s) have no authenticator app yet"
            results.append(Result("second step", "note", f"{who}: the admin pages ask them to set one up"))
        flags = await load_flags_or_defaults(database, settings)
        sound = "ON: everyone can hear the recordings" if flags.audio_public else "off"
        results.append(Result("switches", "note", f"public audio is {sound}; sign-up is {flags.signup_mode}"))
        return results
    except SQLAlchemyError as error:
        return [Result("database", "FAIL", type(error).__name__)]
    finally:
        await database.dispose()


def _get(url: str) -> tuple[int, bytes]:
    if not url.startswith(("https://", "http://")):
        raise ValueError("not a web address")
    try:
        with urllib.request.urlopen(url, timeout=TIMEOUT_SECONDS) as answer:  # noqa: S310  (checked above)
            return answer.status, answer.read()
    except urllib.error.HTTPError as error:
        return error.code, b""


def check_bucket(settings: Settings) -> Result:
    """Stores a small file, reads it with a signed link, tries without one, and deletes it."""
    if settings.storage_backend != "s3":
        return Result("bucket", "note", "files are kept in a folder (STORAGE_BACKEND=local)")
    key = f"preflight/{uuid.uuid4().hex}.txt"
    content = b"ThinkTrace checks that it can store files here. This one can be deleted."
    try:
        storage = storage_from_settings(settings)
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "check.txt"
            source.write_bytes(content)
            storage.put_file(key, source, content_type="text/plain", sha256=hashlib.sha256(content).hexdigest())
        try:
            if storage.read_bytes(key) != content:
                return Result("bucket", "FAIL", "a stored file came back different")
            link = storage.signed_url(key, expires_in=60)
            if _get(link) != (200, content):
                return Result("bucket", "FAIL", "a signed link does not work, so nothing could be played")
            status, _ = _get(link.split("?", 1)[0])
            if status < 400:
                return Result("bucket", "FAIL", "ANYONE can read files in this bucket. Turn off public access now.")
        finally:
            storage.delete(key)
    except (StorageError, OSError, ValueError) as error:
        detail = str(error) if isinstance(error, StorageError) else type(error).__name__
        return Result("bucket", "FAIL", detail)
    return Result("bucket", "ok", "stores, reads and deletes files; strangers are refused")


def check_email(settings: Settings) -> Result:
    if not settings.sends_email:
        return Result("e-mail", "note", "this site sends none, so nobody can reset a forgotten password")
    mailer = mailer_from_settings(settings)
    if not isinstance(mailer, SmtpMailer):
        outcome: Literal["note", "FAIL"] = "note" if settings.email_backend == "console" else "FAIL"
        return Result("e-mail", outcome, "no e-mail server is set (SMTP_HOST, SMTP_USERNAME, SMTP_PASSWORD)")
    try:
        mailer.check()
    except MailError as error:
        return Result("e-mail", "FAIL", str(error))
    return Result("e-mail", "ok", f"signed in to {settings.smtp_host}; nothing was sent")


def check_alerts(settings: Settings) -> Result:
    if settings.alert_email is None or not settings.sends_email:
        return Result("alerts", "note", "nobody gets an e-mail when something breaks (ALERT_EMAIL)")
    return Result("alerts", "ok", "errors are e-mailed to ALERT_EMAIL")


def check_tools(settings: Settings) -> Result:
    missing = [tool for tool in ("ffmpeg", "ffprobe") if shutil.which(tool) is None]
    if missing:
        return Result("recordings", "FAIL", f"{' and '.join(missing)} not installed")
    return Result("recordings", "ok", "ffmpeg is installed")


def check_speech(settings: Settings) -> Result:
    if not settings.transcription_enabled:
        return Result("speech to text", "note", "switched off, so feedback uses only what learners type")
    try:
        speech = Whisper(settings)
        speech.load()
    except SpeechUnavailable as error:
        return Result("speech to text", "FAIL", str(error))
    return Result("speech to text", "ok", f"{speech.version} is ready")


async def run_checks(settings: Settings) -> list[Result]:
    async def in_thread(check: Callable[[Settings], Result]) -> list[Result]:
        return [await asyncio.to_thread(check, settings)]

    checks: list[Awaitable[list[Result]]] = [
        in_thread(check_addresses),
        check_database(settings),
        in_thread(check_bucket),
        in_thread(check_email),
        in_thread(check_alerts),
        in_thread(check_tools),
        in_thread(check_speech),
    ]
    return [result for results in await asyncio.gather(*checks) for result in results]
