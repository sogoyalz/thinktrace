"""Admin API: accounts (section 8.2). Content and clips are in admin_content.py, and the rest is
in admin_site.py. Administrators only; every change writes an audit entry.

Admins cannot change their own role or status here, so the site cannot lose its last admin by
accident; the first admin is made with `thinktrace-api create-admin`, never over HTTP.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated, Literal, Self

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from pydantic import BaseModel, ConfigDict, model_validator
from sqlalchemy import func, or_, select

from thinktrace_api import audit
from thinktrace_api.auth import rate_limit as limits
from thinktrace_api.auth.sessions import revoke_all
from thinktrace_api.auth.tokens import issue_token
from thinktrace_api.db import DbSession
from thinktrace_api.deps import AppMailer, AppSettings
from thinktrace_api.errors import AppError
from thinktrace_api.mailer import need_email, send_quietly
from thinktrace_api.models import User
from thinktrace_api.pagination import Page, Paging
from thinktrace_api.routers.auth import verification_email
from thinktrace_api.text_search import like_pattern
from thinktrace_api.viewer import Admin, require_admin, require_user_id

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])

Role = Literal["learner", "admin"]
Status = Literal["active", "suspended"]


class AdminUserOut(BaseModel):
    id: uuid.UUID
    email: str
    display_name: str
    role: Role
    status: str
    email_verified: bool
    created_at: datetime
    last_login_at: datetime | None


class AdminUserPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Role | None = None
    status: Status | None = None

    @model_validator(mode="after")
    def _something_to_change(self) -> Self:
        if self.role is None and self.status is None:
            raise ValueError("Send a role, a status or both")
        return self


def _out(user: User) -> AdminUserOut:
    return AdminUserOut(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        role="admin" if user.role == "admin" else "learner",
        status=user.status,
        email_verified=user.email_verified_at is not None,
        created_at=user.created_at,
        last_login_at=user.last_login_at,
    )


@router.get("/users", response_model=Page[AdminUserOut])
async def list_users(
    db: DbSession,
    paging: Paging,
    q: Annotated[str | None, Query(min_length=1, max_length=200, description="Part of an e-mail or name.")] = None,
    role: Role | None = None,
    status: Literal["active", "suspended", "deleted"] | None = None,
) -> Page[AdminUserOut]:
    conditions = []
    if q:
        pattern = like_pattern(q.strip())
        conditions.append(or_(User.email.ilike(pattern, escape="\\"), User.display_name.ilike(pattern, escape="\\")))
    if role:
        conditions.append(User.role == role)
    if status:
        conditions.append(User.status == status)
    total = await db.scalar(select(func.count()).select_from(User).where(*conditions)) or 0
    users = await db.scalars(
        select(User)
        .where(*conditions)
        .order_by(User.created_at.desc(), User.id)
        .offset(paging.offset)
        .limit(paging.page_size)
    )
    return Page(items=[_out(user) for user in users], page=paging.page, page_size=paging.page_size, total=total)


@router.patch("/users/{user_id}", response_model=AdminUserOut)
async def change_user(user_id: uuid.UUID, body: AdminUserPatch, viewer: Admin, db: DbSession) -> AdminUserOut:
    admin_id = require_user_id(viewer)
    if user_id == admin_id:
        raise AppError(403, "cannot_change_self", "Ask another admin to change your own role or status.")
    user = await db.get(User, user_id, with_for_update=True)
    if user is None or user.status == "deleted":
        raise AppError(404, "user_not_found", "No such user.")
    if body.role is not None and body.role != user.role:
        audit.record(
            db,
            "admin.role_changed",
            actor_id=admin_id,
            target_type="user",
            target_id=user.id,
            details={"from": user.role, "to": body.role},
        )
        user.role = body.role
    if body.status is not None and body.status != user.status:
        action = "admin.user_suspended" if body.status == "suspended" else "admin.user_reactivated"
        audit.record(db, action, actor_id=admin_id, target_type="user", target_id=user.id)
        user.status = body.status
        if body.status == "suspended":
            await revoke_all(db, user.id)
    await db.commit()
    await db.refresh(user)
    return _out(user)


@router.post("/users/{user_id}/resend-verification", response_model=AdminUserOut, status_code=202)
async def resend_verification(
    user_id: uuid.UUID,
    viewer: Admin,
    background: BackgroundTasks,
    db: DbSession,
    settings: AppSettings,
    mailer: AppMailer,
) -> AdminUserOut:
    """Send someone a new link to confirm their e-mail address."""
    need_email(settings)
    user = await db.get(User, user_id)
    if user is None or user.status != "active":
        raise AppError(404, "user_not_found", "No such user.")
    if user.email_verified_at is not None:
        raise AppError(409, "already_verified", "This address is already confirmed.")
    # The same limit as when the user asks for it themself.
    await limits.count_and_check(db, settings, (limits.VERIFY_EMAIL_PER_USER, str(user_id)))
    token = await issue_token(db, user.id, "verify")
    audit.record(
        db,
        "admin.verification_resent",
        actor_id=require_user_id(viewer),
        target_type="user",
        target_id=user.id,
    )
    await db.commit()
    background.add_task(send_quietly, mailer, verification_email(settings, user, token))
    return _out(user)
