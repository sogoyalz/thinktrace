"""Practice sessions (docs/WEBSITE_BUILD_PLAN.md, section 6): create, list, read, record events,
finish and delete.

Every route is for the signed-in owner only; another user's session answers 404, as if it did
not exist. Learner code runs in the browser, never here: the browser reports each run as a
`run.completed` event, and this API stores it.

Runs are stored from `run.completed` events, not through a separate POST /sessions/{id}/runs,
so a run reaches the server the same durable way as every other event.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated, Any, Literal, cast

from fastapi import APIRouter, Query, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.auth import rate_limit as limits
from thinktrace_api.auth.sessions import now
from thinktrace_api.config import Settings
from thinktrace_api.content_release import ActiveRelease
from thinktrace_api.db import DbSession
from thinktrace_api.deps import AppSettings
from thinktrace_api.errors import AppError
from thinktrace_api.jobs.queue import delete_files_for_good
from thinktrace_api.models import PracticeSession, Problem, Recording, SessionEvent, User
from thinktrace_api.pagination import Page, Paging
from thinktrace_api.recordings import recording_prefix
from thinktrace_api.routers.common import SLUG_PATTERN, not_found
from thinktrace_api.sessions import lifecycle
from thinktrace_api.sessions.events import MAX_BATCH_EVENTS, Limits, account_bytes, check_events, store_batch
from thinktrace_api.simulator import script
from thinktrace_api.viewer import SignedIn, require_user_id

router = APIRouter(prefix="/sessions", tags=["sessions"])

# "simulator" is a mock interview (routers/simulator.py).
Mode = Literal["practice", "explain_only", "debug", "simulator"]
# How the learner explains: in the notes, out loud with the microphone, or both. The notes can be
# written in every case; "mic" says that the learner means to speak instead.
AnswerMode = Literal["text", "mic", "both"]
StatusFilter = Literal["active", "finished"]
# Every status a stored session can have (models/practice.py).
SessionStatus = Literal[
    "draft", "active", "finalizing", "recorded", "transcribing", "review_ready", "evaluating", "complete", "abandoned"
]
SlugText = Annotated[str, Field(pattern=SLUG_PATTERN, max_length=120)]

NOT_FOUND: dict[int | str, dict[str, Any]] = {404: {"description": "No session of yours with that id"}}


class SessionSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answer_mode: AnswerMode = "text"
    # None: no timer. Otherwise the learner sees the time left; nothing stops when it runs out.
    timer_minutes: int | None = Field(default=None, ge=5, le=120)
    # Hints with a level above this stay hidden. 0 means no hints.
    max_hint_level: int = Field(default=3, ge=0, le=10)
    # Mock interviews only: how many questions about the learner's own words a stage may have.
    # None: as many as usual.
    follow_ups: script.Depth | None = None
    # Debug sessions only: the challenge whose buggy code the editor starts with.
    challenge_id: SlugText | None = None


def _settings_of(session: PracticeSession) -> SessionSettings:
    """What is stored, without anything that only a newer version knows: after going back to this
    one, its sessions must still open."""
    known = {key: value for key, value in session.settings.items() if key in SessionSettings.model_fields}
    return SessionSettings.model_validate({**known, "follow_ups": session.follow_ups})


class SessionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Made by the browser, so that a repeated request gives the session it already started.
    id: uuid.UUID | None = None
    problem_id: SlugText
    mode: Mode
    settings: SessionSettings = Field(default_factory=SessionSettings)


class LastSubmit(BaseModel):
    status: Literal["pass", "fail", "error", "timeout"]
    passed: int
    total: int
    revision: int


class InterviewSummary(BaseModel):
    # The stage the interview ended in; "done" when the interviewer closed it.
    stage: str
    steps: int
    prompts: int
    # Replaying the learner's signals through the rules gave exactly the recorded steps.
    follows_rules: bool
    first_wrong_seq: int | None


class ResultSummary(BaseModel):
    """Filled in when the session finishes."""

    runs: int
    submits: int
    # A submission passed every test.
    solved: bool
    last_submit: LastSubmit | None
    hints_revealed: int
    # Simulator sessions only.
    interview: InterviewSummary | None = None


class SessionOut(BaseModel):
    id: uuid.UUID
    problem_id: str
    problem_title: str
    problem_version: int
    mode: Mode
    status: SessionStatus
    settings: SessionSettings
    started_at: datetime | None
    ended_at: datetime | None
    duration_ms: int | None
    submitted: bool
    result_summary: ResultSummary | None
    recording_count: int
    created_at: datetime


class SessionPage(Page[SessionOut]):
    pass


class SavedCodeOut(BaseModel):
    revision: int
    source: str
    sha256: str


class InterviewStepOut(BaseModel):
    """A recorded `simulator.step` event."""

    seq: int
    t_ms: int
    signal: str
    say: list[str]
    stage: str
    hint_level: int
    basis: script.Basis | None = None
    follow_up: script.AskedFollowUp | None = None
    covered: list[str] | None = None


class OpenSegmentOut(BaseModel):
    recording_id: uuid.UUID
    segment_no: int


class MicOut(BaseModel):
    # The highest segment number used so far; 0 before the first recording.
    last_segment_no: int
    # A recording that started and was never said to have ended: the page was closed during it.
    open: OpenSegmentOut | None


class ResumeOut(BaseModel):
    last_seq: int
    last_t_ms: int
    code: SavedCodeOut | None
    notes: dict[str, str]
    hints_revealed: list[str]
    # Simulator sessions: the interview so far, in order.
    interview_steps: list[InterviewStepOut]
    mic: MicOut


class SessionDetail(SessionOut):
    release_id: uuid.UUID
    function_name: str
    check_mode: str
    starting_code: str
    resume: ResumeOut


class EventBatch(BaseModel):
    # Each event is checked against packages/contracts/session-events.schema.json.
    events: list[dict[str, Any]] = Field(min_length=1, max_length=MAX_BATCH_EVENTS)


class EventBatchResult(BaseModel):
    stored: list[int]
    duplicates: list[int]
    last_seq: int
    # Missing seq ranges below last_seq, each [first, last], at most 50.
    gaps: list[tuple[int, int]]


class StoredEvent(BaseModel):
    schema_version: int
    event_id: uuid.UUID
    seq: int
    t_ms: int
    type: str
    payload: dict[str, Any]


class EventPage(BaseModel):
    events: list[StoredEvent]
    # Pass as after_seq to read on; None when there are no more.
    next_after_seq: int | None


class FinishRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # The seq of the browser's last event; every event up to it must have arrived.
    last_seq: int = Field(ge=0)


def _out(session: PracticeSession, title: str, recordings: int) -> SessionOut:
    return SessionOut(
        id=session.id,
        problem_id=session.problem_id,
        problem_title=title,
        problem_version=session.problem_version,
        mode=cast(Mode, session.mode),
        status=cast(SessionStatus, session.status),
        settings=_settings_of(session),
        started_at=session.started_at,
        ended_at=session.ended_at,
        duration_ms=session.duration_ms,
        submitted=session.submitted,
        result_summary=None if session.result_summary is None else ResultSummary.model_validate(session.result_summary),
        recording_count=recordings,
        created_at=session.created_at,
    )


async def _owned(db: AsyncSession, session_id: uuid.UUID, user_id: uuid.UUID, *, lock: bool = False) -> PracticeSession:
    query = select(PracticeSession).where(PracticeSession.id == session_id, PracticeSession.user_id == user_id)
    session = await db.scalar(query.with_for_update() if lock else query)
    if session is None:
        raise not_found("session", "session_not_found")
    return session


def _recording_count() -> Any:
    """How many recordings a session has, as a column of a query on practice_sessions."""
    return (
        select(func.count())
        .select_from(Recording)
        .where(Recording.session_id == PracticeSession.id)
        .correlate(PracticeSession)
        .scalar_subquery()
    )


async def _count_recordings(db: AsyncSession, session_id: uuid.UUID) -> int:
    return int(
        await db.scalar(select(func.count()).select_from(Recording).where(Recording.session_id == session_id)) or 0
    )


async def _problem(db: AsyncSession, session: PracticeSession) -> Problem:
    problem = await db.get(Problem, (session.release_id, session.problem_id))
    if problem is None:  # the foreign key keeps it; this would be a broken database
        raise not_found("problem", "problem_not_found")
    return problem


async def _lock_learner(db: AsyncSession, user_id: uuid.UUID) -> None:
    """One change at a time to what a learner stores, so that requests sent together cannot each
    fit under a limit that they pass as a whole. Always taken before a session's own lock."""
    await db.execute(select(User.id).where(User.id == user_id).with_for_update(key_share=True))


async def _already_started(db: AsyncSession, body: SessionCreate, user_id: uuid.UUID) -> SessionOut | None:
    existing = None if body.id is None else await db.get(PracticeSession, body.id)
    if existing is None:
        return None
    if (existing.user_id, existing.problem_id, existing.mode) != (user_id, body.problem_id, body.mode):
        raise AppError(409, "session_id_in_use", "This session could not be started. Try again.")
    problem = await _problem(db, existing)
    return _out(existing, problem.title, await _count_recordings(db, existing.id))


async def _check_space(db: AsyncSession, settings: Settings, user_id: uuid.UUID) -> None:
    opened = await db.scalar(
        select(func.count())
        .select_from(PracticeSession)
        .where(PracticeSession.user_id == user_id, PracticeSession.status == lifecycle.ACTIVE)
    )
    if int(opened or 0) >= settings.max_open_sessions:
        raise AppError(
            409,
            "too_many_open_sessions",
            f"You have {opened} sessions open, which is as many as you can have. End or delete one first.",
        )
    if await account_bytes(db, user_id) >= Limits.of(settings).account_bytes:
        raise AppError(
            413,
            "practice_storage_full",
            "Your practice sessions use all the space you have. Delete old ones to start a new one.",
        )


@router.post(
    "",
    status_code=201,
    response_model=SessionOut,
    responses={
        200: {"model": SessionOut, "description": "A session with this id was already started"},
        404: {"description": "No such problem"},
        409: {"description": "Too many sessions are open, or another session has this id"},
        413: {"description": "No space left (code practice_storage_full)"},
        429: {"description": "Too many sessions in a day"},
    },
)
async def create_session(
    body: SessionCreate,
    db: DbSession,
    viewer: SignedIn,
    release_id: ActiveRelease,
    settings_: AppSettings,
    response: Response,
) -> SessionOut:
    """Start a session on a problem of the active content release. Asking again with the same `id`
    gives the session that was started."""
    user_id = require_user_id(viewer)
    started_before = await _already_started(db, body, user_id)
    if started_before is None:
        await limits.count_and_check(db, settings_, (limits.SESSIONS_PER_USER, str(user_id)))
        await _lock_learner(db, user_id)
        # Again, now that a request sent at the same time has finished.
        started_before = await _already_started(db, body, user_id)
    if started_before is not None:
        response.status_code = 200
        return started_before
    await _check_space(db, settings_, user_id)
    problem = await db.get(Problem, (release_id, body.problem_id))
    if problem is None:
        raise not_found("problem", "problem_not_found")
    if body.mode == "simulator":
        await script.load_policy(db, release_id)  # refuses when the release has no simulator
    settings = body.settings.model_dump(exclude={"follow_ups"})
    if body.mode == "debug":
        challenges = [cid for cid, _title in await lifecycle.debug_challenges(db, release_id, problem.id)]
        if not challenges:
            raise AppError(422, "no_debug_version", "This problem has no debugging version yet.")
        if settings["challenge_id"] is None:
            settings["challenge_id"] = challenges[0]
        elif settings["challenge_id"] not in challenges:
            raise AppError(422, "unknown_challenge", "That debugging challenge is not for this problem.")
    else:
        settings["challenge_id"] = None
    started = now()
    session = PracticeSession(
        **({} if body.id is None else {"id": body.id}),
        user_id=user_id,
        mode=body.mode,
        release_id=release_id,
        problem_id=problem.id,
        problem_version=problem.version,
        status=lifecycle.ACTIVE,
        started_at=started,
        settings=settings,
        follow_ups=body.settings.follow_ups,
    )
    db.add(session)
    await db.flush()
    await db.refresh(session)
    await db.commit()
    return _out(session, problem.title, 0)


@router.get("", response_model=SessionPage)
async def list_sessions(
    db: DbSession,
    viewer: SignedIn,
    paging: Paging,
    problem_id: Annotated[str | None, Query(pattern=SLUG_PATTERN, max_length=120)] = None,
    status: StatusFilter | None = None,
) -> SessionPage:
    """Your sessions, newest first. status=active gives sessions still open; status=finished the
    ones you ended."""
    where = [PracticeSession.user_id == require_user_id(viewer)]
    if problem_id is not None:
        where.append(PracticeSession.problem_id == problem_id)
    if status == "active":
        where.append(PracticeSession.status == lifecycle.ACTIVE)
    elif status == "finished":
        where.append(PracticeSession.status.in_(lifecycle.FINISHED))
    total = int(await db.scalar(select(func.count()).select_from(PracticeSession).where(*where)) or 0)
    rows = (
        await db.execute(
            select(PracticeSession, Problem.title, _recording_count())
            .join(
                Problem,
                (Problem.release_id == PracticeSession.release_id) & (Problem.id == PracticeSession.problem_id),
            )
            .where(*where)
            .order_by(PracticeSession.created_at.desc(), PracticeSession.id.desc())
            .offset(paging.offset)
            .limit(paging.page_size)
        )
    ).all()
    return SessionPage(
        items=[_out(session, title, recordings) for session, title, recordings in rows],
        page=paging.page,
        page_size=paging.page_size,
        total=total,
    )


@router.get("/{session_id}", response_model=SessionDetail, responses=NOT_FOUND)
async def get_session(session_id: uuid.UUID, db: DbSession, viewer: SignedIn, response: Response) -> SessionDetail:
    """The session, the code to start the editor with, and what has been saved so far, so the
    practice room can carry on after a reload."""
    session = await _owned(db, session_id, require_user_id(viewer))
    problem = await _problem(db, session)
    resume = await lifecycle.resume_state(db, session.id)
    steps = await script.recorded_steps(db, session.id) if session.mode == script.SIMULATOR else []
    response.headers["Cache-Control"] = "private, no-store"
    return SessionDetail(
        **_out(session, problem.title, await _count_recordings(db, session.id)).model_dump(),
        release_id=session.release_id,
        function_name=problem.function_name,
        check_mode=problem.check_mode,
        starting_code=await lifecycle.starting_code(db, session, problem.starter_code),
        resume=ResumeOut(
            last_seq=resume.last_seq,
            last_t_ms=resume.last_t_ms,
            code=None
            if resume.code is None
            else SavedCodeOut(revision=resume.code.revision, source=resume.code.source, sha256=resume.code.sha256),
            notes=resume.notes,
            hints_revealed=resume.hints_revealed,
            interview_steps=[
                InterviewStepOut(
                    seq=s.seq,
                    t_ms=s.t_ms,
                    signal=s.step.signal,
                    say=list(s.step.say),
                    stage=s.step.stage,
                    hint_level=s.step.hint_level,
                    basis=s.basis,
                    follow_up=s.follow_up,
                    covered=list(s.step.covered) or None,
                )
                for s in steps
            ],
            mic=MicOut(
                last_segment_no=resume.last_segment_no,
                open=None if resume.open_segment is None else OpenSegmentOut.model_validate(resume.open_segment),
            ),
        ),
    )


@router.post(
    "/{session_id}/events",
    response_model=EventBatchResult,
    responses={
        404: {"description": "No session of yours with that id"},
        409: {"description": "An event conflicts with a saved one, or the session has ended"},
        413: {"description": "An event, or the session, is too large"},
        422: {"description": "An event breaks the event contract"},
    },
)
async def add_events(
    session_id: uuid.UUID, body: EventBatch, db: DbSession, viewer: SignedIn, settings: AppSettings
) -> EventBatchResult:
    """Store a batch of up to 200 events. Sending a batch again is safe: events already stored
    come back under `duplicates`. `gaps` lists seq ranges that have not arrived."""
    events = check_events(body.events)
    user_id = require_user_id(viewer)
    await _lock_learner(db, user_id)
    session = await _owned(db, session_id, user_id, lock=True)
    started = next((e for e in events if e.type == "session.started"), None)
    if started is not None and (
        started.payload["mode"] != session.mode or started.payload["problem_id"] != session.problem_id
    ):
        raise AppError(422, "session_mismatch", "session.started names a different mode or problem than this session.")
    if session.mode != script.SIMULATOR and any(e.type == script.STEP_EVENT for e in events):
        raise AppError(422, "session_mismatch", "Only a mock interview can record simulator.step events.")
    result = await store_batch(db, session, events, Limits.of(settings))
    await db.commit()
    return EventBatchResult(
        stored=result.stored, duplicates=result.duplicates, last_seq=result.last_seq, gaps=result.gaps
    )


@router.get("/{session_id}/events", response_model=EventPage, responses=NOT_FOUND)
async def list_events(
    session_id: uuid.UUID,
    db: DbSession,
    viewer: SignedIn,
    after_seq: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=500)] = 200,
) -> EventPage:
    """The session's events in seq order, `limit` at a time."""
    await _owned(db, session_id, require_user_id(viewer))
    rows = (
        await db.scalars(
            select(SessionEvent)
            .where(SessionEvent.session_id == session_id, SessionEvent.seq > after_seq)
            .order_by(SessionEvent.seq)
            .limit(limit + 1)
        )
    ).all()
    page = rows[:limit]
    return EventPage(
        events=[
            StoredEvent(schema_version=1, event_id=e.id, seq=e.seq, t_ms=e.t_ms, type=e.type, payload=e.payload)
            for e in page
        ],
        next_after_seq=page[-1].seq if len(rows) > limit else None,
    )


@router.post(
    "/{session_id}/finish",
    response_model=SessionOut,
    responses={**NOT_FOUND, 409: {"description": "Events are missing, or the session cannot be finished"}},
)
async def finish_session(session_id: uuid.UUID, body: FinishRequest, db: DbSession, viewer: SignedIn) -> SessionOut:
    """End the session once every event up to `last_seq` has arrived. Finishing a session
    that has already ended returns it unchanged."""
    session = await _owned(db, session_id, require_user_id(viewer), lock=True)
    await lifecycle.finish(db, session, body.last_seq)
    problem = await _problem(db, session)
    await db.commit()
    return _out(session, problem.title, await _count_recordings(db, session.id))


@router.delete("/{session_id}", status_code=204, responses=NOT_FOUND)
async def delete_session(session_id: uuid.UUID, db: DbSession, viewer: SignedIn) -> Response:
    """Delete the session and everything recorded in it. This cannot be undone."""
    user_id = require_user_id(viewer)
    session = await _owned(db, session_id, user_id, lock=True)
    for recording_id in (await db.scalars(select(Recording.id).where(Recording.session_id == session.id))).all():
        delete_files_for_good(db, recording_prefix(user_id, recording_id))
    await db.execute(delete(PracticeSession).where(PracticeSession.id == session.id))
    await db.commit()
    return Response(status_code=204)
