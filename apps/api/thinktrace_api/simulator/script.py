"""What one interview needs from its content release: the rules, the problem's follow-ups, the
words of every line the interviewer can say, and the key idea the last hint shows."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any, Literal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.errors import AppError
from thinktrace_api.models import (
    AudioClip,
    ContentItem,
    Module,
    PracticeSession,
    Problem,
    SessionEvent,
    SimulatorPolicy,
)
from thinktrace_api.simulator.engine import FollowUp, InterviewProblem, Step, check_steps
from thinktrace_api.simulator.listen import Why, questions

SIMULATOR = "simulator"
STEP_EVENT = "simulator.step"
STUDIO_MODULE_KIND = "studio"
STANDARD = "standard"

Basis = Literal["room", "notes", "recording", "button"]
# The keys of the policy's probes.max_per_stage.
Depth = Literal["light", "standard", "deep"]


@dataclass(frozen=True)
class Line:
    id: str
    text: str
    has_audio: bool


@dataclass(frozen=True)
class KeyIdea:
    name: str
    idea: str
    time: str | None
    space: str | None


@dataclass(frozen=True)
class AskedFollowUp:
    id: str
    why: Why
    about: str | None = None


@dataclass(frozen=True)
class RecordedStep:
    seq: int
    t_ms: int
    step: Step
    # What stood behind the learner's word for it. None in sessions from before it was kept.
    basis: Basis | None = None
    # A question about the learner's words, if this step asked one.
    follow_up: AskedFollowUp | None = None


async def load_policy(db: AsyncSession, release_id: uuid.UUID) -> dict[str, Any]:
    body = await db.scalar(select(SimulatorPolicy.body).where(SimulatorPolicy.release_id == release_id))
    if body is None:
        raise AppError(422, "no_simulator", "The interview simulator is not available yet.")
    return dict(body)


def interview_problem(problem: Problem, policy: dict[str, Any], depth: str = STANDARD) -> InterviewProblem:
    """The problem as the rules see it, without the follow-ups that the policy leaves out."""
    left_out = policy.get("leave_out", ())
    asked = (FollowUp(f["id"], f["stage"]) for f in problem.follow_ups if f["id"] not in left_out)
    return InterviewProblem(problem.id, tuple(asked), frozenset(probe_texts(problem, policy)), depth)


def probe_texts(problem: Problem, policy: dict[str, Any]) -> dict[str, str]:
    """The follow-ups about the learner's words, in releases whose rules have a place for them."""
    return questions(problem.id, problem.body.get("assumptions") or []) if policy.get("probes") else {}


def depth_of(session: PracticeSession) -> str:
    """How many of them a stage may have, as the learner chose it."""
    return str(session.settings.get("follow_ups") or STANDARD)


def line_ids(policy: dict[str, Any], problem: InterviewProblem) -> list[str]:
    """Every line the interviewer could say about this problem, each once."""
    ids = [
        option
        for rule in policy["rules"]
        for selector in rule["say"]
        for option in selector.split("|")
        if ":" not in option
    ]
    ids += [rung["clip"].replace("{problem}", problem.id) for rung in policy["hint_ladder"].values()]
    ids += [follow_up.id for follow_up in problem.follow_ups]
    return list(dict.fromkeys(ids))


async def load_lines(db: AsyncSession, release_id: uuid.UUID, ids: list[str]) -> list[Line]:
    rows = await db.execute(
        select(AudioClip.asset_id, AudioClip.display_text, AudioClip.storage_key)
        .where(AudioClip.release_id == release_id, AudioClip.asset_id.in_(ids))
        .order_by(AudioClip.asset_id)
    )
    return [Line(row.asset_id, row.display_text, row.storage_key is not None) for row in rows]


async def key_idea(db: AsyncSession, problem: Problem) -> KeyIdea | None:
    """The approach the approach studio recommends for the problem, or else the last one listed
    (problems list their approaches from the simplest to the best)."""
    recommended = await db.scalar(
        select(ContentItem.body["default_approach"].astext)
        .join(Module, (Module.release_id == ContentItem.release_id) & (Module.id == ContentItem.module_id))
        .where(
            ContentItem.release_id == problem.release_id,
            ContentItem.problem_id == problem.id,
            Module.kind == STUDIO_MODULE_KIND,
        )
        .limit(1)
    )
    approaches = [a for a in problem.approaches if isinstance(a, dict) and a.get("idea")]
    if not approaches:
        return None
    best = next((a for a in approaches if a.get("id") == recommended), approaches[-1])
    return KeyIdea(best.get("name") or best["id"], best["idea"], best.get("time"), best.get("space"))


async def recorded_steps(db: AsyncSession, session_id: uuid.UUID) -> list[RecordedStep]:
    rows = await db.execute(
        select(SessionEvent.seq, SessionEvent.t_ms, SessionEvent.payload)
        .where(SessionEvent.session_id == session_id, SessionEvent.type == STEP_EVENT)
        .order_by(SessionEvent.seq)
    )
    return [_recorded(row.seq, row.t_ms, row.payload) for row in rows]


def _recorded(seq: int, t_ms: int, payload: dict[str, Any]) -> RecordedStep:
    asked = payload.get("follow_up")
    follow_up = None if asked is None else AskedFollowUp(asked["id"], asked["why"], asked.get("about"))
    step = Step(
        signal=payload["signal"],
        say=tuple(payload["say"]),
        stage=payload["stage"],
        hint_level=payload["hint_level"],
        asks=None if follow_up is None else follow_up.id,
        covered=tuple(payload.get("covered") or ()),
    )
    return RecordedStep(seq, t_ms, step, payload.get("basis"), follow_up)


async def interview_summary(db: AsyncSession, session: PracticeSession) -> dict[str, Any]:
    """How far a finished interview got, and whether replaying its signals through this
    release's rules gives exactly the steps the browser recorded."""
    policy = await load_policy(db, session.release_id)
    problem = await db.get_one(Problem, (session.release_id, session.problem_id))
    recorded = await recorded_steps(db, session.id)
    wrong = check_steps([r.step for r in recorded], policy, interview_problem(problem, policy, depth_of(session)))
    prompts = await db.scalar(
        select(func.count()).where(
            SessionEvent.session_id == session.id, SessionEvent.type == "interviewer.prompt.started"
        )
    )
    return {
        "stage": recorded[-1].step.stage if recorded else policy["start_stage"],
        "steps": len(recorded),
        "prompts": int(prompts or 0),
        "follows_rules": wrong is None,
        "first_wrong_seq": None if wrong is None else recorded[wrong].seq,
    }
