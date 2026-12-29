"""The interview simulator: what the browser needs to run one interview.

An interview is a practice session with mode "simulator", so it is created, recorded, finished
and deleted through /sessions. The browser runs the rules itself, so the interviewer answers at
once and keeps going without a connection; the API replays them when the session finishes
(thinktrace_api/simulator/script.py). For a follow-up question about the learner's own words it
asks here (`listen`), and goes on without one when no answer comes in time.
"""

from __future__ import annotations

import asyncio
import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.auth import rate_limit as limits
from thinktrace_api.db import DbSession
from thinktrace_api.deps import AppSettings
from thinktrace_api.errors import AppError
from thinktrace_api.feedback.evidence import NOTE, Statement
from thinktrace_api.feedback.matching import sentences
from thinktrace_api.feedback.service import note_statements, problem_facts, spoken_statements
from thinktrace_api.models import PracticeSession, Problem, Rubric, SessionEvent
from thinktrace_api.routers.common import SLUG_PATTERN, not_found
from thinktrace_api.simulator import script
from thinktrace_api.simulator.listen import Hearing, Why, listen
from thinktrace_api.viewer import SignedIn, require_user_id

router = APIRouter(prefix="/sessions", tags=["sessions"])


class RuleOut(BaseModel):
    stage: str
    event: str
    say: list[str]
    next: str | None


class ProbesOut(BaseModel):
    """After which signals a follow-up about the learner's words may take the place of a line."""

    signals: list[str]
    # After these the stage waits for the answer.
    holds: list[str]
    # The learner asks, or tests fail: these are not counted.
    uncounted: list[str]
    max_per_stage: int


class PolicyOut(BaseModel):
    start_stage: str
    stages: list[str]
    # Every signal the rules know.
    signals: list[str]
    max_hint_level: int
    # The line for each hint level, from 1; "{problem}" stands for the problem's id.
    hint_ladder: list[str]
    rules: list[RuleOut]
    # None in sessions from a content release without them.
    probes: ProbesOut | None


class FollowUpOut(BaseModel):
    id: str
    stage: str


class InterviewProblemOut(BaseModel):
    id: str
    follow_ups: list[FollowUpOut]


class LineOut(BaseModel):
    id: str
    text: str
    # There is a recording: play it from /audio/{id} when the learner may hear audio.
    has_audio: bool


class KeyIdeaOut(BaseModel):
    name: str
    idea: str
    time: str | None
    space: str | None


class InterviewScript(BaseModel):
    policy: PolicyOut
    problem: InterviewProblemOut
    lines: list[LineOut]
    # Shown with the last hint on the ladder.
    key_idea: KeyIdeaOut | None


# As in packages/contracts/session-events.schema.json.
MAX_QUOTE = 300
Slug = Annotated[str, Field(pattern=SLUG_PATTERN, max_length=120)]


class ListenIn(BaseModel):
    """What the learner just did, and what there is to go on. Nothing of it is stored here."""

    model_config = ConfigDict(extra="forbid")

    stage: Slug
    signal: Slug
    # The notes as they are now: the newest words may not have been saved yet.
    notes: str = Field(default="", max_length=20_000)
    code: str | None = Field(default=None, max_length=64 * 1024)
    # The lines that the interviewer has said.
    said: list[Slug] = Field(default_factory=list, max_length=500)


class FollowUpAsked(BaseModel):
    id: str
    why: Why
    # The sentence it is about, word for word, or its beginning.
    about: str | None
    # Whether that sentence is from the notes. One from a recording must not be stored elsewhere.
    about_is_note: bool


class ListenOut(BaseModel):
    follow_up: FollowUpAsked | None
    # The problem's own questions that need no asking.
    covered: list[str]


async def _own_interview(db: AsyncSession, session_id: uuid.UUID, user_id: uuid.UUID) -> PracticeSession:
    session = await db.scalar(
        select(PracticeSession).where(PracticeSession.id == session_id, PracticeSession.user_id == user_id)
    )
    if session is None:
        raise not_found("session", "session_not_found")
    if session.mode != script.SIMULATOR:
        raise AppError(409, "not_an_interview", "This session is not a mock interview.")
    return session


RESPONSES: dict[int | str, dict[str, Any]] = {
    404: {"description": "No session of yours with that id"},
    409: {"description": "The session is not an interview"},
}


@router.get(
    "/{session_id}/interview",
    response_model=InterviewScript,
    responses=RESPONSES,
)
async def get_interview(session_id: uuid.UUID, db: DbSession, viewer: SignedIn, response: Response) -> InterviewScript:
    """The interviewer's rules and lines for one of your simulator sessions, from the content
    release the session started with."""
    session = await _own_interview(db, session_id, require_user_id(viewer))
    policy = await script.load_policy(db, session.release_id)
    problem = await db.get_one(Problem, (session.release_id, session.problem_id))
    interview = script.interview_problem(problem, policy)
    lines = await script.load_lines(db, session.release_id, script.line_ids(policy, interview))
    lines += [script.Line(name, text, False) for name, text in script.probe_texts(problem, policy).items()]
    probes = policy.get("probes")
    idea = await script.key_idea(db, problem)
    response.headers["Cache-Control"] = "private, no-store"
    ladder = policy["hint_ladder"]
    return InterviewScript(
        policy=PolicyOut(
            start_stage=policy["start_stage"],
            stages=policy["stages"],
            signals=list(policy["events"]),
            max_hint_level=policy["max_hint_level"],
            hint_ladder=[ladder[str(level)]["clip"] for level in range(1, policy["max_hint_level"] + 1)],
            rules=[RuleOut(stage=r["stage"], event=r["event"], say=r["say"], next=r["next"]) for r in policy["rules"]],
            probes=None
            if probes is None
            else ProbesOut(
                signals=probes["signals"],
                holds=probes["holds"],
                uncounted=probes["uncounted"],
                max_per_stage=probes["max_per_stage"][script.depth_of(session)],
            ),
        ),
        problem=InterviewProblemOut(
            id=problem.id, follow_ups=[FollowUpOut(id=f.id, stage=f.stage) for f in interview.follow_ups]
        ),
        lines=[LineOut(id=line.id, text=line.text, has_audio=line.has_audio) for line in lines],
        key_idea=None if idea is None else KeyIdeaOut(name=idea.name, idea=idea.idea, time=idea.time, space=idea.space),
    )


async def _words(db: AsyncSession, session_id: uuid.UUID, notes: str) -> list[Statement]:
    """What the learner said and wrote, oldest first. A sentence that is not saved yet is the newest."""
    events = await db.scalars(
        select(SessionEvent)
        .where(SessionEvent.session_id == session_id, SessionEvent.type == "candidate.note")
        .order_by(SessionEvent.seq)
    )
    saved = {s.text: s.t_ms for s in note_statements(events.all())}
    spoken = await spoken_statements(db, session_id)
    newest = max([*saved.values(), *(s.t_ms for s in spoken)], default=0) + 1
    written = [Statement(text, saved.get(text, newest), NOTE, "") for text in dict.fromkeys(sentences(notes))]
    return sorted([*spoken, *written], key=lambda s: s.t_ms)


@router.post("/{session_id}/interview/listen", response_model=ListenOut, responses=RESPONSES)
async def listen_to_learner(
    session_id: uuid.UUID, body: ListenIn, db: DbSession, viewer: SignedIn, settings: AppSettings, response: Response
) -> ListenOut:
    """The question about the learner's own words that is most worth asking now, if there is one."""
    user_id = require_user_id(viewer)
    session = await _own_interview(db, session_id, user_id)
    release_id, problem_id = session.release_id, session.problem_id
    await limits.count_and_check(db, settings, (limits.LISTEN_PER_USER, str(user_id)))
    policy = await script.load_policy(db, release_id)
    response.headers["Cache-Control"] = "private, no-store"
    hearing = Hearing()
    if body.signal in (policy.get("probes") or {}).get("signals", ()):
        problem = await db.get_one(Problem, (release_id, problem_id))
        facts = problem_facts(problem, await db.get(Rubric, (release_id, problem_id)))
        hearing = await asyncio.to_thread(
            listen,
            facts,
            await _words(db, session_id, body.notes),
            stage=body.stage,
            signal=body.signal,
            code=body.code,
            said=body.said,
            follow_ups=problem.follow_ups,
        )
    ask = hearing.ask
    return ListenOut(
        follow_up=None
        if ask is None
        else FollowUpAsked(
            id=ask.id,
            why=ask.why,
            about=ask.about.text[:MAX_QUOTE].strip() if ask.about else None,
            about_is_note=ask.about is not None and ask.about.source == NOTE,
        ),
        covered=list(hearing.covered),
    )
