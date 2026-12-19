"""The signed-in user's own account: settings, onboarding, consents and deleting the account
(section 6).

Deleting the account also deletes its recordings' files, in a background job. Data export
(POST /me/export, GET /me/exports/{id}) arrives in Step 21.
"""

from __future__ import annotations

import uuid
import zoneinfo
from datetime import datetime
from functools import lru_cache
from typing import Annotated, Literal, Self

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api import audit
from thinktrace_api.auth import rate_limit as limits
from thinktrace_api.auth.passwords import MAX_LENGTH, verify_password
from thinktrace_api.auth.sessions import clear_session_cookie, now
from thinktrace_api.db import DbSession
from thinktrace_api.deps import AppSettings
from thinktrace_api.errors import AppError
from thinktrace_api.jobs.queue import delete_files
from thinktrace_api.models import AuditEntry, Consent, User, UserSettings
from thinktrace_api.recordings import user_prefix
from thinktrace_api.viewer import SignedIn, require_user_id

router = APIRouter(prefix="/me", tags=["account"])

Theme = Literal["system", "light", "dark"]
Keybindings = Literal["default", "vim", "emacs"]
ConsentKind = Literal["terms", "privacy", "recording", "transcription"]
Goal = Literal["job_search", "school", "curiosity"]
ConsentVersion = Annotated[str, Field(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9._-]+$")]
# Withdrawing consent to the terms or privacy notice means leaving: delete the account instead.
WITHDRAWABLE = frozenset({"recording", "transcription"})


@lru_cache(maxsize=1)
def _time_zones() -> frozenset[str]:
    return frozenset(zoneinfo.available_timezones())


def _check_zone(value: str | None) -> str | None:
    if value is not None and value not in _time_zones():
        raise ValueError("Unknown time zone; use a name such as Europe/London")
    return value


class SettingsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    audio_enabled: bool
    playback_rate: float
    captions_on: bool
    text_only_mode: bool
    theme: Theme
    reduced_motion: bool
    editor_font_size: int
    keybindings: Keybindings
    daily_goal_minutes: int
    timezone: str
    goal: Goal | None
    onboarded_at: datetime | None


class SettingsPatch(BaseModel):
    """Only the fields sent are changed."""

    model_config = ConfigDict(extra="forbid")

    audio_enabled: bool | None = None
    playback_rate: float | None = Field(default=None, ge=0.5, le=2.0)
    captions_on: bool | None = None
    text_only_mode: bool | None = None
    theme: Theme | None = None
    reduced_motion: bool | None = None
    editor_font_size: int | None = Field(default=None, ge=10, le=32)
    keybindings: Keybindings | None = None
    daily_goal_minutes: int | None = Field(default=None, ge=0, le=240)
    timezone: str | None = Field(default=None, max_length=64)
    goal: Goal | None = None

    @field_validator("timezone")
    @classmethod
    def _known_zone(cls, value: str | None) -> str | None:
        return _check_zone(value)

    @model_validator(mode="after")
    def _no_nulls(self) -> Self:
        if any(getattr(self, name) is None for name in self.model_fields_set):
            raise ValueError("Leave a setting out instead of sending null")
        return self


class OnboardingIn(BaseModel):
    """The answers from the onboarding page, saved together."""

    model_config = ConfigDict(extra="forbid")

    goal: Goal
    daily_goal_minutes: int = Field(ge=0, le=240)
    # True: the learner types their answers; False: they speak them.
    text_only_mode: bool
    # The browser's time zone, so "today" in the daily goal is the learner's day.
    timezone: str | None = Field(default=None, max_length=64)
    # The version of the recording notice the learner agreed to, or None if they did not.
    recording_consent_version: ConsentVersion | None = None

    @field_validator("timezone")
    @classmethod
    def _known_zone(cls, value: str | None) -> str | None:
        return _check_zone(value)


class ConsentIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: ConsentKind
    version: ConsentVersion
    granted: bool = True


class ConsentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    kind: ConsentKind
    version: str
    granted_at: datetime


class DeleteAccountIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    password: str = Field(min_length=1, max_length=MAX_LENGTH)


async def _settings_row(db: AsyncSession, user_id: uuid.UUID) -> UserSettings:
    row = await db.get(UserSettings, user_id)
    if row is None:  # e.g. an admin made with the command line
        row = UserSettings(user_id=user_id)
        db.add(row)
        await db.flush()
        await db.refresh(row)
    return row


async def _active_consents(db: AsyncSession, user_id: uuid.UUID) -> list[ConsentOut]:
    rows = await db.scalars(
        select(Consent)
        .where(Consent.user_id == user_id, Consent.revoked_at.is_(None))
        .order_by(Consent.kind, Consent.granted_at.desc())
    )
    latest: dict[str, Consent] = {}
    for row in rows:
        latest.setdefault(row.kind, row)
    return [ConsentOut.model_validate(row) for row in latest.values()]


@router.get("/settings", response_model=SettingsOut)
async def get_settings(viewer: SignedIn, db: DbSession) -> SettingsOut:
    row = await _settings_row(db, require_user_id(viewer))
    await db.commit()
    return SettingsOut.model_validate(row)


@router.patch("/settings", response_model=SettingsOut)
async def patch_settings(body: SettingsPatch, viewer: SignedIn, db: DbSession) -> SettingsOut:
    row = await _settings_row(db, require_user_id(viewer))
    for name, value in body.model_dump(exclude_unset=True).items():
        setattr(row, name, value)
    await db.commit()
    await db.refresh(row)
    return SettingsOut.model_validate(row)


@router.post("/onboarding", response_model=SettingsOut)
async def finish_onboarding(body: OnboardingIn, viewer: SignedIn, db: DbSession) -> SettingsOut:
    """Save the onboarding answers and the recording consent (if given) in one transaction, and
    mark onboarding as done. Sending it again changes the answers and keeps the first date."""
    user_id = require_user_id(viewer)
    row = await _settings_row(db, user_id)
    row.goal = body.goal
    row.daily_goal_minutes = body.daily_goal_minutes
    row.text_only_mode = body.text_only_mode
    if body.timezone is not None:
        row.timezone = body.timezone
    if row.onboarded_at is None:
        row.onboarded_at = now()
    if body.recording_consent_version is not None:
        await _grant(db, user_id, "recording", body.recording_consent_version)
    audit.record(
        db,
        "account.onboarded",
        actor_id=user_id,
        target_type="user",
        target_id=user_id,
        details={"goal": body.goal, "text_only": body.text_only_mode},
    )
    await db.commit()
    await db.refresh(row)
    return SettingsOut.model_validate(row)


async def _grant(db: AsyncSession, user_id: uuid.UUID, kind: str, version: str) -> None:
    """Record consent to one version, unless it is already in force."""
    active = Consent.user_id == user_id, Consent.kind == kind, Consent.revoked_at.is_(None)
    existing = await db.scalar(select(Consent.id).where(*active, Consent.version == version))
    if existing is not None:
        return
    db.add(Consent(user_id=user_id, kind=kind, version=version))
    audit.record(
        db,
        "account.consent_given",
        actor_id=user_id,
        target_type="user",
        target_id=user_id,
        details={"kind": kind, "version": version},
    )


@router.get("/consents", response_model=list[ConsentOut])
async def list_consents(viewer: SignedIn, db: DbSession) -> list[ConsentOut]:
    return await _active_consents(db, require_user_id(viewer))


@router.post("/consents", response_model=list[ConsentOut])
async def change_consent(body: ConsentIn, viewer: SignedIn, db: DbSession) -> list[ConsentOut]:
    """Give consent (to a version), or withdraw consent to recording or transcription.
    Returns the consents in force afterwards."""
    user_id = require_user_id(viewer)
    if body.granted:
        await _grant(db, user_id, body.kind, body.version)
    else:
        if body.kind not in WITHDRAWABLE:
            raise AppError(
                422,
                "consent_required",
                "The terms and privacy notice are needed to use ThinkTrace. To withdraw, delete your account.",
            )
        active = Consent.user_id == user_id, Consent.kind == body.kind, Consent.revoked_at.is_(None)
        await db.execute(update(Consent).where(*active).values(revoked_at=now()))
        audit.record(
            db,
            "account.consent_withdrawn",
            actor_id=user_id,
            target_type="user",
            target_id=user_id,
            details={"kind": body.kind},
        )
    await db.commit()
    return await _active_consents(db, user_id)


@router.delete("", status_code=204)
async def delete_account(
    body: DeleteAccountIn, request: Request, response: Response, viewer: SignedIn, db: DbSession, settings: AppSettings
) -> None:
    """Delete the account and everything it owns, after checking the password again."""
    user_id = require_user_id(viewer)
    await limits.count_and_check(db, settings, (limits.DELETE_ACCOUNT_PER_USER, str(user_id)))
    user = await db.get(User, user_id)
    matches, _ = await verify_password(user.password_hash if user else None, body.password)
    if user is None or not matches:
        raise AppError(403, "wrong_password", "The password is not right.")
    # Rows the user owns go with ON DELETE CASCADE. Audit entries stay, but no longer point at
    # the account: actor_id is unlinked by the foreign key, target_id here.
    await db.execute(
        update(AuditEntry)
        .where(AuditEntry.target_type == "user", AuditEntry.target_id == str(user_id))
        .values(target_id=None)
    )
    await db.execute(delete(User).where(User.id == user_id))
    delete_files(db, user_prefix(user_id))
    audit.record(db, "account.deleted")
    await db.commit()
    clear_session_cookie(response, settings)
