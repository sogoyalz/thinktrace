"""The job queue and its worker, with made-up kinds of job."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from tests.conftest import ConnectionDatabase, StubDatabase
from thinktrace_api.jobs.queue import JobContext, JobError, JobKind, Payload, enqueue
from thinktrace_api.jobs.worker import STALE_AFTER, Worker, retry_delay
from thinktrace_api.models import Job

pytestmark = pytest.mark.anyio


async def jobs(session: AsyncSession) -> list[Job]:
    session.expire_all()
    return list(await session.scalars(select(Job).order_by(Job.id)))


async def due_now(session: AsyncSession) -> None:
    # The database's own clock: here it stands still, so a slow computer's clock would be ahead.
    await session.execute(update(Job).values(run_after=func.now()))
    await session.commit()


def worker_for(connection: AsyncConnection, **kinds: JobKind) -> Worker:
    return Worker(JobContext(ConnectionDatabase(connection), None), handlers=kinds, poll_seconds=0.01)


async def test_a_job_runs_once_and_keeps_its_result(connection: AsyncConnection, session: AsyncSession) -> None:
    seen: list[Payload] = []

    async def greet(_: JobContext, payload: Payload) -> Payload:
        seen.append(payload)
        return {"said": "hello"}

    enqueue(session, "greet", {"to": "ada"})
    await session.commit()
    worker = worker_for(connection, greet=JobKind(greet))
    assert await worker.run_one() is True
    assert await worker.run_one() is False
    assert seen == [{"to": "ada"}]
    (job,) = await jobs(session)
    assert (job.status, job.attempts, job.result, job.locked_by) == ("done", 1, {"said": "hello"}, None)


async def test_a_failing_job_is_tried_again_then_given_up(connection: AsyncConnection, session: AsyncSession) -> None:
    gave_up: list[str] = []

    async def fail(*_: Any) -> None:
        raise RuntimeError("a secret detail")

    async def note(_: JobContext, __: Payload, code: str) -> None:
        gave_up.append(code)

    enqueue(session, "fail", {}, max_attempts=2)
    await session.commit()
    worker = worker_for(connection, fail=JobKind(fail, note))
    assert await worker.run_one() is True
    (job,) = await jobs(session)
    assert (job.status, job.error_code, gave_up) == ("queued", "internal_error", [])
    assert "secret" not in (job.error_detail or "")
    assert await worker.run_one() is False  # not due yet
    await due_now(session)
    assert await worker.run_one() is True
    (job,) = await jobs(session)
    assert (job.status, job.attempts, gave_up) == ("failed", 2, ["internal_error"])


async def test_some_failures_are_final_at_once(connection: AsyncConnection, session: AsyncSession) -> None:
    async def refuse(*_: Any) -> None:
        raise JobError("no_good", "This can never work.", retry=False)

    enqueue(session, "refuse", {})
    enqueue(session, "nobody-knows", {})
    await session.commit()
    worker = worker_for(connection, refuse=JobKind(refuse))
    while await worker.run_one():
        pass
    assert {(j.kind, j.status, j.error_code) for j in await jobs(session)} == {
        ("refuse", "failed", "no_good"),
        ("nobody-knows", "failed", "unknown_job"),
    }


async def test_a_job_whose_worker_died_is_queued_again(connection: AsyncConnection, session: AsyncSession) -> None:
    dead = enqueue(session, "a", {})
    busy = enqueue(session, "b", {})
    dead.status = busy.status = "running"
    dead.locked_at = datetime.now(UTC) - STALE_AFTER - timedelta(minutes=1)
    busy.locked_at = datetime.now(UTC)
    await session.commit()
    await worker_for(connection).tidy()
    assert {j.kind: j.status for j in await jobs(session)} == {"a": "queued", "b": "running"}


async def test_the_worker_stops_when_told_and_survives_a_missing_database() -> None:
    stop = asyncio.Event()
    # A database with no sessions: every look at the queue fails.
    worker = Worker(JobContext(StubDatabase(up=False), None), handlers={}, poll_seconds=0.01)
    running = asyncio.create_task(worker.run(stop))
    await asyncio.sleep(0.05)
    assert not running.done()
    stop.set()
    await asyncio.wait_for(running, 1)


def test_pauses_grow_up_to_an_hour() -> None:
    assert [retry_delay(n).total_seconds() for n in (1, 2, 3, 50)] == [5, 10, 20, 3600]
