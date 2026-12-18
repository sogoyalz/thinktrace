"""A practice session from setup to finish (docs/WEBSITE_BUILD_PLAN.md, 5.3).

POST /sessions creates a session as "active". Finishing checks that every event up to the
browser's last one has arrived, fills in the session's summary columns, and moves it to
"review_ready": there is no recording to process until Step 14, which will send sessions with
audio to "recorded" instead.
"""

from __future__ import annotations

import uuid
import zoneinfo
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import func, literal_column, select
from sqlalchemy.dialects.postgresql import distinct_on, insert
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.auth.sessions import now
from thinktrace_api.errors import AppError
from thinktrace_api.models import (
    CodeSnapshot,
    ContentItem,
    DailyActivity,
    Module,
    PracticeSession,
    Run,
    SessionEvent,
    UserSettings,
)
from thinktrace_api.sessions.events import gaps

ACTIVE = "active"
# After finishing: Step 9 uses review_ready; later steps move sessions through the others.
FINISHED = ("recorded", "transcribing", "review_ready", "evaluating", "complete")
DEBUG_MODULE_KIND = "debugging"
NOTES_ID = "notes"


@dataclass(frozen=True)
class SavedCode:
    revision: int
    source: str
    sha256: str


@dataclass(frozen=True)
class ResumeState:
    """What the browser needs to carry on after a reload, when it has nothing saved itself."""

    last_seq: int
    last_t_ms: int
    code: SavedCode | None
    notes: dict[str, str]
    hints_revealed: list[str]


async def resume_state(db: AsyncSession, session_id: uuid.UUID) -> ResumeState:
    last_seq, last_t_ms = (
        await db.execute(
            select(func.coalesce(func.max(SessionEvent.seq), 0), func.coalesce(func.max(SessionEvent.t_ms), 0)).where(
                SessionEvent.session_id == session_id
            )
        )
    ).one()
    snapshot = await db.scalar(
        select(CodeSnapshot)
        .where(CodeSnapshot.session_id == session_id)
        .order_by(CodeSnapshot.revision.desc())
        .limit(1)
    )
    note_id = SessionEvent.payload["note_id"].astext
    notes = (
        await db.execute(
            select(note_id, SessionEvent.payload["text"].astext)
            .where(SessionEvent.session_id == session_id, SessionEvent.type == "candidate.note")
            .order_by(note_id, SessionEvent.seq.desc())
            .ext(distinct_on(note_id))
        )
    ).all()
    hints = (
        await db.scalars(
            select(SessionEvent.payload["hint_id"].astext)
            .where(SessionEvent.session_id == session_id, SessionEvent.type == "hint.revealed")
            .order_by(SessionEvent.seq)
        )
    ).all()
    return ResumeState(
        last_seq=int(last_seq),
        last_t_ms=int(last_t_ms),
        code=SavedCode(snapshot.revision, snapshot.source, snapshot.sha256) if snapshot else None,
        notes={str(n): str(text) for n, text in notes},
        hints_revealed=list(dict.fromkeys(str(h) for h in hints)),
    )


def _debug_challenges_query(release_id: uuid.UUID, problem_id: str | None = None) -> Any:
    query = (
        select(ContentItem.id, ContentItem.title, ContentItem.problem_id)
        .join(Module, (Module.release_id == ContentItem.release_id) & (Module.id == ContentItem.module_id))
        .where(ContentItem.release_id == release_id, Module.kind == DEBUG_MODULE_KIND, ContentItem.kind == "challenge")
        .order_by(ContentItem.position, ContentItem.id)
    )
    return query if problem_id is None else query.where(ContentItem.problem_id == problem_id)


async def debug_challenges(db: AsyncSession, release_id: uuid.UUID, problem_id: str) -> list[tuple[str, str]]:
    """(id, title) of the debugging challenges built on a problem."""
    rows = (await db.execute(_debug_challenges_query(release_id, problem_id))).all()
    return [(row.id, row.title) for row in rows]


async def problems_with_debugging(db: AsyncSession, release_id: uuid.UUID) -> set[str]:
    rows = (await db.execute(_debug_challenges_query(release_id))).all()
    return {row.problem_id for row in rows if row.problem_id}


async def starting_code(db: AsyncSession, session: PracticeSession, starter_code: str) -> str:
    """The code the editor starts with: the problem's starter code, or for a debug session
    the challenge's buggy code."""
    challenge_id = session.settings.get("challenge_id")
    if session.mode != "debug" or not isinstance(challenge_id, str):
        return starter_code
    body = await db.scalar(
        select(ContentItem.body)
        .join(Module, (Module.release_id == ContentItem.release_id) & (Module.id == ContentItem.module_id))
        .where(
            ContentItem.release_id == session.release_id,
            Module.kind == DEBUG_MODULE_KIND,
            ContentItem.id == challenge_id,
        )
    )
    buggy = body.get("buggy_code") if isinstance(body, dict) else None
    return buggy if isinstance(buggy, str) else starter_code


async def _summary(db: AsyncSession, session_id: uuid.UUID) -> dict[str, Any]:
    runs = (await db.scalars(select(Run).where(Run.session_id == session_id).order_by(Run.t_ms))).all()
    submits = [run for run in runs if run.kind == "submit"]
    last_submit = submits[-1] if submits else None
    hints = int(
        await db.scalar(
            select(func.count(func.distinct(SessionEvent.payload["hint_id"].astext))).where(
                SessionEvent.session_id == session_id, SessionEvent.type == "hint.revealed"
            )
        )
        or 0
    )
    return {
        "runs": sum(1 for run in runs if run.kind == "run"),
        "submits": len(submits),
        "solved": any(run.status == "pass" for run in submits),
        "last_submit": None
        if last_submit is None
        else {
            "status": last_submit.status,
            "passed": last_submit.passed,
            "total": last_submit.total,
            "revision": last_submit.revision,
        },
        "hints_revealed": hints,
    }


def _local_day(moment: datetime, zone: str | None) -> Any:
    try:
        return moment.astimezone(zoneinfo.ZoneInfo(zone or "UTC")).date()
    except (zoneinfo.ZoneInfoNotFoundError, ValueError):
        return moment.date()


async def finish(db: AsyncSession, session: PracticeSession, last_seq: int) -> None:
    """End an active session whose events have all arrived. Finishing again does nothing."""
    if session.status in FINISHED:
        return
    if session.status != ACTIVE:
        raise AppError(409, "session_not_active", "This session cannot be finished.")
    stored_last, missing = await gaps(db, session.id)
    if stored_last < last_seq:
        missing = [*missing, (stored_last + 1, last_seq)]
    if missing or stored_last != last_seq:
        raise AppError(
            409,
            "events_missing",
            "Some of this session's events have not arrived yet. Send them, then finish again.",
            details={"last_seq": stored_last, "gaps": [list(gap) for gap in missing]},
        )
    duration = int(
        await db.scalar(
            select(func.coalesce(func.max(SessionEvent.t_ms), 0)).where(SessionEvent.session_id == session.id)
        )
        or 0
    )
    final = await db.scalar(
        select(CodeSnapshot)
        .where(CodeSnapshot.session_id == session.id)
        .order_by(CodeSnapshot.revision.desc())
        .limit(1)
    )
    submitted = await db.scalar(
        select(func.count()).where(SessionEvent.session_id == session.id, SessionEvent.type == "session.submitted")
    )
    ended = now()
    session.status = "review_ready"
    session.ended_at = ended
    session.duration_ms = duration
    session.final_revision = final.revision if final else None
    session.final_sha256 = final.sha256 if final else None
    session.submitted = bool(submitted)
    session.result_summary = await _summary(db, session.id)

    zone = await db.scalar(select(UserSettings.timezone).where(UserSettings.user_id == session.user_id))
    minutes = round(duration / 60_000)
    statement = insert(DailyActivity).values(
        user_id=session.user_id, day=_local_day(ended, zone), minutes=minutes, attempts=0, sessions=1
    )
    await db.execute(
        statement.on_conflict_do_update(
            index_elements=[DailyActivity.user_id, DailyActivity.day],
            set_={
                "minutes": DailyActivity.minutes + statement.excluded.minutes,
                "sessions": DailyActivity.sessions + literal_column("1"),
            },
        )
    )
