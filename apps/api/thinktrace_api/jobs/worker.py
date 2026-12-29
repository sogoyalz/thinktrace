"""The worker: takes queued jobs one at a time and runs them.

Several workers can share the queue (SELECT ... FOR UPDATE SKIP LOCKED). A job that fails is
tried again after a growing pause until its attempts run out. A job whose worker died is queued
again once its lock is old, and that counts as a try, so a job that brings the worker down
cannot do so for ever. Logs name the job's id, kind and error code, never its payload.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import uuid
from collections.abc import Mapping
from datetime import timedelta

from sqlalchemy import delete, func, select, update

from thinktrace_api.jobs.handlers import HANDLERS, SLOW_KINDS
from thinktrace_api.jobs.heartbeat import keep_beating
from thinktrace_api.jobs.queue import JOB_TIMEOUT_SECONDS, JobContext, JobError, JobKind, Payload
from thinktrace_api.models import Job
from thinktrace_api.privacy.housekeeping import keep_house
from thinktrace_api.storage import StorageError
from thinktrace_api.storage.watch import StorageWatch

logger = logging.getLogger("thinktrace_api.jobs")

POLL_SECONDS = 1.0
KEEP_FINISHED = timedelta(days=7)
TIDY_EVERY_SECONDS = 300
FIRST_RETRY_SECONDS = 5
LONGEST_RETRY_SECONDS = 3600
WORKER_DIED = "worker_died"
WORKER_DIED_DETAIL = "The worker stopped while it ran this job."


def stale_after(timeout_seconds: int) -> timedelta:
    """Longer than the job may run, so a job that is still running is never started twice."""
    return timedelta(seconds=2 * timeout_seconds)


STALE_AFTER = stale_after(JOB_TIMEOUT_SECONDS)


def retry_delay(attempts: int) -> timedelta:
    return timedelta(seconds=min(LONGEST_RETRY_SECONDS, FIRST_RETRY_SECONDS * 2 ** min(attempts - 1, 12)))


class Worker:
    def __init__(
        self,
        context: JobContext,
        *,
        handlers: Mapping[str, JobKind] = HANDLERS,
        name: str | None = None,
        poll_seconds: float = POLL_SECONDS,
        only: frozenset[str] | None = None,
        without: frozenset[str] = frozenset(),
    ) -> None:
        """`only` and `without` say which kinds of job this worker takes; by default, all."""
        self.context = context
        self.handlers = handlers
        self.name = name or f"worker-{uuid.uuid4().hex[:8]}"
        self.poll_seconds = poll_seconds
        self.storage_watch = StorageWatch(context.storage)
        self._takes = [Job.kind.not_in(without)] if only is None else [Job.kind.in_(only)]

    async def run(self, stop: asyncio.Event) -> None:
        """Work until `stop` is set. A database that is down is tried again, not fatal."""
        loop = asyncio.get_running_loop()
        tidy_at = loop.time()
        while not stop.is_set():
            worked = False
            pause = self.poll_seconds
            try:
                if loop.time() >= tidy_at:
                    # Set first, and caught here: tidying that fails must not hold up the jobs.
                    tidy_at = loop.time() + TIDY_EVERY_SECONDS
                    try:
                        await self.tidy()
                    except Exception as error:
                        logger.error("tidying failed", extra={"error": type(error).__name__})
                worked = await self.run_one()
            except Exception as error:
                logger.warning("the job queue could not be read", extra={"error": type(error).__name__})
                pause = max(pause, 10.0)
            if not worked:
                with contextlib.suppress(TimeoutError):
                    await asyncio.wait_for(stop.wait(), pause)

    async def tidy(self) -> None:
        """Queue jobs again whose worker died, give up those that have no tries left, forget old
        finished ones, and delete what is past the time it is kept for."""
        given_up: list[Job] = []
        async with self.context.database.sessions() as db:
            longer = {name: kind.timeout_seconds for name, kind in self.handlers.items()}
            longer = {name: limit for name, limit in longer.items() if limit != JOB_TIMEOUT_SECONDS}
            for kinds, limit in (
                (Job.kind.not_in(longer), JOB_TIMEOUT_SECONDS),
                *((Job.kind == name, limit) for name, limit in longer.items()),
            ):
                stale = (Job.status == "running", kinds, Job.locked_at < func.now() - stale_after(limit))
                spent = (*stale, Job.attempts >= Job.max_attempts)
                given_up += (await db.scalars(select(Job).where(*spent).order_by(Job.id))).all()
                await db.execute(
                    update(Job)
                    .where(*stale, Job.attempts < Job.max_attempts)
                    # After jobs that are waiting already: this one may bring the worker down again.
                    .values(
                        status="queued",
                        locked_by=None,
                        locked_at=None,
                        run_after=func.now() + timedelta(seconds=FIRST_RETRY_SECONDS),
                        error_code=WORKER_DIED,
                        error_detail=WORKER_DIED_DETAIL,
                    )
                )
            await db.execute(delete(Job).where(Job.status == "done", Job.updated_at < func.now() - KEEP_FINISHED))
            await db.commit()
        for job in given_up:
            await self._give_up_on_dead(job)
        async with self.context.database.sessions() as db:
            await keep_house(db, self.context.settings)
        await self._look_at_storage()

    async def _look_at_storage(self) -> None:
        """An error in the log is e-mailed to the owner (alerts.py), at most once an hour."""
        state = await self.storage_watch.state()
        if state in {"not answering", "nearly full"}:
            logger.error("file storage is %s", state, extra={"code": "storage"})

    async def _give_up_on_dead(self, job: Job) -> None:
        """End a job that has used up its tries by bringing its worker down every time."""
        extra = {"job_id": str(job.id), "kind": job.kind, "code": WORKER_DIED, "will_retry": False}
        kind = self.handlers.get(job.kind)
        try:
            if kind is not None and kind.gave_up is not None:
                await kind.gave_up(self.context, job.payload, WORKER_DIED)
        except Exception:
            # Left as it is: the next tidying tries again, and other jobs go on.
            logger.exception("a job could not be given up", extra=extra)
            return
        async with self.context.database.sessions() as db:
            await db.execute(
                update(Job)
                .where(Job.id == job.id, Job.status == "running", Job.attempts == job.attempts)
                .values(
                    status="failed",
                    locked_by=None,
                    locked_at=None,
                    error_code=WORKER_DIED,
                    error_detail=WORKER_DIED_DETAIL,
                )
            )
            await db.commit()
        logger.error("job given up", extra=extra)

    async def _claim(self) -> Job | None:
        async with self.context.database.sessions() as db:
            job = await db.scalar(
                select(Job)
                .where(Job.status == "queued", Job.run_after <= func.now(), *self._takes)
                .order_by(Job.run_after, Job.id)
                .limit(1)
                .with_for_update(skip_locked=True)
            )
            if job is None:
                return None
            job.status = "running"
            job.attempts += 1
            job.locked_by = self.name
            job.locked_at = func.now()
            await db.commit()
            return job

    async def run_one(self) -> bool:
        """Run the next job that is due. False when there is none."""
        job = await self._claim()
        if job is None:
            return False
        kind = self.handlers.get(job.kind)
        result: Payload | None = None
        error: JobError | None = None
        if kind is None:
            error = JobError("unknown_job", "No handler for this kind of job.", retry=False)
        else:
            try:
                async with asyncio.timeout(kind.timeout_seconds):
                    result = await kind.run(self.context, job.payload)
            except JobError as caught:
                error = caught
            except StorageError:
                error = JobError("storage_unavailable", "File storage did not answer as expected.")
            except TimeoutError:
                error = JobError("timeout", "The job took too long.")
            except Exception:
                logger.exception("job crashed", extra={"job_id": str(job.id), "kind": job.kind})
                error = JobError("internal_error", "The job stopped unexpectedly.")
        if error is None:
            await self._finish(job, {"status": "done", "result": result, "error_code": None, "error_detail": None})
            logger.info("job done", extra={"job_id": str(job.id), "kind": job.kind})
            return True

        again = error.retry and job.attempts < job.max_attempts
        logger.log(
            logging.WARNING if again else logging.ERROR,
            "job failed" if again else "job given up",
            extra={"job_id": str(job.id), "kind": job.kind, "code": error.code, "will_retry": again},
        )
        if not again and kind is not None and kind.gave_up is not None:
            await kind.gave_up(self.context, job.payload, error.code)
        changes: dict[str, object] = {
            "status": "queued" if again else "failed",
            "error_code": error.code,
            "error_detail": error.detail,
        }
        if again:
            changes["run_after"] = func.now() + retry_delay(job.attempts)
        await self._finish(job, changes)
        return True

    async def _finish(self, job: Job, values: dict[str, object]) -> None:
        async with self.context.database.sessions() as db:
            # Only while this worker still holds it: a stale job may have moved on without it.
            await db.execute(
                update(Job)
                .where(Job.id == job.id, Job.status == "running", Job.locked_by == self.name)
                .values(locked_by=None, locked_at=None, **values)
            )
            await db.commit()


async def run_workers(context: JobContext, stop: asyncio.Event) -> None:
    """The workers one process needs: one for quick jobs and one for those that take minutes."""
    await asyncio.gather(
        keep_beating(context, f"process-{uuid.uuid4().hex[:8]}", stop),
        Worker(context, without=SLOW_KINDS).run(stop),
        Worker(context, only=SLOW_KINDS).run(stop),
    )
