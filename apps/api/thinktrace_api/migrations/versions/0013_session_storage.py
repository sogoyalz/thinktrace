"""How much each practice session's event log holds, so that it can be limited.

practice_sessions.event_count and event_bytes, filled in for the sessions that exist. The size
of a stored event is measured on its payload, which leaves out about 150 bytes an event.

Revision ID: 0013
Revises: 0012
Create Date: 2026-12-22
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0013"
down_revision: str | Sequence[str] | None = "0012"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

COUNT = "ck_practice_sessions_event_count_non_negative"
BYTES = "ck_practice_sessions_event_bytes_non_negative"


def upgrade() -> None:
    op.add_column(
        "practice_sessions", sa.Column("event_count", sa.Integer(), server_default=sa.text("0"), nullable=False)
    )
    op.add_column(
        "practice_sessions", sa.Column("event_bytes", sa.BigInteger(), server_default=sa.text("0"), nullable=False)
    )
    op.execute(
        """
        UPDATE practice_sessions SET event_count = held.events, event_bytes = held.bytes
        FROM (
            SELECT session_id, count(*) AS events, sum(octet_length(payload::text)) AS bytes
            FROM session_events GROUP BY session_id
        ) AS held
        WHERE held.session_id = practice_sessions.id
        """
    )
    op.create_check_constraint(op.f(COUNT), "practice_sessions", "event_count >= 0")
    op.create_check_constraint(op.f(BYTES), "practice_sessions", "event_bytes >= 0")


def downgrade() -> None:
    op.drop_constraint(op.f(BYTES), "practice_sessions", type_="check")
    op.drop_constraint(op.f(COUNT), "practice_sessions", type_="check")
    op.drop_column("practice_sessions", "event_bytes")
    op.drop_column("practice_sessions", "event_count")
