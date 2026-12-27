"""Changing the name and the e-mail address of an account.

A new address takes effect only when its owner opens the link sent to it, so a typing mistake
cannot lock anyone out. The old address is told at once: if somebody else asked, choosing a new
password stops the change.
"""

from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Request
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from thinktrace_api import audit
from thinktrace_api.auth import rate_limit as limits
from thinktrace_api.auth.confirm import confirm_owner
from thinktrace_api.auth.passwords import MAX_LENGTH
from thinktrace_api.auth.sessions import client_ip, now
from thinktrace_api.auth.tokens import cancel_tokens, issue_token, use_token
from thinktrace_api.config import Settings
from thinktrace_api.db import DbSession
from thinktrace_api.deps import AppMailer, AppSettings
from thinktrace_api.errors import AppError
from thinktrace_api.flags import load_flags
from thinktrace_api.mailer import Email, need_email, send_quietly
from thinktrace_api.models import User
from thinktrace_api.routers.auth import MAX_EMAIL_LENGTH, Accepted, DisplayName, TokenIn, UserOut, user_out
from thinktrace_api.viewer import SignedIn, require_user_id

router = APIRouter(tags=["account"])


class ProfilePatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: DisplayName


class ChangeEmailIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr = Field(max_length=MAX_EMAIL_LENGTH)
    # Left out by somebody who only signs in with Google (auth/confirm.py).
    password: str | None = Field(default=None, min_length=1, max_length=MAX_LENGTH)


class EmailChanged(BaseModel):
    email: str


def _confirm_email(settings: Settings, new_email: str, token: str) -> Email:
    # No name: the address may be a stranger's (see `greeting` in routers/auth.py).
    return Email(
        to=new_email,
        subject="Confirm your new e-mail for ThinkTrace",
        text=(
            "Hello,\n\n"
            "Open this link within 30 minutes to use this address for your ThinkTrace account:\n"
            f"{settings.web_origin}/change-email#token={token}\n\n"
            "Until then, you sign in with your old address. "
            "If you did not ask for this, ignore this e-mail and nothing changes."
        ),
    )


def _notice(settings: Settings, user: User) -> Email:
    return Email(
        to=user.email,
        subject="Your ThinkTrace e-mail address is about to change",
        text=(
            f"Hi {user.display_name},\n\n"
            "Someone signed in to your account asked to use another e-mail address for it. "
            "It changes when they open the link we sent to the new address.\n\n"
            "If this was you, there is nothing to do here. If not, choose a new password now, "
            "which stops the change and signs everyone out:\n"
            f"{settings.web_origin}/reset"
        ),
    )


@router.patch("/me/profile", response_model=UserOut)
async def change_profile(body: ProfilePatch, viewer: SignedIn, db: DbSession, settings: AppSettings) -> UserOut:
    user = await db.get(User, require_user_id(viewer))
    if user is None:
        raise AppError(401, message="Sign in to use this.")
    user.display_name = body.display_name
    audit.record(db, "account.name_changed", actor_id=user.id, target_type="user", target_id=user.id)
    await db.commit()
    await db.refresh(user)
    return user_out(user, await load_flags(db, settings))


@router.post("/me/email", response_model=Accepted, status_code=202)
async def request_email_change(
    body: ChangeEmailIn,
    viewer: SignedIn,
    background: BackgroundTasks,
    db: DbSession,
    settings: AppSettings,
    mailer: AppMailer,
) -> Accepted:
    """Send a link to the new address, after checking the password again."""
    need_email(settings)
    user_id = require_user_id(viewer)
    await limits.count_and_check(db, settings, (limits.CHANGE_EMAIL_PER_USER, str(user_id)))
    user = await confirm_owner(db, viewer, await db.get(User, user_id), body.password)
    email = str(body.email)
    if email.lower() == user.email.lower():
        raise AppError(422, "same_email", "This is already the address of your account.")
    if body.password is not None and body.password.strip().lower() == email.lower():
        raise AppError(422, "weak_password", "The password cannot be your e-mail address.")
    if await db.scalar(select(User.id).where(User.email == email)) is not None:
        raise AppError(409, "email_taken", "Another account uses this e-mail address.")
    token = await issue_token(db, user.id, "change_email", new_email=email)
    audit.record(db, "account.email_change_requested", actor_id=user.id, target_type="user", target_id=user.id)
    await db.commit()
    background.add_task(send_quietly, mailer, _confirm_email(settings, email, token))
    if user.email_verified_at is not None:  # otherwise it may be a stranger's
        background.add_task(send_quietly, mailer, _notice(settings, user))
    return Accepted(message="Open the link we sent to your new address. It works for 30 minutes.")


@router.post("/auth/confirm-email-change", response_model=EmailChanged)
async def confirm_email_change(body: TokenIn, request: Request, db: DbSession, settings: AppSettings) -> EmailChanged:
    await limits.count_and_check(db, settings, (limits.TOKEN_PER_IP, client_ip(request)))
    token = await use_token(db, body.token, "change_email")
    user = await db.get(User, token.user_id) if token else None
    if token is None or token.new_email is None or user is None or user.status != "active":
        raise AppError(400, "invalid_token", "This link has expired or was already used. Ask for a new one.")
    email = token.new_email
    user.email = email
    user.email_verified_at = now()  # the link proved the address
    try:
        await db.flush()
    except IntegrityError:  # somebody signed up with it since
        raise AppError(409, "email_taken", "Another account uses this e-mail address.") from None
    # Links sent to the old address must not work for the account any more.
    await cancel_tokens(db, user.id, "verify")
    await cancel_tokens(db, user.id, "reset")
    audit.record(db, "account.email_changed", actor_id=user.id, target_type="user", target_id=user.id)
    await db.commit()
    return EmailChanged(email=email)
