"""Password hashing with argon2id (argon2-cffi's default parameters, RFC 9106 low-memory).

Hashing is deliberately slow, so it runs in a worker thread and never blocks the event loop.
Unknown e-mails are checked against a dummy hash, so a wrong e-mail and a wrong password take
the same time and an attacker cannot tell which accounts exist.
"""

from __future__ import annotations

from functools import lru_cache

import anyio
import anyio.to_thread
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

MIN_LENGTH = 12
MAX_LENGTH = 256

hasher = PasswordHasher()

# Each check takes 64 MB, so this many at a time; the rest wait their turn.
AT_ONCE = 4
_turns = anyio.CapacityLimiter(AT_ONCE)


def hash_password_sync(password: str) -> str:
    return hasher.hash(password)


async def hash_password(password: str) -> str:
    return await anyio.to_thread.run_sync(hash_password_sync, password, limiter=_turns)


def _verify(stored: str, password: str) -> tuple[bool, str | None]:
    try:
        hasher.verify(stored, password)
    except (VerificationError, InvalidHashError):
        return False, None
    return True, hasher.hash(password) if hasher.check_needs_rehash(stored) else None


async def verify_password(stored: str | None, password: str) -> tuple[bool, str | None]:
    """(matches, new hash if the stored one uses outdated parameters). With no stored hash the
    password is checked against a dummy hash and never matches."""
    if stored is None:
        await anyio.to_thread.run_sync(_verify, _dummy_hash(), password, limiter=_turns)
        return False, None
    return await anyio.to_thread.run_sync(_verify, stored, password, limiter=_turns)


@lru_cache(maxsize=1)
def _dummy_hash() -> str:
    return hasher.hash("not a real password, only used to spend the same time")
