"""Question and drill attempts, progress and activity (docs/WEBSITE_BUILD_PLAN.md, 5.4).

Attempts point at the exact content release they answered (RESTRICT). Progress, lesson
position and bookmarks are keyed by (module_id, item slug) without a release, so they carry
over to new releases.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import CheckConstraint, ForeignKey, ForeignKeyConstraint, Index, text
from sqlalchemy.orm import Mapped, mapped_column

from thinktrace_api.models.accounts import USER_FK
from thinktrace_api.models.base import (
    Base,
    JsonObject,
    created_at,
    non_negative,
    one_of,
    rating_check,
    updated_at,
    uuid_pk,
)

ANSWER_MODES = ("typed", "spoken", "both")
PROGRESS_STATUSES = ("new", "seen", "practised", "confident")


class Attempt(Base):
    __tablename__ = "attempts"
    __table_args__ = (
        ForeignKeyConstraint(
            ["release_id", "module_id", "item_id"],
            ["content_items.release_id", "content_items.module_id", "content_items.id"],
            ondelete="RESTRICT",
        ),
        # For removing a content release: the database looks for answers that still use it.
        Index("ix_attempts_item", "release_id", "module_id", "item_id"),
        one_of("answer_mode", ANSWER_MODES),
        rating_check(),
        *non_negative("duration_ms"),
        Index("ix_attempts_user_item", "user_id", "module_id", "item_id", text("created_at DESC")),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(USER_FK, ondelete="CASCADE"))
    release_id: Mapped[uuid.UUID]
    module_id: Mapped[str]
    item_id: Mapped[str]
    answer_mode: Mapped[str]
    answer_text: Mapped[str | None]
    duration_ms: Mapped[int | None]
    # What they did in a drill besides their words: a choice, a list of findings, or code.
    response: Mapped[JsonObject | None]
    # Key points the learner ticked themselves.
    self_check: Mapped[JsonObject | None]
    # What the rule engine matched: key points, required concepts, misconceptions.
    auto_check: Mapped[JsonObject | None]
    rating: Mapped[int | None]
    created_at: Mapped[datetime] = created_at()


class ItemProgress(Base):
    """Spaced review per item (a simple SM-2 variant)."""

    __tablename__ = "item_progress"
    __table_args__ = (
        one_of("status", PROGRESS_STATUSES),
        rating_check("best_rating"),
        *non_negative("attempts_count", "interval_days"),
        CheckConstraint("ease >= 1.3", name="ease_minimum"),
        Index("ix_item_progress_due", "user_id", "next_review_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(USER_FK, ondelete="CASCADE"), primary_key=True)
    module_id: Mapped[str] = mapped_column(primary_key=True)
    item_id: Mapped[str] = mapped_column(primary_key=True)
    status: Mapped[str] = mapped_column(server_default="new")
    attempts_count: Mapped[int] = mapped_column(server_default=text("0"))
    best_rating: Mapped[int | None]
    last_attempt_at: Mapped[datetime | None]
    next_review_at: Mapped[datetime | None]
    interval_days: Mapped[float] = mapped_column(server_default=text("0"))
    ease: Mapped[float] = mapped_column(server_default=text("2.5"))
    updated_at: Mapped[datetime] = updated_at()


class LessonProgress(Base):
    __tablename__ = "lesson_progress"
    __table_args__ = (*non_negative("last_turn_index"),)

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(USER_FK, ondelete="CASCADE"), primary_key=True)
    module_id: Mapped[str] = mapped_column(primary_key=True)
    item_id: Mapped[str] = mapped_column(primary_key=True)
    last_turn_index: Mapped[int] = mapped_column(server_default=text("0"))
    completed_at: Mapped[datetime | None]
    updated_at: Mapped[datetime] = updated_at()


class Bookmark(Base):
    __tablename__ = "bookmarks"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(USER_FK, ondelete="CASCADE"), primary_key=True)
    module_id: Mapped[str] = mapped_column(primary_key=True)
    item_id: Mapped[str] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = created_at()


class DailyActivity(Base):
    """One row per user per local day; updated in the same transaction as the activity."""

    __tablename__ = "daily_activity"
    __table_args__ = (*non_negative("minutes", "attempts", "sessions"),)

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(USER_FK, ondelete="CASCADE"), primary_key=True)
    day: Mapped[date] = mapped_column(primary_key=True)
    minutes: Mapped[int] = mapped_column(server_default=text("0"))
    attempts: Mapped[int] = mapped_column(server_default=text("0"))
    sessions: Mapped[int] = mapped_column(server_default=text("0"))
