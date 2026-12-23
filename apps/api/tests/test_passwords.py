"""Password hashing with the real argon2id parameters."""

from __future__ import annotations

import asyncio
import threading
import time

import pytest
from argon2 import PasswordHasher
from argon2.profiles import CHEAPEST

from thinktrace_api.auth import passwords
from thinktrace_api.auth.passwords import hash_password, verify_password

pytestmark = pytest.mark.anyio

PASSWORD = "correct horse battery"


async def test_hashes_are_argon2id_and_salted() -> None:
    first, second = await hash_password(PASSWORD), await hash_password(PASSWORD)
    assert first.startswith("$argon2id$")
    assert first != second
    assert PASSWORD not in first


async def test_verify_accepts_only_the_right_password() -> None:
    stored = await hash_password(PASSWORD)
    assert await verify_password(stored, PASSWORD) == (True, None)
    assert await verify_password(stored, PASSWORD.upper()) == (False, None)


@pytest.mark.parametrize("stored", [None, "", "not-a-hash", "$argon2id$v=19$broken"])
async def test_missing_or_broken_hashes_never_match(stored: str | None) -> None:
    assert await verify_password(stored, PASSWORD) == (False, None)


async def test_outdated_parameters_are_upgraded_on_sign_in() -> None:
    old = PasswordHasher.from_parameters(CHEAPEST).hash(PASSWORD)
    matches, upgraded = await verify_password(old, PASSWORD)
    assert matches
    assert upgraded is not None and upgraded != old
    assert await verify_password(upgraded, PASSWORD) == (True, None)


async def test_only_a_few_passwords_are_checked_at_once(monkeypatch: pytest.MonkeyPatch) -> None:
    """Each takes 64 MB, so a flood of sign-ins could otherwise use up the server's memory."""
    guard, running, most = threading.Lock(), 0, 0

    def slowly(_stored: str, _password: str) -> tuple[bool, None]:
        nonlocal running, most
        with guard:
            running += 1
            most = max(most, running)
        time.sleep(0.02)
        with guard:
            running -= 1
        return False, None

    monkeypatch.setattr(passwords, "_verify", slowly)
    await asyncio.gather(*(verify_password("stored", "tried") for _ in range(20)))
    assert most == passwords.AT_ONCE
