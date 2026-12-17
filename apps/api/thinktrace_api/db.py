"""Database engine, sessions and transactions (Postgres through psycopg 3, async).

Routes get a session from `get_db`; write code wraps its work in `async with transaction(db)`
so a batch either commits whole or not at all. The engine is created lazily by SQLAlchemy:
nothing connects until the first query, so the app starts even if Postgres is down, and
`/health` reports it as unreachable.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from thinktrace_api.errors import AppError

DRIVER = "postgresql+psycopg"
HEALTH_TIMEOUT_SECONDS = 2.0


def normalise_url(raw: str) -> URL:
    """Accept postgres://, postgresql:// or postgresql+psycopg:// and always use psycopg 3."""
    if raw.startswith("postgres://"):  # an older spelling some hosts still hand out
        raw = "postgresql://" + raw.removeprefix("postgres://")
    url = make_url(raw)
    if url.get_backend_name() != "postgresql":
        raise ValueError("DATABASE_URL must be a PostgreSQL URL")
    return url.set(drivername=DRIVER)


def make_engine(raw_url: str, *, pool_size: int = 5) -> AsyncEngine:
    return create_async_engine(
        normalise_url(raw_url),
        pool_size=pool_size,
        max_overflow=5,
        pool_pre_ping=True,
        pool_recycle=1800,
        # Fail fast instead of hanging a request when the database is unreachable.
        connect_args={"connect_timeout": 5},
    )


class Database:
    def __init__(self, engine: AsyncEngine) -> None:
        self.engine = engine
        self.sessions = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)

    @classmethod
    def from_url(cls, raw_url: str) -> Database:
        return cls(make_engine(raw_url))

    async def ping(self) -> bool:
        try:
            async with asyncio.timeout(HEALTH_TIMEOUT_SECONDS), self.engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
        except Exception:
            return False
        return True

    async def dispose(self) -> None:
        await self.engine.dispose()


def get_database(request: Request) -> Database:
    database = getattr(request.app.state, "database", None)
    if not isinstance(database, Database):
        raise AppError(503, "database_unavailable", "The database is not configured.")
    return database


async def get_db(database: Annotated[Database, Depends(get_database)]) -> AsyncIterator[AsyncSession]:
    async with database.sessions() as session:
        yield session


DbSession = Annotated[AsyncSession, Depends(get_db)]


@asynccontextmanager
async def transaction(session: AsyncSession) -> AsyncIterator[AsyncSession]:
    """Commit on success, roll back on any error. Nested use becomes a savepoint."""
    if session.in_transaction():
        async with session.begin_nested():
            yield session
    else:
        async with session.begin():
            yield session
