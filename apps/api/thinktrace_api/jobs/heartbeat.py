"""Whether the worker runs. It has no address to ask, so it leaves a sign of life in the database.

Each worker process writes its row every minute, also while a long job runs. GET /health/worker
reads them, together with how long the oldest job has been due: a worker that is alive but takes
no jobs is a problem too.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.flags import load_flags
from thinktrace_api.jobs.queue import JobContext
from thinktrace_api.models import Job, WorkerBeat

logger = logging.getLogger("thinktrace_api.jobs")

BEAT_SECONDS = 60
# Three beats missed in a row, and a little more.
GONE_AFTER = timedelta(minutes=4)
# Longer than a job may wait behind the slowest one.
STUCK_AFTER = timedelta(minutes=60)
FORGET_AFTER = timedelta(days=1)

WorkerState = Literal["ok", "stopped", "stuck"]


@dataclass(frozen=True)
class WorkerStatus:
    state: WorkerState
    last_seen_at: datetime | None


async def beat(db: AsyncSession, name: str, *, speech_ready: bool = False) -> None:
    row = insert(WorkerBeat).values(name=name, speech_ready=speech_ready)
    await db.execute(
        row.on_conflict_do_update(
            index_elements=[WorkerBeat.name], set_={"seen_at": func.now(), "speech_ready": speech_ready}
        )
    )
    await db.execute(delete(WorkerBeat).where(WorkerBeat.seen_at < func.now() - FORGET_AFTER))
    await db.commit()


async def stopped(db: AsyncSession, name: str) -> None:
    """A worker that ends as it should takes its row with it."""
    await db.execute(delete(WorkerBeat).where(WorkerBeat.name == name))
    await db.commit()


async def worker_status(db: AsyncSession) -> WorkerStatus:
    seen, alive = (
        await db.execute(select(func.max(WorkerBeat.seen_at), func.max(WorkerBeat.seen_at) > func.now() - GONE_AFTER))
    ).one()
    if not alive:
        return WorkerStatus("stopped", seen)
    stuck = await db.scalar(
        select(Job.id).where(Job.status == "queued", Job.run_after < func.now() - STUCK_AFTER).limit(1)
    )
    return WorkerStatus("stuck" if stuck is not None else "ok", seen)


async def speech_ready(db: AsyncSession) -> bool:
    """Whether a worker that is alive can turn speech into text."""
    ready = await db.scalar(
        select(WorkerBeat.name)
        .where(WorkerBeat.speech_ready.is_(True), WorkerBeat.seen_at > func.now() - GONE_AFTER)
        .limit(1)
    )
    return ready is not None


async def _can_listen(db: AsyncSession, context: JobContext) -> bool:
    if context.speech is None or not (await load_flags(db, context.settings)).transcription_enabled:
        return False
    try:
        return await asyncio.to_thread(context.speech.ready)
    except Exception as error:  # a worker without speech still does all the other work
        logger.warning("the worker could not look for its speech model", extra={"error": type(error).__name__})
        return False


async def keep_beating(context: JobContext, name: str, stop: asyncio.Event) -> None:
    database = context.database
    while not stop.is_set():
        try:
            async with database.sessions() as db:
                await beat(db, name, speech_ready=await _can_listen(db, context))
        except Exception as error:
            logger.warning("the worker could not leave a sign of life", extra={"error": type(error).__name__})
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(stop.wait(), BEAT_SECONDS)
    with contextlib.suppress(Exception):
        async with database.sessions() as db:
            await stopped(db, name)
