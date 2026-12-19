"""Recordings: the "processing" status and why a recording failed (Step 14).

Between the last chunk and a playable file, a job joins the chunks and checks them.

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | Sequence[str] | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _set_statuses(allowed: str) -> None:
    op.drop_constraint(op.f("ck_recordings_status"), "recordings", type_="check")
    op.create_check_constraint(op.f("ck_recordings_status"), "recordings", f"status IN ({allowed})")


def upgrade() -> None:
    _set_statuses("'uploading', 'processing', 'final', 'failed'")
    op.add_column("recordings", sa.Column("failure", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("recordings", "failure")
    op.execute("UPDATE recordings SET status = 'uploading' WHERE status = 'processing'")
    _set_statuses("'uploading', 'final', 'failed'")
