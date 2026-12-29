"""Who is making a request.

Routes depend on `CurrentViewer` instead of reading cookies themselves. `get_viewer` looks the
session cookie up (auth/sessions.py): no cookie, or a revoked, expired or suspended one, means
an anonymous viewer. Tests may stand in a viewer through `app.dependency_overrides[get_viewer]`.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request

from thinktrace_api.auth.second_step import State, state
from thinktrace_api.auth.sessions import find_session, refresh_if_due, session_token
from thinktrace_api.db import DbSession
from thinktrace_api.deps import AppSettings
from thinktrace_api.errors import AppError
from thinktrace_api.security import TOKEN_BYTES


@dataclass(frozen=True)
class Viewer:
    user_id: uuid.UUID | None = None
    email: str | None = None
    role: str | None = None  # "learner" or "admin" (models.accounts.ROLES)
    display_name: str | None = None
    email_verified: bool = False
    session_id: uuid.UUID | None = None
    # Of an administrator: whether a code from their phone is set up, and was given here.
    second_step: State = "off"

    @property
    def signed_in(self) -> bool:
        return self.user_id is not None

    @property
    def is_admin(self) -> bool:
        return self.signed_in and self.role == "admin"


ANONYMOUS = Viewer()
# A cookie token is 43 characters; anything far longer is not one of ours.
MAX_COOKIE_LENGTH = TOKEN_BYTES * 2


async def get_viewer(request: Request, db: DbSession, settings: AppSettings) -> Viewer:
    token = session_token(request, settings)
    if not token or len(token) > MAX_COOKIE_LENGTH:
        return ANONYMOUS
    found = await find_session(db, token)
    if found is None:
        return ANONYMOUS
    session, user = found
    await refresh_if_due(db, settings, session)
    return Viewer(
        user_id=user.id,
        email=user.email,
        role=user.role,
        display_name=user.display_name,
        email_verified=user.email_verified_at is not None,
        session_id=session.id,
        second_step=await state(db, user.id, session.second_step_at) if user.role == "admin" else "off",
    )


CurrentViewer = Annotated[Viewer, Depends(get_viewer)]


def require_user_id(viewer: Viewer) -> uuid.UUID:
    """The signed-in user's id, or 401."""
    if viewer.user_id is None:
        raise AppError(401, message="Sign in to use this.")
    return viewer.user_id


async def require_signed_in(viewer: CurrentViewer) -> Viewer:
    require_user_id(viewer)
    return viewer


async def require_admin_account(viewer: CurrentViewer) -> Viewer:
    """An administrator, with or without the second step: only for setting it up and giving it."""
    require_user_id(viewer)
    if not viewer.is_admin:
        raise AppError(403, "admin_only", "Only an administrator can do this.")
    return viewer


async def require_admin(viewer: Annotated[Viewer, Depends(require_admin_account)], settings: AppSettings) -> Viewer:
    if viewer.second_step == "needed":
        raise AppError(403, "second_step_needed", "Give a code from your authenticator app first.")
    if viewer.second_step == "off" and settings.admins_need_second_step:
        raise AppError(403, "second_step_setup", "Set up an authenticator app first.")
    return viewer


SignedIn = Annotated[Viewer, Depends(require_signed_in)]
AdminAccount = Annotated[Viewer, Depends(require_admin_account)]
Admin = Annotated[Viewer, Depends(require_admin)]
