"""Single-use e-mail tokens for verifying or changing an address and resetting a password.

The raw token goes into the e-mailed link only; the database keeps its SHA-256. A token works
once, for 30 minutes, and issuing a new one cancels the user's older tokens of the same kind.
"""

from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Literal

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.auth.sessions import now
from thinktrace_api.models import EmailToken
from thinktrace_api.security import new_token, sha256_hex

Purpose = Literal["verify", "reset", "change_email"]
LIFETIME = timedelta(minutes=30)
MAX_TOKEN_LENGTH = 128


async def cancel_tokens(db: AsyncSession, user_id: uuid.UUID, purpose: Purpose) -> None:
    await db.execute(
        update(EmailToken)
        .where(EmailToken.user_id == user_id, EmailToken.purpose == purpose, EmailToken.used_at.is_(None))
        .values(used_at=now())
    )


async def issue_token(db: AsyncSession, user_id: uuid.UUID, purpose: Purpose, *, new_email: str | None = None) -> str:
    """`new_email` is the address a "change_email" link moves the account to."""
    await cancel_tokens(db, user_id, purpose)
    token = new_token()
    db.add(
        EmailToken(
            user_id=user_id,
            purpose=purpose,
            token_hash=sha256_hex(token),
            new_email=new_email,
            expires_at=now() + LIFETIME,
        )
    )
    await db.flush()
    return token


async def use_token(db: AsyncSession, token: str, purpose: Purpose) -> EmailToken | None:
    """Mark the token used and return it, or None if it is unknown, expired or already used."""
    if not token or len(token) > MAX_TOKEN_LENGTH:
        return None
    row = await db.scalar(
        select(EmailToken)
        .where(
            EmailToken.token_hash == sha256_hex(token),
            EmailToken.purpose == purpose,
            EmailToken.used_at.is_(None),
            EmailToken.expires_at > now(),
        )
        .with_for_update()
    )
    if row is not None:
        row.used_at = now()
    return row
