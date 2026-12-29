"""Reads for the dashboard. Each function makes a fixed number of queries."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any

from sqlalchemy import ColumnElement, Date, Integer, and_, case, cast, exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.dashboard.recommendations import Facts, Part, Place, Seen
from thinktrace_api.feedback import ENGINE
from thinktrace_api.models import (
    Attempt,
    ContentItem,
    DailyActivity,
    Evaluation,
    Finding,
    ItemProgress,
    LessonProgress,
    Module,
    PracticeSession,
    Problem,
    Rubric,
    Run,
)
from thinktrace_api.routers.common import HIDDEN_MODULE_KINDS
from thinktrace_api.sessions import lifecycle

LESSON_KINDS = ("course", "algohear", "interviews")
# Feedback from this many sessions, newest first, is enough to show which way a part is going.
SKILL_SESSIONS = 10
DIFFICULTIES = ("easy", "medium", "hard")


def _active() -> ColumnElement[bool]:
    return or_(DailyActivity.minutes > 0, DailyActivity.attempts > 0, DailyActivity.sessions > 0)


def _in_release(release_id: uuid.UUID) -> ColumnElement[bool]:
    return and_(
        ContentItem.release_id == release_id,
        Module.release_id == ContentItem.release_id,
        Module.id == ContentItem.module_id,
        Module.kind.not_in(HIDDEN_MODULE_KINDS),
    )


def _progress_of(user_id: uuid.UUID) -> ColumnElement[bool]:
    return and_(
        ItemProgress.user_id == user_id,
        ItemProgress.module_id == ContentItem.module_id,
        ItemProgress.item_id == ContentItem.id,
    )


# --- days -----------------------------------------------------------------------------------


@dataclass(frozen=True)
class Streak:
    current: int
    best: int


async def streak(db: AsyncSession, user_id: uuid.UUID, today: date) -> Streak:
    """Days in a row with any practice. Today does not break a streak until it is over, so one
    that ended yesterday still counts. (A day after today can exist after flying west.)"""
    days = (
        select(
            DailyActivity.day,
            (DailyActivity.day - cast(func.row_number().over(order_by=DailyActivity.day), Integer)).label("run"),
        )
        .where(DailyActivity.user_id == user_id, _active())
        .subquery()
    )
    runs = (await db.execute(select(func.count(), cast(func.max(days.c.day), Date)).group_by(days.c.run))).all()
    return Streak(
        current=max((length for length, last in runs if last >= today - timedelta(days=1)), default=0),
        best=max((length for length, _ in runs), default=0),
    )


async def days_between(db: AsyncSession, user_id: uuid.UUID, start: date, end: date) -> Sequence[DailyActivity]:
    return (
        await db.scalars(
            select(DailyActivity)
            .where(DailyActivity.user_id == user_id, DailyActivity.day.between(start, end), _active())
            .order_by(DailyActivity.day)
        )
    ).all()


# --- progress -------------------------------------------------------------------------------


async def module_totals(db: AsyncSession, user_id: uuid.UUID, release_id: uuid.UUID) -> Sequence[Any]:
    """(module_id, kind, title, done, total) in course order. A lesson is done when it is
    complete; anything else once it has been answered."""
    rows = await db.execute(
        select(
            Module.id,
            Module.kind,
            Module.title,
            case(
                (Module.kind.in_(LESSON_KINDS), func.count(LessonProgress.completed_at)),
                else_=func.count(ItemProgress.item_id),
            ).label("done"),
            func.count().label("total"),
        )
        .select_from(ContentItem)
        .join(Module, and_(Module.release_id == ContentItem.release_id, Module.id == ContentItem.module_id))
        .outerjoin(ItemProgress, _progress_of(user_id))
        .outerjoin(
            LessonProgress,
            and_(
                LessonProgress.user_id == user_id,
                LessonProgress.module_id == ContentItem.module_id,
                LessonProgress.item_id == ContentItem.id,
            ),
        )
        .where(ContentItem.release_id == release_id, Module.kind.not_in(HIDDEN_MODULE_KINDS))
        .group_by(Module.id, Module.kind, Module.title, Module.position)
        .order_by(Module.position)
    )
    return rows.all()


@dataclass(frozen=True)
class ProblemRow:
    id: str
    title: str
    topic: str
    difficulty: str
    solved: bool
    tried: bool


async def problems(db: AsyncSession, user_id: uuid.UUID, release_id: uuid.UUID) -> list[ProblemRow]:
    """Every problem, easiest first, with what the learner has done in any release."""
    mine = and_(PracticeSession.user_id == user_id, PracticeSession.problem_id == Problem.id)
    solved = exists().where(mine, Run.session_id == PracticeSession.id, Run.kind == "submit", Run.status == "pass")
    order = case({name: at for at, name in enumerate(DIFFICULTIES)}, value=Problem.difficulty, else_=9)
    rows = await db.execute(
        select(
            Problem.id,
            Problem.title,
            Problem.topic,
            Problem.difficulty,
            solved.correlate(Problem).label("solved"),
            exists().where(mine).correlate(Problem).label("tried"),
        )
        .where(Problem.release_id == release_id)
        .order_by(order, Problem.title)
    )
    return [ProblemRow(*row) for row in rows]


# --- where they were ------------------------------------------------------------------------


async def open_session(db: AsyncSession, user_id: uuid.UUID) -> Any | None:
    """The newest session still open: (id, title, mode, when)."""
    return (
        await db.execute(
            select(PracticeSession.id, Problem.title, PracticeSession.mode, PracticeSession.updated_at)
            .join(
                Problem,
                and_(Problem.release_id == PracticeSession.release_id, Problem.id == PracticeSession.problem_id),
            )
            .where(PracticeSession.user_id == user_id, PracticeSession.status == lifecycle.ACTIVE)
            .order_by(PracticeSession.created_at.desc())
            .limit(1)
        )
    ).first()


async def open_lesson(db: AsyncSession, user_id: uuid.UUID, release_id: uuid.UUID) -> Any | None:
    """The lesson last listened to and not finished: (module_id, kind, id, title, when)."""
    return (
        await db.execute(
            select(
                Module.id.label("module_id"), Module.kind, ContentItem.id, ContentItem.title, LessonProgress.updated_at
            )
            .select_from(LessonProgress)
            .join(
                ContentItem,
                and_(ContentItem.module_id == LessonProgress.module_id, ContentItem.id == LessonProgress.item_id),
            )
            .join(Module, _in_release(release_id))
            .where(LessonProgress.user_id == user_id, LessonProgress.completed_at.is_(None))
            .order_by(LessonProgress.updated_at.desc())
            .limit(1)
        )
    ).first()


@dataclass(frozen=True)
class Recent:
    kind: str
    id: uuid.UUID
    title: str
    when: datetime
    # A session's mode and status, or an answer's rating and place.
    mode: str | None = None
    status: str | None = None
    rating: int | None = None
    module_id: str | None = None
    module_kind: str | None = None
    module_title: str | None = None
    item_id: str | None = None
    position: int | None = None


async def recent(db: AsyncSession, user_id: uuid.UUID, limit: int) -> list[Recent]:
    """The newest sessions and answers, together."""
    sessions = await db.execute(
        select(
            PracticeSession.id, Problem.title, PracticeSession.created_at, PracticeSession.mode, PracticeSession.status
        )
        .join(Problem, and_(Problem.release_id == PracticeSession.release_id, Problem.id == PracticeSession.problem_id))
        .where(PracticeSession.user_id == user_id)
        .order_by(PracticeSession.created_at.desc())
        .limit(limit)
    )
    found = [Recent("session", r.id, r.title, r.created_at, mode=r.mode, status=r.status) for r in sessions]
    answers = await db.execute(
        select(
            Attempt.id,
            ContentItem.title,
            Attempt.created_at,
            Attempt.rating,
            Attempt.module_id,
            Module.kind,
            Module.title.label("module_title"),
            Attempt.item_id,
            ContentItem.position,
        )
        .join(
            ContentItem,
            and_(
                ContentItem.release_id == Attempt.release_id,
                ContentItem.module_id == Attempt.module_id,
                ContentItem.id == Attempt.item_id,
            ),
        )
        .join(Module, and_(Module.release_id == Attempt.release_id, Module.id == Attempt.module_id))
        .where(Attempt.user_id == user_id)
        .order_by(Attempt.created_at.desc())
        .limit(limit)
    )
    found += [
        Recent(
            "answer",
            r.id,
            r.title,
            r.created_at,
            rating=r.rating,
            module_id=r.module_id,
            module_kind=r.kind,
            module_title=r.module_title,
            item_id=r.item_id,
            position=r.position,
        )
        for r in answers
    ]
    return sorted(found, key=lambda r: (r.when, r.id), reverse=True)[:limit]


# --- reviews --------------------------------------------------------------------------------


async def count_due(db: AsyncSession, user_id: uuid.UUID, release_id: uuid.UUID, moment: datetime) -> int:
    return int(
        await db.scalar(
            select(func.count())
            .select_from(ItemProgress)
            .join(ContentItem, _progress_of(user_id))
            .join(Module, _in_release(release_id))
            .where(ItemProgress.next_review_at <= moment)
        )
        or 0
    )


async def reviews(
    db: AsyncSession, user_id: uuid.UUID, release_id: uuid.UUID, moment: datetime, limit: int
) -> Sequence[Any]:
    """The items due, longest overdue first."""
    rows = await db.execute(
        select(
            ContentItem.module_id,
            Module.kind,
            Module.title.label("module_title"),
            ContentItem.id,
            ContentItem.position,
            ContentItem.title,
            ItemProgress.next_review_at,
        )
        .select_from(ItemProgress)
        .join(ContentItem, _progress_of(user_id))
        .join(Module, _in_release(release_id))
        .where(ItemProgress.next_review_at <= moment)
        .order_by(ItemProgress.next_review_at, ContentItem.module_id, ContentItem.position)
        .limit(limit)
    )
    return rows.all()


async def next_review(db: AsyncSession, user_id: uuid.UUID, release_id: uuid.UUID, moment: datetime) -> datetime | None:
    return await db.scalar(
        select(func.min(ItemProgress.next_review_at))
        .select_from(ItemProgress)
        .join(ContentItem, _progress_of(user_id))
        .join(Module, _in_release(release_id))
        .where(ItemProgress.next_review_at > moment)
    )


# --- feedback -------------------------------------------------------------------------------


@dataclass(frozen=True)
class SkillPoint:
    session_id: uuid.UUID
    problem_title: str
    when: datetime
    level: str
    drill: Place | None


@dataclass(frozen=True)
class Skill:
    id: str
    name: str
    # Newest first.
    points: Sequence[SkillPoint]


async def skills(db: AsyncSession, user_id: uuid.UUID, release_id: uuid.UUID) -> list[Skill]:
    """Each rubric criterion over the last SKILL_SESSIONS sessions with feedback. A finding whose
    dispute was accepted was wrong, so it is left out."""
    # The one that is current for each session, then the newest sessions.
    current = (
        select(
            Evaluation.id,
            Evaluation.session_id,
            func.row_number()
            .over(partition_by=Evaluation.session_id, order_by=(Evaluation.evaluated_at.desc(), Evaluation.id.desc()))
            .label("place"),
        )
        .join(PracticeSession, PracticeSession.id == Evaluation.session_id)
        .where(PracticeSession.user_id == user_id, Evaluation.engine == ENGINE)
        .subquery()
    )
    newest = (
        select(
            current.c.id.label("evaluation_id"),
            PracticeSession.id.label("session_id"),
            PracticeSession.created_at,
            PracticeSession.release_id,
            PracticeSession.problem_id,
        )
        .join(PracticeSession, PracticeSession.id == current.c.session_id)
        .where(current.c.place == 1)
        .order_by(PracticeSession.created_at.desc(), PracticeSession.id.desc())
        .limit(SKILL_SESSIONS)
        .subquery()
    )
    rows = (
        await db.execute(
            select(
                Finding.criterion_id,
                Finding.level,
                newest.c.session_id,
                newest.c.created_at,
                Problem.title,
                Rubric.criteria,
                ContentItem.id,
                ContentItem.module_id,
                ContentItem.title,
                ContentItem.position,
                Module.kind,
            )
            .join(newest, newest.c.evaluation_id == Finding.evaluation_id)
            .join(Problem, and_(Problem.release_id == newest.c.release_id, Problem.id == newest.c.problem_id))
            .outerjoin(Rubric, and_(Rubric.release_id == Problem.release_id, Rubric.problem_id == Problem.id))
            # The drill as it is now, so a link always opens.
            .outerjoin(
                ContentItem,
                and_(
                    ContentItem.release_id == release_id,
                    ContentItem.module_id == Finding.suggested_module_id,
                    ContentItem.id == Finding.suggested_item_id,
                ),
            )
            .outerjoin(Module, and_(Module.release_id == release_id, Module.id == ContentItem.module_id))
            .where(Finding.dispute_status != "accepted")
            .order_by(newest.c.created_at.desc(), newest.c.session_id.desc(), Finding.position)
        )
    ).all()
    names: dict[str, str] = {}
    points: dict[str, list[SkillPoint]] = {}
    for row in rows:
        criterion, level, session_id, when, problem, criteria, item_id, module_id, title, position, kind = row
        for c in criteria or []:
            names.setdefault(c["id"], c.get("name", c["id"]))
        drill = (
            None
            if item_id is None
            else Place("item", title, module_id=module_id, module_kind=kind, id=item_id, position=position)
        )
        points.setdefault(criterion, []).append(SkillPoint(session_id, problem, when, level, drill))
    # In the rubric's order, which is the order the newest session's findings came in.
    return [Skill(id_, names.get(id_, id_), seen) for id_, seen in points.items()]


# --- suggestions ----------------------------------------------------------------------------


async def chapters(db: AsyncSession, user_id: uuid.UUID, release_id: uuid.UUID) -> tuple[Place | None, str | None]:
    """The first course chapter not finished, and the title of the one before it. Somebody who jumps
    ahead can finish the third and not the first: then nothing comes before."""
    rows = (
        await db.execute(
            select(ContentItem.id, ContentItem.title, ContentItem.module_id, LessonProgress.completed_at)
            .join(Module, _in_release(release_id))
            .outerjoin(
                LessonProgress,
                and_(
                    LessonProgress.user_id == user_id,
                    LessonProgress.module_id == ContentItem.module_id,
                    LessonProgress.item_id == ContentItem.id,
                ),
            )
            .where(Module.kind == "course")
            .order_by(ContentItem.position)
        )
    ).all()
    at = next((at for at, row in enumerate(rows) if row.completed_at is None), None)
    following = None if at is None else rows[at]
    place = (
        None
        if following is None
        else Place("lesson", following.title, module_id=following.module_id, module_kind="course", id=following.id)
    )
    return place, rows[at - 1].title if at else None


async def facts(db: AsyncSession, user_id: uuid.UUID, release_id: uuid.UUID, moment: datetime) -> Facts:
    """Everything the suggestion rules look at."""
    chapter, previous = await chapters(db, user_id, release_id)
    every = await problems(db, user_id, release_id)
    tried = {p.topic for p in every if p.tried}
    new = next((p for p in every if p.topic not in tried), None)
    return Facts(
        due=await count_due(db, user_id, release_id, moment),
        parts=[
            Part(skill.id, skill.name, [Seen(p.level, p.drill) for p in skill.points])
            for skill in await skills(db, user_id, release_id)
        ],
        next_chapter=chapter,
        previous_chapter=previous,
        new_problem=None if new is None else Place("problem", new.title, id=new.id),
        new_topic=None if new is None else new.topic,
        tried_any_problem=bool(tried),
    )
