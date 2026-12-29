"""The second step for administrators: what it closes, what opens it, and what never does."""

from __future__ import annotations

from typing import Any
from urllib.parse import parse_qs, urlparse

import pyotp
import pytest
from fastapi import FastAPI
from httpx import AsyncClient, Response
from sqlalchemy import delete, update
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from tests.test_auth_api import (
    API,
    PASSWORD,
    add_user,
    audit_actions,
    client_at,
    fresh,
    link_token,
    login,
    mailer,
    make_app,
    send,
)
from thinktrace_api.auth.second_step import LASTS, qr_rows
from thinktrace_api.auth.sessions import now
from thinktrace_api.mailer import MemoryMailer
from thinktrace_api.models import AuthSession, RateLimitHit, RecoveryCode, SecondStep

__all__ = ["mailer"]  # a fixture, used by name
pytestmark = pytest.mark.anyio

STEP = "/me/second-step"
OWNER = "owner@example.com"
SECRET = "a session secret of the site, long enough"


@pytest.fixture
def site(connection: AsyncConnection, mailer: MemoryMailer) -> FastAPI:
    """A site that asks its administrators for the second step, as a deployed one does."""
    return make_app(connection, mailer, admin_second_step=True, session_secret=SECRET)


async def signed_in(site: FastAPI, ip: str = "203.0.113.10") -> AsyncClient:
    client = client_at(site, ip)
    assert (await login(client, OWNER)).status_code == 200
    return client


async def door(client: AsyncClient) -> str:
    """ "open", or why the admin pages are closed."""
    response = await client.get(f"{API}/admin/users")
    return "open" if response.status_code == 200 else str(response.json()["error"]["code"])


def code(response: Response) -> str:
    return "ok" if response.status_code < 300 else str(response.json()["error"]["code"])


async def turn_on(client: AsyncClient) -> tuple[pyotp.TOTP, list[str]]:
    made = await send(client, "POST", f"{STEP}/set-up", {"password": PASSWORD})
    assert made.status_code == 200, made.text
    app = pyotp.TOTP(made.json()["key"])
    # The code before this one, so that the test has the present one left for later.
    turned = await send(client, "POST", f"{STEP}/turn-on", {"code": app.at(now(), counter_offset=-1)})
    assert turned.status_code == 200, turned.text
    return app, turned.json()["recovery_codes"]


async def test_the_admin_pages_open_only_after_a_code(site: FastAPI, session: AsyncSession) -> None:
    owner = await add_user(session, OWNER, role="admin")
    laptop = await signed_in(site)
    assert await door(laptop) == "second_step_setup"
    assert (await laptop.get(f"{API}{STEP}")).json() == {"state": "off", "required": True, "recovery_codes_left": 0}

    app, codes = await turn_on(laptop)
    assert await door(laptop) == "open"
    assert (len(set(codes)), len(codes[0])) == (10, 19)
    assert (await laptop.get(f"{API}{STEP}")).json() == {"state": "done", "required": True, "recovery_codes_left": 10}

    # The password alone, in another browser, is not enough.
    other = await signed_in(site, "203.0.113.11")
    assert await door(other) == "second_step_needed"
    present = app.at(now())
    assert code(await send(other, "POST", f"{STEP}/give", {"code": f"{present[:3]} {present[3:]}"})) == "ok"
    assert await door(other) == "open"

    # Twelve hours later it is asked again.
    await session.execute(
        update(AuthSession).where(AuthSession.user_id == owner.id).values(second_step_at=now() - LASTS)
    )
    await session.commit()
    assert await door(other) == "second_step_needed"
    assert "admin.second_step_on" in await audit_actions(session)


async def test_a_code_works_once(site: FastAPI, session: AsyncSession) -> None:
    await add_user(session, OWNER, role="admin")
    client = await signed_in(site)
    app, codes = await turn_on(client)
    present = app.at(now())
    assert code(await send(client, "POST", f"{STEP}/give", {"code": present})) == "ok"
    thief = await signed_in(site, "203.0.113.11")
    assert code(await send(thief, "POST", f"{STEP}/give", {"code": present})) == "wrong_code"
    assert code(await send(thief, "POST", f"{STEP}/give", {"code": codes[0].upper()})) == "ok"
    assert (await thief.get(f"{API}{STEP}")).json()["recovery_codes_left"] == 9
    # The limit is for guessing by the minute; this is about the code itself.
    await session.execute(delete(RateLimitHit))
    await session.commit()
    assert code(await send(client, "POST", f"{STEP}/give", {"code": codes[0]})) == "wrong_code"
    assert (await audit_actions(session)).count("auth.second_step_failed") == 2


async def test_guessing_is_stopped(site: FastAPI, session: AsyncSession) -> None:
    await add_user(session, OWNER, role="admin")
    app, _ = await turn_on(await signed_in(site))
    guesser = await signed_in(site, "203.0.113.11")
    right = {app.at(now(), counter_offset=offset) for offset in range(-3, 4)}
    wrong = [f"{number:06}" for number in range(20) if f"{number:06}" not in right]
    answers = [code(await send(guesser, "POST", f"{STEP}/give", {"code": guess})) for guess in wrong[:6]]
    assert set(answers) <= {"wrong_code", "rate_limited"}
    assert answers[-1] == "rate_limited"
    assert await door(guesser) == "second_step_needed"


async def test_setting_up_takes_the_password_and_never_replaces_one_that_is_on(
    site: FastAPI, session: AsyncSession
) -> None:
    owner = await add_user(session, OWNER, role="admin")
    client = await signed_in(site)
    assert code(await send(client, "POST", f"{STEP}/set-up", {"password": "not the password"})) == "wrong_password"
    assert code(await send(client, "POST", f"{STEP}/turn-on", {"code": "123456"})) == "second_step_off"

    # Begun and left: nothing is on, and nobody is locked out.
    first = (await send(client, "POST", f"{STEP}/set-up", {"password": PASSWORD})).json()
    assert await door(client) == "second_step_setup"
    link = parse_qs(urlparse(first["link"]).query)
    assert (link["secret"], link["issuer"]) == ([first["key"]], ["ThinkTrace"])
    assert first["qr"] == qr_rows(first["link"])
    assert {len(row) for row in first["qr"]} == {len(first["qr"])}
    assert set("".join(first["qr"])) == {"0", "1"}
    assert code(await send(client, "POST", f"{STEP}/give", {"code": pyotp.TOTP(first["key"]).now()})) == (
        "second_step_off"
    )

    await session.execute(update(SecondStep).where(SecondStep.user_id == owner.id).values(turned_on_at=now()))
    await session.commit()
    intruder = await signed_in(site, "203.0.113.11")
    assert code(await send(intruder, "POST", f"{STEP}/set-up", {"password": PASSWORD})) in {
        "second_step_on",
        "rate_limited",
    }
    [row] = await fresh(session, SecondStep, SecondStep.user_id == owner.id)
    assert first["key"] not in (row.key_salt, *vars(row).values())


async def test_turning_it_off_takes_a_code_and_forgets_everything(site: FastAPI, session: AsyncSession) -> None:
    owner = await add_user(session, OWNER, role="admin")
    client = await signed_in(site)
    _, codes = await turn_on(client)
    replaced = await send(client, "POST", f"{STEP}/recovery-codes", {"code": codes[0]})
    newer = replaced.json()["recovery_codes"]
    assert set(newer).isdisjoint(codes)
    assert code(await send(client, "POST", f"{STEP}/turn-off", {"code": codes[1]})) == "wrong_code"
    assert code(await send(client, "POST", f"{STEP}/turn-off", {"code": newer[0]})) == "ok"
    assert await door(client) == "second_step_setup"
    assert await fresh(session, RecoveryCode, RecoveryCode.user_id == owner.id) == []


async def test_a_new_password_does_not_go_round_it(site: FastAPI, session: AsyncSession, mailer: MemoryMailer) -> None:
    """Whoever reads the owner's e-mail can choose a password, and still needs the phone."""
    await add_user(session, OWNER, role="admin")
    await turn_on(await signed_in(site))
    reader = client_at(site, "203.0.113.12")
    await send(reader, "POST", "/auth/request-reset", {"email": OWNER})
    token = link_token(mailer)
    chosen = "another long passphrase"
    assert (await send(reader, "POST", "/auth/reset-password", {"token": token, "password": chosen})).status_code == 204
    assert (await login(reader, OWNER, chosen)).status_code == 200
    assert await door(reader) == "second_step_needed"


async def test_after_a_new_session_secret_a_recovery_code_still_opens(
    site: FastAPI, connection: AsyncConnection, mailer: MemoryMailer, session: AsyncSession
) -> None:
    await add_user(session, OWNER, role="admin")
    app, codes = await turn_on(await signed_in(site))
    moved = make_app(connection, mailer, admin_second_step=True, session_secret=SECRET[::-1])
    client = await signed_in(moved, "203.0.113.13")
    assert code(await send(client, "POST", f"{STEP}/give", {"code": app.at(now())})) == "wrong_code"
    assert code(await send(client, "POST", f"{STEP}/give", {"code": codes[0]})) == "ok"
    assert await door(client) == "open"


async def test_it_is_for_administrators_only(site: FastAPI, session: AsyncSession) -> None:
    await add_user(session, OWNER)
    learner, visitor = await signed_in(site), client_at(site, "203.0.113.14")
    calls: list[tuple[str, str, dict[str, Any] | None]] = [
        ("GET", STEP, None),
        ("POST", f"{STEP}/set-up", {"password": PASSWORD}),
        *(("POST", f"{STEP}/{what}", {"code": "123456"}) for what in ("turn-on", "give", "recovery-codes", "turn-off")),
    ]
    for method, path, body in calls:
        assert code(await send(learner, method, path, body)) == "admin_only"
        assert (await send(visitor, method, path, body)).status_code == 401


async def test_where_it_is_not_required_it_can_still_be_turned_on(
    connection: AsyncConnection, mailer: MemoryMailer, session: AsyncSession
) -> None:
    await add_user(session, OWNER, role="admin")
    local = make_app(connection, mailer)
    client = await signed_in(local)
    assert await door(client) == "open"
    await turn_on(client)
    assert await door(await signed_in(local, "203.0.113.11")) == "second_step_needed"
