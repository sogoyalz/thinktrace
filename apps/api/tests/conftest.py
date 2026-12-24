from __future__ import annotations

import os
from collections.abc import AsyncIterator, Callable, Iterator
from typing import Any, NoReturn

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from thinktrace_api import migrate
from thinktrace_api.config import Environment, Settings
from thinktrace_api.db import Database, normalise_url
from thinktrace_api.main import create_app

WEB_ORIGIN = "http://127.0.0.1:5173"
BASE_URL = "http://127.0.0.1:8765"


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


def make_settings(**overrides: Any) -> Settings:
    """Settings for tests: never read the developer's .env file. Sound and speech to
    text are off unless a test turns them on."""
    values: dict[str, Any] = {
        "app_env": Environment.TEST,
        "web_origin": WEB_ORIGIN,
        "audio_public": False,
        "transcription_enabled": False,
        **overrides,
    }
    return Settings(_env_file=None, **values)  # type: ignore[call-arg]


@pytest.fixture
def settings() -> Settings:
    return make_settings()


@pytest.fixture
def app(settings: Settings) -> FastAPI:
    return create_app(settings)


ClientFactory = Callable[[FastAPI], AsyncClient]


def client_for(app: FastAPI) -> AsyncClient:
    # raise_app_exceptions=False: let the app's own 500 handling answer, as a real server would.
    return AsyncClient(transport=ASGITransport(app=app, raise_app_exceptions=False), base_url=BASE_URL)


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    async with client_for(app) as c:
        yield c


class StubDatabase(Database):
    """A database that answers pings without a server, for tests that only need /health."""

    def __init__(self, *, up: bool = True) -> None:
        self.up = up

    async def ping(self) -> bool:
        return self.up

    async def dispose(self) -> None:
        return None


# --- real Postgres -------------------------------------------------------------------------
# Database tests run against the local Docker Postgres (`pnpm db:up`) in a separate database,
# thinktrace_test, created fresh and migrated once per test run. Each test runs inside a
# transaction that is rolled back, so tests never see each other's rows.
# Without a reachable server these tests are skipped, unless REQUIRE_DB_TESTS=1 (CI), where
# they fail instead.

# Made new and dropped by each run. Runs at the same time need a name each.
TEST_DB_NAME = os.environ.get("TEST_DB_NAME") or "thinktrace_test"


def _server_url(database: str) -> str:
    explicit = os.environ.get("TEST_DATABASE_URL")
    if explicit:
        return str(make_url(explicit).set(database=database))
    password = os.environ.get("POSTGRES_PASSWORD") or "thinktrace_dev"
    return f"postgresql://thinktrace:{password}@127.0.0.1:5433/{database}"


def _unavailable(reason: str) -> NoReturn:
    if os.environ.get("REQUIRE_DB_TESTS") == "1":
        pytest.fail(reason)
    pytest.skip(reason)


@pytest.fixture(scope="session")
def database_url() -> Iterator[str]:
    admin = create_engine(normalise_url(_server_url("postgres")), poolclass=NullPool, isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as conn:
            conn.execute(text(f'DROP DATABASE IF EXISTS "{TEST_DB_NAME}" WITH (FORCE)'))
            conn.execute(text(f'CREATE DATABASE "{TEST_DB_NAME}"'))
    except OperationalError:
        admin.dispose()
        _unavailable("Postgres is not reachable on 127.0.0.1:5433; start it with `pnpm db:up`")
    url = _server_url(TEST_DB_NAME)
    migrate.upgrade(url)
    yield url
    with admin.connect() as conn:
        conn.execute(text(f'DROP DATABASE IF EXISTS "{TEST_DB_NAME}" WITH (FORCE)'))
    admin.dispose()


@pytest.fixture
async def db_engine(database_url: str) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(normalise_url(database_url), poolclass=NullPool)
    yield engine
    await engine.dispose()


@pytest.fixture
async def connection(db_engine: AsyncEngine) -> AsyncIterator[AsyncConnection]:
    """One connection inside an outer transaction that is always rolled back."""
    async with db_engine.connect() as conn:
        outer = await conn.begin()
        try:
            yield conn
        finally:
            await outer.rollback()


@pytest.fixture
async def session(connection: AsyncConnection) -> AsyncIterator[AsyncSession]:
    """An ORM session on the test's connection; its writes are rolled back with it."""
    db = AsyncSession(bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False)
    try:
        yield db
    finally:
        await db.close()


class ConnectionDatabase(Database):
    """The app's database bound to the test's connection: requests see the rows a test has
    flushed, and everything is rolled back when the test ends. Requests run one at a time."""

    def __init__(self, conn: AsyncConnection) -> None:
        self.engine = conn.engine
        self.sessions = async_sessionmaker(
            bind=conn, join_transaction_mode="create_savepoint", expire_on_commit=False, autoflush=False
        )

    async def ping(self) -> bool:
        return True

    async def dispose(self) -> None:
        return None
