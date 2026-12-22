"""Content tables (docs/WEBSITE_BUILD_PLAN.md, section 5.1). Filled only by the importer.

Every content row belongs to a release, so a new import can be staged next to the active one
and old practice sessions keep pointing at the content they used. Keys are therefore
(release_id, slug), and (release_id, module_id, slug) for content items. Deleting a release
deletes its content; a release that sessions or attempts point at cannot be deleted
(RESTRICT on those foreign keys).

The owner's listening review of a clip is kept in `clip_reviews`, keyed by asset id only, so
it survives re-imports.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import ARRAY, ForeignKey, ForeignKeyConstraint, Index, Text, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR
from sqlalchemy.orm import Mapped, MappedColumn, mapped_column

from thinktrace_api.models.base import Base, JsonList, JsonObject, created_at, non_negative, one_of, updated_at, uuid_pk

RELEASE_STATUSES = ("staged", "active", "retired")
DIFFICULTIES = ("easy", "medium", "hard")
CHECK_MODES = ("exact", "unordered", "sorted-groups", "valid-pair", "valid-topo", "linked-list", "linked-cycle")
TEST_KINDS = ("example", "edge")
MODULE_KINDS = (
    "knowledge",
    "resume",
    "behavioral",
    "system_design",
    "course",
    "algohear",
    "interviews",
    "exercises",
    "gym",
    "interruptions",
    "pressure",
    "debugging",
    "code_review",
    "consistency",
    "studio",
    "coaching",
)
ITEM_KINDS = (
    "question",
    "prompt",
    "topic",
    "chapter",
    "lesson",
    "interview",
    "exercise",
    "gym_exercise",
    "drill",
    "scenario",
    "challenge",
    "review",
    "comparison",
    "feedback_line",
)
# Statuses written by the transcript check (docs/automation/TRANSCRIPT_VERIFICATION.json).
# NULL means the clip has no recorded check.
STT_STATUSES = (
    "PASS",
    "PASS_WITH_MINOR_VARIATION",
    "POSSIBLE_TECHNICAL_ERROR",
    "POSSIBLE_TRUNCATION",
    "REVIEW_REQUIRED",
)
CLIP_REVIEW_STATUSES = ("unheard", "ok", "retake_wanted")

_RELEASE_FK = "content_releases.id"


def _release_fk() -> MappedColumn[Any]:
    return mapped_column(ForeignKey(_RELEASE_FK, ondelete="CASCADE"), primary_key=True)


class ContentRelease(Base):
    __tablename__ = "content_releases"
    __table_args__ = (
        one_of("status", RELEASE_STATUSES),
        UniqueConstraint("git_commit", "content_hash", postgresql_nulls_not_distinct=True),
        # At most one active release at a time.
        Index("ix_content_releases_one_active", "status", unique=True, postgresql_where=text("status = 'active'")),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    git_commit: Mapped[str | None]
    content_hash: Mapped[str]
    status: Mapped[str] = mapped_column(server_default="staged")
    counts: Mapped[JsonObject] = mapped_column(server_default=text("'{}'::jsonb"))
    imported_by: Mapped[str | None]
    # The audio budget as the repository's files gave it at import (content_import/budget.py).
    audio_budget: Mapped[JsonObject | None]
    activated_at: Mapped[datetime | None]
    created_at: Mapped[datetime] = created_at()


class Problem(Base):
    __tablename__ = "problems"
    __table_args__ = (one_of("difficulty", DIFFICULTIES), one_of("check_mode", CHECK_MODES))

    release_id: Mapped[uuid.UUID] = _release_fk()
    id: Mapped[str] = mapped_column(primary_key=True)
    version: Mapped[int]
    title: Mapped[str]
    topic: Mapped[str]
    topics: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default=text("'{}'::text[]"))
    difficulty: Mapped[str]
    function_name: Mapped[str]
    signature: Mapped[str]
    statement: Mapped[str]
    input_spec: Mapped[JsonObject]
    output_spec: Mapped[str]
    constraints: Mapped[JsonList]
    starter_code: Mapped[str]
    hints: Mapped[JsonList]
    approaches: Mapped[JsonList]
    edge_cases: Mapped[JsonList]
    follow_ups: Mapped[JsonList]
    learning_objectives: Mapped[JsonList]
    check_mode: Mapped[str]
    review_status: Mapped[str]
    # The full problem.json, for fields not broken out above (assumptions, correctness, ...).
    body: Mapped[JsonObject]


class ProblemTest(Base):
    __tablename__ = "problem_tests"
    __table_args__ = (
        ForeignKeyConstraint(["release_id", "problem_id"], ["problems.release_id", "problems.id"], ondelete="CASCADE"),
        one_of("kind", TEST_KINDS),
        *non_negative("position"),
    )

    release_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    problem_id: Mapped[str] = mapped_column(primary_key=True)
    case_id: Mapped[str] = mapped_column(primary_key=True)
    kind: Mapped[str]
    input: Mapped[JsonObject]
    expected: Mapped[Any] = mapped_column(JSONB)
    # "example" cases are shown to the learner; "edge" cases only run on submit.
    visible: Mapped[bool]
    position: Mapped[int]


class Rubric(Base):
    __tablename__ = "rubrics"
    __table_args__ = (
        ForeignKeyConstraint(["release_id", "problem_id"], ["problems.release_id", "problems.id"], ondelete="CASCADE"),
    )

    release_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    problem_id: Mapped[str] = mapped_column(primary_key=True)
    version: Mapped[int]
    levels: Mapped[JsonObject]
    criteria: Mapped[JsonList]
    common_mistakes: Mapped[JsonList]
    review_status: Mapped[str]


class Module(Base):
    __tablename__ = "modules"
    __table_args__ = (one_of("kind", MODULE_KINDS), *non_negative("position"))

    release_id: Mapped[uuid.UUID] = _release_fk()
    id: Mapped[str] = mapped_column(primary_key=True)
    kind: Mapped[str]
    title: Mapped[str]
    about: Mapped[str | None]
    position: Mapped[int]
    settings: Mapped[JsonObject] = mapped_column(server_default=text("'{}'::jsonb"))


class AudioGroup(Base):
    __tablename__ = "audio_groups"

    release_id: Mapped[uuid.UUID] = _release_fk()
    group_id: Mapped[str] = mapped_column(primary_key=True)
    title: Mapped[str]
    category: Mapped[str]
    sequence: Mapped[int]
    objective: Mapped[str | None]
    disclosure: Mapped[str | None]
    review_status: Mapped[str]


class ContentItem(Base):
    __tablename__ = "content_items"
    __table_args__ = (
        ForeignKeyConstraint(["release_id", "module_id"], ["modules.release_id", "modules.id"], ondelete="CASCADE"),
        # MATCH SIMPLE: a NULL problem_id or audio_group_id skips the check.
        ForeignKeyConstraint(["release_id", "problem_id"], ["problems.release_id", "problems.id"], ondelete="CASCADE"),
        ForeignKeyConstraint(
            ["release_id", "audio_group_id"], ["audio_groups.release_id", "audio_groups.group_id"], ondelete="CASCADE"
        ),
        one_of("kind", ITEM_KINDS),
        *non_negative("position"),
        Index("ix_content_items_module_order", "release_id", "module_id", "position"),
        Index("ix_content_items_problem", "release_id", "problem_id"),
        Index("ix_content_items_audio_group", "release_id", "audio_group_id"),
        Index("ix_content_items_search", "search", postgresql_using="gin"),
    )

    # Slugs are unique within a module, not across modules ("greedy-coins" is both a pressure
    # scenario and a debugging challenge), so the key includes the module.
    release_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    module_id: Mapped[str] = mapped_column(primary_key=True)
    id: Mapped[str] = mapped_column(primary_key=True)
    kind: Mapped[str]
    position: Mapped[int]
    title: Mapped[str]
    level: Mapped[str | None]
    problem_id: Mapped[str | None]
    # The full source object from the content file; every field is kept.
    body: Mapped[JsonObject]
    audio_group_id: Mapped[str | None]
    # Filled by the importer from the title, question or prompt text and key points.
    search: Mapped[Any | None] = mapped_column(TSVECTOR)


class AudioClip(Base):
    __tablename__ = "audio_clips"
    __table_args__ = (
        ForeignKeyConstraint(
            ["release_id", "group_id"], ["audio_groups.release_id", "audio_groups.group_id"], ondelete="CASCADE"
        ),
        one_of("stt_status", STT_STATUSES),
        *non_negative("position"),
        Index("ix_audio_clips_group_order", "release_id", "group_id", "position"),
    )

    release_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    asset_id: Mapped[str] = mapped_column(primary_key=True)
    group_id: Mapped[str]
    position: Mapped[int]
    speaker_role: Mapped[str]
    display_text: Mapped[str]
    duration_ms: Mapped[int | None]
    sha256: Mapped[str | None]
    storage_key: Mapped[str | None]
    rights_status: Mapped[str | None]
    stt_status: Mapped[str | None]


class ClipReview(Base):
    """The owner's listening review of a clip. Keyed by asset id alone so it survives imports;
    changed only from the admin dashboard."""

    __tablename__ = "clip_reviews"
    __table_args__ = (one_of("status", CLIP_REVIEW_STATUSES),)

    asset_id: Mapped[str] = mapped_column(primary_key=True)
    status: Mapped[str] = mapped_column(server_default="unheard")
    note: Mapped[str | None]
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()


class ReplayDemo(Base):
    __tablename__ = "replay_demos"
    __table_args__ = (*non_negative("duration_ms"),)

    release_id: Mapped[uuid.UUID] = _release_fk()
    id: Mapped[str] = mapped_column(primary_key=True)
    group_id: Mapped[str | None]
    problem_id: Mapped[str | None]
    category: Mapped[str]
    title: Mapped[str]
    duration_ms: Mapped[int]
    events: Mapped[JsonList]
    feedback: Mapped[JsonList]


class SimulatorPolicy(Base):
    __tablename__ = "simulator_policies"

    release_id: Mapped[uuid.UUID] = _release_fk()
    id: Mapped[str] = mapped_column(primary_key=True)
    body: Mapped[JsonObject]
