"""GET /health: is the API up, which version, and which public switches are on. No secrets.

GET /health/ready: can it do its work: tables, content and file storage. For the moment after a
deployment, and for a slower uptime check. Apart, because starting the API again repairs none of
these, and a host should not try.

GET /health/worker: do background jobs run. Apart, so that a stopped worker does not make the
host restart an API that works.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel
from sqlalchemy import select, text

from thinktrace_api import __version__, migrate
from thinktrace_api.db import HEALTH_TIMEOUT_SECONDS, Database, within
from thinktrace_api.deps import AppSettings
from thinktrace_api.flags import FLAG_TIMEOUT_SECONDS, Flags, load_flags_or_defaults
from thinktrace_api.jobs.heartbeat import WorkerStatus, speech_ready, worker_status
from thinktrace_api.models import ContentRelease
from thinktrace_api.storage.watch import StorageState

router = APIRouter(tags=["health"])


async def _speech_ready(database: Database) -> bool:
    async def asked() -> bool:
        async with database.sessions() as db:
            return await speech_ready(db)

    try:
        return await within(FLAG_TIMEOUT_SECONDS, asked())
    except Exception:
        return False


class PublicFlags(BaseModel):
    audio_public: bool
    signup_mode: Literal["open", "invite", "closed"]
    transcription_enabled: bool
    # Switched on, and a worker that has the speech model is running: spoken words can count.
    transcription_ready: bool
    maintenance: bool
    # Whether to offer "Continue with Google".
    google_sign_in: bool
    # Whether links to confirm an address or reset a password can be sent.
    sends_email: bool


class Health(BaseModel):
    # "degraded" (with HTTP 503) when the database is configured but not answering, so uptime
    # checks notice; the body still says what works.
    status: Literal["ok", "degraded"]
    version: str
    # "unknown" when no DATABASE_URL is configured (allowed in development only).
    database: Literal["ok", "unreachable", "unknown"]
    flags: PublicFlags


@router.get("/health", response_model=Health, responses={503: {"model": Health}})
async def health(request: Request, response: Response, settings: AppSettings) -> Health:
    database = getattr(request.app.state, "database", None)
    db_state: Literal["ok", "unreachable", "unknown"] = "unknown"
    flags = Flags.from_settings(settings)
    if isinstance(database, Database):
        db_state = "ok" if await database.ping() else "unreachable"
        if db_state == "ok":
            # Switches the owner changed on the admin dashboard win over the environment.
            flags = await load_flags_or_defaults(database, settings)
            if flags.transcription_enabled:
                flags = replace(flags, speech_ready=await _speech_ready(database))
    if db_state == "unreachable":
        response.status_code = 503
    return Health(
        status="degraded" if db_state == "unreachable" else "ok",
        version=__version__,
        database=db_state,
        flags=PublicFlags.model_validate(flags.public()),
    )


class Ready(BaseModel):
    ready: bool
    database: Literal["ok", "unreachable", "unknown"]
    # "behind": this version needs `thinktrace-api db upgrade` first.
    tables: Literal["ok", "behind", "unknown"]
    # "missing": no release is active, so there is nothing to learn or practise.
    content: Literal["ok", "missing", "unknown"]
    storage: StorageState


async def _tables_and_content(database: Database) -> tuple[bool, bool]:
    async with database.sessions() as db:
        there = await db.scalar(text("SELECT to_regclass('alembic_version') IS NOT NULL"))
        current = await db.scalar(text("SELECT version_num FROM alembic_version")) if there else None
        if migrate.is_behind(current):
            return False, False
        active = await db.scalar(select(ContentRelease.id).where(ContentRelease.status == "active").limit(1))
        return True, active is not None


@router.get("/health/ready", response_model=Ready, responses={503: {"model": Ready}})
async def ready(request: Request, response: Response) -> Ready:
    """503 unless everything that learners need is there."""
    database = getattr(request.app.state, "database", None)
    answer = Ready(
        ready=False,
        database="unknown",
        tables="unknown",
        content="unknown",
        storage=await request.app.state.storage_watch.state(),
    )
    if isinstance(database, Database):
        try:
            tables, content = await within(HEALTH_TIMEOUT_SECONDS, _tables_and_content(database))
            answer.database = "ok"
            answer.tables = "ok" if tables else "behind"
            if tables:
                answer.content = "ok" if content else "missing"
        except Exception:
            answer.database = "unreachable"
    # "nearly full" still works: it is for the owner to see, not a reason to turn learners away.
    answer.ready = answer.content == "ok" and answer.storage in {"ok", "nearly full"}
    if not answer.ready:
        response.status_code = 503
    return answer


class WorkerHealth(BaseModel):
    # "stopped": no sign of life. "stuck": alive, but a job has been due for an hour.
    worker: Literal["ok", "stopped", "stuck", "unknown"]
    last_seen_at: datetime | None = None


@router.get("/health/worker", response_model=WorkerHealth, responses={503: {"model": WorkerHealth}})
async def worker_health(request: Request, response: Response) -> WorkerHealth:
    """503 unless background jobs run, for an uptime check of its own."""
    database = getattr(request.app.state, "database", None)
    if isinstance(database, Database):

        async def asked() -> WorkerStatus:
            async with database.sessions() as db:
                return await worker_status(db)

        try:
            status = await within(HEALTH_TIMEOUT_SECONDS, asked())
        except Exception:
            response.status_code = 503
            return WorkerHealth(worker="unknown")
        if status.state != "ok":
            response.status_code = 503
        return WorkerHealth(worker=status.state, last_seen_at=status.last_seen_at)
    response.status_code = 503
    return WorkerHealth(worker="unknown")
