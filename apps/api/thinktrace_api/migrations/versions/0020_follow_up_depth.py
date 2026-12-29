"""How many questions about their own words a learner chose for a mock interview, in a column of its
own. It was among the session's settings for a day, where versions from before it refuse to read a
session: going back to one of them would have hidden the learner's whole history.

Revision ID: 0020
Revises: 0019
Create Date: 2026-12-29
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0020"
down_revision: str | Sequence[str] | None = "0019"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DEPTH = "ck_practice_sessions_follow_ups"


def upgrade() -> None:
    op.add_column("practice_sessions", sa.Column("follow_ups", sa.Text(), nullable=True))
    op.create_check_constraint(op.f(DEPTH), "practice_sessions", "follow_ups IN ('light', 'standard', 'deep')")
    op.execute(
        "UPDATE practice_sessions SET follow_ups = settings->>'follow_ups', settings = settings - 'follow_ups' "
        "WHERE settings ? 'follow_ups'"
    )


def downgrade() -> None:
    op.execute(
        "UPDATE practice_sessions SET settings = settings || jsonb_build_object('follow_ups', follow_ups) "
        "WHERE follow_ups IS NOT NULL"
    )
    op.drop_column("practice_sessions", "follow_ups")
