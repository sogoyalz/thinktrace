"""Turning the second step for administrators on and off, and giving its codes (auth/second_step.py)."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api import audit
from thinktrace_api.auth import rate_limit as limits
from thinktrace_api.auth import second_step
from thinktrace_api.auth.confirm import confirm_owner
from thinktrace_api.auth.passwords import MAX_LENGTH
from thinktrace_api.auth.sessions import now
from thinktrace_api.config import Settings
from thinktrace_api.db import DbSession
from thinktrace_api.deps import AppSettings
from thinktrace_api.errors import AppError
from thinktrace_api.models import AuthSession, SecondStep, User
from thinktrace_api.viewer import AdminAccount, Viewer, require_user_id

router = APIRouter(prefix="/me/second-step", tags=["account"])


class SecondStepOut(BaseModel):
    state: second_step.State
    # Whether this site opens the admin pages only to administrators who have it.
    required: bool
    recovery_codes_left: int


class SetUpIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Left out by somebody who only signs in with Google (auth/confirm.py).
    password: str | None = Field(default=None, min_length=1, max_length=MAX_LENGTH)


class SetUpOut(BaseModel):
    """What the authenticator app needs. Nothing is turned on until a code from it comes back."""

    key: str
    link: str
    # The same link as a QR code: one text for each row, "1" for a dark square.
    qr: list[str]


class CodeIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: Annotated[str, Field(min_length=6, max_length=40)]


class RecoveryCodesOut(BaseModel):
    """Shown once: the server keeps only their hashes."""

    recovery_codes: list[str]


async def _count(db: AsyncSession, settings: Settings, user_id: uuid.UUID) -> None:
    checks = ((rule, str(user_id)) for rule in (limits.SECOND_STEP_PER_MINUTE, limits.SECOND_STEP_PER_DAY))
    await limits.count_and_check(db, settings, *checks)


async def _step(db: AsyncSession, user_id: uuid.UUID) -> SecondStep | None:
    return await db.scalar(select(SecondStep).where(SecondStep.user_id == user_id))


async def _accept(
    db: AsyncSession, settings: Settings, viewer: Viewer, step: SecondStep | None, code: str
) -> SecondStep:
    """Use the code up and remember it for this sign-in, or answer 403."""
    if step is None:
        raise AppError(409, "second_step_off", "The second step is not set up.")
    kind = await second_step.take_code(db, settings, step, code)
    if kind is None:
        audit.record(db, "auth.second_step_failed", target_type="user", target_id=step.user_id)
        await db.commit()
        raise AppError(403, "wrong_code", "This code is not right, or it was used before. Wait for the next one.")
    if kind == "recovery":
        audit.record(db, "auth.recovery_code_used", actor_id=step.user_id, target_type="user", target_id=step.user_id)
    session = await db.get(AuthSession, viewer.session_id) if viewer.session_id else None
    if session is not None:
        session.second_step_at = now()
    return step


@router.get("", response_model=SecondStepOut)
async def read(viewer: AdminAccount, db: DbSession, settings: AppSettings) -> SecondStepOut:
    return SecondStepOut(
        state=viewer.second_step,
        required=settings.admins_need_second_step,
        recovery_codes_left=await second_step.codes_left(db, require_user_id(viewer)),
    )


@router.post("/set-up", response_model=SetUpOut)
async def set_up(body: SetUpIn, viewer: AdminAccount, db: DbSession, settings: AppSettings) -> SetUpOut:
    """A new key for the app, after checking the password again."""
    user_id = require_user_id(viewer)
    await _count(db, settings, user_id)
    user = await confirm_owner(db, viewer, await db.get(User, user_id), body.password)
    salt = second_step.new_salt()
    statement = insert(SecondStep).values(user_id=user_id, key_salt=salt)
    # Never over one that is on: that takes a code from it, by turning it off.
    kept = await db.scalar(
        statement.on_conflict_do_update(
            index_elements=[SecondStep.user_id],
            set_={"key_salt": salt, "last_timecode": 0},
            where=SecondStep.turned_on_at.is_(None),
        ).returning(SecondStep.user_id)
    )
    if kept is None:
        raise AppError(409, "second_step_on", "The second step is already on.")
    await db.commit()
    link = second_step.app_link(settings, salt, user.email)
    return SetUpOut(key=second_step.app_key(settings, salt), link=link, qr=second_step.qr_rows(link))


@router.post("/turn-on", response_model=RecoveryCodesOut)
async def turn_on(body: CodeIn, viewer: AdminAccount, db: DbSession, settings: AppSettings) -> RecoveryCodesOut:
    """A first code from the app proves that it has the key."""
    user_id = require_user_id(viewer)
    await _count(db, settings, user_id)
    step = await _step(db, user_id)
    if step is not None and step.turned_on_at is not None:
        raise AppError(409, "second_step_on", "The second step is already on.")
    at = now()
    step = await _accept(db, settings, viewer, step, body.code)
    step.turned_on_at = at
    codes = await second_step.new_recovery_codes(db, user_id)
    audit.record(db, "admin.second_step_on", actor_id=user_id, target_type="user", target_id=user_id)
    await db.commit()
    return RecoveryCodesOut(recovery_codes=codes)


def _on(step: SecondStep | None) -> SecondStep | None:
    return step if step is not None and step.turned_on_at is not None else None


@router.post("/give", status_code=204)
async def give(body: CodeIn, viewer: AdminAccount, db: DbSession, settings: AppSettings) -> None:
    """Open the admin pages in this browser for twelve hours."""
    user_id = require_user_id(viewer)
    await _count(db, settings, user_id)
    await _accept(db, settings, viewer, _on(await _step(db, user_id)), body.code)
    await db.commit()


@router.post("/recovery-codes", response_model=RecoveryCodesOut)
async def replace_recovery_codes(
    body: CodeIn, viewer: AdminAccount, db: DbSession, settings: AppSettings
) -> RecoveryCodesOut:
    """Ten new codes; the old ones stop working."""
    user_id = require_user_id(viewer)
    await _count(db, settings, user_id)
    await _accept(db, settings, viewer, _on(await _step(db, user_id)), body.code)
    codes = await second_step.new_recovery_codes(db, user_id)
    audit.record(db, "admin.recovery_codes_replaced", actor_id=user_id, target_type="user", target_id=user_id)
    await db.commit()
    return RecoveryCodesOut(recovery_codes=codes)


@router.post("/turn-off", status_code=204)
async def turn_off(body: CodeIn, viewer: AdminAccount, db: DbSession, settings: AppSettings) -> None:
    """Also the way to a new phone: turn it off with a code, then set it up again."""
    user_id = require_user_id(viewer)
    await _count(db, settings, user_id)
    await _accept(db, settings, viewer, _on(await _step(db, user_id)), body.code)
    await second_step.remove(db, user_id)
    audit.record(db, "admin.second_step_off", actor_id=user_id, target_type="user", target_id=user_id)
    await db.commit()
