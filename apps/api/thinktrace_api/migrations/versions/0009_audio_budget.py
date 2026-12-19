"""The audio budget read from the repository's files when content is imported (Step 18).

It is for the admin pages only and is not part of the content, so it does not change a
release's hash. NULL when the files were not there.

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-19
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0009"
down_revision: str | Sequence[str] | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("content_releases", sa.Column("audio_budget", postgresql.JSONB(), nullable=True))


def downgrade() -> None:
    op.drop_column("content_releases", "audio_budget")
