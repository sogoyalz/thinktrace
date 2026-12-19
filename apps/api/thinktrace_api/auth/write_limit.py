"""One limit on everything a signed-in user changes, so that a broken or hostile script cannot
fill the database. Routes that need a tighter limit have their own as well (rate_limit.py);
sign-in, sign-up and the other routes for visitors are limited by address there."""

from __future__ import annotations

from fastapi import Request

from thinktrace_api.auth import rate_limit as limits
from thinktrace_api.auth.csrf import SAFE_METHODS
from thinktrace_api.auth.sessions import find_session, session_token
from thinktrace_api.db import Database
from thinktrace_api.deps import AppSettings


async def limit_writes(request: Request, settings: AppSettings) -> None:
    """Router dependency: passes reads and visitors, counts the rest per user."""
    if request.method in SAFE_METHODS:
        return
    token = session_token(request, settings)
    database = getattr(request.app.state, "database", None)
    if not token or not isinstance(database, Database):
        return
    async with database.sessions() as db:
        found = await find_session(db, token)
        if found is not None:
            await limits.count_and_check(db, settings, (limits.WRITES_PER_USER, str(found[1].id)))
