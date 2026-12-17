"""Add user_settings.goal and user_settings.onboarded_at for the onboarding page (Step 7).

Both are nullable: accounts made before onboarding existed have neither, and the web app
offers onboarding to anyone whose onboarded_at is empty.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-17
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | Sequence[str] | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("user_settings", sa.Column("goal", sa.Text(), nullable=True))
    op.add_column("user_settings", sa.Column("onboarded_at", sa.DateTime(timezone=True), nullable=True))
    op.create_check_constraint(
        op.f("ck_user_settings_goal"), "user_settings", "goal IN ('job_search', 'school', 'curiosity')"
    )


def downgrade() -> None:
    op.drop_constraint(op.f("ck_user_settings_goal"), "user_settings", type_="check")
    op.drop_column("user_settings", "onboarded_at")
    op.drop_column("user_settings", "goal")
