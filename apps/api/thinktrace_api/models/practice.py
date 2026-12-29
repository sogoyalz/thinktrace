"""Practice sessions, recordings, transcripts and feedback (docs/WEBSITE_BUILD_PLAN.md, 5.3).

A session's event log is append-only: `session_events` is the record, and `code_snapshots`
and `runs` are materialised from it for fast replay. Event types are checked by the API
against packages/contracts/session-events.schema.json (Step 9), not by a database CHECK, so a
new event type does not need a migration.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, ForeignKeyConstraint, Index, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from thinktrace_api.models.accounts import USER_FK
from thinktrace_api.models.base import (
    Base,
    JsonList,
    JsonObject,
    created_at,
    non_negative,
    one_of,
    rating_check,
    updated_at,
    uuid_pk,
)

SESSION_MODES = ("practice", "simulator", "explain_only", "debug")
FOLLOW_UP_DEPTHS = ("light", "standard", "deep")
SESSION_STATUSES = (
    "draft",
    "active",
    "finalizing",
    "recorded",
    "transcribing",
    "review_ready",
    "evaluating",
    "complete",
    "abandoned",
)
RUN_KINDS = ("run", "submit")
RUN_STATUSES = ("pass", "fail", "error", "timeout")
# uploading: chunks are arriving; processing: a job is joining and checking them; final: ready to
# play; failed: `failure` says why.
RECORDING_STATUSES = ("uploading", "processing", "final", "failed")
TRANSCRIPT_SOURCES = ("asr", "typed", "corrected")
# As in content/coaching/feedback.json, where "snapshot" is also one.
FINDING_KINDS = ("observed-strength", "observed-gap", "unobserved", "revision", "snapshot")
FINDING_LEVELS = ("found", "partly", "unchecked", "conflict", "not_observed")
DISPUTE_STATUSES = ("none", "open", "accepted", "rejected")

MAX_SNAPSHOT_BYTES = 65_536
SESSION_FK = "practice_sessions.id"


class PracticeSession(Base):
    __tablename__ = "practice_sessions"
    __table_args__ = (
        # RESTRICT: a release that sessions used cannot be deleted.
        ForeignKeyConstraint(["release_id", "problem_id"], ["problems.release_id", "problems.id"], ondelete="RESTRICT"),
        one_of("mode", SESSION_MODES),
        one_of("status", SESSION_STATUSES),
        one_of("follow_ups", FOLLOW_UP_DEPTHS),
        *non_negative("duration_ms", "final_revision", "event_count", "event_bytes"),
        # For removing a content release: the database looks for sessions that still use it.
        Index("ix_practice_sessions_problem", "release_id", "problem_id"),
        Index("ix_practice_sessions_user_recent", "user_id", text("created_at DESC")),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(USER_FK, ondelete="CASCADE"))
    mode: Mapped[str]
    release_id: Mapped[uuid.UUID]
    problem_id: Mapped[str]
    problem_version: Mapped[int]
    status: Mapped[str] = mapped_column(server_default="draft")
    started_at: Mapped[datetime | None]
    ended_at: Mapped[datetime | None]
    duration_ms: Mapped[int | None]
    final_revision: Mapped[int | None]
    final_sha256: Mapped[str | None]
    submitted: Mapped[bool] = mapped_column(server_default=text("false"))
    # The setup page's choices (answer mode, timer, hint level, debug challenge); see routers/sessions.py.
    # A new choice gets a column of its own: versions up to 0.9.0 refuse a key they do not know here,
    # so after going back to one of them the learner's sessions could not be read.
    settings: Mapped[JsonObject] = mapped_column(server_default=text("'{}'::jsonb"))
    # Mock interviews: how many questions about the learner's own words. None: as many as usual.
    follow_ups: Mapped[str | None]
    # How much the event log holds: kept here so that the limits need not count the log each time.
    event_count: Mapped[int] = mapped_column(server_default=text("0"))
    event_bytes: Mapped[int] = mapped_column(BigInteger, server_default=text("0"))
    result_summary: Mapped[JsonObject | None]
    client_info: Mapped[JsonObject | None]
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()


class SessionEvent(Base):
    __tablename__ = "session_events"
    __table_args__ = (
        UniqueConstraint("session_id", "seq"),
        *non_negative("seq", "t_ms"),
        Index("ix_session_events_timeline", "session_id", "t_ms", "seq"),
    )

    # The client's event_id, so a retried batch is recognised as the same event.
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(SESSION_FK, ondelete="CASCADE"))
    seq: Mapped[int]
    t_ms: Mapped[int] = mapped_column(BigInteger)
    type: Mapped[str]
    payload: Mapped[JsonObject]
    digest: Mapped[str]
    created_at: Mapped[datetime] = created_at()


class CodeSnapshot(Base):
    __tablename__ = "code_snapshots"
    __table_args__ = (
        *non_negative("revision", "t_ms"),
        CheckConstraint(f"octet_length(source) <= {MAX_SNAPSHOT_BYTES}", name="source_size"),
    )

    session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(SESSION_FK, ondelete="CASCADE"), primary_key=True)
    revision: Mapped[int] = mapped_column(primary_key=True)
    t_ms: Mapped[int] = mapped_column(BigInteger)
    sha256: Mapped[str]
    source: Mapped[str]
    created_at: Mapped[datetime] = created_at()


class Run(Base):
    __tablename__ = "runs"
    __table_args__ = (
        UniqueConstraint("session_id", "client_run_id"),
        one_of("kind", RUN_KINDS),
        one_of("status", RUN_STATUSES),
        *non_negative("revision", "passed", "total", "elapsed_ms", "t_ms"),
        CheckConstraint("passed <= total", name="passed_within_total"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(SESSION_FK, ondelete="CASCADE"))
    client_run_id: Mapped[str]
    revision: Mapped[int]
    kind: Mapped[str]
    status: Mapped[str]
    passed: Mapped[int]
    total: Mapped[int]
    results: Mapped[JsonList]
    elapsed_ms: Mapped[int]
    runner_version: Mapped[str]
    t_ms: Mapped[int] = mapped_column(BigInteger)
    created_at: Mapped[datetime] = created_at()


class Recording(Base):
    """Audio the learner recorded, for a practice session or for one answer (attempt)."""

    __tablename__ = "recordings"
    __table_args__ = (
        CheckConstraint("num_nonnulls(session_id, attempt_id) = 1", name="one_owner"),
        one_of("status", RECORDING_STATUSES),
        *non_negative("segment_no", "bytes", "duration_ms"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(USER_FK, ondelete="CASCADE"), index=True)
    session_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey(SESSION_FK, ondelete="CASCADE"), index=True)
    attempt_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("attempts.id", ondelete="CASCADE"), index=True)
    segment_no: Mapped[int] = mapped_column(server_default=text("0"))
    storage_key: Mapped[str | None]
    mime: Mapped[str]
    bytes: Mapped[int] = mapped_column(BigInteger, server_default=text("0"))
    sha256: Mapped[str | None]
    duration_ms: Mapped[int | None]
    status: Mapped[str] = mapped_column(server_default="uploading")
    # A short code, when status is "failed": see recordings/finalize.py.
    failure: Mapped[str | None]
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()


class RecordingChunk(Base):
    __tablename__ = "recording_chunks"
    __table_args__ = (*non_negative("idx", "bytes"),)

    recording_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("recordings.id", ondelete="CASCADE"), primary_key=True)
    idx: Mapped[int] = mapped_column(primary_key=True)
    bytes: Mapped[int]
    sha256: Mapped[str]
    created_at: Mapped[datetime] = created_at()


class Transcript(Base):
    __tablename__ = "transcripts"
    __table_args__ = (
        UniqueConstraint("recording_id", "revision"),
        one_of("source", TRANSCRIPT_SOURCES),
        *non_negative("revision"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    recording_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("recordings.id", ondelete="CASCADE"))
    revision: Mapped[int]
    source: Mapped[str]
    engine: Mapped[str | None]
    engine_version: Mapped[str | None]
    created_at: Mapped[datetime] = created_at()


class TranscriptSegment(Base):
    __tablename__ = "transcript_segments"
    __table_args__ = (
        *non_negative("start_ms"),
        CheckConstraint("end_ms >= start_ms", name="end_after_start"),
        CheckConstraint("confidence IS NULL OR confidence BETWEEN 0 AND 1", name="confidence_range"),
        Index("ix_transcript_segments_order", "transcript_id", "start_ms"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    transcript_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("transcripts.id", ondelete="CASCADE"))
    start_ms: Mapped[int] = mapped_column(BigInteger)
    end_ms: Mapped[int] = mapped_column(BigInteger)
    text: Mapped[str]
    corrected_text: Mapped[str | None]
    confidence: Mapped[float | None]
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()


class Evaluation(Base):
    """Feedback for one session or one attempt. The same input digest reuses the stored result."""

    __tablename__ = "evaluations"
    __table_args__ = (
        CheckConstraint("num_nonnulls(session_id, attempt_id) = 1", name="one_subject"),
        UniqueConstraint("session_id", "attempt_id", "engine", "input_digest", postgresql_nulls_not_distinct=True),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    session_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey(SESSION_FK, ondelete="CASCADE"), index=True)
    attempt_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("attempts.id", ondelete="CASCADE"), index=True)
    rubric_version: Mapped[int | None]
    engine: Mapped[str]
    input_digest: Mapped[str]
    output: Mapped[JsonObject]
    created_at: Mapped[datetime] = created_at()
    # The last time this input was evaluated. The subject's newest is its current feedback.
    evaluated_at: Mapped[datetime] = mapped_column(server_default=text("now()"))


class Finding(Base):
    __tablename__ = "findings"
    __table_args__ = (
        rating_check(),
        one_of("dispute_status", DISPUTE_STATUSES),
        one_of("kind", FINDING_KINDS),
        one_of("level", FINDING_LEVELS),
        *non_negative("position"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    evaluation_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("evaluations.id", ondelete="CASCADE"), index=True)
    # Its place among the evaluation's findings.
    position: Mapped[int]
    # A rubric criterion for a session, or one of the item's lists for an attempt.
    criterion_id: Mapped[str]
    kind: Mapped[str]
    # What was found, never a grade (feedback/session_rules.py). NULL in results of rules-v1.
    level: Mapped[str | None]
    # Only in results of rules-v1, which are kept and not shown.
    rating: Mapped[int | None]
    evidence: Mapped[JsonList] = mapped_column(server_default=text("'[]'::jsonb"))
    explanation: Mapped[str]
    # A drill to try next, in the session's content release.
    suggested_module_id: Mapped[str | None]
    suggested_item_id: Mapped[str | None]
    # A coaching line that shows what feedback like this means, in the same release.
    coaching_id: Mapped[str | None]
    dispute_status: Mapped[str] = mapped_column(server_default="none")
    dispute_reason: Mapped[str | None]
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()
