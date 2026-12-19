"""Data export and how long recordings are kept (Step 21).

user_settings: the number of days recordings are kept, 0 for "until I delete them".
data_exports: whether the recordings are in it, and how big it is.

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-19
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0010"
down_revision: str | Sequence[str] | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "user_settings",
        sa.Column("recording_retention_days", sa.Integer(), server_default=sa.text("0"), nullable=False),
    )
    op.create_check_constraint(
        op.f("ck_user_settings_recording_retention_days"),
        "user_settings",
        "recording_retention_days IN (0, 30, 90, 180, 365)",
    )
    op.add_column(
        "data_exports", sa.Column("include_audio", sa.Boolean(), server_default=sa.text("false"), nullable=False)
    )
    op.add_column("data_exports", sa.Column("bytes", sa.BigInteger(), nullable=True))


def downgrade() -> None:
    op.drop_column("data_exports", "bytes")
    op.drop_column("data_exports", "include_audio")
    op.drop_constraint(op.f("ck_user_settings_recording_retention_days"), "user_settings", type_="check")
    op.drop_column("user_settings", "recording_retention_days")
