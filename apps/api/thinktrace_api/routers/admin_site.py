"""Admin API: the overview, practice statistics, disputes, jobs, switches and the audit log
(section 8.2). Administrators only; every change writes an audit entry.

Nothing here returns a learner's answers, transcripts, code, notes or recordings. Statistics are
counts. A job is shown without its payload and its owner. A dispute shows the reason the learner
wrote for us and which part of the feedback it is about, without the words it quotes.
"""

from __future__ import annotations

import uuid
from dataclasses import asdict
from datetime import UTC, date, datetime, timedelta
from typing import Annotated, Any, Literal, Self, cast

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import Date, and_, func, select
from sqlalchemy import cast as sql_cast
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api import audit, maintenance
from thinktrace_api.auth.sessions import now
from thinktrace_api.config import Settings, SignupMode
from thinktrace_api.db import DbSession
from thinktrace_api.deps import AppSettings
from thinktrace_api.errors import AppError
from thinktrace_api.feedback import ENGINE
from thinktrace_api.feedback.session_rules import FindingLevel
from thinktrace_api.flags import (
    AUDIO_PUBLIC,
    AUDIO_TESTERS,
    KEYS,
    MAINTENANCE,
    SIGNUP_MODE,
    TRANSCRIPTION,
    load_flags,
    parse_emails,
)
from thinktrace_api.jobs.handlers import HANDLERS
from thinktrace_api.jobs.heartbeat import worker_status
from thinktrace_api.jobs.queue import JobContext
from thinktrace_api.models import (
    Attempt,
    AuditEntry,
    ClipReport,
    ContentRelease,
    DailyActivity,
    Evaluation,
    FeatureFlag,
    Finding,
    Job,
    Module,
    PracticeSession,
    Problem,
    Rubric,
    Run,
    User,
)
from thinktrace_api.models.practice import FINDING_LEVELS
from thinktrace_api.pagination import Page, Paging
from thinktrace_api.routers.common import NOT_FOUND_ERRORS, not_found
from thinktrace_api.sessions import lifecycle
from thinktrace_api.storage.watch import StorageState
from thinktrace_api.viewer import Admin, require_admin, require_user_id
from thinktrace_api.vitals import memory_limit_mb, memory_mb

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])

OVERVIEW_DAYS = 14


# --- overview -------------------------------------------------------------------------------


class DayCount(BaseModel):
    day: date
    sessions: int
    attempts: int


class ActiveReleaseOut(BaseModel):
    id: uuid.UUID
    git_commit: str | None
    activated_at: datetime | None


class ServerOut(BaseModel):
    """The API process that answered, in the last hour or since it started (vitals.py)."""

    minutes: int
    answers: int
    failed: int = Field(description="Answers with status 500 or more.")
    p50_ms: float | None
    p95_ms: float | None = Field(description="95 of 100 answers took no longer.")
    slowest_ms: float | None
    memory_mb: int
    memory_limit_mb: int | None
    storage: StorageState


class OverviewOut(BaseModel):
    users: int
    new_users: int = Field(description="In the last 7 days.")
    active_users: int = Field(description="With any practice in the last 7 days.")
    days: list[DayCount]
    failed_jobs: int
    waiting_jobs: int
    worker: Literal["ok", "stopped", "stuck"]
    worker_seen_at: datetime | None
    reported_clips: int
    open_disputes: int
    release: ActiveReleaseOut | None
    staged_releases: int
    server: ServerOut


async def _server(request: Request) -> ServerOut:
    return ServerOut(
        **asdict(request.app.state.vitals.speed()),
        memory_mb=memory_mb(),
        memory_limit_mb=memory_limit_mb(),
        storage=await request.app.state.storage_watch.state(),
    )


async def _days(db: AsyncSession, count: int) -> list[DayCount]:
    """Sessions and answers on each UTC day, with the empty days."""
    today = now().astimezone(UTC).date()
    first = today - timedelta(days=count - 1)
    start = datetime(first.year, first.month, first.day, tzinfo=UTC)
    found: list[dict[date, int]] = []
    for created in (PracticeSession.created_at, Attempt.created_at):
        day = sql_cast(func.timezone("UTC", created), Date)
        rows = await db.execute(select(day, func.count()).where(created >= start).group_by(day))
        found.append({row[0]: row[1] for row in rows})
    sessions, attempts = found
    return [
        DayCount(day=d, sessions=sessions.get(d, 0), attempts=attempts.get(d, 0))
        for d in (first + timedelta(days=n) for n in range(count))
    ]


@router.get("/overview", response_model=OverviewOut)
async def overview(request: Request, db: DbSession) -> OverviewOut:
    week_ago = now() - timedelta(days=7)
    users, new_users = (
        await db.execute(
            select(func.count(), func.count().filter(User.created_at >= week_ago)).where(User.status != "deleted")
        )
    ).one()
    failed, waiting = (
        await db.execute(
            select(
                func.count().filter(Job.status == "failed"), func.count().filter(Job.status.in_(("queued", "running")))
            )
        )
    ).one()
    release = await db.scalar(select(ContentRelease).where(ContentRelease.status == "active"))
    worker = await worker_status(db)
    return OverviewOut(
        users=users,
        new_users=new_users,
        active_users=await db.scalar(
            select(func.count(DailyActivity.user_id.distinct())).where(DailyActivity.day > week_ago.date())
        )
        or 0,
        days=await _days(db, OVERVIEW_DAYS),
        failed_jobs=failed,
        waiting_jobs=waiting,
        worker=worker.state,
        worker_seen_at=worker.last_seen_at,
        reported_clips=await db.scalar(
            select(func.count(ClipReport.asset_id.distinct())).where(ClipReport.status == "open")
        )
        or 0,
        open_disputes=await db.scalar(select(func.count()).select_from(Finding).where(Finding.dispute_status == "open"))
        or 0,
        release=None
        if release is None
        else ActiveReleaseOut(id=release.id, git_commit=release.git_commit, activated_at=release.activated_at),
        staged_releases=await db.scalar(
            select(func.count()).select_from(ContentRelease).where(ContentRelease.status == "staged")
        )
        or 0,
        server=await _server(request),
    )


# --- practice, in numbers -------------------------------------------------------------------


class ModeStats(BaseModel):
    mode: str
    started: int
    finished: int
    # With at least one submission that passed every test.
    solved: int
    average_minutes: float | None = Field(description="Of finished sessions, without the time paused.")


class ModuleStats(BaseModel):
    module_id: str
    title: str
    attempts: int
    average_rating: float | None = Field(description="Learners' ratings of their own answers, 0 to 3.")


class CriterionStats(BaseModel):
    """How often feedback had each level. Counts only."""

    criterion_id: str
    name: str
    found: int
    partly: int
    unchecked: int
    conflict: int
    not_observed: int


class StatsOut(BaseModel):
    days: int
    by_day: list[DayCount]
    modes: list[ModeStats]
    modules: list[ModuleStats]
    feedback: list[CriterionStats]


@router.get("/sessions/stats", response_model=StatsOut)
async def session_stats(db: DbSession, days: Annotated[int, Query(ge=1, le=90)] = 30) -> StatsOut:
    """Practice in the last `days` days, in numbers. Nothing about one learner or one answer."""
    since = now() - timedelta(days=days)
    solved = (
        select(Run.session_id)
        .where(Run.session_id == PracticeSession.id, Run.kind == "submit", Run.status == "pass")
        .correlate(PracticeSession)
        .exists()
    )
    finished = PracticeSession.status.in_(lifecycle.FINISHED)
    modes = await db.execute(
        select(
            PracticeSession.mode,
            func.count(),
            func.count().filter(finished),
            func.count().filter(solved),
            func.avg(PracticeSession.duration_ms).filter(finished),
        )
        .where(PracticeSession.created_at >= since)
        .group_by(PracticeSession.mode)
        .order_by(func.count().desc(), PracticeSession.mode)
    )
    modules = await db.execute(
        select(Attempt.module_id, func.max(Module.title), func.count(), func.avg(Attempt.rating))
        .join(Module, and_(Module.release_id == Attempt.release_id, Module.id == Attempt.module_id))
        .where(Attempt.created_at >= since)
        .group_by(Attempt.module_id)
        .order_by(func.count().desc(), Attempt.module_id)
    )
    feedback = await db.execute(
        select(
            Finding.criterion_id,
            *(func.count().filter(Finding.level == level) for level in FINDING_LEVELS),
        )
        .join(Evaluation, Evaluation.id == Finding.evaluation_id)
        .where(Evaluation.session_id.is_not(None), Evaluation.engine == ENGINE, Evaluation.evaluated_at >= since)
        .group_by(Finding.criterion_id)
        .order_by(func.min(Finding.position))
    )
    names = await _criterion_names(db)
    return StatsOut(
        days=days,
        by_day=await _days(db, days),
        modes=[
            ModeStats(
                mode=mode,
                started=started,
                finished=done,
                solved=n,
                average_minutes=None if average is None else round(float(average) / 60_000, 1),
            )
            for mode, started, done, n, average in modes
        ],
        modules=[
            ModuleStats(
                module_id=id_, title=title, attempts=n, average_rating=None if avg is None else round(float(avg), 1)
            )
            for id_, title, n, avg in modules
        ],
        feedback=[
            CriterionStats(criterion_id=id_, name=names.get(id_, id_), **dict(zip(FINDING_LEVELS, counts, strict=True)))
            for id_, *counts in feedback
        ],
    )


async def _criterion_names(db: AsyncSession) -> dict[str, str]:
    rows = await db.scalars(
        select(Rubric.criteria)
        .join(ContentRelease, ContentRelease.id == Rubric.release_id)
        .where(ContentRelease.status == "active")
    )
    return {c["id"]: c.get("name", c["id"]) for criteria in rows for c in criteria}


# --- disputes -------------------------------------------------------------------------------


class DisputeAdminOut(BaseModel):
    """What a learner said is wrong with their feedback. The words the feedback quoted, and who
    the learner is, are not here."""

    finding_id: uuid.UUID
    criterion: str
    level: FindingLevel | None = Field(description="Null for feedback from earlier rules.")
    problem_title: str | None
    reason: str | None
    status: Literal["open", "accepted", "rejected"]
    updated_at: datetime


class DisputePatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["accepted", "rejected"]


async def _disputes(db: AsyncSession, *where: Any, offset: int = 0, limit: int = 1) -> list[DisputeAdminOut]:
    rows = await db.execute(
        select(Finding, Problem.title)
        .join(Evaluation, Evaluation.id == Finding.evaluation_id)
        .outerjoin(PracticeSession, PracticeSession.id == Evaluation.session_id)
        .outerjoin(
            Problem,
            and_(Problem.release_id == PracticeSession.release_id, Problem.id == PracticeSession.problem_id),
        )
        .where(*where)
        .order_by(Finding.updated_at.desc(), Finding.id)
        .offset(offset)
        .limit(limit)
    )
    names = await _criterion_names(db)
    return [
        DisputeAdminOut(
            finding_id=f.id,
            criterion=names.get(f.criterion_id, f.criterion_id),
            level=cast(FindingLevel | None, f.level),
            problem_title=title,
            reason=f.dispute_reason,
            status=cast(Literal["open", "accepted", "rejected"], f.dispute_status),
            updated_at=f.updated_at,
        )
        for f, title in rows
    ]


@router.get("/disputes", response_model=Page[DisputeAdminOut])
async def list_disputes(
    db: DbSession, paging: Paging, status: Literal["open", "accepted", "rejected"] = "open"
) -> Page[DisputeAdminOut]:
    where = Finding.dispute_status == status
    total = await db.scalar(select(func.count()).select_from(Finding).where(where)) or 0
    items = await _disputes(db, where, offset=paging.offset, limit=paging.page_size)
    return Page(items=items, page=paging.page, page_size=paging.page_size, total=total)


@router.patch("/disputes/{finding_id}", response_model=DisputeAdminOut, responses=NOT_FOUND_ERRORS)
async def answer_dispute(finding_id: uuid.UUID, body: DisputePatch, db: DbSession, viewer: Admin) -> DisputeAdminOut:
    """Agree with the learner or not. Feedback they were right about no longer counts towards
    their dashboard."""
    finding = await db.get(Finding, finding_id, with_for_update=True)
    if finding is None or finding.dispute_status == "none":
        raise not_found("dispute", "dispute_not_found")
    if finding.dispute_status != body.status:
        audit.record(
            db,
            "admin.dispute_answered",
            actor_id=require_user_id(viewer),
            target_type="finding",
            target_id=finding.id,
            details={"from": finding.dispute_status, "to": body.status},
        )
        finding.dispute_status = body.status
        await db.commit()
    return (await _disputes(db, Finding.id == finding_id))[0]


# --- jobs -----------------------------------------------------------------------------------

JobStatus = Literal["queued", "running", "done", "failed", "cancelled"]


class JobOut(BaseModel):
    id: uuid.UUID
    kind: str
    status: JobStatus
    attempts: int
    max_attempts: int
    run_after: datetime
    error_code: str | None
    error_detail: str | None
    created_at: datetime
    updated_at: datetime
    can_retry: bool
    can_cancel: bool


class JobCounts(BaseModel):
    queued: int = 0
    running: int = 0
    done: int = 0
    failed: int = 0
    cancelled: int = 0


class JobsOut(Page[JobOut]):
    counts: JobCounts


def _job_out(job: Job) -> JobOut:
    kind = HANDLERS.get(job.kind)
    return JobOut(
        id=job.id,
        kind=job.kind,
        status=cast(JobStatus, job.status),
        attempts=job.attempts,
        max_attempts=job.max_attempts,
        run_after=job.run_after,
        error_code=job.error_code,
        error_detail=job.error_detail,
        created_at=job.created_at,
        updated_at=job.updated_at,
        can_retry=job.status in ("failed", "cancelled"),
        can_cancel=job.status == "queued" and (kind is None or kind.can_cancel),
    )


@router.get("/jobs", response_model=JobsOut)
async def list_jobs(
    db: DbSession,
    paging: Paging,
    status: JobStatus | None = None,
    kind: Annotated[str | None, Query(pattern=r"^[a-z]+\.[a-z]+$", max_length=60)] = None,
) -> JobsOut:
    """Background jobs, the latest change first. Finished ones are kept for a week."""
    where = [*([Job.status == status] if status else []), *([Job.kind == kind] if kind else [])]
    counts = {row[0]: row[1] for row in await db.execute(select(Job.status, func.count()).group_by(Job.status))}
    total = await db.scalar(select(func.count()).select_from(Job).where(*where)) or 0
    jobs = await db.scalars(
        select(Job).where(*where).order_by(Job.updated_at.desc(), Job.id).offset(paging.offset).limit(paging.page_size)
    )
    return JobsOut(
        items=[_job_out(j) for j in jobs],
        page=paging.page,
        page_size=paging.page_size,
        total=total,
        counts=JobCounts(**counts),
    )


async def _locked_job(db: AsyncSession, job_id: uuid.UUID) -> Job:
    job = await db.get(Job, job_id, with_for_update=True)
    if job is None:
        raise not_found("job", "job_not_found")
    return job


CONFLICT: dict[int | str, dict[str, Any]] = {409: {"description": "The job is not in a state that allows this"}}


@router.post("/jobs/{job_id}/retry", response_model=JobOut, responses={**NOT_FOUND_ERRORS, **CONFLICT})
async def retry_job(job_id: uuid.UUID, db: DbSession, viewer: Admin) -> JobOut:
    """Queue a job again that failed or was cancelled, with all its tries."""
    job = await _locked_job(db, job_id)
    if job.status not in ("failed", "cancelled"):
        raise AppError(409, "job_not_stopped", "Only a job that failed or was cancelled can be tried again.")
    kind = HANDLERS.get(job.kind)
    if kind is not None and kind.reopen is not None:
        await kind.reopen(db, job.payload)
    audit.record(
        db,
        "admin.job_retried",
        actor_id=require_user_id(viewer),
        target_type="job",
        target_id=job.id,
        details={"kind": job.kind, "error_code": job.error_code},
    )
    job.status = "queued"
    job.attempts = 0
    job.run_after = now()
    await db.commit()
    await db.refresh(job)
    return _job_out(job)


@router.post("/jobs/{job_id}/cancel", response_model=JobOut, responses={**NOT_FOUND_ERRORS, **CONFLICT})
async def cancel_job(job_id: uuid.UUID, request: Request, db: DbSession, viewer: Admin) -> JobOut:
    """Stop a job that has not started. Deleting files cannot be cancelled: a learner deleted
    them, or their account."""
    job = await _locked_job(db, job_id)
    kind = HANDLERS.get(job.kind)
    if kind is not None and not kind.can_cancel:
        raise AppError(409, "job_must_run", "This job deletes files that a learner deleted, so it has to run.")
    if job.status != "queued":
        raise AppError(409, "job_not_waiting", "Only a job that is still waiting can be cancelled.")
    audit.record(
        db,
        "admin.job_cancelled",
        actor_id=require_user_id(viewer),
        target_type="job",
        target_id=job.id,
        details={"kind": job.kind},
    )
    job.status = "cancelled"
    await db.commit()
    if kind is not None and kind.gave_up is not None:
        # So that a recording does not wait for ever to be prepared.
        context = JobContext(request.app.state.database, request.app.state.storage, request.app.state.settings)
        await kind.gave_up(context, job.payload, "cancelled")
    await db.refresh(job)
    return _job_out(job)


# --- switches -------------------------------------------------------------------------------

FlagKey = Literal["AUDIO_PUBLIC", "AUDIO_TESTERS", "TRANSCRIPTION", "SIGNUP_MODE", "MAINTENANCE"]


class FlagOut(BaseModel):
    key: FlagKey
    # What applies now.
    enabled: bool
    value: str | None
    # True when it was set here, so that the server's own setting no longer applies.
    changed_here: bool
    updated_at: datetime | None


class FlagPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: FlagKey
    enabled: bool | None = None
    value: Annotated[str | None, Field(max_length=5_000)] = None

    @model_validator(mode="after")
    def _fits_the_switch(self) -> Self:
        if self.key == SIGNUP_MODE:
            if self.value not in {mode.value for mode in SignupMode}:
                raise ValueError("SIGNUP_MODE takes a value: open, invite or closed")
        elif self.key == AUDIO_TESTERS:
            if self.value is None:
                raise ValueError("AUDIO_TESTERS takes a value: e-mail addresses")
        elif self.enabled is None or self.value is not None:
            raise ValueError(f"{self.key} is on or off: send enabled")
        return self


async def _flags_out(db: AsyncSession, settings: Settings) -> list[FlagOut]:
    flags = await load_flags(db, settings)
    rows = {row.key: row for row in await db.scalars(select(FeatureFlag).where(FeatureFlag.key.in_(KEYS)))}
    now_on: dict[str, tuple[bool, str | None]] = {
        MAINTENANCE: (flags.maintenance, None),
        SIGNUP_MODE: (flags.signup_mode is not SignupMode.CLOSED, flags.signup_mode.value),
        AUDIO_PUBLIC: (flags.audio_public, None),
        AUDIO_TESTERS: (bool(flags.audio_testers), ", ".join(sorted(flags.audio_testers))),
        TRANSCRIPTION: (flags.transcription_enabled, None),
    }
    return [
        FlagOut(
            key=cast(FlagKey, key),
            enabled=enabled,
            value=value,
            changed_here=key in rows,
            updated_at=rows[key].updated_at if key in rows else None,
        )
        for key, (enabled, value) in now_on.items()
    ]


@router.get("/flags", response_model=list[FlagOut])
async def list_flags(db: DbSession, settings: AppSettings) -> list[FlagOut]:
    return await _flags_out(db, settings)


@router.patch("/flags", response_model=list[FlagOut])
async def change_flag(
    body: FlagPatch, request: Request, db: DbSession, settings: AppSettings, viewer: Admin
) -> list[FlagOut]:
    """Change one switch. It applies at once, and wins over the server's own setting."""
    admin_id = require_user_id(viewer)
    before = {flag.key: flag for flag in await _flags_out(db, settings)}[body.key]
    value: str | None = None
    enabled = bool(body.enabled)
    details: dict[str, Any]
    if body.key == AUDIO_TESTERS:
        testers = parse_emails(body.value)
        value, enabled = " ".join(sorted(testers)), bool(testers)
        # The log never holds an e-mail address.
        details = {"key": body.key, "addresses": len(testers)}
    elif body.key == SIGNUP_MODE:
        value, enabled = body.value, True
        details = {"key": body.key, "from": before.value, "to": value}
    else:
        details = {"key": body.key, "from": before.enabled, "to": enabled}
    changed = {"enabled": enabled, "value": value, "updated_by": admin_id, "updated_at": now()}
    await db.execute(
        insert(FeatureFlag).values(key=body.key, **changed).on_conflict_do_update(index_elements=["key"], set_=changed)
    )
    audit.record(
        db, "admin.flag_changed", actor_id=admin_id, target_type="feature_flag", target_id=body.key, details=details
    )
    await db.commit()
    maintenance.forget(request)
    return await _flags_out(db, settings)


# --- the audit log --------------------------------------------------------------------------


class AuditOut(BaseModel):
    id: uuid.UUID
    action: str
    # Who did it, when they still have an account.
    actor_email: str | None
    target_type: str | None
    target_id: str | None
    details: dict[str, Any]
    created_at: datetime


@router.get("/audit", response_model=Page[AuditOut])
async def list_audit(
    db: DbSession,
    paging: Paging,
    action: Annotated[
        str | None, Query(pattern=r"^[a-z_.]+$", max_length=60, description="An action, or how it begins: admin.")
    ] = None,
    target_id: Annotated[str | None, Query(max_length=200)] = None,
) -> Page[AuditOut]:
    """Sign-ins, account changes and everything administrators changed, newest first."""
    where = []
    if action:
        where.append(AuditEntry.action.startswith(action, autoescape=True))
    if target_id:
        where.append(AuditEntry.target_id == target_id)
    total = await db.scalar(select(func.count()).select_from(AuditEntry).where(*where)) or 0
    rows = await db.execute(
        select(AuditEntry, User.email)
        .outerjoin(User, User.id == AuditEntry.actor_id)
        .where(*where)
        .order_by(AuditEntry.created_at.desc(), AuditEntry.id.desc())
        .offset(paging.offset)
        .limit(paging.page_size)
    )
    return Page(
        items=[
            AuditOut(
                id=entry.id,
                action=entry.action,
                actor_email=email,
                target_type=entry.target_type,
                target_id=entry.target_id,
                details=entry.details,
                created_at=entry.created_at,
            )
            for entry, email in rows
        ],
        page=paging.page,
        page_size=paging.page_size,
        total=total,
    )
