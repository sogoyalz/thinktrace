"""Two more ways to check an answer, for problems about linked lists.

problems.check_mode: "linked-list" and "linked-cycle" make the runner build real nodes.

Revision ID: 0011
Revises: 0010
Create Date: 2026-12-19
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0011"
down_revision: str | Sequence[str] | None = "0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

BEFORE = "check_mode IN ('exact', 'unordered', 'sorted-groups', 'valid-pair', 'valid-topo')"
AFTER = (
    "check_mode IN ('exact', 'unordered', 'sorted-groups', 'valid-pair', 'valid-topo', 'linked-list', 'linked-cycle')"
)


def upgrade() -> None:
    op.drop_constraint(op.f("ck_problems_check_mode"), "problems", type_="check")
    op.create_check_constraint(op.f("ck_problems_check_mode"), "problems", AFTER)


def downgrade() -> None:
    """Fails, and changes nothing, while a content release uses the new checks: with them its
    problems could not be judged."""
    op.drop_constraint(op.f("ck_problems_check_mode"), "problems", type_="check")
    op.create_check_constraint(op.f("ck_problems_check_mode"), "problems", BEFORE)
