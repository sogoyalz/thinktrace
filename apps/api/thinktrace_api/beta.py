"""How far a small group of invited learners came (docs/beta/README.md): counts from what the site
stores anyway. Nothing is recorded for this, and no name, address, answer or time of one person is
read. With very few learners a count can still point at somebody: the report says so.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import ColumnElement, Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute

from thinktrace_api.models import (
    Attempt,
    ClipReport,
    DailyActivity,
    Evaluation,
    Finding,
    LessonProgress,
    PracticeSession,
    Recording,
    User,
    UserSettings,
)
from thinktrace_api.sessions.lifecycle import FINISHED
from thinktrace_api.simulator.script import SIMULATOR

# A session untouched for this long counts as left, not as going on.
LEFT_AFTER = timedelta(days=1)
# With fewer learners than this, a count is nearly a statement about a person.
FEW = 5


@dataclass(frozen=True)
class Line:
    what: str
    count: int
    # What the count is a part of, if it is a part of something.
    of: int | None = None


async def report(db: AsyncSession, since: datetime, now: datetime) -> dict[str, list[Line]]:
    """What the learners who signed up since then did. Administrators are not counted."""
    group = select(User.id).where(User.role == "learner", User.created_at >= since)
    owner = PracticeSession.user_id
    interview, ended = PracticeSession.mode == SIMULATOR, PracticeSession.status.in_(FINISHED)

    async def rows(query: Select[*tuple[Any, ...]]) -> int:
        return int(await db.scalar(select(func.count()).select_from(query.subquery())) or 0)

    async def learners(user: InstrumentedAttribute[uuid.UUID], *where: ColumnElement[bool]) -> int:
        return await rows(select(user).where(user.in_(group), *where).distinct())

    async def sessions(*where: ColumnElement[bool]) -> int:
        return await rows(select(PracticeSession.id).where(owner.in_(group), *where))

    async def parts(*where: ColumnElement[bool]) -> int:
        # Feedback that was asked for again counts once.
        found = select(PracticeSession.id, Finding.criterion_id).join_from(Finding, Evaluation)
        found = found.join(PracticeSession, PracticeSession.id == Evaluation.session_id)
        return await rows(found.where(owner.in_(group), *where).distinct())

    several_days = select(DailyActivity.user_id).where(DailyActivity.user_id.in_(group))
    several_days = several_days.group_by(DailyActivity.user_id).having(func.count() > 1)
    everybody = await rows(group)
    practised, interviewed = await learners(owner, ~interview), await learners(owner, interview)
    started, given = await sessions(), await parts()
    left = PracticeSession.updated_at < now - LEFT_AFTER
    return {
        "Learners": [
            Line("signed up", everybody),
            Line(
                "finished the welcome questions",
                await learners(UserSettings.user_id, _set(UserSettings.onboarded_at)),
                everybody,
            ),
            Line(
                "finished a lesson",
                await learners(LessonProgress.user_id, _set(LessonProgress.completed_at)),
                everybody,
            ),
            Line("answered a question or a drill", await learners(Attempt.user_id), everybody),
            Line("started a practice session", practised, everybody),
            Line("finished a practice session", await learners(owner, ~interview, ended), practised),
            Line("started a mock interview", interviewed, everybody),
            Line("finished a mock interview", await learners(owner, interview, ended), interviewed),
            Line("recorded their voice", await learners(Recording.user_id), everybody),
            Line("came back on another day", await rows(several_days), everybody),
        ],
        "Sessions": [
            Line("started", started),
            Line("finished", await sessions(ended), started),
            Line("left unfinished for more than a day", await sessions(~ended, left), started),
        ],
        "Feedback": [
            Line("parts given", given),
            Line("called wrong by the learner", await parts(Finding.dispute_status != "none"), given),
        ],
        "Reported": [
            Line(
                "problems with a lesson's sound", await rows(select(ClipReport.id).where(ClipReport.user_id.in_(group)))
            )
        ],
    }


def _set(column: InstrumentedAttribute[datetime | None]) -> ColumnElement[bool]:
    return column.is_not(None)


def as_text(found: dict[str, list[Line]]) -> str:
    text = []
    for title, lines in found.items():
        text.append(title)
        text += [f"  {line.count:>5}{'' if line.of is None else f' of {line.of}':<9} {line.what}" for line in lines]
    if found["Learners"][0].count < FEW:
        text.append(f"Fewer than {FEW} learners: these counts say what single people did. Keep them to yourself.")
    return "\n".join(text)
