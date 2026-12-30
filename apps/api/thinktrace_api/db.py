"""Database engine, sessions and transactions (Postgres through psycopg 3, async).

Routes get a session from `get_db`; write code wraps its work in `async with transaction(db)`
so a batch either commits whole or not at all. The engine is created lazily by SQLAlchemy:
nothing connects until the first query, so the app starts even if Postgres is down, and
`/health` reports it as unreachable.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Coroutine
from contextlib import asynccontextmanager
from typing import Annotated, Any

from fastapi import Depends, Request
from sqlalchemy import event, text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from thinktrace_api.errors import AppError

DRIVER = "postgresql+psycopg"
HEALTH_TIMEOUT_SECONDS = 2.0
# A server that vanished (its machine is gone, the network is cut) says nothing at all. The
# operating system then asks it for a sign of life, and gives the connection up after about a
# minute instead of two hours.
NOTICE_A_DEAD_SERVER = {
    "keepalives": 1,
    "keepalives_idle": 30,
    "keepalives_interval": 10,
    "keepalives_count": 3,
    "tcp_user_timeout": 60_000,
}


def normalise_url(raw: str) -> URL:
    """Accept postgres://, postgresql:// or postgresql+psycopg:// and always use psycopg 3."""
    if raw.startswith("postgres://"):  # an older spelling some hosts still hand out
        raw = "postgresql://" + raw.removeprefix("postgres://")
    url = make_url(raw)
    if url.get_backend_name() != "postgresql":
        raise ValueError("DATABASE_URL must be a PostgreSQL URL")
    return url.set(drivername=DRIVER)


def make_engine(raw_url: str, *, pool_size: int = 5) -> AsyncEngine:
    engine = create_async_engine(
        normalise_url(raw_url),
        pool_size=pool_size,
        max_overflow=5,
        pool_pre_ping=True,
        pool_recycle=1800,
        # Fail fast instead of hanging a request when the database is unreachable.
        connect_args={"connect_timeout": 5, **NOTICE_A_DEAD_SERVER},
    )
    event.listen(engine.sync_engine, "connect", _use_utc)
    return engine


def _use_utc(connection: Any, _: object) -> None:
    """Times are answered in UTC, whatever the server's own time zone is. A Postgres installed on a
    laptop has the laptop's, and the same moment would then read differently on every computer.
    As a command and not as a start option, which connection poolers refuse."""
    cursor = connection.cursor()
    cursor.execute("SET TIME ZONE 'UTC'")
    cursor.close()
    connection.commit()  # a rollback would take it back


# Work that was given up on but has not ended yet. A task nobody refers to may vanish.
_left_behind: set[asyncio.Future[Any]] = set()


def leave_behind(task: asyncio.Future[Any]) -> None:
    """Cancel a task without waiting for it. psycopg asks the server to stop its query, and a
    server that does not answer takes its time over that too."""
    _left_behind.add(task)

    def ended(task: asyncio.Future[Any]) -> None:
        _left_behind.discard(task)
        if not task.cancelled():
            task.exception()  # seen, so that asyncio does not log it

    task.add_done_callback(ended)
    task.cancel()


async def within[T](seconds: float, work: Coroutine[Any, Any, T]) -> T:
    """`work`'s result, or TimeoutError after `seconds`, even if it cannot be stopped quickly."""
    task = asyncio.ensure_future(work)
    try:
        done, _ = await asyncio.wait({task}, timeout=seconds)
    except asyncio.CancelledError:
        leave_behind(task)
        raise
    if not done:
        leave_behind(task)
        raise TimeoutError
    return task.result()


class Database:
    def __init__(self, engine: AsyncEngine) -> None:
        self.engine = engine
        self.sessions = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)

    @classmethod
    def from_url(cls, raw_url: str) -> Database:
        return cls(make_engine(raw_url))

    async def ping(self) -> bool:
        try:
            await within(HEALTH_TIMEOUT_SECONDS, self._ask())
        except Exception:
            return False
        return True

    async def _ask(self) -> None:
        async with self.engine.connect() as conn:
            await conn.execute(text("SELECT 1"))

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
