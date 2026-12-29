"""Continue with Google, against a stand-in for Google on this computer (tests/google_server.py):
who gets which account, and every answer that must not sign anybody in."""

from __future__ import annotations

import json
import re
import threading
import time
from collections.abc import Iterator
from datetime import timedelta
from typing import Any
from urllib.parse import parse_qs, parse_qsl, urlencode, urlsplit

import pytest
from argon2 import PasswordHasher
from argon2.profiles import CHEAPEST
from fastapi import FastAPI
from httpx import AsyncClient, Response
from pydantic import ValidationError
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from tests import factories as f
from tests.conftest import BASE_URL, WEB_ORIGIN, ConnectionDatabase, make_settings
from tests.google_server import CLIENT_ID, CLIENT_SECRET, GoogleServer, Person, StandIn, subject_for
from tests.test_auth_api import (
    API,
    PASSWORD,
    PINNED_TIME,
    TERMS,
    add_user,
    audit_actions,
    client_at,
    fresh,
    link_token,
    login,
    me,
    register,
    send,
    set_cookie,
)
from thinktrace_api.auth import google, passwords, rate_limit, sealed
from thinktrace_api.auth.sessions import now
from thinktrace_api.mailer import MemoryMailer
from thinktrace_api.main import create_app
from thinktrace_api.models import (
    AuditEntry,
    AuthSession,
    Consent,
    FeatureFlag,
    GoogleAccount,
    Invite,
    User,
    UserSettings,
)
from thinktrace_api.routers.google import clean_next, suggested_name
from thinktrace_api.security import sha256_hex

pytestmark = pytest.mark.anyio

CALLBACK = f"{BASE_URL}{API}/auth/google/callback"
ASHA = Person()
KEYS = {"google_client_id": CLIENT_ID, "google_client_secret": CLIENT_SECRET}


@pytest.fixture(autouse=True)
def quick_and_pinned(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(passwords, "hasher", PasswordHasher.from_parameters(CHEAPEST))
    monkeypatch.setattr(rate_limit, "clock", lambda: PINNED_TIME)


@pytest.fixture(scope="module")
def server() -> Iterator[GoogleServer]:
    with GoogleServer(0, frozenset({CALLBACK})) as running:
        thread = threading.Thread(target=running.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
        thread.start()
        yield running
        running.shutdown()


@pytest.fixture
def stand_in(server: GoogleServer) -> StandIn:
    server.stand_in = StandIn(frozenset({CALLBACK}))
    return server.stand_in


@pytest.fixture
def mailer() -> MemoryMailer:
    return MemoryMailer()


def app_with(connection: AsyncConnection, mailer: MemoryMailer, server: GoogleServer, **settings: Any) -> FastAPI:
    values = {**KEYS, "google_stand_in": server.address, **settings}
    return create_app(make_settings(**values), database=ConnectionDatabase(connection), mailer=mailer)


@pytest.fixture
def api(connection: AsyncConnection, mailer: MemoryMailer, server: GoogleServer, stand_in: StandIn) -> FastAPI:
    return app_with(connection, mailer, server)


async def begin(client: AsyncClient, next_page: str = "/") -> dict[str, str]:
    """Press the button: what the browser takes along to Google."""
    response = await send(client, "POST", "/auth/google/start", {"next": next_page})
    assert response.status_code == 200, response.text
    return dict(parse_qsl(urlsplit(response.json()["url"]).query))


async def come_back(client: AsyncClient, address: str) -> str:
    """Follow the link back from Google: the page of the website it ends on."""
    response = await client.get(address)
    assert response.status_code == 303, response.text
    location = response.headers["location"]
    assert location.startswith(f"{WEB_ORIGIN}/")
    return location.removeprefix(WEB_ORIGIN)


async def through_google(client: AsyncClient, stand_in: StandIn, person: Person = ASHA, next_page: str = "/") -> str:
    return await come_back(client, stand_in.agree(await begin(client, next_page), person))


async def google_signup(client: AsyncClient, **extra: Any) -> Response:
    body = {"display_name": "Asha", "terms_version": TERMS, **extra}
    return await send(client, "POST", "/auth/google/signup", body)


async def google_link(client: AsyncClient, password: str = PASSWORD) -> Response:
    return await send(client, "POST", "/auth/google/link", {"password": password})


async def pending(client: AsyncClient) -> dict[str, Any]:
    body: dict[str, Any] = (await client.get(f"{API}/auth/google/pending")).json()
    return body


async def nobody_got_in(client: AsyncClient, session: AsyncSession) -> None:
    assert (await me(client)).status_code == 401
    assert (await pending(client))["step"] == "none"
    assert await fresh(session, GoogleAccount) == []
    assert await fresh(session, AuthSession) == []


# --- Who gets which account ---------------------------------------------------------------


async def test_somebody_new_agrees_to_the_terms_and_then_has_an_account(
    api: FastAPI, session: AsyncSession, stand_in: StandIn, mailer: MemoryMailer
) -> None:
    async with client_at(api) as client:
        assert await through_google(client, stand_in, next_page="/practice?topic=arrays") == (
            "/google?next=%2Fpractice%3Ftopic%3Darrays"
        )
        # Nothing exists before they agree.
        assert (await me(client)).status_code == 401
        assert await fresh(session, User) == []
        assert await pending(client) == {
            "step": "signup",
            "email": "asha@gmail.com",
            "display_name": "Asha Learner",
        }
        response = await google_signup(client, timezone="Asia/Kolkata")
        assert response.status_code == 201, response.text
        body = response.json()
        assert (body["email"], body["display_name"], body["role"]) == ("asha@gmail.com", "Asha", "learner")
        assert body["email_verified"] is True
        assert body["has_password"] is False
        cookie = set_cookie(response, "tt_session")
        assert "HttpOnly" in cookie
        assert "samesite=lax" in cookie.lower()
        assert (await me(client)).json()["id"] == body["id"]
        assert (await pending(client))["step"] == "none"

    [user] = await fresh(session, User)
    assert user.password_hash is None
    [connection] = await fresh(session, GoogleAccount)
    assert (connection.subject, connection.user_id) == (subject_for("asha@gmail.com"), user.id)
    assert {(c.kind, c.version) for c in await fresh(session, Consent)} == {("terms", TERMS), ("privacy", TERMS)}
    [settings] = await fresh(session, UserSettings)
    assert settings.timezone == "Asia/Kolkata"
    [entry] = await fresh(session, AuditEntry)
    assert (entry.action, entry.details["with"]) == ("auth.register", "google")
    assert mailer.sent == []  # Google runs the mailbox, so there is nothing to confirm


async def test_coming_back_later_signs_in_at_once(api: FastAPI, session: AsyncSession, stand_in: StandIn) -> None:
    async with client_at(api) as client, client_at(api, ip="203.0.113.11") as phone:
        await through_google(client, stand_in)
        user_id = (await google_signup(client)).json()["id"]
        assert await through_google(phone, stand_in, next_page="/learn") == "/google?next=%2Flearn"
        assert (await me(phone)).json()["id"] == user_id
        assert (await pending(phone))["step"] == "none"
    assert await audit_actions(session) == ["auth.register", "auth.login"]
    [user] = await fresh(session, User)
    assert user.last_login_at is not None


async def test_google_knows_them_by_number_not_by_address(
    api: FastAPI, session: AsyncSession, stand_in: StandIn
) -> None:
    async with client_at(api) as client, client_at(api, ip="203.0.113.11") as stranger:
        await through_google(client, stand_in, Person(subject="111"))
        user_id = (await google_signup(client)).json()["id"]
        # The same person with a new address at Google keeps the account, and its address here.
        await through_google(client, stand_in, Person(email="asha.new@gmail.com", subject="111"))
        body = (await me(client)).json()
        assert (body["id"], body["email"]) == (user_id, "asha@gmail.com")
        # Another person who now has the old address does not get in.
        await through_google(stranger, stand_in, Person(subject="222"))
        assert (await me(stranger)).status_code == 401
        assert (await pending(stranger))["step"] == "link"
    assert len(await fresh(session, User)) == 1


async def test_an_account_with_a_password_is_connected_once_it_is_typed(
    api: FastAPI, session: AsyncSession, stand_in: StandIn, mailer: MemoryMailer
) -> None:
    user = await add_user(session, "Asha@Gmail.com", display_name="Asha")
    async with client_at(api) as client, client_at(api, ip="203.0.113.11") as phone:
        await through_google(client, stand_in)
        assert (await me(client)).status_code == 401
        assert (await pending(client))["step"] == "link"
        # It cannot be made into a new account instead.
        assert (await google_signup(client)).json()["error"]["code"] == "google_expired"

        refused = await google_link(client, "not the password")
        assert (refused.status_code, refused.json()["error"]["code"]) == (403, "wrong_password")
        assert (await me(client)).status_code == 401
        assert await fresh(session, GoogleAccount) == []

        response = await google_link(client)
        assert response.status_code == 200, response.text
        assert response.json()["id"] == str(user.id)
        assert response.json()["has_password"] is True
        assert (await me(client)).json()["email_verified"] is True

        await through_google(phone, stand_in)
        assert (await me(phone)).json()["id"] == str(user.id)
        assert (await login(phone, "asha@gmail.com")).status_code == 200  # the password still works
    assert await audit_actions(session) == [
        "auth.login_failed",
        "auth.google_connected",
        "auth.login",
        "auth.login",
        "auth.login",
    ]
    [told] = mailer.sent
    assert told.to == "Asha@Gmail.com"
    assert "connected to the Google account" in told.text


async def test_password_tries_are_counted_together_with_signing_in(
    api: FastAPI, session: AsyncSession, stand_in: StandIn
) -> None:
    await add_user(session, "asha@gmail.com")
    async with client_at(api) as client:
        await through_google(client, stand_in)
        for _ in range(3):
            assert (await google_link(client, "wrong")).status_code == 403
        for _ in range(2):
            assert (await login(client, "asha@gmail.com", "wrong")).status_code == 401
        assert (await google_link(client)).status_code == 429


async def test_an_account_has_at_most_one_google_account(
    api: FastAPI, session: AsyncSession, stand_in: StandIn
) -> None:
    user = await add_user(session, "asha@gmail.com")
    await f.add(session, GoogleAccount(subject="111", user_id=user.id))
    async with client_at(api) as client:
        await through_google(client, stand_in, Person(subject="222"))
        response = await google_link(client)
        assert (response.status_code, response.json()["error"]["code"]) == (409, "google_taken")
        assert (await me(client)).status_code == 401
    assert [row.subject for row in await fresh(session, GoogleAccount)] == ["111"]


async def test_signing_up_in_two_tabs_makes_one_account(api: FastAPI, session: AsyncSession, stand_in: StandIn) -> None:
    async with client_at(api) as client, client_at(api) as other:
        await through_google(client, stand_in)
        await through_google(other, stand_in)
        assert (await google_signup(client)).status_code == 201
        response = await google_signup(other)
        assert (response.status_code, response.json()["error"]["code"]) == (409, "email_taken")
    assert len(await fresh(session, User)) == 1


async def test_a_suspended_account_stays_shut(api: FastAPI, session: AsyncSession, stand_in: StandIn) -> None:
    user = await add_user(session, "asha@gmail.com", status="suspended")
    async with client_at(api) as client:
        await through_google(client, stand_in)
        response = await google_link(client)
        assert (response.status_code, response.json()["error"]["code"]) == (403, "account_suspended")
        await f.add(session, GoogleAccount(subject=subject_for("asha@gmail.com"), user_id=user.id))
        assert await through_google(client, stand_in) == "/login?google=suspended"
        assert (await me(client)).status_code == 401
    assert [entry.details["reason"] for entry in await fresh(session, AuditEntry)] == ["suspended", "suspended"]


async def test_signing_in_with_google_ends_the_sign_in_that_was_there(
    api: FastAPI, session: AsyncSession, stand_in: StandIn
) -> None:
    async with client_at(api) as client:
        await through_google(client, stand_in)
        await google_signup(client)
        before = client.cookies["tt_session"]
        await through_google(client, stand_in)
        assert client.cookies["tt_session"] != before
    [old] = await fresh(session, AuthSession, AuthSession.token_hash == sha256_hex(before))
    assert old.revoked_at is not None


# --- Addresses ----------------------------------------------------------------------------


async def test_an_address_google_has_not_checked_is_refused(
    api: FastAPI, session: AsyncSession, stand_in: StandIn
) -> None:
    async with client_at(api) as client:
        back = await through_google(client, stand_in, Person(verified=False), next_page="/learn")
        assert back == "/login?google=unverified&next=%2Flearn"
        await nobody_got_in(client, session)


@pytest.mark.parametrize("said", ["true", 1, None])
async def test_checked_means_exactly_true(api: FastAPI, session: AsyncSession, stand_in: StandIn, said: object) -> None:
    stand_in.claims = lambda claims: claims | {"email_verified": said}
    async with client_at(api) as client:
        assert await through_google(client, stand_in) == "/login?google=unverified"
        await nobody_got_in(client, session)


@pytest.mark.parametrize(
    ("email", "domain", "confirmed"),
    [("a@gmail.com", None, True), ("a@school.example", "school.example", True), ("a@other.example", None, False)],
)
async def test_an_address_that_google_does_not_run_still_has_to_be_confirmed(
    api: FastAPI, stand_in: StandIn, mailer: MemoryMailer, email: str, domain: str | None, confirmed: bool
) -> None:
    async with client_at(api) as client:
        await through_google(client, stand_in, Person(email=email, hosted_domain=domain))
        assert (await google_signup(client)).json()["email_verified"] is confirmed
    assert [sent.to for sent in mailer.sent] == ([] if confirmed else [email])


# --- Sign-up modes ------------------------------------------------------------------------


async def test_closed_sign_up_keeps_new_people_out_and_lets_others_in(
    connection: AsyncConnection,
    session: AsyncSession,
    mailer: MemoryMailer,
    server: GoogleServer,
    stand_in: StandIn,
) -> None:
    api = app_with(connection, mailer, server, signup_mode="closed")
    await add_user(session, "known@gmail.com")
    async with client_at(api) as client:
        assert await through_google(client, stand_in) == "/login?google=closed"
        assert (await pending(client))["step"] == "none"
        await through_google(client, stand_in, Person(email="known@gmail.com"))
        assert (await google_link(client)).status_code == 200


async def test_closing_sign_up_also_stops_who_is_halfway(
    api: FastAPI, session: AsyncSession, stand_in: StandIn
) -> None:
    async with client_at(api) as client:
        await through_google(client, stand_in)
        await f.add(session, FeatureFlag(key="SIGNUP_MODE", enabled=True, value="closed"))
        response = await google_signup(client)
        assert (response.status_code, response.json()["error"]["code"]) == (403, "signup_closed")
    assert await fresh(session, User) == []


async def test_an_invite_is_needed_with_google_too(
    connection: AsyncConnection,
    session: AsyncSession,
    mailer: MemoryMailer,
    server: GoogleServer,
    stand_in: StandIn,
) -> None:
    api = app_with(connection, mailer, server, signup_mode="invite")
    await f.add(session, Invite(code_hash=sha256_hex("come-in"), max_uses=1))
    async with client_at(api) as client:
        await through_google(client, stand_in)
        assert (await google_signup(client)).json()["error"]["code"] == "invite_required"
        assert (await google_signup(client, invite_code="wrong")).json()["error"]["code"] == "invite_invalid"
        assert (await google_signup(client, invite_code="come-in")).status_code == 201
    [invite] = await fresh(session, Invite)
    assert invite.uses == 1


async def test_only_the_terms_in_force_can_be_agreed_to(api: FastAPI, session: AsyncSession, stand_in: StandIn) -> None:
    async with client_at(api) as client:
        await through_google(client, stand_in)
        response = await google_signup(client, terms_version="1999-01-01")
        assert (response.status_code, response.json()["error"]["code"]) == (422, "unknown_version")
        assert (await send(client, "POST", "/auth/google/signup", {"display_name": "Asha"})).status_code == 422
    assert await fresh(session, User) == []


# --- Replies that must not work -----------------------------------------------------------


def without(claims: dict[str, Any], name: str) -> dict[str, Any]:
    return {key: value for key, value in claims.items() if key != name}


LIES: dict[str, Any] = {
    "another writer": lambda c: c | {"iss": "https://accounts.google.com.evil.example"},
    "no writer": lambda c: without(c, "iss"),
    "another app": lambda c: c | {"aud": "another-app.apps.example"},
    "several apps": lambda c: c | {"aud": [CLIENT_ID, "another-app.apps.example"]},
    "too old": lambda c: c | {"exp": int(time.time()) - 120},
    "no end": lambda c: without(c, "exp"),
    "an end that is no number": lambda c: c | {"exp": "tomorrow"},
    "an end that is true": lambda c: c | {"exp": True},
    "another sign-in": lambda c: c | {"nonce": "somebody-else's"},
    "no sign-in": lambda c: without(c, "nonce"),
    "nobody": lambda c: without(c, "sub"),
    "an empty number": lambda c: c | {"sub": ""},
    "a number that is too long": lambda c: c | {"sub": "1" * 256},
    "no address": lambda c: without(c, "email"),
    "no real address": lambda c: c | {"email": "not an address"},
}


@pytest.mark.parametrize("lie", LIES)
async def test_a_statement_that_does_not_fit_signs_nobody_in(
    api: FastAPI, session: AsyncSession, stand_in: StandIn, lie: str
) -> None:
    stand_in.claims = LIES[lie]
    async with client_at(api) as client:
        assert await through_google(client, stand_in) == "/login?google=failed"
        await nobody_got_in(client, session)


@pytest.mark.parametrize(
    "answer",
    [
        (200, b"<html>"),
        (200, b"[]"),
        (200, b"{}"),
        (200, b'{"id_token": 5}'),
        (200, b'{"id_token": "one.two"}'),
        (200, b'{"id_token": "a.!!!.c"}'),
        (200, b'{"id_token": "a.WzFd.c"}'),
        (200, b"x" * (google.MAX_ANSWER_BYTES + 1)),
        (302, b""),
        (400, b'{"error": "a secret thing"}'),
        (500, b"broken"),
    ],
)
async def test_an_answer_that_makes_no_sense_signs_nobody_in(
    api: FastAPI, session: AsyncSession, stand_in: StandIn, answer: tuple[int, bytes], caplog: pytest.LogCaptureFixture
) -> None:
    stand_in.answer = answer
    async with client_at(api) as client:
        assert await through_google(client, stand_in) == "/login?google=failed"
        await nobody_got_in(client, session)
    assert "a secret thing" not in caplog.text


async def test_google_not_answering_is_said_calmly(
    connection: AsyncConnection, session: AsyncSession, mailer: MemoryMailer, server: GoogleServer, stand_in: StandIn
) -> None:
    api = app_with(connection, mailer, server, google_stand_in="http://127.0.0.1:1")
    async with client_at(api) as client:
        assert await through_google(client, stand_in) == "/login?google=failed"
        await nobody_got_in(client, session)


async def test_a_reply_works_once(api: FastAPI, stand_in: StandIn) -> None:
    async with client_at(api) as client:
        address = stand_in.agree(await begin(client), ASHA)
        assert await come_back(client, address) == "/google?next=%2F"
        assert await come_back(client, address) == "/login?google=expired"
    assert len(stand_in.asked) == 1


async def test_a_used_code_does_not_work_with_the_cookie_put_back(
    api: FastAPI, session: AsyncSession, stand_in: StandIn
) -> None:
    async with client_at(api) as client, client_at(api) as thief:
        address = stand_in.agree(await begin(client), ASHA)
        cookie = client.cookies["tt_google"]
        await come_back(client, address)
        thief.cookies.set("tt_google", cookie)
        assert await come_back(thief, address) == "/login?google=failed"
        await nobody_got_in(thief, session)


async def test_a_reply_works_only_in_the_browser_that_asked(
    api: FastAPI, session: AsyncSession, stand_in: StandIn
) -> None:
    """Otherwise a link could sign somebody in to a stranger's account without their noticing."""
    async with client_at(api) as attacker, client_at(api) as victim:
        address = stand_in.agree(await begin(attacker), Person(email="attacker@gmail.com"))
        assert await come_back(victim, address) == "/login?google=expired"
        await begin(victim)  # also with a sign-in of their own under way
        assert await come_back(victim, address) == "/login?google=expired"
        await nobody_got_in(victim, session)
    assert stand_in.asked == []


async def test_a_code_for_another_sign_in_does_not_work(api: FastAPI, session: AsyncSession, stand_in: StandIn) -> None:
    async with client_at(api) as attacker, client_at(api) as victim:
        stolen = parse_qs(urlsplit(stand_in.agree(await begin(victim), ASHA)).query)["code"][0]
        own = await begin(attacker)
        address = f"{CALLBACK}?{urlencode({'state': own['state'], 'code': stolen})}"
        assert await come_back(attacker, address) == "/login?google=failed"
        await nobody_got_in(attacker, session)


@pytest.mark.parametrize("query", ["", "state=", "code=4/abc", "state=made-up&code=4/abc", "state=%FF&code=a"])
async def test_a_made_up_reply_does_nothing(api: FastAPI, session: AsyncSession, stand_in: StandIn, query: str) -> None:
    async with client_at(api) as client:
        assert await come_back(client, f"{CALLBACK}?{query}") == "/login?google=expired"
        await begin(client)
        assert await come_back(client, f"{CALLBACK}?{query}") == "/login?google=expired"
        await nobody_got_in(client, session)
    assert stand_in.asked == []


async def test_a_reply_with_a_null_character_is_refused_before_anything_else(api: FastAPI, stand_in: StandIn) -> None:
    async with client_at(api) as client:
        assert (await client.get(f"{CALLBACK}?state=a&code=%00")).status_code == 422
    assert stand_in.asked == []


async def test_taking_too_long_means_starting_again(
    api: FastAPI, session: AsyncSession, stand_in: StandIn, monkeypatch: pytest.MonkeyPatch
) -> None:
    async with client_at(api) as client:
        address = stand_in.agree(await begin(client), ASHA)
        monkeypatch.setattr(sealed, "clock", lambda: time.time() + 11 * 60)
        assert await come_back(client, address) == "/login?google=expired"
        monkeypatch.undo()
        await through_google(client, stand_in)
        monkeypatch.setattr(sealed, "clock", lambda: time.time() + 31 * 60)
        assert (await pending(client))["step"] == "none"
        assert (await google_signup(client)).json()["error"]["code"] == "google_expired"
    assert await fresh(session, User) == []


async def test_what_google_said_cannot_be_changed_in_the_cookie(
    api: FastAPI, session: AsyncSession, stand_in: StandIn
) -> None:
    settings = make_settings(**KEYS)
    note = {"step": "signup", "subject": "1", "email": "boss@gmail.com", "name": "", "theirs_now": "yes"}
    async with client_at(api) as client:
        started = await begin(client)
        real = client.cookies["tt_google"]
        body, _, signature = sealed.seal(settings, "tt_google_pending", note, lifetime_seconds=60).partition(".")
        elsewhere = sealed.seal(
            make_settings(**KEYS, session_secret="x" * 40), "tt_google_pending", note, lifetime_seconds=60
        )
        for forged in (elsewhere, f"{body}.{'0' * len(signature)}", f"{body}.", body, real, "é.é", "a" * 5000):
            client.cookies.delete("tt_google_pending")
            headers = {b"Cookie": f"tt_google_pending={forged}".encode()}
            got = await client.get(f"{API}/auth/google/pending", headers=headers)
            assert got.json()["step"] == "none", forged[:40]
        assert started["state"]
    assert await fresh(session, User) == []


async def test_pressing_cancel_at_google_goes_back_to_the_sign_in_page(api: FastAPI, stand_in: StandIn) -> None:
    async with client_at(api) as client:
        query = {"state": (await begin(client, "/learn"))["state"], "error": "access_denied"}
        assert await come_back(client, f"{CALLBACK}?{urlencode(query)}") == "/login?google=cancelled&next=%2Flearn"
        query = {"state": (await begin(client))["state"], "error": "server_error"}
        assert await come_back(client, f"{CALLBACK}?{urlencode(query)}") == "/login?google=failed"


async def test_starting_and_coming_back_are_limited(api: FastAPI, stand_in: StandIn) -> None:
    async with client_at(api) as client:
        for _ in range(10):
            assert await come_back(client, CALLBACK) == "/login?google=expired"
        assert await come_back(client, CALLBACK) == "/login?google=busy"
        for _ in range(10):
            await begin(client)
        assert (await send(client, "POST", "/auth/google/start", {})).status_code == 429


# --- What goes to Google, and what stays here ---------------------------------------------


async def test_google_is_asked_for_little_and_the_browser_never_sees_the_secret(
    api: FastAPI, session: AsyncSession, stand_in: StandIn, caplog: pytest.LogCaptureFixture
) -> None:
    async with client_at(api) as client:
        response = await send(client, "POST", "/auth/google/start", {"next": "/learn"})
        asked = dict(parse_qsl(urlsplit(response.json()["url"]).query))
        assert asked["scope"] == "openid email profile"
        assert "access_type" not in asked  # no lasting access
        cookie = set_cookie(response, "tt_google")
        assert "HttpOnly" in cookie
        assert "Max-Age=600" in cookie
        address = stand_in.agree(asked, ASHA)
        came_back = await client.get(address)
        seen = response.text + cookie + str(came_back.headers) + came_back.text
        assert CLIENT_SECRET not in seen
        await google_signup(client)
    [form] = stand_in.asked
    assert form["client_secret"] == CLIENT_SECRET
    for private in (CLIENT_SECRET, form["code"], form["code_verifier"], asked["state"], "asha@gmail.com"):
        assert private not in caplog.text


async def test_the_real_address_is_used_without_a_stand_in(connection: AsyncConnection, mailer: MemoryMailer) -> None:
    api = create_app(make_settings(**KEYS), database=ConnectionDatabase(connection), mailer=mailer)
    async with client_at(api) as client:
        url = (await send(client, "POST", "/auth/google/start", {})).json()["url"]
    assert url.startswith("https://accounts.google.com/o/oauth2/v2/auth?")
    assert dict(parse_qsl(urlsplit(url).query))["redirect_uri"] == CALLBACK


async def test_over_https_the_cookies_are_locked_to_the_api(
    connection: AsyncConnection, mailer: MemoryMailer, server: GoogleServer, stand_in: StandIn
) -> None:
    api = app_with(connection, mailer, server, cookie_secure=True)
    async with client_at(api, base_url="https://127.0.0.1:8765") as client:
        response = await send(client, "POST", "/auth/google/start", {})
        cookie = set_cookie(response, "__Host-tt_google")
        assert "Secure" in cookie
        assert "Path=/" in cookie
        assert "Domain" not in cookie


async def test_without_keys_there_is_no_google(connection: AsyncConnection, mailer: MemoryMailer) -> None:
    for keys in ({}, {"google_client_id": CLIENT_ID}, {"google_client_id": "", "google_client_secret": ""}):
        api = create_app(make_settings(**keys), database=ConnectionDatabase(connection), mailer=mailer)
        async with client_at(api) as client:
            assert (await client.get("/health")).json()["flags"]["google_sign_in"] is False
            response = await send(client, "POST", "/auth/google/start", {})
            assert (response.status_code, response.json()["error"]["code"]) == (404, "google_off")
            assert (await google_signup(client)).status_code == 404
            assert (await google_link(client)).status_code == 404
            assert await come_back(client, CALLBACK) == "/login?google=failed"


async def test_the_site_is_told_that_google_is_on(api: FastAPI) -> None:
    async with client_at(api) as client:
        assert (await client.get("/health")).json()["flags"]["google_sign_in"] is True


async def test_every_step_needs_the_csrf_token(api: FastAPI) -> None:
    async with client_at(api) as client:
        for step in ("start", "signup", "link"):
            response = await client.post(f"{API}/auth/google/{step}", json={})
            assert (response.status_code, response.json()["error"]["code"]) == (403, "csrf_failed")


@pytest.mark.parametrize(
    ("asked", "kept"),
    [
        ("/practice?x=1#y", "/practice?x=1#y"),
        ("//evil.example", "/"),
        ("https://evil.example", "/"),
        ("/\\evil.example", "/"),
        ("/a\r\nSet-Cookie: x=1", "/"),
        ("/é", "/"),
        ("", "/"),
    ],
)
def test_only_a_path_of_the_website_is_kept(asked: str, kept: str) -> None:
    assert clean_next(asked) == kept


def test_the_name_from_google_is_only_a_suggestion() -> None:
    assert suggested_name("  Asha   Learner ") == "Asha Learner"
    assert suggested_name("") == ""
    assert suggested_name("a\u202eb") == ""
    assert suggested_name("x" * 200) == "x" * 60


# --- Accounts without a password ----------------------------------------------------------


async def _google_only(client: AsyncClient, stand_in: StandIn) -> str:
    await through_google(client, stand_in)
    user_id: str = (await google_signup(client)).json()["id"]
    return user_id


async def _long_ago(session: AsyncSession) -> None:
    await session.execute(update(AuthSession).values(created_at=now() - timedelta(minutes=11)))
    await session.commit()


async def test_no_password_opens_an_account_that_has_none(api: FastAPI, stand_in: StandIn) -> None:
    async with client_at(api) as client, client_at(api) as other:
        await _google_only(client, stand_in)
        for guess in ("None", "!", "password"):
            assert (await login(other, "asha@gmail.com", guess)).status_code == 401


async def test_deleting_an_account_without_a_password_needs_a_fresh_sign_in(
    api: FastAPI, session: AsyncSession, stand_in: StandIn
) -> None:
    async with client_at(api) as client:
        await _google_only(client, stand_in)
        await _long_ago(session)
        for body in ({}, {"password": "a guess"}):
            response = await send(client, "DELETE", "/me", body)
            assert (response.status_code, response.json()["error"]["code"]) == (403, "sign_in_again")
        await through_google(client, stand_in)
        assert (await send(client, "DELETE", "/me", {})).status_code == 204
    assert await fresh(session, User) == []
    assert await fresh(session, GoogleAccount) == []


async def test_leaving_the_password_out_does_not_help_when_there_is_one(api: FastAPI, session: AsyncSession) -> None:
    async with client_at(api) as client:
        await register(client)
        for method, path, body in (
            ("DELETE", "/me", {}),
            ("POST", "/me/email", {"email": "new@example.com"}),
        ):
            response = await send(client, method, path, body)
            assert (response.status_code, response.json()["error"]["code"]) == (403, "wrong_password")
    assert len(await fresh(session, User)) == 1


async def test_changing_the_address_without_a_password(
    api: FastAPI, session: AsyncSession, stand_in: StandIn, mailer: MemoryMailer
) -> None:
    async with client_at(api) as client:
        user_id = await _google_only(client, stand_in)
        await _long_ago(session)
        body = {"email": "asha@work.example"}
        assert (await send(client, "POST", "/me/email", body)).json()["error"]["code"] == "sign_in_again"
        await through_google(client, stand_in)
        assert (await send(client, "POST", "/me/email", body)).status_code == 202
        token = next(sent.text for sent in mailer.sent if sent.to == "asha@work.example")
        match = re.search(r"#token=([A-Za-z0-9_-]+)", token)
        assert match is not None
        assert (await send(client, "POST", "/auth/confirm-email-change", {"token": match.group(1)})).status_code == 200
        # Google still opens the same account.
        await through_google(client, stand_in)
        assert (await me(client)).json()["id"] == user_id


async def _reset(client: AsyncClient, mailer: MemoryMailer, email: str, password: str) -> None:
    await send(client, "POST", "/auth/request-reset", {"email": email})
    body = {"token": link_token(mailer), "password": password}
    assert (await send(client, "POST", "/auth/reset-password", body)).status_code == 204


async def test_a_reset_gives_a_google_account_a_password_as_well(
    api: FastAPI, stand_in: StandIn, mailer: MemoryMailer
) -> None:
    async with client_at(api) as client:
        user_id = await _google_only(client, stand_in)
        await _reset(client, mailer, "asha@gmail.com", PASSWORD)
        assert (await login(client, "asha@gmail.com")).json()["has_password"] is True
        await through_google(client, stand_in)
        assert (await me(client)).json()["id"] == user_id


async def test_a_new_password_shuts_out_a_google_account_that_a_thief_connected(
    api: FastAPI, session: AsyncSession, stand_in: StandIn, mailer: MemoryMailer
) -> None:
    user = await add_user(session, "asha@gmail.com", email_verified_at=now())
    await f.add(session, GoogleAccount(subject="the thief", user_id=user.id))
    async with client_at(api) as owner, client_at(api, ip="203.0.113.11") as thief:
        await through_google(thief, stand_in, Person(email="thief@gmail.com", subject="the thief"))
        assert (await me(thief)).json()["id"] == str(user.id)
        await _reset(owner, mailer, "asha@gmail.com", "a different long passphrase")
        assert (await me(thief)).status_code == 401
        await through_google(thief, stand_in, Person(email="thief@gmail.com", subject="the thief"))
        assert (await me(thief)).status_code == 401
        assert (await pending(thief))["step"] == "signup"  # an account of their own


async def test_so_does_proving_an_address_that_somebody_else_signed_up_with(
    api: FastAPI, session: AsyncSession, stand_in: StandIn, mailer: MemoryMailer
) -> None:
    """Google does not run this mailbox, so whoever had it before may have signed up with it."""
    before = Person(email="shared@other.example", subject="before")
    async with client_at(api) as former, client_at(api, ip="203.0.113.11") as owner:
        await through_google(former, stand_in, before)
        assert (await google_signup(former)).json()["email_verified"] is False
        await _reset(owner, mailer, "shared@other.example", PASSWORD)
        await through_google(former, stand_in, before)
        assert (await me(former)).status_code == 401
    assert await fresh(session, GoogleAccount) == []


# --- Settings -----------------------------------------------------------------------------

DEPLOYED: dict[str, Any] = {
    "app_env": "production",
    "database_url": "postgresql://u:p@db.example/thinktrace",
    "session_secret": "s" * 40,
    "web_origin": "https://www.example.com",
    "allowed_hosts": "api.example.com",
    "storage_backend": "s3",
    "s3_endpoint": "https://s3.example.com",
    "s3_bucket": "b",
    "s3_access_key": "k",
    "s3_secret_key": "s",
    "email_backend": "provider",
    "smtp_host": "smtp.example.com",
    "smtp_username": "u",
    "smtp_password": "p",
    "email_from": "ThinkTrace <no-reply@example.com>",
}


def test_a_deployment_takes_both_keys_or_none_and_no_stand_in() -> None:
    assert make_settings(**DEPLOYED).google_sign_in is False
    assert make_settings(**DEPLOYED, **KEYS).google_sign_in is True
    with pytest.raises(ValidationError, match="go together"):
        make_settings(**DEPLOYED, google_client_id=CLIENT_ID)
    with pytest.raises(ValidationError, match="only for tests"):
        make_settings(**DEPLOYED, **KEYS, google_stand_in="http://127.0.0.1:8767")


@pytest.mark.parametrize("address", ["http://evil.example", "https://127.0.0.1:1", "http://127.0.0.1:1@evil.example"])
def test_a_stand_in_can_only_be_on_this_computer(address: str) -> None:
    with pytest.raises(ValidationError, match="GOOGLE_STAND_IN"):
        make_settings(google_stand_in=address)


def test_showing_the_settings_hides_the_secret() -> None:
    shown = json.dumps(make_settings(**KEYS).redacted(), default=str)
    assert CLIENT_SECRET not in shown
