"""A learner's plan: what they prepare for, the date, and how often they practise. The weeks are
worked out from it and not stored.

Revision ID: 0021
Revises: 0020
Create Date: 2026-12-29
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0021"
down_revision: str | Sequence[str] | None = "0020"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NONE = sa.text("'{}'::text[]")


def upgrade() -> None:
    op.create_table(
        "practice_plans",
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("aim", sa.Text(), nullable=False),
        sa.Column("interview_on", sa.Date(), nullable=True),
        sa.Column("days_a_week", sa.Integer(), nullable=False),
        sa.Column("focus", sa.ARRAY(sa.Text()), server_default=NONE, nullable=False),
        sa.Column("ticked", sa.ARRAY(sa.Text()), server_default=NONE, nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("aim IN ('internship', 'new_grad', 'job', 'course')", name=op.f("ck_practice_plans_aim")),
        sa.CheckConstraint("days_a_week BETWEEN 1 AND 7", name=op.f("ck_practice_plans_days_a_week_range")),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_practice_plans_user_id_users"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_practice_plans")),
    )


def downgrade() -> None:
    op.drop_table("practice_plans")
