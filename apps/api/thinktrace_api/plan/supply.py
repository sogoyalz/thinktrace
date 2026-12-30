"""What there is to plan for one learner, read from the content and from what they have done."""

from __future__ import annotations

import uuid
from collections.abc import Iterator, Sequence
from datetime import datetime
from itertools import batched, zip_longest

from sqlalchemy import and_, case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.dashboard.queries import DIFFICULTIES
from thinktrace_api.models import Attempt, ContentItem, LessonProgress, Module, PracticeSession, Problem, Run
from thinktrace_api.plan.builder import Area, Item, Kind, Step, Supply
from thinktrace_api.sessions.lifecycle import FINISHED

LESSON_MINUTES = 10
PROBLEM_MINUTES = {"easy": 30, "medium": 40, "hard": 45}
DESIGN_MINUTES = 30
# Questions and drills are planned in short sets that can be worked through together.
SET_MINUTES = 15
SET_SIZE = {"knowledge": 5, "about_you": 3, "drills": 4}
AREAS: dict[str, Area] = {
    "course": "lessons",
    "algohear": "lessons",
    "knowledge": "knowledge",
    "resume": "about_you",
    "behavioral": "about_you",
    "system_design": "design",
    "exercises": "drills",
    "gym": "drills",
    "interruptions": "drills",
    "pressure": "drills",
    "debugging": "drills",
    "code_review": "drills",
    "consistency": "drills",
    "studio": "drills",
}


def _in_turn(rows: Sequence[Sequence[Step]]) -> list[Step]:
    """The first set of every module, then the second of each, and so on."""
    return [step for turn in zip_longest(*rows) for step in turn if step is not None]


async def _problems(db: AsyncSession, user_id: uuid.UUID, release_id: uuid.UUID, since: datetime) -> list[Step]:
    solved = (
        select(PracticeSession.problem_id, func.min(Run.created_at).label("at"))
        .join(Run, Run.session_id == PracticeSession.id)
        .where(PracticeSession.user_id == user_id, Run.kind == "submit", Run.status == "pass")
        .group_by(PracticeSession.problem_id)
        .subquery()
    )
    order = case({name: at for at, name in enumerate(DIFFICULTIES)}, value=Problem.difficulty, else_=9)
    rows = await db.execute(
        select(Problem.id, Problem.title, Problem.difficulty, solved.c.at)
        .outerjoin(solved, solved.c.problem_id == Problem.id)
        .where(Problem.release_id == release_id)
        .order_by(order, Problem.title)
    )
    return [
        Step("problem", title, PROBLEM_MINUTES.get(difficulty, 40), (Item(id_, title, 0, done=at is not None),))
        for id_, title, difficulty, at in rows
        if at is None or at >= since
    ]


async def _modules(
    db: AsyncSession, user_id: uuid.UUID, release_id: uuid.UUID, since: datetime
) -> Iterator[tuple[str, str, str, list[Item]]]:
    """(id, kind, title, items) of each module in the site's order, without what was done before."""
    answered = (
        select(Attempt.module_id, Attempt.item_id, func.min(Attempt.created_at).label("at"))
        .where(Attempt.user_id == user_id)
        .group_by(Attempt.module_id, Attempt.item_id)
        .subquery()
    )
    rows = await db.execute(
        select(
            Module.id,
            Module.kind,
            Module.title,
            ContentItem.id,
            ContentItem.title,
            ContentItem.position,
            func.coalesce(LessonProgress.completed_at, answered.c.at),
        )
        .select_from(ContentItem)
        .join(Module, and_(Module.release_id == ContentItem.release_id, Module.id == ContentItem.module_id))
        .outerjoin(answered, and_(answered.c.module_id == ContentItem.module_id, answered.c.item_id == ContentItem.id))
        .outerjoin(
            LessonProgress,
            and_(
                LessonProgress.user_id == user_id,
                LessonProgress.module_id == ContentItem.module_id,
                LessonProgress.item_id == ContentItem.id,
            ),
        )
        .where(ContentItem.release_id == release_id, Module.kind.in_(AREAS))
        .order_by(Module.position, ContentItem.position, ContentItem.id)
    )
    found: dict[str, tuple[str, str, str, list[Item]]] = {}
    for module_id, kind, module_title, item_id, title, position, at in rows:
        module = found.setdefault(module_id, (module_id, kind, module_title, []))
        if at is None or at >= since:
            module[3].append(Item(item_id, title, position, done=at is not None))
    return iter(found.values())


async def read_supply(db: AsyncSession, user_id: uuid.UUID, release_id: uuid.UUID, since: datetime) -> Supply:
    lessons: list[Step] = []
    design: list[Step] = []
    sets: dict[Area, list[list[Step]]] = {"knowledge": [], "about_you": [], "drills": []}
    for module_id, module_kind, title, items in await _modules(db, user_id, release_id, since):
        area = AREAS[module_kind]
        if area == "lessons":
            lessons += [Step("lesson", i.title, LESSON_MINUTES, (i,), module_id, module_kind) for i in items]
        elif area == "design":
            design += [Step("questions", i.title, DESIGN_MINUTES, (i,), module_id, module_kind) for i in items]
        else:
            kind: Kind = "drills" if area == "drills" else "questions"
            size = SET_SIZE[area]
            sets[area].append(
                [Step(kind, title, SET_MINUTES, tuple(few), module_id, module_kind) for few in batched(items, size)]
            )
    mocks = await db.scalar(
        select(func.count())
        .select_from(PracticeSession)
        .where(
            PracticeSession.user_id == user_id,
            PracticeSession.mode == "simulator",
            PracticeSession.status.in_(FINISHED),
            PracticeSession.created_at >= since,
        )
    )
    return Supply(
        steps={
            "lessons": lessons,
            "problems": await _problems(db, user_id, release_id, since),
            "design": design,
            **{area: _in_turn(rows) for area, rows in sets.items()},
        },
        mocks_done=int(mocks or 0),
    )
