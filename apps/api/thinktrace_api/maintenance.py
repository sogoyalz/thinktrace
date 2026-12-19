"""Maintenance mode: while the switch is on, only administrators can use the site.

Signing in still works, so an administrator can get in to turn it off, and so does GET /health.
Everyone else gets 503 with code "maintenance", which the web app treats as "try again later":
work that a practice session has not sent yet stays on the learner's device until then.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass

from fastapi import Request
from sqlalchemy import select

from thinktrace_api.auth.sessions import find_session, session_token
from thinktrace_api.db import Database
from thinktrace_api.errors import AppError
from thinktrace_api.flags import MAINTENANCE
from thinktrace_api.models import FeatureFlag

logger = logging.getLogger("thinktrace_api.maintenance")

# How long a process may go on with an old answer after the switch is changed elsewhere.
CHECK_EVERY_SECONDS = 5.0
OPEN_PREFIXES = ("/api/v1/auth/",)


def clock() -> float:
    """Seconds that only go up; tests replace it."""
    return time.monotonic()


@dataclass
class _Known:
    on: bool = False
    until: float = 0.0


def forget(request: Request) -> None:
    """Read the switch again on the next request to this process."""
    request.app.state.maintenance = _Known()


async def _is_on(request: Request, database: Database) -> bool:
    known: _Known | None = getattr(request.app.state, "maintenance", None)
    if known is None or clock() >= known.until:
        try:
            async with database.sessions() as db:
                on = await db.scalar(select(FeatureFlag.enabled).where(FeatureFlag.key == MAINTENANCE))
        except Exception:
            # The route itself says what is wrong with the database.
            logger.warning("the maintenance switch could not be read")
            return False
        known = _Known(on=bool(on), until=clock() + CHECK_EVERY_SECONDS)
        request.app.state.maintenance = known
    return known.on


async def closed_for_maintenance(request: Request) -> None:
    database = getattr(request.app.state, "database", None)
    if request.url.path.startswith(OPEN_PREFIXES) or not isinstance(database, Database):
        return
    if not await _is_on(request, database):
        return
    token = session_token(request, request.app.state.settings)
    if token:
        async with database.sessions() as db:
            found = await find_session(db, token)
        if found is not None and found[1].role == "admin":
            return
    raise AppError(
        503,
        "maintenance",
        "ThinkTrace is closed for maintenance. Try again a little later. Your saved work is safe.",
        headers={"Retry-After": "300"},
    )
