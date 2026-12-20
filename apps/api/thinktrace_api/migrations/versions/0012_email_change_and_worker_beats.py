"""Changing the e-mail address, seeing whether the worker runs, and three missing indexes.

email_tokens: the purpose "change_email" and the address it moves the account to.
worker_beats: when each worker process was last seen.
Indexes for foreign keys that had none, so that deleting what they point to stays quick.

Revision ID: 0012
Revises: 0011
Create Date: 2026-12-19
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0012"
down_revision: str | Sequence[str] | None = "0011"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

PURPOSE = "ck_email_tokens_purpose"
NEW_EMAIL = "ck_email_tokens_new_email_for_a_change"


def upgrade() -> None:
    op.add_column("email_tokens", sa.Column("new_email", postgresql.CITEXT(), nullable=True))
    op.drop_constraint(op.f(PURPOSE), "email_tokens", type_="check")
    op.create_check_constraint(op.f(PURPOSE), "email_tokens", "purpose IN ('verify', 'reset', 'change_email')")
    op.create_check_constraint(op.f(NEW_EMAIL), "email_tokens", "(purpose = 'change_email') = (new_email IS NOT NULL)")
    op.create_table(
        "worker_beats",
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("seen_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("name", name=op.f("pk_worker_beats")),
    )
    op.create_index(op.f("ix_clip_reports_user_id"), "clip_reports", ["user_id"])
    op.create_index("ix_practice_sessions_problem", "practice_sessions", ["release_id", "problem_id"])
    op.create_index("ix_attempts_item", "attempts", ["release_id", "module_id", "item_id"])


def downgrade() -> None:
    op.drop_index("ix_attempts_item", table_name="attempts")
    op.drop_index("ix_practice_sessions_problem", table_name="practice_sessions")
    op.drop_index(op.f("ix_clip_reports_user_id"), table_name="clip_reports")
    op.drop_table("worker_beats")
    # Links that are still open stop working; the learner can ask again.
    op.execute("DELETE FROM email_tokens WHERE purpose = 'change_email'")
    op.drop_constraint(op.f(NEW_EMAIL), "email_tokens", type_="check")
    op.drop_constraint(op.f(PURPOSE), "email_tokens", type_="check")
    op.create_check_constraint(op.f(PURPOSE), "email_tokens", "purpose IN ('verify', 'reset')")
    op.drop_column("email_tokens", "new_email")
