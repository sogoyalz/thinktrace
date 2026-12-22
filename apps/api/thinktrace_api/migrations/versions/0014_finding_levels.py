"""Feedback without scores: what was found in place of a rating.

findings.level. Results of the earlier rules keep their rating and have no level; they are not
shown any more, and asking for feedback again makes new ones.

Revision ID: 0014
Revises: 0013
Create Date: 2026-12-22
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0014"
down_revision: str | Sequence[str] | None = "0013"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

LEVEL = "ck_findings_level"


def upgrade() -> None:
    op.add_column("findings", sa.Column("level", sa.Text(), nullable=True))
    op.create_check_constraint(op.f(LEVEL), "findings", "level IN ('found', 'partly', 'conflict', 'not_observed')")


def downgrade() -> None:
    op.drop_constraint(op.f(LEVEL), "findings", type_="check")
    op.drop_column("findings", "level")
