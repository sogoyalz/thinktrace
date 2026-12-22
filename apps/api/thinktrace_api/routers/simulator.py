"""The interview simulator: what the browser needs to run one interview.

An interview is a practice session with mode "simulator", so it is created, recorded, finished
and deleted through /sessions. The browser runs the rules itself, so the interviewer answers at
once and keeps going without a connection; the API replays them when the session finishes
(thinktrace_api/simulator/script.py).
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Response
from pydantic import BaseModel
from sqlalchemy import select

from thinktrace_api.db import DbSession
from thinktrace_api.errors import AppError
from thinktrace_api.models import PracticeSession, Problem
from thinktrace_api.routers.common import not_found
from thinktrace_api.simulator import script
from thinktrace_api.viewer import SignedIn, require_user_id

router = APIRouter(prefix="/sessions", tags=["sessions"])


class RuleOut(BaseModel):
    stage: str
    event: str
    say: list[str]
    next: str | None


class PolicyOut(BaseModel):
    start_stage: str
    stages: list[str]
    # Every signal the rules know.
    signals: list[str]
    max_hint_level: int
    # The line for each hint level, from 1; "{problem}" stands for the problem's id.
    hint_ladder: list[str]
    rules: list[RuleOut]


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


@router.get(
    "/{session_id}/interview",
    response_model=InterviewScript,
    responses={
        404: {"description": "No session of yours with that id"},
        409: {"description": "The session is not an interview"},
    },
)
async def get_interview(session_id: uuid.UUID, db: DbSession, viewer: SignedIn, response: Response) -> InterviewScript:
    """The interviewer's rules and lines for one of your simulator sessions, from the content
    release the session started with."""
    session = await db.scalar(
        select(PracticeSession).where(
            PracticeSession.id == session_id, PracticeSession.user_id == require_user_id(viewer)
        )
    )
    if session is None:
        raise not_found("session", "session_not_found")
    if session.mode != script.SIMULATOR:
        raise AppError(409, "not_an_interview", "This session is not a mock interview.")
    policy = await script.load_policy(db, session.release_id)
    problem = await db.get_one(Problem, (session.release_id, session.problem_id))
    interview = script.interview_problem(problem, policy)
    lines = await script.load_lines(db, session.release_id, script.line_ids(policy, interview))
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
        ),
        problem=InterviewProblemOut(
            id=problem.id, follow_ups=[FollowUpOut(id=f.id, stage=f.stage) for f in interview.follow_ups]
        ),
        lines=[LineOut(id=line.id, text=line.text, has_audio=line.has_audio) for line in lines],
        key_idea=None if idea is None else KeyIdeaOut(name=idea.name, idea=idea.idea, time=idea.time, space=idea.space),
    )
