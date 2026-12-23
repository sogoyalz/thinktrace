"""Adding jobs, and what a job handler is given and may raise."""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.config import Settings, get_settings
from thinktrace_api.db import Database
from thinktrace_api.models import Job
from thinktrace_api.speech.engine import Transcriber
from thinktrace_api.storage import Storage, StorageError

FINALIZE_RECORDING = "recording.finalize"
DELETE_FILES = "storage.delete"
EVALUATE_SESSION = "session.evaluate"
TRANSCRIBE_RECORDING = "recording.transcribe"
BUILD_EXPORT = "account.export"

JOB_TIMEOUT_SECONDS = 600
# Longer than any job that stores files may run, its worker's death included.
DELETE_AGAIN_AFTER = timedelta(hours=2)


class JobError(Exception):
    """A job failed for a known reason. `code` and `detail` are stored with the job and may be
    shown: never user content, a path or a secret."""

    def __init__(self, code: str, detail: str, *, retry: bool = True) -> None:
        self.code = code
        self.detail = detail
        self.retry = retry
        super().__init__(f"{code}: {detail}")


@dataclass(frozen=True)
class JobContext:
    database: Database
    storage: Storage | None
    settings: Settings = field(default_factory=get_settings)
    # What turns speech into text; None where there is nothing to do it with.
    speech: Transcriber | None = None

    def need_storage(self) -> Storage:
        if self.storage is None:
            raise StorageError("file storage is not configured")
        return self.storage


Payload = dict[str, Any]


@dataclass(frozen=True)
class JobKind:
    run: Callable[[JobContext, Payload], Awaitable[Payload | None]]
    # Called once, after the last try has failed: (context, payload, error code).
    gave_up: Callable[[JobContext, Payload, str], Awaitable[None]] | None = None
    # Puts back what gave_up changed, when an administrator queues the job again.
    reopen: Callable[[AsyncSession, Payload], Awaitable[None]] | None = None
    # False for work that must happen, such as deleting files a learner deleted.
    can_cancel: bool = True
    timeout_seconds: int = JOB_TIMEOUT_SECONDS


def enqueue(
    db: AsyncSession, kind: str, payload: Payload, *, user_id: uuid.UUID | None = None, max_attempts: int = 5
) -> Job:
    """Add a job to the caller's transaction."""
    job = Job(kind=kind, payload=payload, user_id=user_id, max_attempts=max_attempts)
    db.add(job)
    return job


def delete_files(db: AsyncSession, prefix: str, *, at: datetime | None = None) -> None:
    """Remove every stored file under `prefix`, after the caller's transaction commits (or later,
    `at` a given time). The job belongs to no user, so that deleting the account does not delete
    it as well."""
    job = enqueue(db, DELETE_FILES, {"prefix": prefix}, max_attempts=100)
    if at is not None:
        job.run_after = at


def delete_files_for_good(db: AsyncSession, prefix: str) -> None:
    """Remove a folder whose owner is gone: now, and once more later. A job that ran out of time
    may still be storing a file, and no job is left that knows of it."""
    delete_files(db, prefix)
    delete_files(db, prefix, at=datetime.now(UTC) + DELETE_AGAIN_AFTER)
