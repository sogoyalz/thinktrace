"""A practice session from setup to finish (docs/WEBSITE_BUILD_PLAN.md, 5.3).

POST /sessions creates a session as "active". Finishing checks that every event up to the
browser's last one has arrived, fills in the session's summary columns, and moves it to
"review_ready", or to "recorded" when the learner recorded themself. It also queues the
feedback (feedback/service.py), which does not change the status.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.activity import add_activity, local_day, user_zone
from thinktrace_api.auth.sessions import now
from thinktrace_api.errors import AppError
from thinktrace_api.feedback.service import ask_for_evaluation
from thinktrace_api.models import (
    CodeSnapshot,
    ContentItem,
    Module,
    PracticeSession,
    Recording,
    Run,
    SessionEvent,
)
from thinktrace_api.sessions.events import gaps
from thinktrace_api.simulator import script

ACTIVE = "active"
# After finishing; later steps move sessions through the others.
FINISHED = ("recorded", "transcribing", "review_ready", "evaluating", "complete")
DEBUG_MODULE_KIND = "debugging"
NOTES_ID = "notes"
# With nothing recorded for longer than this, the learner is taken to have gone away. Reading and
# thinking for this long still counts. While they record, a part is stored every few seconds.
AWAY_AFTER_MS = 5 * 60_000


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
    last_segment_no: int
    # recording_id and segment_no of a recording with no mic.segment.ended event.
    open_segment: dict[str, Any] | None


async def _mic_state(db: AsyncSession, session_id: uuid.UUID) -> tuple[int, dict[str, Any] | None]:
    """The last recording's number, and that recording if nothing says that it ended."""
    last = await db.scalar(
        select(SessionEvent)
        .where(
            SessionEvent.session_id == session_id, SessionEvent.type.in_(("mic.segment.started", "mic.segment.ended"))
        )
        .order_by(SessionEvent.seq.desc())
        .limit(1)
    )
    if last is None:
        return 0, None
    segment = {"recording_id": last.payload["recording_id"], "segment_no": last.payload["segment_no"]}
    return int(segment["segment_no"]), segment if last.type == "mic.segment.started" else None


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
    last_segment_no, open_segment = await _mic_state(db, session_id)
    return ResumeState(
        last_seq=int(last_seq),
        last_t_ms=int(last_t_ms),
        code=SavedCode(snapshot.revision, snapshot.source, snapshot.sha256) if snapshot else None,
        notes={str(n): str(text) for n, text in notes},
        hints_revealed=list(dict.fromkeys(str(h) for h in hints)),
        last_segment_no=last_segment_no,
        open_segment=open_segment,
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


async def _practised_ms(db: AsyncSession, session_id: uuid.UUID) -> int:
    """How long the learner was at work. The session's own clock runs for as long as the room is
    open, also overnight in a forgotten tab, so of each stretch without an event only the first
    AWAY_AFTER_MS count."""
    since = SessionEvent.t_ms - func.lag(SessionEvent.t_ms, 1, 0).over(order_by=(SessionEvent.t_ms, SessionEvent.seq))
    stretches = select(since.label("ms")).where(SessionEvent.session_id == session_id).subquery()
    return int(await db.scalar(select(func.coalesce(func.sum(func.least(stretches.c.ms, AWAY_AFTER_MS)), 0))) or 0)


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
    recorded = await db.scalar(
        select(func.count())
        .select_from(Recording)
        .where(Recording.session_id == session.id, Recording.status != "failed")
    )
    session.status = "recorded" if recorded else "review_ready"
    session.ended_at = ended
    session.duration_ms = duration
    session.final_revision = final.revision if final else None
    session.final_sha256 = final.sha256 if final else None
    session.submitted = bool(submitted)
    summary = await _summary(db, session.id)
    if session.mode == script.SIMULATOR:
        summary["interview"] = await script.interview_summary(db, session)
    session.result_summary = summary
    await ask_for_evaluation(db, session)

    day = local_day(ended, await user_zone(db, session.user_id))
    minutes = round(await _practised_ms(db, session.id) / 60_000)
    await add_activity(db, session.user_id, day, minutes=minutes, sessions=1)
