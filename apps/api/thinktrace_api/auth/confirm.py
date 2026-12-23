"""Asking the owner again before something that cannot be taken back, such as deleting the account.

With a password, they type it. Somebody who only signs in with Google has none, so they must have
signed in a short while ago: the browser then just went through Google.
"""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.auth.passwords import verify_password
from thinktrace_api.auth.sessions import now
from thinktrace_api.errors import AppError
from thinktrace_api.models import AuthSession, User
from thinktrace_api.viewer import Viewer

RECENT = timedelta(minutes=10)


async def confirm_owner(db: AsyncSession, viewer: Viewer, user: User | None, password: str | None) -> User:
    """The user, or 403: "wrong_password", or "sign_in_again" for an account without a password."""
    if user is not None and user.password_hash is None:
        session = await db.get(AuthSession, viewer.session_id) if viewer.session_id else None
        if session is None or session.created_at < now() - RECENT:
            raise AppError(403, "sign_in_again", "Sign in with Google again first, then do this within 10 minutes.")
        return user
    matches, _ = await verify_password(user.password_hash if user else None, password or "")
    if user is None or not matches:
        raise AppError(403, "wrong_password", "The password is not right.")
    return user
