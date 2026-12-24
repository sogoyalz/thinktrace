"""Operations: jobs, clip reports, feature switches, audit log, rate limits and exports (section 5.5)."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import BigInteger, ForeignKey, Index, text
from sqlalchemy.orm import Mapped, mapped_column

from thinktrace_api.models.accounts import USER_FK
from thinktrace_api.models.base import Base, JsonObject, created_at, non_negative, one_of, updated_at, uuid_pk

JOB_STATUSES = ("queued", "running", "done", "failed", "cancelled")
CLIP_REPORT_REASONS = ("wrong_word", "quality", "other")
CLIP_REPORT_STATUSES = ("open", "resolved", "dismissed")
EXPORT_STATUSES = ("queued", "running", "ready", "failed", "expired")


class Job(Base):
    __tablename__ = "jobs"
    __table_args__ = (
        one_of("status", JOB_STATUSES),
        *non_negative("attempts"),
        # The worker's queue scan: SELECT ... WHERE status = 'queued' AND run_after <= now().
        Index("ix_jobs_queue", "run_after", postgresql_where=text("status = 'queued'")),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    kind: Mapped[str]
    status: Mapped[str] = mapped_column(server_default="queued")
    # The user the job belongs to, if any; only they (or the system) may read it.
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey(USER_FK, ondelete="CASCADE"), index=True)
    payload: Mapped[JsonObject] = mapped_column(server_default=text("'{}'::jsonb"))
    attempts: Mapped[int] = mapped_column(server_default=text("0"))
    max_attempts: Mapped[int] = mapped_column(server_default=text("3"))
    run_after: Mapped[datetime] = mapped_column(server_default=text("now()"))
    locked_by: Mapped[str | None]
    locked_at: Mapped[datetime | None]
    error_code: Mapped[str | None]
    # Safe to show: never a traceback, secret or user content.
    error_detail: Mapped[str | None]
    result: Mapped[JsonObject | None]
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()


class WorkerBeat(Base):
    """When a worker process was last seen. Each one writes its row every minute."""

    __tablename__ = "worker_beats"

    name: Mapped[str] = mapped_column(primary_key=True)
    started_at: Mapped[datetime] = mapped_column(server_default=text("now()"))
    seen_at: Mapped[datetime] = mapped_column(server_default=text("now()"))
    # Whether it can turn speech into text: switched on, and the model is there.
    speech_ready: Mapped[bool] = mapped_column(server_default=text("false"))


class ClipReport(Base):
    __tablename__ = "clip_reports"
    __table_args__ = (one_of("reason", CLIP_REPORT_REASONS), one_of("status", CLIP_REPORT_STATUSES))

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(USER_FK, ondelete="CASCADE"), index=True)
    asset_id: Mapped[str] = mapped_column(index=True)
    reason: Mapped[str]
    note: Mapped[str | None]
    status: Mapped[str] = mapped_column(server_default="open")
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()


class FeatureFlag(Base):
    """Runtime switches. `value` holds non-boolean settings such as SIGNUP_MODE."""

    __tablename__ = "feature_flags"

    key: Mapped[str] = mapped_column(primary_key=True)
    enabled: Mapped[bool] = mapped_column(server_default=text("false"))
    value: Mapped[str | None]
    description: Mapped[str | None]
    updated_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey(USER_FK, ondelete="SET NULL"), index=True)
    updated_at: Mapped[datetime] = updated_at()


class AuditEntry(Base):
    """Admin actions, logins and account deletions. Kept when the actor is deleted (SET NULL),
    and deleted by privacy/housekeeping.py after the days in the settings."""

    __tablename__ = "audit_log"
    __table_args__ = (Index("ix_audit_log_recent", text("created_at DESC")),)

    id: Mapped[uuid.UUID] = uuid_pk()
    actor_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey(USER_FK, ondelete="SET NULL"), index=True)
    action: Mapped[str]
    target_type: Mapped[str | None]
    target_id: Mapped[str | None]
    details: Mapped[JsonObject] = mapped_column(server_default=text("'{}'::jsonb"))
    created_at: Mapped[datetime] = created_at()


class RateLimitHit(Base):
    """Fixed-window counters for rate limits (auth/rate_limit.py). The key is an HMAC of the
    IP address or e-mail, never the value itself. Rows older than a day are deleted."""

    __tablename__ = "rate_limits"
    __table_args__ = (*non_negative("hits"), Index("ix_rate_limits_window_start", "window_start"))

    bucket: Mapped[str] = mapped_column(primary_key=True)
    key_hash: Mapped[str] = mapped_column(primary_key=True)
    window_start: Mapped[datetime] = mapped_column(primary_key=True)
    hits: Mapped[int] = mapped_column(server_default=text("0"))


class DataExport(Base):
    """A copy of a learner's data that they asked for (privacy/export.py)."""

    __tablename__ = "data_exports"
    __table_args__ = (one_of("status", EXPORT_STATUSES),)

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(USER_FK, ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(server_default="queued")
    include_audio: Mapped[bool] = mapped_column(server_default=text("false"))
    storage_key: Mapped[str | None]
    bytes: Mapped[int | None] = mapped_column(BigInteger)
    # When the file is deleted and the download stops working.
    expires_at: Mapped[datetime | None]
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()
