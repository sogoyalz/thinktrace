"""Feedback on a finished session (docs/WEBSITE_BUILD_PLAN.md, section 6): asking for it, reading
it, and disputing a finding.

Finishing a session queues its feedback, so POST /sessions/{id}/evaluate is for sessions that
have none yet, and for trying again. Owner only: anyone else gets 404.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated, Any, Literal, cast

from fastapi import APIRouter, Response
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.content_release import active_release_id
from thinktrace_api.db import DbSession
from thinktrace_api.errors import AppError
from thinktrace_api.feedback.service import COACHING, ReviewStatus, ask_for_evaluation, review_state
from thinktrace_api.feedback.session_rules import FindingLevel
from thinktrace_api.feedback.telling_cases import TELLING_CASES
from thinktrace_api.models import (
    Attempt,
    ContentItem,
    Evaluation,
    Finding,
    Module,
    PracticeSession,
    Problem,
    ProblemTest,
    Rubric,
)
from thinktrace_api.routers.common import not_found
from thinktrace_api.sessions import lifecycle
from thinktrace_api.viewer import SignedIn, require_user_id

router = APIRouter(tags=["review"])

NOT_FOUND: dict[int | str, dict[str, Any]] = {404: {"description": "No session of yours with that id"}}

FindingKind = Literal["observed-strength", "observed-gap", "unobserved", "revision", "snapshot"]
DisputeStatus = Literal["none", "open", "accepted", "rejected"]


class EvidenceOut(BaseModel):
    """Where in the session a finding was seen."""

    kind: Literal["note", "transcript", "code", "run"]
    t_ms: int
    # The learner's own words, for a note or a transcript.
    quote: str | None
    # The code as it was then.
    revision: int | None
    # The run's id in its run.completed event.
    run_id: str | None
    # The candidate.note event or the transcript segment.
    source_id: str | None
    # The point of the rubric, or the approach, that the words were matched with.
    concept: str | None


class DrillOut(BaseModel):
    """A drill as it is now, so that a link to it opens."""

    module_id: str
    item_id: str
    # Its place in the module, from 0: some drills are addressed by number (routers/drills.py).
    position: int
    title: str


class CoachingExampleOut(BaseModel):
    """Feedback of the same kind on a made-up session, to show what it means."""

    quote: str | None
    line: str


class FindingOut(BaseModel):
    id: uuid.UUID
    criterion_id: str
    criterion_name: str
    kind: FindingKind
    # What the rules found, never a grade. "not_observed" is never a fault.
    level: FindingLevel
    evidence: list[EvidenceOut]
    explanation: str
    suggested_drill: DrillOut | None
    example: CoachingExampleOut | None
    dispute_status: DisputeStatus
    dispute_reason: str | None


class BasisOut(BaseModel):
    """What the feedback was made from."""

    # Sentences in the notes, and sentences said out loud that were turned into text.
    written: int
    spoken: int
    code: bool
    runs: int


class CompareOut(BaseModel):
    """What the learner can check their own reason with, because the rules cannot."""

    # One way to argue that a solution is right, from the problem itself.
    reason: str
    # An input on which a well-known wrong idea fails, and what it should give.
    idea: str
    input: dict[str, Any]
    expected: Any


class ReviewOut(BaseModel):
    session_id: uuid.UUID
    # working: feedback is being prepared; `findings` may still hold the previous one.
    # outdated: only earlier rules have looked at this session. Ask again to see feedback.
    status: ReviewStatus
    engine: str | None
    evaluated_at: datetime | None
    # Null for feedback made before this was kept.
    basis: BasisOut | None
    findings: list[FindingOut]
    # Null while there is no feedback, and for a problem without such an input.
    compare: CompareOut | None


class DisputeIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1_000)]


class DisputeOut(BaseModel):
    id: uuid.UUID
    dispute_status: DisputeStatus = Field(description="open until someone has looked at it")
    dispute_reason: str


async def _owned(db: AsyncSession, session_id: uuid.UUID, user_id: uuid.UUID, *, lock: bool = False) -> PracticeSession:
    query = select(PracticeSession).where(PracticeSession.id == session_id, PracticeSession.user_id == user_id)
    session = await db.scalar(query.with_for_update() if lock else query)
    if session is None:
        raise not_found("session", "session_not_found")
    return session


async def _findings(db: AsyncSession, session: PracticeSession, evaluation: Evaluation) -> list[FindingOut]:
    rows = (
        await db.scalars(select(Finding).where(Finding.evaluation_id == evaluation.id).order_by(Finding.position))
    ).all()
    rubric = await db.get(Rubric, (session.release_id, session.problem_id))
    names = {c["id"]: c.get("name", c["id"]) for c in (rubric.criteria if rubric else [])}
    drills = {
        (item.module_id, item.id): item
        for item in await db.scalars(
            select(ContentItem).where(
                ContentItem.release_id == await active_release_id(db),
                ContentItem.id.in_([f.suggested_item_id for f in rows if f.suggested_item_id]),
            )
        )
    }
    examples = {
        item.id: item.body
        for item in await db.scalars(
            select(ContentItem)
            .join(Module, (Module.release_id == ContentItem.release_id) & (Module.id == ContentItem.module_id))
            .where(
                ContentItem.release_id == session.release_id,
                Module.kind == COACHING,
                ContentItem.id.in_([f.coaching_id for f in rows if f.coaching_id]),
            )
        )
    }
    found = []
    for f in rows:
        module_id, item_id = f.suggested_module_id, f.suggested_item_id
        drill = drills.get((module_id, item_id)) if module_id and item_id else None
        example = examples.get(f.coaching_id or "")
        found.append(
            FindingOut(
                id=f.id,
                criterion_id=f.criterion_id,
                criterion_name=names.get(f.criterion_id, f.criterion_id),
                kind=cast(FindingKind, f.kind),
                level=cast(FindingLevel, f.level),
                evidence=[EvidenceOut(**e) for e in f.evidence],
                explanation=f.explanation,
                suggested_drill=None
                if drill is None
                else DrillOut(module_id=drill.module_id, item_id=drill.id, position=drill.position, title=drill.title),
                example=CoachingExampleOut(quote=(example.get("segment") or {}).get("quote"), line=example["line"])
                if example
                else None,
                dispute_status=cast(DisputeStatus, f.dispute_status),
                dispute_reason=f.dispute_reason,
            )
        )
    return found


def _basis(evaluation: Evaluation) -> BasisOut | None:
    made_from = {name: evaluation.output.get(name) for name in BasisOut.model_fields}
    return None if None in made_from.values() else BasisOut.model_validate(made_from)


async def _compare(db: AsyncSession, session: PracticeSession) -> CompareOut | None:
    telling = TELLING_CASES.get(session.problem_id)
    if telling is None:
        return None
    case = await db.get(ProblemTest, (session.release_id, session.problem_id, telling.case_id))
    problem = await db.get(Problem, (session.release_id, session.problem_id))
    reason = problem.body.get("correctness") if problem else None
    if case is None or not reason:
        return None
    return CompareOut(reason=reason, idea=telling.idea, input=case.input, expected=case.expected)


async def _review(db: AsyncSession, session: PracticeSession) -> ReviewOut:
    status, evaluation = await review_state(db, session)
    return ReviewOut(
        session_id=session.id,
        status=status,
        engine=evaluation.engine if evaluation else None,
        evaluated_at=evaluation.evaluated_at if evaluation else None,
        basis=_basis(evaluation) if evaluation else None,
        findings=await _findings(db, session, evaluation) if evaluation else [],
        compare=await _compare(db, session) if evaluation else None,
    )


@router.post(
    "/sessions/{session_id}/evaluate",
    status_code=202,
    response_model=ReviewOut,
    responses={**NOT_FOUND, 409: {"description": "The session has not ended"}},
)
async def evaluate(session_id: uuid.UUID, db: DbSession, viewer: SignedIn) -> ReviewOut:
    """Ask for feedback on a session that has ended. If nothing in it has changed, the result is
    the stored one. Poll GET /sessions/{id}/review until its status is no longer "working"."""
    session = await _owned(db, session_id, require_user_id(viewer), lock=True)
    if session.status not in lifecycle.FINISHED:
        raise AppError(409, "session_not_finished", "End the session first, then ask for feedback.")
    await ask_for_evaluation(db, session)
    await db.commit()
    return await _review(db, session)


@router.get("/sessions/{session_id}/review", response_model=ReviewOut, responses=NOT_FOUND)
async def get_review(session_id: uuid.UUID, db: DbSession, viewer: SignedIn, response: Response) -> ReviewOut:
    """The feedback on one of your sessions: one finding for each of the problem's criteria."""
    session = await _owned(db, session_id, require_user_id(viewer))
    response.headers["Cache-Control"] = "private, no-store"
    return await _review(db, session)


@router.post(
    "/findings/{finding_id}/dispute",
    response_model=DisputeOut,
    responses={
        404: {"description": "No finding of yours with that id"},
        409: {"description": "The dispute has been answered"},
    },
)
async def dispute(finding_id: uuid.UUID, body: DisputeIn, db: DbSession, viewer: SignedIn) -> DisputeOut:
    """Say that a finding is wrong, and why. Doing it again changes the reason."""
    user_id = require_user_id(viewer)
    finding = await db.scalar(
        select(Finding)
        .join(Evaluation, Evaluation.id == Finding.evaluation_id)
        .outerjoin(PracticeSession, PracticeSession.id == Evaluation.session_id)
        .outerjoin(Attempt, Attempt.id == Evaluation.attempt_id)
        .where(Finding.id == finding_id, or_(PracticeSession.user_id == user_id, Attempt.user_id == user_id))
        .with_for_update(of=Finding)
    )
    if finding is None:
        raise not_found("finding", "finding_not_found")
    if finding.dispute_status not in ("none", "open"):
        raise AppError(409, "dispute_answered", "This has already been looked at.")
    finding.dispute_status = "open"
    finding.dispute_reason = body.reason
    await db.commit()
    return DisputeOut(id=finding.id, dispute_status="open", dispute_reason=body.reason)
