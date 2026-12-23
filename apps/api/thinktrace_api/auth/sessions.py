"""Sign-in sessions: a random 32-byte token in an httpOnly cookie, its SHA-256 in auth_sessions.

A session lasts SESSION_DAYS (30) days from its last use: each visit at least an hour after the
previous one moves the expiry forward (sliding expiry). Logging out revokes the session; a
password reset revokes all of them.

Over https the cookie is named `__Host-tt_session`: browsers then accept it only with Secure,
Path=/ and no Domain, so a sibling subdomain cannot plant or overwrite it.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from ipaddress import IPv4Address, IPv6Network, ip_address

from fastapi import Request, Response
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.config import Settings
from thinktrace_api.models import AuthSession, User
from thinktrace_api.security import ip_hash, new_token, sha256_hex

SESSION_COOKIE = "tt_session"
SECURE_PREFIX = "__Host-"
REFRESH_AFTER = timedelta(hours=1)
MAX_USER_AGENT = 200
# What a provider gives one customer, at the least.
IPV6_NETWORK_BITS = 64


def now() -> datetime:
    return datetime.now(UTC)


def session_cookie_name(settings: Settings) -> str:
    return SECURE_PREFIX + SESSION_COOKIE if settings.secure_cookies else SESSION_COOKIE


def session_token(request: Request, settings: Settings) -> str | None:
    return request.cookies.get(session_cookie_name(settings))


def client_ip(request: Request) -> str:
    """The visitor's address, or their network for IPv6, where one line has 2^64 addresses to
    choose from. Behind a proxy that is so only when TRUSTED_PROXIES lists it; otherwise this is
    the proxy's own address, and a warning is logged."""
    host = request.client.host if request.client else "unknown"
    try:
        address = ip_address(host)
    except ValueError:
        return host
    if isinstance(address, IPv4Address):
        return host
    if address.ipv4_mapped is not None:
        return str(address.ipv4_mapped)
    return str(IPv6Network((int(address), IPV6_NETWORK_BITS), strict=False))


async def create_session(
    db: AsyncSession, settings: Settings, user_id: uuid.UUID, request: Request
) -> tuple[str, AuthSession]:
    """Add a session row; return the raw token for the cookie (never stored) and the row."""
    token = new_token()
    session = AuthSession(
        user_id=user_id,
        token_hash=sha256_hex(token),
        expires_at=now() + timedelta(days=settings.session_days),
        last_seen_at=now(),
        ip_hash=ip_hash(settings, client_ip(request)),
        user_agent=(request.headers.get("user-agent") or "")[:MAX_USER_AGENT] or None,
    )
    db.add(session)
    await db.flush()
    return token, session


async def find_session(db: AsyncSession, token: str) -> tuple[AuthSession, User] | None:
    """The live session for a cookie token and its active user, or None."""
    row = (
        await db.execute(
            select(AuthSession, User)
            .join(User, User.id == AuthSession.user_id)
            .where(
                AuthSession.token_hash == sha256_hex(token),
                AuthSession.revoked_at.is_(None),
                AuthSession.expires_at > now(),
                User.status == "active",
            )
        )
    ).first()
    return (row[0], row[1]) if row is not None else None


async def refresh_if_due(db: AsyncSession, settings: Settings, session: AuthSession) -> bool:
    """Slide the expiry forward at most once an hour, so reads do not write on every request."""
    if now() - session.last_seen_at < REFRESH_AFTER:
        return False
    session.last_seen_at = now()
    session.expires_at = now() + timedelta(days=settings.session_days)
    await db.commit()
    return True


async def revoke_token(db: AsyncSession, token: str) -> AuthSession | None:
    session = await db.scalar(
        select(AuthSession).where(AuthSession.token_hash == sha256_hex(token), AuthSession.revoked_at.is_(None))
    )
    if session is not None:
        session.revoked_at = now()
    return session


async def revoke_all(db: AsyncSession, user_id: uuid.UUID) -> None:
    await db.execute(
        update(AuthSession)
        .where(AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None))
        .values(revoked_at=now())
    )


def set_session_cookie(response: Response, settings: Settings, token: str, expires_at: datetime) -> None:
    response.set_cookie(
        session_cookie_name(settings),
        token,
        max_age=max(0, int((expires_at - now()).total_seconds())),
        httponly=True,
        secure=settings.secure_cookies,
        samesite="lax",
        path="/",
    )


def clear_session_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        session_cookie_name(settings), path="/", secure=settings.secure_cookies, httponly=True, samesite="lax"
    )
