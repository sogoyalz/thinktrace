"""The audit log: sign-ins, password resets, role changes and admin actions.

Entries never hold passwords, tokens or e-mail addresses in the clear; an e-mail is recorded
as a keyed hash (security.email_hash) and an IP address as security.ip_hash.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.models import AuditEntry


def record(
    db: AsyncSession,
    action: str,
    *,
    actor_id: uuid.UUID | None = None,
    target_type: str | None = None,
    target_id: str | uuid.UUID | None = None,
    details: dict[str, Any] | None = None,
) -> None:
    """Add an entry to the session; it is written with the caller's transaction."""
    db.add(
        AuditEntry(
            actor_id=actor_id,
            action=action,
            target_type=target_type,
            target_id=str(target_id) if target_id is not None else None,
            details=details or {},
        )
    )
