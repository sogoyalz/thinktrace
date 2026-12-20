"""The worker's sign of life, GET /health/worker, and the e-mails about errors."""

from __future__ import annotations

import asyncio
import logging
import threading
from datetime import timedelta

import pytest
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from tests.conftest import ConnectionDatabase, client_for, make_settings
from thinktrace_api.alerts import AlertHandler, alerts_from_settings
from thinktrace_api.jobs import heartbeat
from thinktrace_api.jobs.heartbeat import GONE_AFTER, STUCK_AFTER, beat, keep_beating
from thinktrace_api.jobs.queue import enqueue
from thinktrace_api.mailer import Email, MailError, MemoryMailer
from thinktrace_api.main import create_app
from thinktrace_api.models import Job, WorkerBeat

pytestmark = pytest.mark.anyio
SECOND = timedelta(seconds=1)


async def ask(connection: AsyncConnection) -> tuple[int, str]:
    app = create_app(make_settings(), database=ConnectionDatabase(connection))
    async with client_for(app) as client:
        answer = await client.get("/health/worker")
    return answer.status_code, answer.json()["worker"]


async def test_a_worker_is_ok_until_it_is_not_seen(connection: AsyncConnection, session: AsyncSession) -> None:
    assert await ask(connection) == (503, "stopped")
    await beat(session, "one")
    assert await ask(connection) == (200, "ok")
    await session.execute(update(WorkerBeat).values(seen_at=func.now() - GONE_AFTER - SECOND))
    await session.commit()
    assert await ask(connection) == (503, "stopped")
    await beat(session, "two")  # one that died does not hide one that works
    assert await ask(connection) == (200, "ok")


async def test_a_job_nobody_takes_is_noticed(connection: AsyncConnection, session: AsyncSession) -> None:
    await beat(session, "one")
    enqueue(session, "greet", {})
    await session.commit()
    assert await ask(connection) == (200, "ok")
    await session.execute(update(Job).values(run_after=func.now() - STUCK_AFTER - SECOND))
    await session.commit()
    assert await ask(connection) == (503, "stuck")


async def test_without_a_database_the_answer_is_unknown() -> None:
    async with client_for(create_app(make_settings())) as client:
        answer = await client.get("/health/worker")
    assert (answer.status_code, answer.json()["worker"]) == (503, "unknown")


async def test_a_worker_signs_in_and_out(
    connection: AsyncConnection, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    here = asyncio.Event()

    async def noted(db: AsyncSession, name: str) -> None:
        await beat(db, name)
        here.set()

    monkeypatch.setattr(heartbeat, "beat", noted)
    stop = asyncio.Event()
    beating = asyncio.create_task(keep_beating(ConnectionDatabase(connection), "one", stop))
    async with asyncio.timeout(5):
        await here.wait()
        assert list(await session.scalars(select(WorkerBeat.name))) == ["one"]
        await session.commit()
        stop.set()
        await beating
    assert list(await session.scalars(select(WorkerBeat.name))) == []


class WaitingMailer(MemoryMailer):
    """Lets a test wait for the e-mails, which another thread sends."""

    def __init__(self) -> None:
        super().__init__()
        self.arrived = threading.Semaphore(0)

    def send(self, email: Email) -> None:
        super().send(email)
        self.arrived.release()


def entry(message: str, **extra: object) -> logging.LogRecord:
    record = logging.LogRecord("thinktrace_api.test", logging.ERROR, "", 0, message, None, None)
    vars(record).update(extra)
    return record


def test_the_first_error_is_sent_at_once_and_the_rest_together() -> None:
    mailer = WaitingMailer()
    handler = AlertHandler(mailer, "owner@example.com", "https://example.com", quiet_seconds=0.3)
    handler.handle(entry("job given up", kind="transcribe", code="timeout"))
    assert mailer.arrived.acquire(timeout=5)
    for _ in range(3):
        handler.handle(entry("unhandled error", error_type="ValueError"))
    assert len(mailer.sent) == 1
    assert mailer.arrived.acquire(timeout=5)
    first, second = mailer.sent
    assert (first.to, first.subject) == ("owner@example.com", "ThinkTrace: 1 error")
    assert "1 x job given up (timeout, job transcribe)" in first.text
    assert second.subject == "ThinkTrace: 3 errors"
    assert "3 x unhandled error (ValueError)" in second.text


def test_an_alert_that_cannot_be_sent_does_not_ask_for_another(caplog: pytest.LogCaptureFixture) -> None:
    tried = threading.Event()

    class Broken(MemoryMailer):
        def send(self, email: Email) -> None:
            super().send(email)
            tried.set()
            raise MailError("no")

    mailer = Broken()
    handler = AlertHandler(mailer, "owner@example.com", "https://example.com")
    handler.handle(entry("broken"))
    assert tried.wait(5)
    handler.handle(entry("broken"))
    assert len(mailer.sent) == 1


def test_warnings_are_not_sent_and_nothing_is_without_an_address() -> None:
    assert alerts_from_settings(make_settings(), MemoryMailer()) is None
    handler = alerts_from_settings(make_settings(alert_email="owner@example.com"), MemoryMailer())
    assert handler is not None
    assert handler.level == logging.ERROR
