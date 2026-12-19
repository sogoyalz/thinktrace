"""What rule-based feedback needs (Step 15).

findings: its order, its kind, the module of the suggested drill, and a coaching line that shows
what the kind means. evaluations: when the input was last evaluated, so that a stored result used
again becomes the current one. Nothing wrote to either table before this step.

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-19
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008"
down_revision: str | Sequence[str] | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "evaluations",
        sa.Column("evaluated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.add_column("findings", sa.Column("position", sa.Integer(), nullable=False))
    op.add_column("findings", sa.Column("kind", sa.Text(), nullable=False))
    op.add_column("findings", sa.Column("suggested_module_id", sa.Text(), nullable=True))
    op.add_column("findings", sa.Column("coaching_id", sa.Text(), nullable=True))
    op.create_check_constraint(
        op.f("ck_findings_kind"),
        "findings",
        "kind IN ('observed-strength', 'observed-gap', 'unobserved', 'revision', 'snapshot')",
    )
    op.create_check_constraint(op.f("ck_findings_position_non_negative"), "findings", "position >= 0")


def downgrade() -> None:
    for column in ("coaching_id", "suggested_module_id", "kind", "position"):
        op.drop_column("findings", column)
    op.drop_column("evaluations", "evaluated_at")
