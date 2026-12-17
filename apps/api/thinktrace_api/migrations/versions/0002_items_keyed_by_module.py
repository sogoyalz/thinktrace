"""Key content items by module; accept every transcript-check status.

Written by hand: Alembic's autogenerate does not detect primary key changes.

- content_items: the key becomes (release_id, module_id, id). Slugs are unique within a module
  but not across modules ("greedy-coins" is a pressure scenario and a debugging challenge).
- attempts: the foreign key to content_items gains module_id; its lookup index too.
- item_progress, lesson_progress, bookmarks: module_id joins the key. These tables hold no rows
  before launch; on a database that has rows, the NOT NULL column cannot be added and the
  migration stops without changing anything.
- audio_clips.stt_status: allows the five statuses the transcript check writes.

Downgrading fails while two modules in one release share a slug, because the old key cannot
hold both rows; delete that release first.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-17
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | Sequence[str] | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OLD_STT = "stt_status IN ('PASS', 'REVIEW_REQUIRED')"
NEW_STT = (
    "stt_status IN ('PASS', 'PASS_WITH_MINOR_VARIATION', 'POSSIBLE_TECHNICAL_ERROR', "
    "'POSSIBLE_TRUNCATION', 'REVIEW_REQUIRED')"
)
PROGRESS_TABLES = ("item_progress", "lesson_progress", "bookmarks")


def upgrade() -> None:
    op.drop_constraint(op.f("ck_audio_clips_stt_status"), "audio_clips", type_="check")
    op.create_check_constraint(op.f("ck_audio_clips_stt_status"), "audio_clips", NEW_STT)

    op.drop_constraint(op.f("fk_attempts_release_id_item_id_content_items"), "attempts", type_="foreignkey")
    op.drop_index(op.f("ix_attempts_user_item"), table_name="attempts")

    op.drop_constraint(op.f("pk_content_items"), "content_items", type_="primary")
    op.create_primary_key(op.f("pk_content_items"), "content_items", ["release_id", "module_id", "id"])

    op.create_foreign_key(
        op.f("fk_attempts_release_id_module_id_item_id_content_items"),
        "attempts",
        "content_items",
        ["release_id", "module_id", "item_id"],
        ["release_id", "module_id", "id"],
        ondelete="RESTRICT",
    )
    op.create_index(
        op.f("ix_attempts_user_item"),
        "attempts",
        ["user_id", "module_id", "item_id", sa.literal_column("created_at DESC")],
        unique=False,
    )

    for table in PROGRESS_TABLES:
        op.add_column(table, sa.Column("module_id", sa.Text(), nullable=False))
        op.drop_constraint(op.f(f"pk_{table}"), table, type_="primary")
        op.create_primary_key(op.f(f"pk_{table}"), table, ["user_id", "module_id", "item_id"])


def downgrade() -> None:
    for table in PROGRESS_TABLES:
        op.drop_constraint(op.f(f"pk_{table}"), table, type_="primary")
        op.create_primary_key(op.f(f"pk_{table}"), table, ["user_id", "item_id"])
        op.drop_column(table, "module_id")

    op.drop_index(op.f("ix_attempts_user_item"), table_name="attempts")
    op.drop_constraint(op.f("fk_attempts_release_id_module_id_item_id_content_items"), "attempts", type_="foreignkey")

    op.drop_constraint(op.f("pk_content_items"), "content_items", type_="primary")
    op.create_primary_key(op.f("pk_content_items"), "content_items", ["release_id", "id"])

    op.create_index(
        op.f("ix_attempts_user_item"),
        "attempts",
        ["user_id", "item_id", sa.literal_column("created_at DESC")],
        unique=False,
    )
    op.create_foreign_key(
        op.f("fk_attempts_release_id_item_id_content_items"),
        "attempts",
        "content_items",
        ["release_id", "item_id"],
        ["release_id", "id"],
        ondelete="RESTRICT",
    )

    op.drop_constraint(op.f("ck_audio_clips_stt_status"), "audio_clips", type_="check")
    op.create_check_constraint(op.f("ck_audio_clips_stt_status"), "audio_clips", OLD_STT)
