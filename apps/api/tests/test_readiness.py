"""What tells the owner that the site cannot do its work: GET /health/ready, the limits on waiting
for something that hangs, the watch on file storage, and the numbers on the admin page Overview."""

from __future__ import annotations

import asyncio
import logging
import re
import shutil
import threading
import time
from collections import namedtuple
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text, update
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession
from starlette.requests import Request
from starlette.responses import PlainTextResponse, StreamingResponse
from starlette.types import Receive, Scope, Send

from tests.conftest import ConnectionDatabase, StubDatabase, client_for, make_settings
from tests.content_seed import seed_content
from thinktrace_api import migrate, vitals
from thinktrace_api.db import Database, within
from thinktrace_api.jobs.queue import JobContext
from thinktrace_api.jobs.worker import Worker
from thinktrace_api.main import create_app
from thinktrace_api.middleware import DeadlineMiddleware
from thinktrace_api.models import ContentRelease
from thinktrace_api.storage import LocalStorage, StorageError
from thinktrace_api.storage.watch import StorageWatch

pytestmark = pytest.mark.anyio
Room = namedtuple("Room", "total used free")


# --- ready or not ---------------------------------------------------------------------------


async def ask(connection: AsyncConnection, folder: Path) -> tuple[int, dict[str, object]]:
    app = create_app(make_settings(), database=ConnectionDatabase(connection), storage=LocalStorage(folder))
    async with client_for(app) as client:
        answer = await client.get("/health/ready")
    return answer.status_code, answer.json()


async def test_ready_once_tables_content_and_files_are_there(
    connection: AsyncConnection, session: AsyncSession, tmp_path: Path
) -> None:
    status, found = await ask(connection, tmp_path / "not-made-yet")
    assert (status, found["ready"], found["tables"], found["content"]) == (503, False, "ok", "missing")

    await seed_content(session)
    assert await ask(connection, tmp_path) == (
        200,
        {"ready": True, "database": "ok", "tables": "ok", "content": "ok", "storage": "ok"},
    )

    await session.execute(update(ContentRelease).values(status="staged"))
    await session.commit()
    assert (await ask(connection, tmp_path))[0] == 503


async def test_older_tables_are_not_ready_and_newer_ones_are(
    connection: AsyncConnection, session: AsyncSession, tmp_path: Path
) -> None:
    await seed_content(session)
    for revision, tables, status in (("0018", "behind", 503), ("9999", "ok", 200)):
        await session.execute(text("UPDATE alembic_version SET version_num = :r"), {"r": revision})
        await session.commit()
        found = await ask(connection, tmp_path)
        assert (found[0], found[1]["tables"]) == (status, tables)
    await session.execute(text("DELETE FROM alembic_version"))
    await session.commit()
    assert (await ask(connection, tmp_path))[1]["tables"] == "behind"


def test_which_databases_are_behind() -> None:
    assert not migrate.is_behind(migrate.head_revision())
    assert migrate.is_behind("0001")
    assert migrate.is_behind(None)


async def test_not_ready_without_a_database() -> None:
    async with client_for(create_app(make_settings())) as client:
        answer = await client.get("/health/ready")
    assert (answer.status_code, answer.json()["database"]) == (503, "unknown")


# --- something that hangs -------------------------------------------------------------------


@pytest.fixture
async def frozen() -> AsyncIterator[Database]:
    """A database server that takes connections and then says nothing, as a frozen one does."""
    held: list[asyncio.StreamWriter] = []

    async def say_nothing(_reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        held.append(writer)

    server = await asyncio.start_server(say_nothing, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    database = Database.from_url(f"postgresql://u:p@127.0.0.1:{port}/x?sslmode=disable")
    yield database
    for writer in held:
        writer.close()
    server.close()
    await database.dispose()


async def test_a_frozen_database_is_noticed_quickly(frozen: Database) -> None:
    async with client_for(create_app(make_settings(), database=frozen)) as client:
        for path, seconds in (("/health", 3), ("/health/worker", 3), ("/health/ready", 3)):
            started = time.monotonic()
            assert (await client.get(path)).status_code == 503
            assert time.monotonic() - started < seconds


async def test_within_does_not_wait_for_work_that_is_slow_to_stop() -> None:
    async def stubborn() -> None:
        try:
            await asyncio.sleep(30)
        finally:
            await asyncio.sleep(0.5)

    started = time.monotonic()
    with pytest.raises(TimeoutError):
        await within(0.05, stubborn())
    assert time.monotonic() - started < 0.4


async def _slow_app(scope: Scope, receive: Receive, send: Send) -> None:
    path = scope["path"]
    if path == "/upload":
        size = len(await Request(scope, receive).body())
        await PlainTextResponse(str(size))(scope, receive, send)
    elif path == "/download":

        async def pieces() -> AsyncIterator[bytes]:
            for _ in range(3):
                yield b"x"
                await asyncio.sleep(0.15)

        await StreamingResponse(pieces())(scope, receive, send)
    elif path == "/broken":
        raise ValueError
    else:
        await asyncio.sleep(0.3 if path == "/patient" else 30)
        await PlainTextResponse("done")(scope, receive, send)


def _limited() -> AsyncClient:
    app = DeadlineMiddleware(_slow_app, seconds=0.2, longer=((re.compile("/patient"), 5.0),))
    return AsyncClient(transport=ASGITransport(app=app, raise_app_exceptions=False), base_url="http://api")


@pytest.mark.parametrize("method", ["GET", "POST"])
async def test_work_that_hangs_is_answered_with_an_error(method: str, caplog: pytest.LogCaptureFixture) -> None:
    async with _limited() as client:
        started = time.monotonic()
        answer = await client.request(method, "/hangs")
    assert time.monotonic() - started < 2
    assert answer.status_code == 503
    assert (answer.json()["error"]["code"], answer.json()["error"]["retryable"]) == ("too_slow", True)
    assert [r.levelno for r in caplog.records if r.getMessage() == "a request took too long"] == [logging.ERROR]


async def test_a_slow_upload_a_long_download_and_patient_paths_are_left_alone() -> None:
    async def slowly() -> AsyncIterator[bytes]:
        for _ in range(3):
            await asyncio.sleep(0.15)
            yield b"abc"

    async with _limited() as client:
        assert (await client.post("/upload", content=slowly())).text == "9"
        assert (await client.get("/download")).text == "xxx"
        assert (await client.get("/patient")).text == "done"
        # What goes wrong inside still reaches the code that logs it.
        assert (await client.get("/broken")).status_code == 500


# --- file storage ---------------------------------------------------------------------------


class Bucket(LocalStorage):
    """Counts how often it is asked, and can break or hang."""

    asked = 0
    broken = False
    hold: threading.Event | None = None

    def exists(self, key: str) -> bool:
        self.asked += 1
        if self.hold is not None:
            self.hold.wait(10)
        if self.broken:
            raise StorageError("could not check: AccessDenied")
        return super().exists(key)


async def test_storage_is_asked_once_a_minute_and_says_what_is_wrong(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    bucket = Bucket(tmp_path)
    watch = StorageWatch(bucket)
    assert [await watch.state() for _ in range(3)] == ["ok"] * 3
    assert bucket.asked == 1

    bucket.broken = True
    assert await StorageWatch(bucket).state() == "not answering"
    bucket.broken = False
    monkeypatch.setattr(shutil, "disk_usage", lambda _: Room(10, 9, 1))
    assert await StorageWatch(bucket).state() == "nearly full"
    assert await StorageWatch(None).state() == "not configured"


async def test_storage_that_hangs_uses_one_thread(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("thinktrace_api.storage.watch.ANSWER_WITHIN_SECONDS", 0.05)
    bucket = Bucket(tmp_path)
    bucket.hold = threading.Event()
    watch = StorageWatch(bucket, ask_every=0)
    assert [await watch.state() for _ in range(3)] == ["not answering"] * 3
    assert bucket.asked == 1
    bucket.hold.set()
    await asyncio.sleep(0.05)
    bucket.hold = None
    assert await watch.state() == "ok"


async def test_the_worker_tells_the_owner_about_storage(
    connection: AsyncConnection, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    bucket = Bucket(tmp_path)
    context = JobContext(ConnectionDatabase(connection), bucket, make_settings())
    await Worker(context).tidy()
    assert "file storage" not in caplog.text
    bucket.broken = True
    await Worker(context).tidy()
    assert [r.levelno for r in caplog.records if r.getMessage() == "file storage is not answering"] == [logging.ERROR]


# --- numbers --------------------------------------------------------------------------------


def test_speed_forgets_after_an_hour(monkeypatch: pytest.MonkeyPatch) -> None:
    clock = [1000.0]
    monkeypatch.setattr(time, "monotonic", lambda: clock[0])
    found = vitals.Vitals()
    assert (found.speed().answers, found.speed().p95_ms) == (0, None)
    for ms in range(1, 101):
        found.note(float(ms), 500 if ms == 100 else 200)
    clock[0] += 90
    speed = found.speed()
    assert (speed.answers, speed.failed, speed.minutes) == (100, 1, 2)
    assert (speed.p50_ms, speed.p95_ms, speed.slowest_ms) == (50.0, 95.0, 100.0)
    clock[0] += 3600
    assert (found.speed().answers, found.speed().minutes) == (0, 60)


async def test_uptime_checks_are_not_counted() -> None:
    app = create_app(make_settings(), database=StubDatabase())
    async with client_for(app) as client:
        await client.get("/health")
        await client.get("/health/ready")
        await client.get("/nowhere")
    assert app.state.vitals.speed().answers == 1


def test_memory(tmp_path: Path) -> None:
    assert 10 < vitals.memory_mb() < 4000
    limit = tmp_path / "memory.max"
    assert vitals.memory_limit_mb(limit) is None
    limit.write_text("max\n")
    assert vitals.memory_limit_mb(limit) is None
    limit.write_text("536870912\n")
    assert vitals.memory_limit_mb(limit) == 512
