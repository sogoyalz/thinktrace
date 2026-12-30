"""The database as the app uses it: URL handling, the session dependency, transactions, health."""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from tests import factories as f
from tests.conftest import client_for, make_settings
from thinktrace_api.db import Database, DbSession, normalise_url, transaction
from thinktrace_api.main import create_app
from thinktrace_api.models import User


@pytest.mark.parametrize(
    "raw",
    [
        "postgres://u:p@h:5432/d",
        "postgresql://u:p@h:5432/d",
        "postgresql+psycopg://u:p@h:5432/d",
        "postgresql+psycopg2://u:p@h:5432/d",
    ],
)
def test_urls_always_use_psycopg3(raw: str) -> None:
    url = normalise_url(raw)
    assert url.drivername == "postgresql+psycopg"
    assert (url.host, url.port, url.database) == ("h", 5432, "d")


def test_non_postgres_urls_are_refused() -> None:
    with pytest.raises(ValueError, match="PostgreSQL"):
        normalise_url("sqlite:///x.db")


async def _count_users(session: AsyncSession) -> int:
    return int(await session.scalar(select(func.count()).select_from(User)) or 0)


@pytest.mark.anyio
async def test_transaction_commits_on_success(session: AsyncSession) -> None:
    async with transaction(session):
        session.add(f.user())
    assert await _count_users(session) == 1


@pytest.mark.anyio
async def test_transaction_rolls_back_on_error(session: AsyncSession) -> None:
    with pytest.raises(RuntimeError):
        async with transaction(session):
            session.add(f.user())
            await session.flush()
            raise RuntimeError("stop")
    assert await _count_users(session) == 0


@pytest.mark.anyio
async def test_times_are_in_utc_whatever_the_servers_zone(database_url: str) -> None:
    """As on a laptop, where Postgres takes the computer's zone."""
    here = f"{database_url}{'&' if '?' in database_url else '?'}options=-c%20timezone%3DAmerica/Chicago"
    database = Database.from_url(here)
    try:
        for _ in range(2):  # a connection that has been used before as well
            async with database.sessions() as session:
                assert await session.scalar(text("SHOW TIME ZONE")) == "UTC"
                moment = await session.scalar(select(func.now()))
            assert moment is not None and moment.isoformat().endswith("+00:00")
    finally:
        await database.dispose()


@pytest.mark.anyio
async def test_health_with_a_real_database(database_url: str) -> None:
    app = create_app(make_settings(database_url=database_url))
    async with client_for(app) as client:
        response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["database"] == "ok"


@pytest.mark.anyio
async def test_health_with_an_unreachable_database() -> None:
    app = create_app(make_settings(database_url="postgresql://nobody:x@127.0.0.1:1/nothing"))
    async with client_for(app) as client:
        response = await client.get("/health")
    assert response.status_code == 503
    assert response.json()["database"] == "unreachable"


def _app_with_db_route(database_url: str | None) -> FastAPI:
    app = create_app(make_settings(database_url=database_url))

    @app.get("/api/v1/_test/users")
    async def count_users(db: DbSession) -> dict[str, int]:
        return {"users": await _count_users(db)}

    return app


@pytest.mark.anyio
async def test_routes_get_a_working_session(database_url: str) -> None:
    async with client_for(_app_with_db_route(database_url)) as client:
        response = await client.get("/api/v1/_test/users")
    assert response.status_code == 200
    assert response.json() == {"users": 0}


@pytest.mark.anyio
async def test_routes_answer_503_without_a_database() -> None:
    async with client_for(_app_with_db_route(None)) as client:
        response = await client.get("/api/v1/_test/users")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "database_unavailable"
    assert response.json()["error"]["retryable"] is True
