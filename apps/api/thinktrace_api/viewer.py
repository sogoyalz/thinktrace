"""Who is making a request.

Routes depend on `CurrentViewer` instead of reading cookies themselves. Until sign-in exists
(Step 5) every request is anonymous; Step 5 replaces `get_viewer` with the session-cookie
lookup and keeps this shape. Tests stand in a signed-in user or an admin through
`app.dependency_overrides[get_viewer]`.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends

from thinktrace_api.errors import AppError


@dataclass(frozen=True)
class Viewer:
    user_id: uuid.UUID | None = None
    email: str | None = None
    role: str | None = None  # "learner" or "admin" (models.accounts.ROLES)

    @property
    def signed_in(self) -> bool:
        return self.user_id is not None

    @property
    def is_admin(self) -> bool:
        return self.signed_in and self.role == "admin"


ANONYMOUS = Viewer()


async def get_viewer() -> Viewer:
    return ANONYMOUS


CurrentViewer = Annotated[Viewer, Depends(get_viewer)]


def require_user_id(viewer: Viewer) -> uuid.UUID:
    """The signed-in user's id, or 401."""
    if viewer.user_id is None:
        raise AppError(401, message="Sign in to use this.")
    return viewer.user_id
