"""The learner's day, in their own time zone, and the daily_activity row it is counted in.

Callers add activity in the same transaction as the attempt or session it comes from.
"""

from __future__ import annotations

import uuid
import zoneinfo
from datetime import UTC, date, datetime, time, timedelta, tzinfo
from functools import lru_cache

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.models import DailyActivity, UserSettings


@lru_cache(maxsize=1)
def _time_zones() -> frozenset[str]:
    return frozenset(zoneinfo.available_timezones())


def is_known_zone(name: str) -> bool:
    return name in _time_zones()


async def user_zone(db: AsyncSession, user_id: uuid.UUID) -> tzinfo:
    """The learner's time zone; UTC when it is not set or not one this server knows."""
    name = await db.scalar(select(UserSettings.timezone).where(UserSettings.user_id == user_id))
    try:
        return zoneinfo.ZoneInfo(name or "UTC")
    except (zoneinfo.ZoneInfoNotFoundError, ValueError):
        return UTC


def local_day(moment: datetime, zone: tzinfo) -> date:
    return moment.astimezone(zone).date()


def start_of_day(day: date, zone: tzinfo) -> datetime:
    return datetime.combine(day, time.min, tzinfo=zone).astimezone(UTC)


def start_of_day_after(moment: datetime, zone: tzinfo, days: int) -> datetime:
    """Midnight, where the learner is, `days` days after the day of `moment`."""
    return start_of_day(local_day(moment, zone) + timedelta(days=days), zone)


async def add_activity(
    db: AsyncSession, user_id: uuid.UUID, day: date, *, minutes: int = 0, attempts: int = 0, sessions: int = 0
) -> None:
    statement = insert(DailyActivity).values(
        user_id=user_id, day=day, minutes=minutes, attempts=attempts, sessions=sessions
    )
    added = statement.excluded
    await db.execute(
        statement.on_conflict_do_update(
            index_elements=[DailyActivity.user_id, DailyActivity.day],
            set_={
                "minutes": DailyActivity.minutes + added.minutes,
                "attempts": DailyActivity.attempts + added.attempts,
                "sessions": DailyActivity.sessions + added.sessions,
            },
        )
    )
