"""Users and accounts (docs/WEBSITE_BUILD_PLAN.md, section 5.2).

Secrets are never stored: session tokens, email tokens and invite codes are kept only as
SHA-256 hashes, and passwords as argon2id hashes (Step 5). Deleting a user deletes every row
they own (ON DELETE CASCADE); audit entries and admin references are kept but unlinked
(SET NULL).
"""

from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import ARRAY, BigInteger, CheckConstraint, ForeignKey, Index, Text, text
from sqlalchemy.dialects.postgresql import CITEXT
from sqlalchemy.orm import Mapped, mapped_column

from thinktrace_api.models.base import Base, created_at, one_of, updated_at, uuid_pk

ROLES = ("learner", "admin")
USER_STATUSES = ("active", "suspended", "deleted")
EMAIL_TOKEN_PURPOSES = ("verify", "reset", "change_email")
THEMES = ("system", "light", "dark")
KEYBINDINGS = ("default", "vim", "emacs")
CONSENT_KINDS = ("terms", "privacy", "recording", "transcription")
# Why the learner is here, chosen during onboarding (Step 7).
GOALS = ("job_search", "school", "curiosity")
# How many days recordings are kept; 0 means until the learner deletes them.
RETENTION_DAYS = (0, 30, 90, 180, 365)
# What a practice plan prepares for (plan/builder.py).
PLAN_AIMS = ("internship", "new_grad", "job", "course")

USER_FK = "users.id"


class User(Base):
    __tablename__ = "users"
    __table_args__ = (one_of("role", ROLES), one_of("status", USER_STATUSES))

    id: Mapped[uuid.UUID] = uuid_pk()
    email: Mapped[str] = mapped_column(CITEXT, unique=True)
    # None for somebody who only signs in with Google. A password reset gives them one.
    password_hash: Mapped[str | None]
    display_name: Mapped[str]
    role: Mapped[str] = mapped_column(server_default="learner")
    status: Mapped[str] = mapped_column(server_default="active")
    email_verified_at: Mapped[datetime | None]
    last_login_at: Mapped[datetime | None]
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()


class GoogleAccount(Base):
    """Which Google account opens which account here. At most one each way."""

    __tablename__ = "google_accounts"

    # Google's own number for the account ("sub"): it stays when the address changes.
    subject: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(USER_FK, ondelete="CASCADE"), unique=True)
    created_at: Mapped[datetime] = created_at()


class AuthSession(Base):
    __tablename__ = "auth_sessions"

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(USER_FK, ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(unique=True)
    expires_at: Mapped[datetime]
    last_seen_at: Mapped[datetime] = mapped_column(server_default=text("now()"))
    ip_hash: Mapped[str | None]
    user_agent: Mapped[str | None]
    revoked_at: Mapped[datetime | None]
    # When a code from the owner's phone was last given in this browser (auth/second_step.py).
    second_step_at: Mapped[datetime | None]
    created_at: Mapped[datetime] = created_at()


class SecondStep(Base):
    """An administrator's authenticator app. The key is not here: only what it is made from,
    together with SESSION_SECRET (auth/second_step.py)."""

    __tablename__ = "second_steps"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(USER_FK, ondelete="CASCADE"), primary_key=True)
    key_salt: Mapped[str]
    # The half minute of the last code that was taken: that one and those before work no more.
    last_timecode: Mapped[int] = mapped_column(BigInteger, server_default=text("0"))
    # None until a first code proved that the app has the key.
    turned_on_at: Mapped[datetime | None]
    created_at: Mapped[datetime] = created_at()


class RecoveryCode(Base):
    """Stands in once for the phone. Kept only as a hash."""

    __tablename__ = "recovery_codes"

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(USER_FK, ondelete="CASCADE"), index=True)
    code_hash: Mapped[str] = mapped_column(unique=True)
    used_at: Mapped[datetime | None]
    created_at: Mapped[datetime] = created_at()


class EmailToken(Base):
    __tablename__ = "email_tokens"
    __table_args__ = (
        one_of("purpose", EMAIL_TOKEN_PURPOSES),
        CheckConstraint("(purpose = 'change_email') = (new_email IS NOT NULL)", name="new_email_for_a_change"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(USER_FK, ondelete="CASCADE"), index=True)
    purpose: Mapped[str]
    token_hash: Mapped[str] = mapped_column(unique=True)
    # The address a "change_email" link moves the account to.
    new_email: Mapped[str | None] = mapped_column(CITEXT)
    expires_at: Mapped[datetime]
    used_at: Mapped[datetime | None]
    created_at: Mapped[datetime] = created_at()


class Invite(Base):
    __tablename__ = "invites"
    __table_args__ = (
        CheckConstraint("max_uses > 0", name="max_uses_positive"),
        CheckConstraint("uses >= 0 AND uses <= max_uses", name="uses_within_max"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    code_hash: Mapped[str] = mapped_column(unique=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey(USER_FK, ondelete="SET NULL"), index=True)
    max_uses: Mapped[int] = mapped_column(server_default=text("1"))
    uses: Mapped[int] = mapped_column(server_default=text("0"))
    expires_at: Mapped[datetime | None]
    created_at: Mapped[datetime] = created_at()


class UserSettings(Base):
    __tablename__ = "user_settings"
    __table_args__ = (
        one_of("theme", THEMES),
        one_of("keybindings", KEYBINDINGS),
        one_of("goal", GOALS),
        CheckConstraint("playback_rate BETWEEN 0.5 AND 2.0", name="playback_rate_range"),
        CheckConstraint("editor_font_size BETWEEN 10 AND 32", name="editor_font_size_range"),
        CheckConstraint("daily_goal_minutes BETWEEN 0 AND 240", name="daily_goal_minutes_range"),
        CheckConstraint(f"recording_retention_days IN {RETENTION_DAYS}", name="recording_retention_days"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(USER_FK, ondelete="CASCADE"), primary_key=True)
    audio_enabled: Mapped[bool] = mapped_column(server_default=text("true"))
    playback_rate: Mapped[float] = mapped_column(server_default=text("1.0"))
    captions_on: Mapped[bool] = mapped_column(server_default=text("true"))
    text_only_mode: Mapped[bool] = mapped_column(server_default=text("false"))
    theme: Mapped[str] = mapped_column(server_default="system")
    reduced_motion: Mapped[bool] = mapped_column(server_default=text("false"))
    editor_font_size: Mapped[int] = mapped_column(server_default=text("14"))
    keybindings: Mapped[str] = mapped_column(server_default="default")
    daily_goal_minutes: Mapped[int] = mapped_column(server_default=text("15"))
    timezone: Mapped[str] = mapped_column(server_default="UTC")
    goal: Mapped[str | None]
    recording_retention_days: Mapped[int] = mapped_column(server_default=text("0"))
    # Set when the learner finishes onboarding; until then the web app offers it after sign-in.
    onboarded_at: Mapped[datetime | None]
    updated_at: Mapped[datetime] = updated_at()


class PracticePlan(Base):
    """What the learner prepares for and by when. The weeks are worked out from it each time
    (plan/builder.py) and never stored, so they always fit the content and what is done."""

    __tablename__ = "practice_plans"
    __table_args__ = (
        one_of("aim", PLAN_AIMS),
        CheckConstraint("days_a_week BETWEEN 1 AND 7", name="days_a_week_range"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(USER_FK, ondelete="CASCADE"), primary_key=True)
    aim: Mapped[str]
    # None while no date is known.
    interview_on: Mapped[date | None]
    days_a_week: Mapped[int]
    focus: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default=text("'{}'::text[]"))
    # What the learner ticked off outside the site, such as their resume.
    ticked: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default=text("'{}'::text[]"))
    # What was done before then is not planned again.
    started_at: Mapped[datetime] = mapped_column(server_default=text("now()"))
    updated_at: Mapped[datetime] = updated_at()


class Consent(Base):
    __tablename__ = "consents"
    __table_args__ = (one_of("kind", CONSENT_KINDS), Index("ix_consents_user_kind", "user_id", "kind"))

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(USER_FK, ondelete="CASCADE"))
    kind: Mapped[str]
    version: Mapped[str]
    granted_at: Mapped[datetime] = mapped_column(server_default=text("now()"))
    revoked_at: Mapped[datetime | None]
