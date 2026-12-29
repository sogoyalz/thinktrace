"""Accounts and sign-in through the API: sign-up modes, sessions, CSRF, e-mail tokens, password
reset, rate limits, account settings and the admin check (Step 5)."""

from __future__ import annotations

import json
import re
import uuid
from datetime import timedelta
from typing import Any

import pytest
from argon2 import PasswordHasher
from argon2.profiles import CHEAPEST
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient, Response
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from tests import factories as f
from tests.conftest import BASE_URL, ConnectionDatabase, make_settings
from thinktrace_api.auth import passwords, rate_limit
from thinktrace_api.auth.sessions import now
from thinktrace_api.mailer import MemoryMailer
from thinktrace_api.main import create_app
from thinktrace_api.models import (
    AuditEntry,
    AuthSession,
    Consent,
    EmailToken,
    FeatureFlag,
    Invite,
    RateLimitHit,
    User,
    UserSettings,
)
from thinktrace_api.routers import auth as auth_routes
from thinktrace_api.security import sha256_hex

pytestmark = pytest.mark.anyio

API = "/api/v1"
PASSWORD = "correct horse battery"
NEW_PASSWORD = "a different long passphrase"
TERMS = "2026-12-22"
RECORDING = "2026-12-20"
# Pinned so a burst of requests never straddles a rate-limit window: 30 s into a minute.
PINNED_TIME = 1_800_000_000.0 + 30


@pytest.fixture(autouse=True)
def cheap_hashing(monkeypatch: pytest.MonkeyPatch) -> None:
    # Real parameters are checked in test_passwords.py; here they would only slow the suite.
    monkeypatch.setattr(passwords, "hasher", PasswordHasher.from_parameters(CHEAPEST))


@pytest.fixture(autouse=True)
def pinned_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(rate_limit, "clock", lambda: PINNED_TIME)


@pytest.fixture
def mailer() -> MemoryMailer:
    return MemoryMailer()


def make_app(connection: AsyncConnection, mailer: MemoryMailer, **settings: Any) -> FastAPI:
    return create_app(make_settings(**settings), database=ConnectionDatabase(connection), mailer=mailer)


@pytest.fixture
def api(connection: AsyncConnection, mailer: MemoryMailer) -> FastAPI:
    return make_app(connection, mailer)


def client_at(app: FastAPI, ip: str = "203.0.113.10", base_url: str = BASE_URL) -> AsyncClient:
    """A browser at one IP address, with its own cookie jar."""
    transport = ASGITransport(app=app, raise_app_exceptions=False, client=(ip, 50000))
    return AsyncClient(transport=transport, base_url=base_url)


async def csrf(client: AsyncClient) -> str:
    response = await client.get(f"{API}/auth/csrf")
    assert response.status_code == 200
    token: str = response.json()["csrf_token"]
    return token


async def send(client: AsyncClient, method: str, path: str, body: dict[str, Any] | None = None) -> Response:
    headers = {"X-CSRF-Token": await csrf(client)}
    return await client.request(method, API + path, json=body, headers=headers)


async def register(client: AsyncClient, email: str = "ada@example.com", **extra: Any) -> Response:
    body = {"email": email, "password": PASSWORD, "display_name": "Ada", "terms_version": TERMS, **extra}
    return await send(client, "POST", "/auth/register", body)


async def login(client: AsyncClient, email: str = "ada@example.com", password: str = PASSWORD) -> Response:
    return await send(client, "POST", "/auth/login", {"email": email, "password": password})


async def me(client: AsyncClient) -> Response:
    return await client.get(f"{API}/auth/me")


def link_token(mailer: MemoryMailer) -> str:
    match = re.search(r"#token=([A-Za-z0-9_-]+)", mailer.sent[-1].text)
    assert match is not None
    return match.group(1)


def set_cookie(response: Response, name: str) -> str:
    """The Set-Cookie header for one cookie."""
    for header in response.headers.get_list("set-cookie"):
        if header.startswith(f"{name}="):
            return header
    raise AssertionError(f"no {name} cookie in {response.headers.get_list('set-cookie')}")


async def add_user(session: AsyncSession, email: str = "ada@example.com", **values: Any) -> User:
    user = f.user(email=email, password_hash=passwords.hash_password_sync(PASSWORD), **values)
    await f.add(session, user)
    return user


async def fresh(session: AsyncSession, model: Any, *conditions: Any) -> list[Any]:
    """Rows as the database has them now (the app commits through its own sessions)."""
    statement = select(model).where(*conditions).execution_options(populate_existing=True)
    return list(await session.scalars(statement))


async def audit_actions(session: AsyncSession) -> list[str]:
    return [entry.action for entry in await fresh(session, AuditEntry)]


# --- CSRF ---------------------------------------------------------------------------------


async def test_csrf_route_sets_a_readable_cookie_and_returns_the_same_token(api: FastAPI) -> None:
    async with client_at(api) as client:
        response = await client.get(f"{API}/auth/csrf")
        cookie = set_cookie(response, "tt_csrf")
        assert "HttpOnly" not in cookie
        assert "samesite=lax" in cookie.lower()
        assert response.json()["csrf_token"] == client.cookies["tt_csrf"]
        assert await csrf(client) == response.json()["csrf_token"]


async def _post_login(client: AsyncClient, headers: dict[str, str]) -> Response:
    return await client.post(f"{API}/auth/login", json={"email": "a@example.com", "password": "x"}, headers=headers)


@pytest.mark.parametrize("case", ["no header", "no cookie", "different token", "forged token", "other origin"])
async def test_state_changing_requests_need_the_csrf_token(api: FastAPI, case: str) -> None:
    async with client_at(api) as client, client_at(api) as other:
        token = await csrf(client)
        headers = {"X-CSRF-Token": token}
        if case == "no header":
            headers = {}
        elif case == "no cookie":
            client.cookies.clear()
        elif case == "different token":
            headers = {"X-CSRF-Token": await csrf(other)}
        elif case == "forged token":
            client.cookies.clear()
            client.cookies.set("tt_csrf", "made-up.0000")
            headers = {"X-CSRF-Token": "made-up.0000"}
        else:
            headers["Origin"] = "https://evil.example"
        response = await _post_login(client, headers)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "csrf_failed"


async def test_a_csrf_token_with_other_letters_is_refused_like_any_wrong_one(api: FastAPI) -> None:
    async with client_at(api) as client:
        raw = "caf\u00e9.token".encode()
        headers = {b"cookie": b"tt_csrf=" + raw, b"x-csrf-token": raw}
        refused = await client.post(f"{API}/auth/logout", headers=headers)
        assert (refused.status_code, refused.json()["error"]["code"]) == (403, "csrf_failed")
        given = await client.get(f"{API}/auth/csrf", headers={b"cookie": b"tt_csrf=" + raw})
        assert given.status_code == 200
        assert given.json()["csrf_token"].isascii()


async def test_the_web_origin_and_reads_pass_the_csrf_check(api: FastAPI) -> None:
    async with client_at(api) as client:
        assert (await me(client)).status_code == 401  # a GET needs no token
        headers = {"X-CSRF-Token": await csrf(client), "Origin": "http://127.0.0.1:5173"}
        assert (await _post_login(client, headers)).status_code == 401  # got past CSRF to the password check


# --- Registration -------------------------------------------------------------------------


async def test_register_creates_the_account_signs_in_and_emails_a_link(
    api: FastAPI, session: AsyncSession, mailer: MemoryMailer
) -> None:
    async with client_at(api) as client:
        response = await register(client)
        assert response.status_code == 201
        body = response.json()
        assert body["email"] == "ada@example.com"
        assert body["role"] == "learner"
        assert body["email_verified"] is False
        assert body["can_play_audio"] is False
        cookie = set_cookie(response, "tt_session")
        assert "HttpOnly" in cookie
        assert "samesite=lax" in cookie.lower()
        assert "Secure" not in cookie  # local http
        assert (await me(client)).json()["id"] == body["id"]

    [user] = await fresh(session, User)
    assert user.password_hash.startswith("$argon2id$")
    assert PASSWORD not in user.password_hash
    consents = await fresh(session, Consent, Consent.user_id == user.id)
    assert {(c.kind, c.version) for c in consents} == {("terms", TERMS), ("privacy", TERMS)}
    assert await fresh(session, UserSettings, UserSettings.user_id == user.id) != []

    [mail] = mailer.sent
    assert mail.to == "ada@example.com"
    assert "http://127.0.0.1:5173/verify#token=" in mail.text
    [token_row] = await fresh(session, EmailToken)
    assert token_row.purpose == "verify"
    assert token_row.token_hash == sha256_hex(link_token(mailer))
    assert "auth.register" in await audit_actions(session)


@pytest.mark.parametrize(
    ("sent", "kept"),
    [
        ({"timezone": "Asia/Kolkata"}, "Asia/Kolkata"),
        ({"timezone": "Mars/Olympus"}, "UTC"),  # an odd browser must not stop anyone from signing up
        ({"timezone": None}, "UTC"),
        ({}, "UTC"),
    ],
)
async def test_register_keeps_the_time_zone_of_the_browser(
    api: FastAPI, session: AsyncSession, sent: dict[str, Any], kept: str
) -> None:
    async with client_at(api) as client:
        assert (await register(client, **sent)).status_code == 201
    [settings] = await fresh(session, UserSettings)
    assert settings.timezone == kept


@pytest.mark.parametrize(
    "change",
    [
        {"password": "elevenchars"},
        {"password": "Ada@Example.com"},  # the e-mail address itself
        {"email": "not-an-email"},
        {"terms_version": ""},
        {"terms_version": "2099-01-01"},  # never published
        {"terms_version": "2026-12-20"},  # no longer in force
        {"display_name": "Ada\u0000"},
        {"role": "admin"},  # nobody signs up as an admin
    ],
)
async def test_register_rejects_bad_input(api: FastAPI, session: AsyncSession, change: dict[str, str]) -> None:
    async with client_at(api) as client:
        response = await register(client, **change)
    assert response.status_code == 422
    assert await fresh(session, User) == []


async def test_register_refuses_an_email_that_is_taken_in_any_case(api: FastAPI, session: AsyncSession) -> None:
    await add_user(session)
    async with client_at(api) as client:
        response = await register(client, email="ADA@example.com")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "email_taken"


async def test_closed_signup_refuses_everyone(connection: AsyncConnection, mailer: MemoryMailer) -> None:
    async with client_at(make_app(connection, mailer, signup_mode="closed")) as client:
        response = await register(client)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "signup_closed"


async def test_the_stored_signup_switch_overrides_the_environment(api: FastAPI, session: AsyncSession) -> None:
    await f.add(session, FeatureFlag(key="SIGNUP_MODE", enabled=True, value="closed"))
    async with client_at(api) as client:
        assert (await register(client)).status_code == 403


async def test_invite_mode_needs_a_valid_unused_code(
    connection: AsyncConnection, session: AsyncSession, mailer: MemoryMailer
) -> None:
    app = make_app(connection, mailer, signup_mode="invite")
    await f.add(
        session,
        Invite(code_hash=sha256_hex("good-code"), max_uses=1),
        Invite(code_hash=sha256_hex("old-code"), max_uses=5, expires_at=now() - timedelta(days=1)),
    )

    async def attempt(ip: str, email: str, code: str | None) -> Response:
        async with client_at(app, ip) as client:
            extra = {"invite_code": code} if code else {}
            return await register(client, email=email, **extra)

    missing = await attempt("198.51.100.1", "a@example.com", None)
    assert missing.json()["error"]["code"] == "invite_required"
    for ip, code in [("198.51.100.2", "wrong-code"), ("198.51.100.3", "old-code")]:
        refused = await attempt(ip, "a@example.com", code)
        assert (refused.status_code, refused.json()["error"]["code"]) == (403, "invite_invalid")
    assert (await attempt("198.51.100.4", "a@example.com", "good-code")).status_code == 201
    used_up = await attempt("198.51.100.5", "b@example.com", "good-code")
    assert used_up.json()["error"]["code"] == "invite_invalid"
    [invite] = await fresh(session, Invite, Invite.code_hash == sha256_hex("good-code"))
    assert invite.uses == 1


# --- Signing in and out -------------------------------------------------------------------


async def test_login_sets_a_new_session_and_records_it(api: FastAPI, session: AsyncSession) -> None:
    await add_user(session)
    async with client_at(api) as client:
        response = await login(client, email="ADA@example.com")
        assert response.status_code == 200
        assert response.json()["email"] == "ada@example.com"
        cookie_value = client.cookies["tt_session"]
        assert (await me(client)).status_code == 200
    [row] = await fresh(session, AuthSession)
    assert row.token_hash == sha256_hex(cookie_value)  # only the hash is stored
    assert row.ip_hash and "203.0.113.10" not in row.ip_hash
    [user] = await fresh(session, User)
    assert user.last_login_at is not None
    assert "auth.login" in await audit_actions(session)


async def test_wrong_password_and_unknown_email_get_the_same_answer(api: FastAPI, session: AsyncSession) -> None:
    await add_user(session)
    async with client_at(api) as client:
        wrong = await login(client, password="not the right password")
        unknown = await login(client, email="nobody@example.com")
        assert "tt_session" not in client.cookies
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json()["error"]["code"] == unknown.json()["error"]["code"] == "invalid_credentials"
    assert wrong.json()["error"]["message"] == unknown.json()["error"]["message"]
    entries = await fresh(session, AuditEntry, AuditEntry.action == "auth.login_failed")
    assert sorted(e.details["reason"] for e in entries) == ["unknown_email", "wrong_password"]
    logged = json.dumps([e.details for e in entries])
    assert "not the right password" not in logged
    assert "nobody@example.com" not in logged


async def test_a_suspended_user_cannot_sign_in_or_keep_a_session(api: FastAPI, session: AsyncSession) -> None:
    user = await add_user(session)
    async with client_at(api) as client:
        assert (await login(client)).status_code == 200
        await session.execute(update(User).where(User.id == user.id).values(status="suspended"))
        await session.flush()
        assert (await me(client)).status_code == 401
        refused = await login(client)
        assert (refused.status_code, refused.json()["error"]["code"]) == (403, "account_suspended")
        # With a wrong password the answer does not reveal the suspension.
        assert (await login(client, password="not the right password")).status_code == 401


async def test_logout_revokes_the_session(api: FastAPI, session: AsyncSession) -> None:
    await add_user(session)
    async with client_at(api) as client:
        await login(client)
        token = client.cookies["tt_session"]
        response = await send(client, "POST", "/auth/logout")
        assert response.status_code == 204
        assert "Max-Age=0" in set_cookie(response, "tt_session")
        client.cookies.set("tt_session", token)  # a copied cookie no longer works
        assert (await me(client)).status_code == 401
    [row] = await fresh(session, AuthSession)
    assert row.revoked_at is not None
    assert "auth.logout" in await audit_actions(session)


async def test_signing_in_again_replaces_the_old_session(api: FastAPI, session: AsyncSession) -> None:
    await add_user(session)
    async with client_at(api) as client:
        await login(client)
        first = client.cookies["tt_session"]
        await login(client)
        assert client.cookies["tt_session"] != first
    rows = await fresh(session, AuthSession)
    assert sorted(row.revoked_at is None for row in rows) == [False, True]


@pytest.mark.parametrize("cookie", ["garbage", "x" * 500, ""])
async def test_unknown_cookies_mean_signed_out(api: FastAPI, cookie: str) -> None:
    async with client_at(api) as client:
        client.cookies.set("tt_session", cookie)
        assert (await me(client)).status_code == 401


async def test_expired_sessions_are_signed_out(api: FastAPI, session: AsyncSession) -> None:
    await add_user(session)
    async with client_at(api) as client:
        await login(client)
        await session.execute(update(AuthSession).values(expires_at=now() - timedelta(seconds=1)))
        await session.flush()
        assert (await me(client)).status_code == 401


async def test_sessions_slide_forward_when_used(api: FastAPI, session: AsyncSession) -> None:
    await add_user(session)
    async with client_at(api) as client:
        await login(client)
        await session.execute(
            update(AuthSession).values(last_seen_at=now() - timedelta(hours=2), expires_at=now() + timedelta(days=1))
        )
        await session.flush()
        response = await me(client)
        assert response.status_code == 200
        max_age = int(re.search(r"Max-Age=(\d+)", set_cookie(response, "tt_session")).group(1))  # type: ignore[union-attr]
    assert max_age > 29 * 24 * 3600
    [row] = await fresh(session, AuthSession)
    assert row.expires_at > now() + timedelta(days=29)
    assert row.last_seen_at > now() - timedelta(minutes=1)


async def test_cookies_are_secure_host_only_over_https(connection: AsyncConnection, mailer: MemoryMailer) -> None:
    app = make_app(connection, mailer, cookie_secure=True)
    async with client_at(app, base_url="https://127.0.0.1:8765") as client:
        csrf_response = await client.get(f"{API}/auth/csrf")
        response = await register(client)
    assert "Secure" in set_cookie(csrf_response, "__Host-tt_csrf")
    cookie = set_cookie(response, "__Host-tt_session")
    assert "Secure" in cookie
    assert "Path=/" in cookie
    assert "Domain" not in cookie


# --- Rate limits --------------------------------------------------------------------------


async def test_login_is_limited_per_ip_address(api: FastAPI, session: AsyncSession) -> None:
    await add_user(session)
    async with client_at(api) as client:
        for n in range(5):
            assert (await login(client, email=f"guess{n}@example.com")).status_code == 401
        limited = await login(client)  # even the right password waits
    assert limited.status_code == 429
    assert limited.json()["error"]["code"] == "rate_limited"
    assert limited.headers["Retry-After"] == "30"


async def test_login_is_limited_per_email_across_addresses(api: FastAPI, session: AsyncSession) -> None:
    await add_user(session)
    for n in range(5):
        async with client_at(api, f"192.0.2.{n + 1}") as client:
            assert (await login(client, password="not the right password")).status_code == 401
    async with client_at(api, "192.0.2.99") as client:
        assert (await login(client)).status_code == 429


async def test_addresses_of_one_ipv6_network_share_their_limits(api: FastAPI) -> None:
    """A single line has 2^64 of them, so counting each apart would be no limit at all."""
    for number in range(5):
        async with client_at(api, ip=f"2001:db8:1:2::{number + 1:x}") as client:
            assert (await login(client, f"someone{number}@example.com")).status_code == 401
    async with client_at(api, ip="2001:db8:1:2:aaaa::1") as client:
        assert (await login(client, "another@example.com")).status_code == 429
    async with client_at(api, ip="2001:db8:1:3::1") as client:
        assert (await login(client, "another@example.com")).status_code == 401


async def test_register_is_limited_per_ip_address(api: FastAPI) -> None:
    async with client_at(api) as client:
        for n in range(3):
            assert (await register(client, email=f"user{n}@example.com")).status_code == 201
        assert (await register(client, email="user9@example.com")).status_code == 429


async def test_limits_reset_in_the_next_window(session: AsyncSession) -> None:
    settings = make_settings()
    rule = rate_limit.Rule("test:window", 2, 60)
    start = 1_800_000_000.0
    for _ in range(2):
        await rate_limit.count_and_check(session, settings, (rule, "k"), at=start + 5)
    with pytest.raises(rate_limit.RateLimited) as limited:
        await rate_limit.count_and_check(session, settings, (rule, "k"), at=start + 50)
    assert limited.value.retry_after == 10
    await rate_limit.count_and_check(session, settings, (rule, "k"), at=start + 61)
    await rate_limit.count_and_check(session, settings, (rule, "other key"), at=start + 50)
    stored = await session.scalar(select(func.count()).select_from(RateLimitHit))
    assert stored == 3  # two windows for "k", one for the other key, keyed by hash only
    keys = await session.scalars(select(RateLimitHit.key_hash))
    assert "k" not in set(keys)


async def test_the_cleanup_keeps_the_current_window(session: AsyncSession, monkeypatch: pytest.MonkeyPatch) -> None:
    """The cleanup goes by the same clock as the counting, so a pinned clock keeps its counts."""
    monkeypatch.setattr(rate_limit, "CLEANUP_ONE_IN", 1)
    settings = make_settings()
    rule = rate_limit.Rule("test:cleanup", 2, 60)
    long_ago = 1_000_000.0
    await rate_limit.count_and_check(session, settings, (rule, "k"), at=long_ago - 2 * 24 * 3600)
    for _ in range(2):
        await rate_limit.count_and_check(session, settings, (rule, "k"), at=long_ago)
    with pytest.raises(rate_limit.RateLimited):
        await rate_limit.count_and_check(session, settings, (rule, "k"), at=long_ago)
    stored = await session.scalar(select(func.count()).select_from(RateLimitHit))
    assert stored == 1  # the window two days before is gone, the current one stays


# --- E-mail verification ------------------------------------------------------------------


async def test_verification_link_works_once(api: FastAPI, session: AsyncSession, mailer: MemoryMailer) -> None:
    async with client_at(api) as client:
        await register(client)
        token = link_token(mailer)
        response = await send(client, "POST", "/auth/verify-email", {"token": token})
        assert (response.status_code, response.json()) == (200, {"email_verified": True})
        assert (await me(client)).json()["email_verified"] is True
        reused = await send(client, "POST", "/auth/verify-email", {"token": token})
    assert (reused.status_code, reused.json()["error"]["code"]) == (400, "invalid_token")
    assert "auth.email_verified" in await audit_actions(session)


async def test_expired_verification_links_are_refused(
    api: FastAPI, session: AsyncSession, mailer: MemoryMailer
) -> None:
    async with client_at(api) as client:
        await register(client)
        await session.execute(update(EmailToken).values(expires_at=now() - timedelta(seconds=1)))
        await session.flush()
        response = await send(client, "POST", "/auth/verify-email", {"token": link_token(mailer)})
    assert response.status_code == 400
    [user] = await fresh(session, User)
    assert user.email_verified_at is None


async def test_a_new_verification_link_cancels_the_old_one(
    api: FastAPI, session: AsyncSession, mailer: MemoryMailer
) -> None:
    async with client_at(api) as client:
        await register(client)
        first = link_token(mailer)
        assert (await send(client, "POST", "/auth/request-verification")).status_code == 202
        second = link_token(mailer)
        assert first != second
        assert (await send(client, "POST", "/auth/verify-email", {"token": first})).status_code == 400
        assert (await send(client, "POST", "/auth/verify-email", {"token": second})).status_code == 200
        await send(client, "POST", "/auth/request-verification")
    assert len(mailer.sent) == 2  # nothing more once verified


async def test_a_reset_link_cannot_verify_an_address(api: FastAPI, session: AsyncSession, mailer: MemoryMailer) -> None:
    await add_user(session)
    async with client_at(api) as client:
        await send(client, "POST", "/auth/request-reset", {"email": "ada@example.com"})
        response = await send(client, "POST", "/auth/verify-email", {"token": link_token(mailer)})
    assert response.status_code == 400


# --- Password reset -----------------------------------------------------------------------


async def test_password_reset_signs_out_everywhere(api: FastAPI, session: AsyncSession, mailer: MemoryMailer) -> None:
    await add_user(session)
    async with client_at(api, "192.0.2.1") as laptop, client_at(api, "192.0.2.2") as phone:
        await login(laptop)
        await login(phone)
        response = await send(laptop, "POST", "/auth/request-reset", {"email": "ada@example.com"})
        assert response.status_code == 202
        assert "/reset/confirm#token=" in mailer.sent[-1].text
        token = link_token(mailer)
        reset = await send(laptop, "POST", "/auth/reset-password", {"token": token, "password": NEW_PASSWORD})
        assert reset.status_code == 204
        assert (await me(laptop)).status_code == 401
        assert (await me(phone)).status_code == 401
        again = await send(laptop, "POST", "/auth/reset-password", {"token": token, "password": NEW_PASSWORD})
        assert again.status_code == 400
        assert (await login(phone)).status_code == 401
        assert (await login(phone, password=NEW_PASSWORD)).status_code == 200
    # The two sessions from before the reset are revoked; only the last sign-in is live.
    assert sorted(row.revoked_at is None for row in await fresh(session, AuthSession)) == [False, False, True]
    actions = await audit_actions(session)
    assert "auth.password_reset" in actions
    assert NEW_PASSWORD not in json.dumps([e.details for e in await fresh(session, AuditEntry)])


async def test_reset_requests_look_the_same_for_unknown_addresses(
    api: FastAPI, session: AsyncSession, mailer: MemoryMailer
) -> None:
    await add_user(session)
    await add_user(session, email="parked@example.com", status="suspended")
    async with client_at(api) as client:
        known = await send(client, "POST", "/auth/request-reset", {"email": "ada@example.com"})
        unknown = await send(client, "POST", "/auth/request-reset", {"email": "nobody@example.com"})
        suspended = await send(client, "POST", "/auth/request-reset", {"email": "parked@example.com"})
    assert known.status_code == unknown.status_code == suspended.status_code == 202
    assert known.json() == unknown.json() == suspended.json()
    assert [mail.to for mail in mailer.sent] == ["ada@example.com"]


async def test_reset_refuses_expired_tokens_and_short_passwords(
    api: FastAPI, session: AsyncSession, mailer: MemoryMailer
) -> None:
    await add_user(session)
    async with client_at(api) as client:
        await send(client, "POST", "/auth/request-reset", {"email": "ada@example.com"})
        token = link_token(mailer)
        short = await send(client, "POST", "/auth/reset-password", {"token": token, "password": "too short"})
        assert short.status_code == 422
        await session.execute(update(EmailToken).values(expires_at=now() - timedelta(seconds=1)))
        await session.flush()
        expired = await send(client, "POST", "/auth/reset-password", {"token": token, "password": NEW_PASSWORD})
        assert expired.status_code == 400
        assert (await login(client)).status_code == 200  # the old password still works


async def test_reset_emails_are_limited_per_address(api: FastAPI, session: AsyncSession, mailer: MemoryMailer) -> None:
    await add_user(session)
    statuses = []
    for n in range(4):
        async with client_at(api, f"192.0.2.{n + 1}") as client:
            response = await send(client, "POST", "/auth/request-reset", {"email": "ada@example.com"})
            statuses.append(response.status_code)
    assert statuses == [202, 202, 202, 429]
    assert len(mailer.sent) == 3


# --- The whole flow -----------------------------------------------------------------------


async def test_register_verify_login_me_logout_reset(api: FastAPI, session: AsyncSession, mailer: MemoryMailer) -> None:
    async with client_at(api) as client:
        assert (await register(client, email="grace@example.com")).status_code == 201
        assert (await send(client, "POST", "/auth/verify-email", {"token": link_token(mailer)})).status_code == 200
        assert (await send(client, "POST", "/auth/logout")).status_code == 204
        assert (await me(client)).status_code == 401
        assert (await login(client, email="grace@example.com")).status_code == 200
        profile = (await me(client)).json()
        assert (profile["email"], profile["email_verified"]) == ("grace@example.com", True)
        assert (await send(client, "POST", "/auth/logout")).status_code == 204
        await send(client, "POST", "/auth/request-reset", {"email": "grace@example.com"})
        body = {"token": link_token(mailer), "password": NEW_PASSWORD}
        assert (await send(client, "POST", "/auth/reset-password", body)).status_code == 204
        assert (await login(client, email="grace@example.com", password=NEW_PASSWORD)).status_code == 200
    actions = await audit_actions(session)
    for action in ("auth.register", "auth.email_verified", "auth.login", "auth.logout", "auth.password_reset"):
        assert action in actions


async def test_me_says_whether_audio_plays_for_a_verified_tester(
    api: FastAPI, session: AsyncSession, mailer: MemoryMailer
) -> None:
    await f.add(session, FeatureFlag(key="AUDIO_TESTERS", enabled=True, value="ada@example.com"))
    async with client_at(api) as client:
        assert (await register(client)).json()["can_play_audio"] is False
        await send(client, "POST", "/auth/verify-email", {"token": link_token(mailer)})
        assert (await me(client)).json()["can_play_audio"] is True


# --- Admin --------------------------------------------------------------------------------


async def test_signed_out_visitors_cannot_ask_for_a_verification_link(api: FastAPI) -> None:
    async with client_at(api) as client:
        assert (await send(client, "POST", "/auth/request-verification")).status_code == 401


async def test_admin_routes_need_an_admin(api: FastAPI, session: AsyncSession) -> None:
    await add_user(session)
    await add_user(session, email="owner@example.com", role="admin")
    async with client_at(api) as client:
        assert (await client.get(f"{API}/admin/users")).status_code == 401
        await login(client)
        blocked = await client.get(f"{API}/admin/users")
        assert (blocked.status_code, blocked.json()["error"]["code"]) == (403, "admin_only")
    async with client_at(api, "192.0.2.50") as admin:
        await login(admin, email="owner@example.com")
        listed = await admin.get(f"{API}/admin/users", params={"q": "ada"})
    assert listed.status_code == 200
    assert [u["email"] for u in listed.json()["items"]] == ["ada@example.com"]


async def test_admins_change_roles_and_suspend_with_audit_entries(api: FastAPI, session: AsyncSession) -> None:
    learner = await add_user(session)
    admin = await add_user(session, email="owner@example.com", role="admin")
    async with client_at(api, "192.0.2.1") as target, client_at(api, "192.0.2.2") as owner:
        await login(target)
        await login(owner, email="owner@example.com")
        promoted = await send(owner, "PATCH", f"/admin/users/{learner.id}", {"role": "admin"})
        assert promoted.json()["role"] == "admin"
        assert (await target.get(f"{API}/admin/users")).status_code == 200
        suspended = await send(owner, "PATCH", f"/admin/users/{learner.id}", {"status": "suspended"})
        assert suspended.json()["status"] == "suspended"
        assert (await me(target)).status_code == 401  # signed out at once
        self_change = await send(owner, "PATCH", f"/admin/users/{admin.id}", {"role": "learner"})
        assert (self_change.status_code, self_change.json()["error"]["code"]) == (403, "cannot_change_self")
        assert (await send(owner, "PATCH", f"/admin/users/{learner.id}", {})).status_code == 422
        assert (await send(owner, "PATCH", f"/admin/users/{uuid.uuid4()}", {"role": "admin"})).status_code == 404
    [role_change] = await fresh(session, AuditEntry, AuditEntry.action == "admin.role_changed")
    assert role_change.actor_id == admin.id
    assert role_change.target_id == str(learner.id)
    assert role_change.details == {"from": "learner", "to": "admin"}
    assert "admin.user_suspended" in await audit_actions(session)


# --- Account ------------------------------------------------------------------------------


async def test_settings_can_be_read_and_changed(api: FastAPI) -> None:
    async with client_at(api) as client:
        assert (await client.get(f"{API}/me/settings")).status_code == 401
        await register(client)
        defaults = (await client.get(f"{API}/me/settings")).json()
        assert (defaults["theme"], defaults["playback_rate"], defaults["timezone"]) == ("system", 1.0, "UTC")
        changed = await send(client, "PATCH", "/me/settings", {"theme": "dark", "timezone": "Asia/Kolkata"})
        assert (changed.json()["theme"], changed.json()["timezone"], changed.json()["captions_on"]) == (
            "dark",
            "Asia/Kolkata",
            True,
        )
        for bad in ({"timezone": "Mars/Base"}, {"theme": None}, {"playback_rate": 3}, {"colour": "red"}):
            assert (await send(client, "PATCH", "/me/settings", bad)).status_code == 422


async def test_consents_can_be_given_and_withdrawn(api: FastAPI, session: AsyncSession) -> None:
    async with client_at(api) as client:
        await register(client)
        given = await send(client, "POST", "/me/consents", {"kind": "recording", "version": RECORDING})
        assert {c["kind"] for c in given.json()} == {"terms", "privacy", "recording"}
        withdrawn = await send(
            client, "POST", "/me/consents", {"kind": "recording", "version": RECORDING, "granted": False}
        )
        assert {c["kind"] for c in withdrawn.json()} == {"terms", "privacy"}
        refused = await send(client, "POST", "/me/consents", {"kind": "terms", "version": TERMS, "granted": False})
        assert (refused.status_code, refused.json()["error"]["code"]) == (422, "consent_required")
    actions = await audit_actions(session)
    assert "account.consent_given" in actions
    assert "account.consent_withdrawn" in actions


async def test_only_published_versions_can_be_agreed_to(api: FastAPI, session: AsyncSession) -> None:
    async with client_at(api) as client:
        await register(client)
        for kind, version in (("recording", "v1"), ("transcription", "2099-01-01"), ("terms", RECORDING)):
            refused = await send(client, "POST", "/me/consents", {"kind": kind, "version": version})
            assert (refused.status_code, refused.json()["error"]["code"]) == (422, "unknown_version"), kind
        # A consent to an older text can still be withdrawn.
        user = (await fresh(session, User))[0]
        session.add(Consent(user_id=user.id, kind="recording", version="2025-01-01"))
        await session.commit()
        body = {"kind": "recording", "version": "2025-01-01", "granted": False}
        withdrawn = await send(client, "POST", "/me/consents", body)
        assert {c["kind"] for c in withdrawn.json()} == {"terms", "privacy"}


async def test_onboarding_saves_the_answers_and_the_recording_consent(api: FastAPI, session: AsyncSession) -> None:
    async with client_at(api) as client:
        await register(client)
        before = (await client.get(f"{API}/me/settings")).json()
        assert (before["goal"], before["onboarded_at"]) == (None, None)
        answers = {
            "goal": "job_search",
            "daily_goal_minutes": 30,
            "text_only_mode": False,
            "timezone": "Asia/Kolkata",
            "recording_consent_version": RECORDING,
        }
        done = await send(client, "POST", "/me/onboarding", answers)
        assert done.status_code == 200
        saved = done.json()
        assert (saved["goal"], saved["daily_goal_minutes"], saved["text_only_mode"], saved["timezone"]) == (
            "job_search",
            30,
            False,
            "Asia/Kolkata",
        )
        assert saved["onboarded_at"] is not None
        consents = (await client.get(f"{API}/me/consents")).json()
        assert ("recording", RECORDING) in {(c["kind"], c["version"]) for c in consents}

        # Answering again changes the answers but keeps the first date, and needs no consent.
        again = await send(
            client, "POST", "/me/onboarding", {"goal": "curiosity", "daily_goal_minutes": 0, "text_only_mode": True}
        )
        assert (again.json()["goal"], again.json()["text_only_mode"], again.json()["timezone"]) == (
            "curiosity",
            True,
            "Asia/Kolkata",
        )
        assert again.json()["onboarded_at"] == saved["onboarded_at"]
    actions = await audit_actions(session)
    assert actions.count("account.onboarded") == 2
    assert actions.count("account.consent_given") == 1


async def test_onboarding_without_consent_records_none(api: FastAPI, session: AsyncSession) -> None:
    async with client_at(api) as client:
        await register(client)
        answers = {"goal": "school", "daily_goal_minutes": 10, "text_only_mode": True}
        assert (await send(client, "POST", "/me/onboarding", answers)).status_code == 200
        consents = (await client.get(f"{API}/me/consents")).json()
        assert {c["kind"] for c in consents} == {"terms", "privacy"}


async def test_onboarding_refuses_bad_answers_and_signed_out_visitors(api: FastAPI) -> None:
    good = {"goal": "school", "daily_goal_minutes": 10, "text_only_mode": True}
    async with client_at(api) as client:
        assert (await send(client, "POST", "/me/onboarding", good)).status_code == 401
        await register(client)
        for bad in (
            {**good, "goal": "fame"},
            {**good, "daily_goal_minutes": 241},
            {**good, "timezone": "Mars/Base"},
            {**good, "recording_consent_version": "has spaces"},
            {key: value for key, value in good.items() if key != "goal"},
            {**good, "extra": True},
        ):
            assert (await send(client, "POST", "/me/onboarding", bad)).status_code == 422, bad


async def test_the_goal_can_be_changed_in_settings(api: FastAPI) -> None:
    async with client_at(api) as client:
        await register(client)
        changed = await send(client, "PATCH", "/me/settings", {"goal": "curiosity"})
        assert (changed.status_code, changed.json()["goal"], changed.json()["onboarded_at"]) == (200, "curiosity", None)
        assert (await send(client, "PATCH", "/me/settings", {"goal": "fame"})).status_code == 422


async def test_deleting_the_account_needs_the_password_and_removes_it(api: FastAPI, session: AsyncSession) -> None:
    async with client_at(api) as client:
        await register(client)
        wrong = await send(client, "DELETE", "/me", {"password": "not the right password"})
        assert (wrong.status_code, wrong.json()["error"]["code"]) == (403, "wrong_password")
        deleted = await send(client, "DELETE", "/me", {"password": PASSWORD})
        assert deleted.status_code == 204
        assert (await me(client)).status_code == 401
    for model in (User, AuthSession, Consent, UserSettings, EmailToken):
        assert await fresh(session, model) == []
    entries = await fresh(session, AuditEntry)
    assert "account.deleted" in [e.action for e in entries]
    assert all(e.actor_id is None and e.target_id is None for e in entries)


async def test_a_link_to_an_address_nobody_confirmed_repeats_no_name(
    api: FastAPI, session: AsyncSession, mailer: MemoryMailer
) -> None:
    """Anyone can sign up with somebody else's address, and would choose what we write to them."""
    async with client_at(api) as client:
        assert (await register(client, display_name="Win at evil.example")).status_code == 201
        assert (await send(client, "POST", "/auth/request-reset", {"email": "ada@example.com"})).status_code == 202
        assert len(mailer.sent) == 2
        assert all("evil.example" not in email.text for email in mailer.sent)
        await session.execute(update(User).values(email_verified_at=now()))
        await session.commit()
        await send(client, "POST", "/auth/request-reset", {"email": "ada@example.com"})
        assert "Hi Win at evil.example," in mailer.sent[-1].text


@pytest.mark.parametrize("meanwhile", ["reset", "suspended"])
async def test_a_sign_in_does_not_outlive_a_change_made_while_the_password_was_checked(
    api: FastAPI, session: AsyncSession, connection: AsyncConnection, monkeypatch: pytest.MonkeyPatch, meanwhile: str
) -> None:
    """Checking a password takes a moment. A new password chosen in it signs everyone out."""
    user = await add_user(session)
    check = passwords.verify_password

    async def slowly(stored: str | None, password: str) -> tuple[bool, str | None]:
        found = await check(stored, password)
        change = {"password_hash": "another"} if meanwhile == "reset" else {"status": "suspended"}
        await connection.execute(update(User).where(User.id == user.id).values(**change))
        return found

    monkeypatch.setattr(auth_routes, "verify_password", slowly)
    async with client_at(api) as client:
        assert (await login(client)).status_code in (401, 403)
        assert (await me(client)).status_code == 401
    assert await fresh(session, AuthSession) == []


async def test_signing_up_ends_the_sign_in_that_was_there(api: FastAPI, session: AsyncSession) -> None:
    async with client_at(api) as client:
        await register(client)
        await register(client, "bob@example.com")
        assert (await me(client)).json()["email"] == "bob@example.com"
    live = await fresh(session, AuthSession, AuthSession.revoked_at.is_(None))
    assert len(live) == 1


# --- A site without e-mail ------------------------------------------------------------------


async def test_a_site_without_e_mail_makes_accounts_and_refuses_to_send_links(
    connection: AsyncConnection, session: AsyncSession, mailer: MemoryMailer
) -> None:
    app = make_app(connection, mailer, email_backend="none")
    async with client_at(app) as client:
        assert (await register(client)).status_code == 201
        assert (await me(client)).json()["email_verified"] is False
        change = {"email": "new@example.com", "password": PASSWORD}
        refused = [
            await send(client, "POST", "/auth/request-verification"),
            await send(client, "POST", "/auth/request-reset", {"email": "ada@example.com"}),
            await send(client, "POST", "/me/email", change),
        ]
        assert [(r.status_code, r.json()["error"]["code"]) for r in refused] == [(404, "email_off")] * 3
    assert mailer.sent == []
    assert await fresh(session, EmailToken) == []
