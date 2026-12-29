"""The second step for administrators: a code from an authenticator app on their phone (TOTP,
RFC 6238, by the pyotp library), or one of ten recovery codes that work once each.

Signing in stays as it is, with a password or with Google. The admin routes also ask whether a
code was given in this browser in the last twelve hours (viewer.require_admin).

The app's key is never stored. It is made from SESSION_SECRET and a random salt in the database,
so a copy of the database alone gives no codes. A new SESSION_SECRET therefore means setting the
app up again; a recovery code still opens the door for that.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import re
import secrets
import uuid
from datetime import datetime, timedelta
from typing import Literal

import pyotp
import segno
from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.auth.sessions import now
from thinktrace_api.config import Settings
from thinktrace_api.models import RecoveryCode, SecondStep
from thinktrace_api.security import derive_key, sha256_hex

LASTS = timedelta(hours=12)
ISSUER = "ThinkTrace"
# One code earlier or later is fine too: clocks differ, and typing takes a moment.
WINDOW = 1
RECOVERY_CODES = 10
RECOVERY_BYTES = 10  # 80 random bits: 16 letters and digits
KEY_BYTES = 20  # what RFC 4226 recommends, and what every app reads

State = Literal["off", "needed", "done"]


def new_salt() -> str:
    return secrets.token_urlsafe(24)


def app_key(settings: Settings, salt: str) -> str:
    """The key the authenticator app is given, in the letters such apps use."""
    made = hmac.new(derive_key(settings, "thinktrace second step v1"), salt.encode(), hashlib.sha256).digest()
    return base64.b32encode(made[:KEY_BYTES]).decode()


def app_link(settings: Settings, salt: str, email: str) -> str:
    return pyotp.TOTP(app_key(settings, salt)).provisioning_uri(name=email, issuer_name=ISSUER)


def qr_rows(text: str) -> list[str]:
    """The squares of a QR code, row by row: "1" is dark. The page draws them itself."""
    return ["".join("1" if module else "0" for module in row) for row in segno.make_qr(text, error="m").matrix]


def _plain(code: str) -> str:
    return re.sub(r"[\s-]", "", code).lower()


async def _take_app_code(db: AsyncSession, settings: Settings, step: SecondStep, code: str) -> bool:
    if not re.fullmatch(r"[0-9]{6}", code):
        return False
    try:
        timecode = pyotp.TOTP(app_key(settings, step.key_salt)).verify_and_get_timecode(
            code, for_time=now(), valid_window=WINDOW
        )
    except pyotp.OTPVerificationError:
        return False
    # In one statement, so that of two requests with the same code only one is let in.
    taken = await db.scalar(
        update(SecondStep)
        .where(SecondStep.user_id == step.user_id, SecondStep.last_timecode < timecode)
        .values(last_timecode=timecode)
        .returning(SecondStep.user_id)
    )
    return taken is not None


async def _take_recovery_code(db: AsyncSession, user_id: uuid.UUID, code: str) -> bool:
    taken = await db.scalar(
        update(RecoveryCode)
        .where(
            RecoveryCode.user_id == user_id,
            RecoveryCode.code_hash == sha256_hex(code),
            RecoveryCode.used_at.is_(None),
        )
        .values(used_at=now())
        .returning(RecoveryCode.id)
    )
    return taken is not None


async def take_code(
    db: AsyncSession, settings: Settings, step: SecondStep, code: str
) -> Literal["app", "recovery"] | None:
    """Which kind of code this is, now used up, or None if it is wrong or was used before."""
    plain = _plain(code)
    if await _take_app_code(db, settings, step, plain):
        return "app"
    if step.turned_on_at is not None and await _take_recovery_code(db, step.user_id, plain):
        return "recovery"
    return None


async def new_recovery_codes(db: AsyncSession, user_id: uuid.UUID) -> list[str]:
    """Ten new codes in place of any older ones. They are shown once and stored as hashes."""
    await db.execute(delete(RecoveryCode).where(RecoveryCode.user_id == user_id))
    codes = [base64.b32encode(secrets.token_bytes(RECOVERY_BYTES)).decode().lower() for _ in range(RECOVERY_CODES)]
    db.add_all(RecoveryCode(user_id=user_id, code_hash=sha256_hex(code)) for code in codes)
    await db.flush()
    return ["-".join(code[at : at + 4] for at in range(0, len(code), 4)) for code in codes]


async def codes_left(db: AsyncSession, user_id: uuid.UUID) -> int:
    count = select(func.count()).select_from(RecoveryCode)
    return int(await db.scalar(count.where(RecoveryCode.user_id == user_id, RecoveryCode.used_at.is_(None))) or 0)


async def remove(db: AsyncSession, user_id: uuid.UUID) -> bool:
    """Turn the second step off and forget its codes. False if there was none."""
    await db.execute(delete(RecoveryCode).where(RecoveryCode.user_id == user_id))
    gone = await db.scalar(delete(SecondStep).where(SecondStep.user_id == user_id).returning(SecondStep.user_id))
    return gone is not None


async def state(db: AsyncSession, user_id: uuid.UUID, given_at: datetime | None) -> State:
    turned_on = await db.scalar(select(SecondStep.turned_on_at).where(SecondStep.user_id == user_id))
    if turned_on is None:
        return "off"
    # A code given before it was turned on (again) was for another app.
    return "done" if given_at is not None and given_at >= max(turned_on, now() - LASTS) else "needed"
