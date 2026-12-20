"""Changing the name and the e-mail address of an account."""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from sqlalchemy import func, update
from sqlalchemy.ext.asyncio import AsyncSession

from tests.test_auth_api import (  # noqa: F401  (fixtures)
    NEW_PASSWORD,
    PASSWORD,
    add_user,
    api,
    audit_actions,
    cheap_hashing,
    client_at,
    fresh,
    link_token,
    login,
    mailer,
    me,
    pinned_clock,
    register,
    send,
)
from thinktrace_api.mailer import MemoryMailer
from thinktrace_api.models import EmailToken, User

pytestmark = pytest.mark.anyio

NEW = "ada.new@example.com"


async def verified(session: AsyncSession) -> None:
    await session.execute(update(User).values(email_verified_at=func.now()))
    await session.commit()


async def test_the_name_can_be_changed(api: FastAPI, session: AsyncSession) -> None:  # noqa: F811
    async with client_at(api) as client:
        assert (await send(client, "PATCH", "/me/profile", {"display_name": "Ada"})).status_code == 401
        await register(client)
        changed = await send(client, "PATCH", "/me/profile", {"display_name": "  Ada   Lovelace "})
        assert (changed.status_code, changed.json()["display_name"]) == (200, "Ada Lovelace")
        assert (await me(client)).json()["display_name"] == "Ada Lovelace"
        for bad in ("", "   ", "a" * 61, "Ada\u202eevil"):
            assert (await send(client, "PATCH", "/me/profile", {"display_name": bad})).status_code == 422, bad
        sneaky = {"display_name": "Ada", "role": "admin"}
        assert (await send(client, "PATCH", "/me/profile", sneaky)).status_code == 422
    assert "account.name_changed" in await audit_actions(session)


async def test_a_new_address_works_only_after_its_link_is_opened(
    api: FastAPI,  # noqa: F811
    session: AsyncSession,
    mailer: MemoryMailer,  # noqa: F811
) -> None:
    async with client_at(api) as client:
        await register(client)
        await verified(session)
        mailer.sent.clear()
        asked = await send(client, "POST", "/me/email", {"email": NEW, "password": PASSWORD})
        assert asked.status_code == 202
        link, notice = mailer.sent
        assert (link.to, notice.to) == (NEW, "ada@example.com")
        assert "/change-email#token=" in link.text
        assert "#token=" not in notice.text
        assert NEW not in notice.text
        assert (await me(client)).json()["email"] == "ada@example.com"

        mailer.sent.pop()
        token = link_token(mailer)
        async with client_at(api, ip="203.0.113.20") as elsewhere:  # opened on a phone, signed out
            done = await send(elsewhere, "POST", "/auth/confirm-email-change", {"token": token})
            assert (done.status_code, done.json()) == (200, {"email": NEW})
            again = await send(elsewhere, "POST", "/auth/confirm-email-change", {"token": token})
            assert (again.status_code, again.json()["error"]["code"]) == (400, "invalid_token")
            assert (await login(elsewhere)).status_code == 401
            assert (await login(elsewhere, email=NEW)).status_code == 200
        mine = (await me(client)).json()
        assert (mine["email"], mine["email_verified"]) == (NEW, True)
    actions = await audit_actions(session)
    assert {"account.email_change_requested", "account.email_changed"} <= set(actions)


async def test_the_change_is_refused_without_the_password_or_for_a_bad_address(
    api: FastAPI,  # noqa: F811
    session: AsyncSession,
    mailer: MemoryMailer,  # noqa: F811
) -> None:
    await add_user(session, "grace@example.com")
    async with client_at(api) as client:
        assert (await send(client, "POST", "/me/email", {"email": NEW, "password": PASSWORD})).status_code == 401
        await register(client)
        mailer.sent.clear()
        for body, status, code in (
            ({"email": NEW, "password": "not the right password"}, 403, "wrong_password"),
            ({"email": "ADA@example.com", "password": PASSWORD}, 422, "same_email"),
            ({"email": "Grace@example.com", "password": PASSWORD}, 409, "email_taken"),
            ({"email": "nonsense", "password": PASSWORD}, 422, "validation_error"),
        ):
            refused = await send(client, "POST", "/me/email", body)
            assert (refused.status_code, refused.json()["error"]["code"]) == (status, code)
        assert mailer.sent == []
        for _ in range(2):
            asked = await send(client, "POST", "/me/email", {"email": NEW, "password": PASSWORD})
            assert asked.status_code == 202
        limited = await send(client, "POST", "/me/email", {"email": NEW, "password": PASSWORD})
        assert limited.status_code == 429


async def test_an_unconfirmed_old_address_gets_no_notice(
    api: FastAPI,  # noqa: F811
    mailer: MemoryMailer,  # noqa: F811
) -> None:
    async with client_at(api) as client:
        await register(client)
        mailer.sent.clear()
        await send(client, "POST", "/me/email", {"email": NEW, "password": PASSWORD})
    assert [mail.to for mail in mailer.sent] == [NEW]


async def test_a_new_password_stops_the_change(
    api: FastAPI,  # noqa: F811
    session: AsyncSession,
    mailer: MemoryMailer,  # noqa: F811
) -> None:
    async with client_at(api) as client:
        await register(client)
        await send(client, "POST", "/me/email", {"email": NEW, "password": PASSWORD})
        change = link_token(mailer)
        await send(client, "POST", "/auth/request-reset", {"email": "ada@example.com"})
        await send(client, "POST", "/auth/reset-password", {"token": link_token(mailer), "password": NEW_PASSWORD})
        stopped = await send(client, "POST", "/auth/confirm-email-change", {"token": change})
        assert stopped.status_code == 400
    assert [user.email for user in await fresh(session, User)] == ["ada@example.com"]


async def test_links_sent_to_the_old_address_stop_working(
    api: FastAPI,  # noqa: F811
    session: AsyncSession,
    mailer: MemoryMailer,  # noqa: F811
) -> None:
    async with client_at(api) as client:
        await register(client)
        await send(client, "POST", "/auth/request-reset", {"email": "ada@example.com"})
        reset = link_token(mailer)
        await send(client, "POST", "/me/email", {"email": NEW, "password": PASSWORD})
        await send(client, "POST", "/auth/confirm-email-change", {"token": link_token(mailer)})
        late = await send(client, "POST", "/auth/reset-password", {"token": reset, "password": NEW_PASSWORD})
        assert late.status_code == 400
    assert all(token.used_at is not None for token in await fresh(session, EmailToken))


async def test_an_address_taken_in_the_meantime_is_refused(
    api: FastAPI,  # noqa: F811
    session: AsyncSession,
    mailer: MemoryMailer,  # noqa: F811
) -> None:
    async with client_at(api) as client:
        await register(client)
        await send(client, "POST", "/me/email", {"email": NEW, "password": PASSWORD})
        token = link_token(mailer)
        async with client_at(api, ip="203.0.113.21") as other:
            assert (await register(other, NEW)).status_code == 201
        refused = await send(client, "POST", "/auth/confirm-email-change", {"token": token})
        assert (refused.status_code, refused.json()["error"]["code"]) == (409, "email_taken")
        assert (await me(client)).json()["email"] == "ada@example.com"


async def test_other_links_cannot_change_the_address(
    api: FastAPI,  # noqa: F811
    mailer: MemoryMailer,  # noqa: F811
) -> None:
    async with client_at(api) as client:
        await register(client)
        wrong = await send(client, "POST", "/auth/confirm-email-change", {"token": link_token(mailer)})
        assert wrong.status_code == 400
