"""Feedback can say "you said this, and nobody checked it", which is neither praise nor a gap.

Revision ID: 0018
Revises: 0017
Create Date: 2026-12-24
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0018"
down_revision: str | Sequence[str] | None = "0017"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

LEVEL = "ck_findings_level"
BEFORE = "level IN ('found', 'partly', 'conflict', 'not_observed')"
AFTER = "level IN ('found', 'partly', 'unchecked', 'conflict', 'not_observed')"


def upgrade() -> None:
    op.drop_constraint(op.f(LEVEL), "findings", type_="check")
    op.create_check_constraint(op.f(LEVEL), "findings", AFTER)


def downgrade() -> None:
    # The earlier rules had no such level. "Not observed" is the only one that claims nothing.
    op.execute("UPDATE findings SET level = 'not_observed' WHERE level = 'unchecked'")
    op.drop_constraint(op.f(LEVEL), "findings", type_="check")
    op.create_check_constraint(op.f(LEVEL), "findings", BEFORE)
    # The version before knows "text" and "mic" only, and cannot list a session with anything else.
    op.execute(
        "UPDATE practice_sessions SET settings = jsonb_set(settings, '{answer_mode}', '\"mic\"') "
        "WHERE settings ->> 'answer_mode' = 'both'"
    )
