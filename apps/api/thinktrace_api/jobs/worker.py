"""The worker: takes queued jobs one at a time and runs them.

Several workers can share the queue (SELECT ... FOR UPDATE SKIP LOCKED). A job that fails is
tried again after a growing pause until its attempts run out. A job whose worker died is queued
again once its lock is old. Logs name the job's id, kind and error code, never its payload.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import uuid
from collections.abc import Mapping
from datetime import timedelta

from sqlalchemy import delete, func, select, update

from thinktrace_api.jobs.handlers import HANDLERS
from thinktrace_api.jobs.queue import JobContext, JobError, JobKind, Payload
from thinktrace_api.models import Job
from thinktrace_api.storage import StorageError

logger = logging.getLogger("thinktrace_api.jobs")

POLL_SECONDS = 1.0
JOB_TIMEOUT_SECONDS = 600
# Longer than any job may run, so a job that is still running is never started twice.
STALE_AFTER = timedelta(seconds=2 * JOB_TIMEOUT_SECONDS)
KEEP_FINISHED = timedelta(days=7)
TIDY_EVERY_SECONDS = 300
FIRST_RETRY_SECONDS = 5
LONGEST_RETRY_SECONDS = 3600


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
    ) -> None:
        self.context = context
        self.handlers = handlers
        self.name = name or f"worker-{uuid.uuid4().hex[:8]}"
        self.poll_seconds = poll_seconds

    async def run(self, stop: asyncio.Event) -> None:
        """Work until `stop` is set. A database that is down is tried again, not fatal."""
        loop = asyncio.get_running_loop()
        tidy_at = loop.time()
        while not stop.is_set():
            worked = False
            pause = self.poll_seconds
            try:
                if loop.time() >= tidy_at:
                    await self.tidy()
                    tidy_at = loop.time() + TIDY_EVERY_SECONDS
                worked = await self.run_one()
            except Exception as error:
                logger.warning("the job queue could not be read", extra={"error": type(error).__name__})
                pause = max(pause, 10.0)
            if not worked:
                with contextlib.suppress(TimeoutError):
                    await asyncio.wait_for(stop.wait(), pause)

    async def tidy(self) -> None:
        """Queue jobs again whose worker died, and forget old finished ones."""
        async with self.context.database.sessions() as db:
            await db.execute(
                update(Job)
                .where(Job.status == "running", Job.locked_at < func.now() - STALE_AFTER)
                .values(status="queued", locked_by=None, locked_at=None)
            )
            await db.execute(delete(Job).where(Job.status == "done", Job.updated_at < func.now() - KEEP_FINISHED))
            await db.commit()

    async def _claim(self) -> Job | None:
        async with self.context.database.sessions() as db:
            job = await db.scalar(
                select(Job)
                .where(Job.status == "queued", Job.run_after <= func.now())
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
                async with asyncio.timeout(JOB_TIMEOUT_SECONDS):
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
        logger.warning(
            "job failed", extra={"job_id": str(job.id), "kind": job.kind, "code": error.code, "will_retry": again}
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
