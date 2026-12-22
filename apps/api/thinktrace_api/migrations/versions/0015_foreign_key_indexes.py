"""An index for each foreign key that had none.

Without one, deleting a user, a problem or an audio group reads the whole table that points at it.

Revision ID: 0015
Revises: 0014
Create Date: 2026-12-22
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0015"
down_revision: str | Sequence[str] | None = "0014"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

INDEXES = {
    "ix_clip_reviews_reviewed_by": ("clip_reviews", ["reviewed_by"]),
    "ix_feature_flags_updated_by": ("feature_flags", ["updated_by"]),
    "ix_invites_created_by": ("invites", ["created_by"]),
    "ix_content_items_problem": ("content_items", ["release_id", "problem_id"]),
    "ix_content_items_audio_group": ("content_items", ["release_id", "audio_group_id"]),
}


def upgrade() -> None:
    for name, (table, columns) in INDEXES.items():
        op.create_index(name, table, columns)


def downgrade() -> None:
    for name, (table, _) in INDEXES.items():
        op.drop_index(name, table_name=table)
