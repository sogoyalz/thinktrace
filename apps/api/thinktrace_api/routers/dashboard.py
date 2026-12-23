"""The learner's dashboard (docs/WEBSITE_BUILD_PLAN.md, section 8.1): one route for each panel.

Everything is the signed-in learner's own, read fresh: the web app keeps each answer for a
minute, and asks again after the learner saves something. There is no score anywhere: `rating` is
the learner's own, of an answer, and `level` says what feedback found in one part of a session.
"""

from __future__ import annotations

import uuid
from collections import Counter
from datetime import date, datetime, timedelta
from typing import Annotated, Literal, cast

from fastapi import APIRouter, Depends, Query, Response
from pydantic import BaseModel
from sqlalchemy import select

from thinktrace_api.activity import local_day, user_zone
from thinktrace_api.auth.sessions import now
from thinktrace_api.content_release import active_release_id
from thinktrace_api.dashboard import queries
from thinktrace_api.dashboard.recommendations import Place, RuleName, TargetKind, recommend
from thinktrace_api.db import DbSession
from thinktrace_api.errors import AppError
from thinktrace_api.feedback.session_rules import FindingLevel
from thinktrace_api.models import UserSettings
from thinktrace_api.viewer import SignedIn, require_user_id

WEEKS = 12
MAX_DAYS = 371
RECENT_COUNT = 10
DEFAULT_GOAL_MINUTES = 15


def _private(response: Response) -> None:
    response.headers["Cache-Control"] = "private, no-store"


router = APIRouter(prefix="/dashboard", tags=["dashboard"], dependencies=[Depends(_private)])


class PlaceOut(BaseModel):
    """Something to open. `position` is there because some drills are addressed by number."""

    kind: TargetKind
    title: str
    module_id: str | None
    module_kind: str | None
    id: str | None
    position: int | None


class TodayOut(BaseModel):
    day: date
    minutes: int
    attempts: int
    sessions: int
    # 0 when the learner chose to have no goal.
    goal_minutes: int


class StreakOut(BaseModel):
    current: int
    best: int


class ContinueOut(BaseModel):
    kind: Literal["session", "lesson"]
    id: str
    title: str
    # A session's mode, or a lesson's module kind.
    detail: str
    updated_at: datetime


class ModuleTotal(BaseModel):
    module_id: str
    kind: str
    title: str
    done: int
    total: int


class ProblemTotal(BaseModel):
    name: str
    solved: int
    # Tried, and not solved yet.
    attempted: int
    total: int


class ProblemsOut(ProblemTotal):
    by_difficulty: list[ProblemTotal]
    by_topic: list[ProblemTotal]


class RecentOut(BaseModel):
    kind: Literal["session", "answer"]
    id: uuid.UUID
    title: str
    when: datetime
    mode: str | None
    status: str | None
    rating: int | None
    module_id: str | None
    module_kind: str | None
    module_title: str | None
    item_id: str | None
    position: int | None


class SummaryOut(BaseModel):
    today: TodayOut
    streak: StreakOut
    resume: ContinueOut | None
    modules: list[ModuleTotal]
    problems: ProblemsOut
    recent: list[RecentOut]


class DayOut(BaseModel):
    day: date
    minutes: int
    attempts: int
    sessions: int


class ActivityOut(BaseModel):
    start: date
    end: date
    # Only days with something in them.
    days: list[DayOut]


class SkillPointOut(BaseModel):
    session_id: uuid.UUID
    problem_title: str
    when: datetime
    # What was found, never a grade (feedback/session_rules.py).
    level: FindingLevel


class SkillOut(BaseModel):
    id: str
    name: str
    # Oldest first, as a trend reads.
    points: list[SkillPointOut]
    not_observed: int


class SkillsOut(BaseModel):
    sessions: int
    skills: list[SkillOut]


class ReviewItemOut(BaseModel):
    module_id: str
    module_kind: str
    module_title: str
    id: str
    position: int
    title: str
    due_since: datetime


class ReviewQueueOut(BaseModel):
    total: int
    items: list[ReviewItemOut]
    # When the next one comes due after these.
    next_at: datetime | None


class RecommendationOut(BaseModel):
    rule: RuleName
    title: str
    # Follows "Because".
    reason: str
    target: PlaceOut


def _place(place: Place) -> PlaceOut:
    return PlaceOut(
        kind=place.kind,
        title=place.title,
        module_id=place.module_id,
        module_kind=place.module_kind,
        id=place.id,
        position=place.position,
    )


def _total(name: str, rows: list[queries.ProblemRow]) -> ProblemTotal:
    solved = sum(r.solved for r in rows)
    return ProblemTotal(name=name, solved=solved, attempted=sum(r.tried for r in rows) - solved, total=len(rows))


def _problems(rows: list[queries.ProblemRow]) -> ProblemsOut:
    return ProblemsOut(
        **_total("all", rows).model_dump(),
        by_difficulty=[
            _total(name, mine) for name in queries.DIFFICULTIES if (mine := [r for r in rows if r.difficulty == name])
        ],
        by_topic=[_total(name, [r for r in rows if r.topic == name]) for name in sorted({r.topic for r in rows})],
    )


@router.get("/summary", response_model=SummaryOut)
async def summary(db: DbSession, viewer: SignedIn) -> SummaryOut:
    """Today, the streak, where the learner left off, progress by module and recent work."""
    user_id = require_user_id(viewer)
    release_id = await active_release_id(db)
    today = local_day(now(), await user_zone(db, user_id))
    goal = await db.scalar(select(UserSettings.daily_goal_minutes).where(UserSettings.user_id == user_id))
    mine = next(iter(await queries.days_between(db, user_id, today, today)), None)
    streak = await queries.streak(db, user_id, today)
    session = await queries.open_session(db, user_id)
    lesson = await queries.open_lesson(db, user_id, release_id)
    resume = None
    if session is not None and (lesson is None or session.updated_at >= lesson.updated_at):
        resume = ContinueOut(
            kind="session",
            id=str(session.id),
            title=session.title,
            detail=session.mode,
            updated_at=session.updated_at,
        )
    elif lesson is not None:
        resume = ContinueOut(
            kind="lesson", id=lesson.id, title=lesson.title, detail=lesson.kind, updated_at=lesson.updated_at
        )
    return SummaryOut(
        today=TodayOut(
            day=today,
            minutes=mine.minutes if mine else 0,
            attempts=mine.attempts if mine else 0,
            sessions=mine.sessions if mine else 0,
            goal_minutes=DEFAULT_GOAL_MINUTES if goal is None else goal,
        ),
        streak=StreakOut(current=streak.current, best=streak.best),
        resume=resume,
        modules=[
            ModuleTotal(module_id=r.id, kind=r.kind, title=r.title, done=r.done, total=r.total)
            for r in await queries.module_totals(db, user_id, release_id)
        ],
        problems=_problems(await queries.problems(db, user_id, release_id)),
        recent=[
            RecentOut(
                kind=cast(Literal["session", "answer"], r.kind),
                id=r.id,
                title=r.title,
                when=r.when,
                mode=r.mode,
                status=r.status,
                rating=r.rating,
                module_id=r.module_id,
                module_kind=r.module_kind,
                module_title=r.module_title,
                item_id=r.item_id,
                position=r.position,
            )
            for r in await queries.recent(db, user_id, RECENT_COUNT)
        ],
    )


@router.get(
    "/activity", response_model=ActivityOut, responses={422: {"description": "The dates are the wrong way round"}}
)
async def activity(
    db: DbSession,
    viewer: SignedIn,
    start: Annotated[date | None, Query(alias="from")] = None,
    end: Annotated[date | None, Query(alias="to")] = None,
) -> ActivityOut:
    """The learner's days, in their own time zone: the last 12 weeks, or the dates asked for."""
    user_id = require_user_id(viewer)
    last = end or local_day(now(), await user_zone(db, user_id))
    # Whole weeks, from a Monday.
    before = timedelta(days=last.weekday() + 7 * (WEEKS - 1))
    # The calendar begins with the year 1, so there may be no such day.
    first = start or (last - before if last - date.min >= before else None)
    if first is None or not 0 <= (last - first).days < MAX_DAYS:
        raise AppError(422, "bad_dates", f"Ask for 1 to {MAX_DAYS} days, the first one before the last.")
    days = await queries.days_between(db, user_id, first, last)
    return ActivityOut(
        start=first,
        end=last,
        days=[DayOut(day=d.day, minutes=d.minutes, attempts=d.attempts, sessions=d.sessions) for d in days],
    )


@router.get("/skills", response_model=SkillsOut)
async def skills(db: DbSession, viewer: SignedIn) -> SkillsOut:
    """Feedback on each part of explaining, over recent sessions. Feedback on practice, not a
    score of the person, so nothing is added up."""
    found = await queries.skills(db, require_user_id(viewer), await active_release_id(db))
    return SkillsOut(
        sessions=len({p.session_id for s in found for p in s.points}),
        skills=[
            SkillOut(
                id=s.id,
                name=s.name,
                points=[
                    SkillPointOut(
                        session_id=p.session_id,
                        problem_title=p.problem_title,
                        when=p.when,
                        level=cast(FindingLevel, p.level),
                    )
                    for p in reversed(s.points)
                ],
                not_observed=Counter(p.level == "not_observed" for p in s.points)[True],
            )
            for s in found
        ],
    )


@router.get("/review-queue", response_model=ReviewQueueOut)
async def review_queue(
    db: DbSession, viewer: SignedIn, limit: Annotated[int, Query(ge=1, le=50)] = 5
) -> ReviewQueueOut:
    """Questions and drills whose review date has come, longest overdue first."""
    user_id, release_id, moment = require_user_id(viewer), await active_release_id(db), now()
    return ReviewQueueOut(
        total=await queries.count_due(db, user_id, release_id, moment),
        items=[
            ReviewItemOut(
                module_id=r.module_id,
                module_kind=r.kind,
                module_title=r.module_title,
                id=r.id,
                position=r.position,
                title=r.title,
                due_since=r.next_review_at,
            )
            for r in await queries.reviews(db, user_id, release_id, moment, limit)
        ],
        next_at=await queries.next_review(db, user_id, release_id, moment),
    )


@router.get("/recommendations", response_model=list[RecommendationOut])
async def recommendations(db: DbSession, viewer: SignedIn) -> list[RecommendationOut]:
    """What to do next, from fixed rules (dashboard/recommendations.py), each with its reason."""
    facts = await queries.facts(db, require_user_id(viewer), await active_release_id(db), now())
    return [
        RecommendationOut(rule=r.rule, title=r.title, reason=r.reason, target=_place(r.target))
        for r in recommend(facts)
    ]
