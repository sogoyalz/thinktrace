"""Export, account deletion, retention and sign-ins (Step 21)."""

from __future__ import annotations

import asyncio
import hashlib
import io
import json
import re
import threading
import uuid
import zipfile
from collections.abc import AsyncIterator
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from httpx import AsyncClient, Response
from sqlalchemy import Table, func, select, text, update
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from tests import factories as f
from tests.conftest import ConnectionDatabase, client_for, make_settings
from tests.content_seed import V1, seed_content
from tests.test_auth_api import PASSWORD, client_at, login, make_app, me, send
from thinktrace_api.auth import passwords
from thinktrace_api.ids import uuid7
from thinktrace_api.jobs.queue import JobContext, enqueue
from thinktrace_api.jobs.worker import Worker
from thinktrace_api.mailer import MemoryMailer
from thinktrace_api.main import create_app
from thinktrace_api.models import (
    Attempt,
    AuditEntry,
    AuthSession,
    Base,
    Bookmark,
    ClipReport,
    CodeSnapshot,
    Consent,
    DailyActivity,
    DataExport,
    EmailToken,
    Evaluation,
    Finding,
    GoogleAccount,
    ItemProgress,
    Job,
    LessonProgress,
    PracticePlan,
    Recording,
    RecordingChunk,
    RecoveryCode,
    Run,
    SecondStep,
    SessionEvent,
    Transcript,
    TranscriptSegment,
    User,
    UserSettings,
)
from thinktrace_api.privacy.export import NOT_EXPORTED, SECTIONS, build_export
from thinktrace_api.recordings import audio_key, chunk_key
from thinktrace_api.storage import LocalStorage

pytestmark = pytest.mark.anyio

SOUND = b"the sound of an answer"
PIECE = b"a piece of an unfinished recording"
SECRETS = ("token_hash", "password_hash", "storage_key")


@pytest.fixture
def store(tmp_path: Path) -> LocalStorage:
    return LocalStorage(tmp_path / "store", link_key=b"a test signing key, not a secret")


@pytest.fixture
def api(connection: AsyncConnection, store: LocalStorage) -> FastAPI:
    return create_app(make_settings(), database=ConnectionDatabase(connection), mailer=MemoryMailer(), storage=store)


@pytest.fixture
async def ada(session: AsyncSession) -> User:
    user = f.user(email="ada@example.com", display_name="Ada", password_hash=passwords.hash_password_sync(PASSWORD))
    await f.add(session, user)
    return user


@pytest.fixture
async def client(api: FastAPI, ada: User) -> AsyncIterator[AsyncClient]:
    async with client_for(api) as client:
        assert (await login(client)).status_code == 200
        yield client


def put(store: LocalStorage, tmp_path: Path, key: str, data: bytes) -> None:
    source = tmp_path / "source"
    source.write_bytes(data)
    store.put_file(key, source, content_type="audio/webm", sha256=hashlib.sha256(data).hexdigest())


async def own_everything(session: AsyncSession, store: LocalStorage, tmp_path: Path, user: User, mark: str) -> None:
    """One row in every table that holds a learner's data, and files for two recordings."""
    release_id = (await session.execute(text("SELECT id FROM content_releases WHERE status = 'active'"))).scalar_one()
    practice = f.practice_session(user.id, release_id, status="recorded")
    attempt = Attempt(
        user_id=user.id, release_id=release_id, module_id="os", item_id="os-processes", answer_mode="both",
        answer_text=f"{mark} answered",
    )  # fmt: skip
    await f.add(session, practice, attempt)
    done, part = uuid7(), uuid7()
    recording = Recording(
        id=done, user_id=user.id, session_id=practice.id, mime="audio/webm", status="final", bytes=len(SOUND),
        storage_key=audio_key(user.id, done, "audio/webm"),
    )  # fmt: skip
    unfinished = Recording(id=part, user_id=user.id, attempt_id=attempt.id, mime="audio/mp4", bytes=len(PIECE))
    evaluation = Evaluation(session_id=practice.id, engine="rules", input_digest=mark, output={})
    await f.add(session, recording, unfinished, evaluation)
    transcript = Transcript(recording_id=done, revision=1, source="asr")
    await f.add(session, transcript)
    now = datetime.now(UTC)
    digest = hashlib.sha256(mark.encode()).hexdigest()
    await f.add(
        session,
        Consent(user_id=user.id, kind="recording", version="v1"),
        GoogleAccount(subject=f"{mark} at Google", user_id=user.id),
        EmailToken(user_id=user.id, purpose="verify", token_hash=digest, expires_at=now),
        SecondStep(user_id=user.id, key_salt=f"{mark} salt", turned_on_at=now),
        RecoveryCode(user_id=user.id, code_hash=digest),
        SessionEvent(
            id=uuid7(), session_id=practice.id, seq=0, t_ms=0, type="note.saved", payload={"text": f"{mark} wrote"},
            digest="d",
        ),
        CodeSnapshot(session_id=practice.id, revision=1, t_ms=1, sha256="s", source=f"# {mark}"),
        Run(
            session_id=practice.id, client_run_id="r", revision=1, kind="run", status="pass", passed=1, total=1,
            results=[], elapsed_ms=1, runner_version="1", t_ms=2,
        ),
        RecordingChunk(recording_id=part, idx=0, bytes=len(PIECE), sha256="s"),
        TranscriptSegment(transcript_id=transcript.id, start_ms=0, end_ms=5, text=f"{mark} said"),
        Finding(evaluation_id=evaluation.id, position=0, criterion_id="c", kind="observed-gap", explanation=mark),
        ItemProgress(user_id=user.id, module_id="os", item_id="os-processes"),
        LessonProgress(user_id=user.id, module_id="os", item_id="os-processes"),
        Bookmark(user_id=user.id, module_id="os", item_id="os-processes"),
        PracticePlan(user_id=user.id, aim="internship", days_a_week=5, interview_on=date(2027, 1, 13)),
        DailyActivity(user_id=user.id, day=now.date()),
        ClipReport(user_id=user.id, asset_id="a", reason="other", note=f"{mark} reported"),
    )  # fmt: skip
    put(store, tmp_path, audio_key(user.id, done, "audio/webm"), SOUND)
    put(store, tmp_path, chunk_key(user.id, part, 0, "s"), PIECE)


@pytest.fixture
async def eve(session: AsyncSession, store: LocalStorage, tmp_path: Path, ada: User) -> User:
    """Another learner with the same kinds of data, and Ada with all of hers."""
    await seed_content(session)
    other = f.user(email="eve@example.com", display_name="Eve")
    await f.add(session, other)
    await f.add(session, UserSettings(user_id=other.id), UserSettings(user_id=ada.id))
    await f.add(session, AuthSession(user_id=other.id, token_hash="eve", expires_at=func.now()))
    await f.add(
        session, AuditEntry(actor_id=other.id, action="auth.login", target_type="user", target_id=str(other.id))
    )
    await own_everything(session, store, tmp_path, ada, "ada")
    await own_everything(session, store, tmp_path, other, "eve")
    await f.add(session, DataExport(user_id=other.id))
    return other


async def work(connection: AsyncConnection, store: LocalStorage) -> None:
    worker = Worker(JobContext(ConnectionDatabase(connection), store, make_settings()))
    while await worker.run_one():
        pass


def stored(store: LocalStorage, user: User) -> list[str]:
    return [str(p) for p in store.root.rglob("*") if p.is_file() and str(user.id) in str(p)]


def code(response: Response) -> tuple[int, str]:
    return response.status_code, response.json()["error"]["code"]


async def make_export(
    client: AsyncClient, connection: AsyncConnection, store: LocalStorage, **body: Any
) -> tuple[dict[str, Any], zipfile.ZipFile]:
    started = await send(client, "POST", "/me/export", body)
    assert started.status_code == 202, started.text
    assert started.json()["status"] == "queued"
    await work(connection, store)
    export = (await client.get(f"{V1}/me/exports/{started.json()['id']}")).json()
    assert export["status"] == "ready", export
    link = await client.get(f"{V1}/me/exports/{export['id']}/download")
    assert link.status_code == 302
    assert link.headers["cache-control"] == "private, no-store"
    file = await client.get(link.headers["location"])
    assert (file.status_code, file.headers["content-type"]) == (200, "application/zip")
    assert file.headers["cache-control"] == "private, no-store"
    assert len(file.content) == export["bytes"]
    return export, zipfile.ZipFile(io.BytesIO(file.content))


# --- every table is accounted for -----------------------------------------------------------


def tables_of_a_learner() -> dict[str, Table]:
    """Every table that points at a user, directly or through another table."""
    found: dict[str, Table] = {"users": Base.metadata.tables["users"]}
    while True:
        more = {
            name: table
            for name, table in Base.metadata.tables.items()
            if name not in found
            and any(key.column.table.name in found and key.ondelete == "CASCADE" for key in table.foreign_keys)
        }
        if not more:
            return found
        found |= more


async def test_every_table_about_a_learner_is_exported_or_has_a_reason_not_to_be() -> None:
    exported = {str(section.model.__tablename__) for section in SECTIONS}
    pointing = {
        name
        for name, table in Base.metadata.tables.items()
        if any(key.column.table.name == "users" for key in table.foreign_keys)
    }
    assert exported.isdisjoint(NOT_EXPORTED)
    assert exported | set(NOT_EXPORTED) == set(tables_of_a_learner()) | pointing


async def test_no_secret_column_is_exported() -> None:
    for section in SECTIONS:
        columns = {column.name for column in section.model.__table__.columns}
        assert section.without <= columns, section.name
        assert not (columns - section.without) & set(SECRETS), section.name


# --- export ---------------------------------------------------------------------------------


async def test_the_export_holds_everything_the_learner_owns_and_nothing_of_anyone_else(
    client: AsyncClient, connection: AsyncConnection, store: LocalStorage, session: AsyncSession, ada: User, eve: User
) -> None:
    _, archive = await make_export(client, connection, store, include_audio=True)
    data = json.loads(archive.read("data.json"))
    assert list(data) == ["format", "made_at", *(section.name for section in SECTIONS)]
    for section in SECTIONS:
        assert data[section.name], f"nothing in {section.name}"
        wanted = await session.scalar(select(func.count()).select_from(section.model).where(section.where(ada.id)))
        assert len(data[section.name]) == wanted, section.name
    assert data["account"][0]["email"] == "ada@example.com"
    assert data["code_versions"][0]["source"] == "# ada"
    assert data["transcript_lines"][0]["text"] == "ada said"

    everything = archive.read("data.json").decode()
    for theirs in (str(eve.id), "eve@example.com", "eve said", "eve wrote", "eve answered", "eve reported"):
        assert theirs not in everything
    for secret in SECRETS:
        assert f'"{secret}"' not in everything

    done, part = sorted(data["recordings"], key=lambda r: str(r["status"]))
    assert archive.read(f"recordings/{done['id']}.webm") == SOUND
    assert archive.read(f"recordings/{part['id']}-unfinished.m4a") == PIECE
    assert archive.testzip() is None
    readme = archive.read("README.txt").decode()
    assert all(f"  {section.name}: " in readme for section in SECTIONS)


async def test_the_sound_is_left_out_unless_asked_for(
    client: AsyncClient, connection: AsyncConnection, store: LocalStorage, eve: User
) -> None:
    _, archive = await make_export(client, connection, store)
    assert archive.namelist() == ["README.txt", "data.json"]


async def test_a_download_stops_after_24_hours_and_the_file_goes(
    client: AsyncClient, connection: AsyncConnection, store: LocalStorage, session: AsyncSession, ada: User
) -> None:
    export, _ = await make_export(client, connection, store)
    expires = datetime.fromisoformat(export["expires_at"])
    assert timedelta(hours=23, minutes=59) < expires - datetime.now(UTC) <= timedelta(hours=24)
    assert len(stored(store, ada)) == 1

    past = func.now() - timedelta(minutes=1)
    await session.execute(update(DataExport).values(expires_at=past))
    await session.execute(update(Job).where(Job.status == "queued").values(run_after=past))
    await session.flush()
    path = f"{V1}/me/exports/{export['id']}"
    assert (await client.get(path)).json()["status"] == "expired"
    assert code(await client.get(f"{path}/download")) == (410, "export_expired")
    await work(connection, store)
    assert stored(store, ada) == []
    await Worker(JobContext(ConnectionDatabase(connection), store, make_settings())).tidy()
    row = (await session.scalars(select(DataExport).execution_options(populate_existing=True))).one()
    assert (row.status, row.storage_key) == ("expired", None)


async def test_one_export_at_a_time_and_a_new_one_replaces_the_old(
    client: AsyncClient, connection: AsyncConnection, store: LocalStorage, ada: User
) -> None:
    first = (await send(client, "POST", "/me/export", {})).json()
    assert (await send(client, "POST", "/me/export", {"include_audio": True})).json()["id"] == first["id"]
    assert code(await client.get(f"{V1}/me/exports/{first['id']}/download")) == (409, "export_not_ready")
    await work(connection, store)
    second, _ = await make_export(client, connection, store)
    listed = (await client.get(f"{V1}/me/exports")).json()
    assert [(e["id"], e["status"]) for e in listed] == [(second["id"], "ready"), (first["id"], "expired")]
    (only,) = stored(store, ada)
    assert second["id"] in only


async def test_exports_are_limited_to_five_a_day(
    client: AsyncClient, connection: AsyncConnection, store: LocalStorage
) -> None:
    for _ in range(5):
        assert (await send(client, "POST", "/me/export", {})).status_code == 202
        await work(connection, store)
    assert (await send(client, "POST", "/me/export", {})).status_code == 429


async def test_an_export_that_cannot_be_made_says_so(
    client: AsyncClient, connection: AsyncConnection, session: AsyncSession
) -> None:
    export = (await send(client, "POST", "/me/export", {})).json()
    worker = Worker(JobContext(ConnectionDatabase(connection), None, make_settings()))
    for _ in range(3):
        assert await worker.run_one()
        await session.execute(update(Job).values(run_after=func.now()))
        await session.flush()
    assert (await client.get(f"{V1}/me/exports/{export['id']}")).json()["status"] == "failed"
    assert (await send(client, "POST", "/me/export", {})).json()["id"] != export["id"]


async def test_exports_are_for_their_owner_only(
    api: FastAPI, client: AsyncClient, connection: AsyncConnection, store: LocalStorage, session: AsyncSession
) -> None:
    export, _ = await make_export(client, connection, store)
    admin = f.user(email="root@example.com", role="admin", password_hash=passwords.hash_password_sync(PASSWORD))
    await f.add(session, admin)
    async with client_at(api, "203.0.113.50") as other:
        assert (await other.get(f"{V1}/me/exports/{export['id']}")).status_code == 401
        assert (await login(other, "root@example.com")).status_code == 200
        for path in ("", "/download"):
            assert code(await other.get(f"{V1}/me/exports/{export['id']}{path}")) == (404, "export_not_found")
        assert (await other.get(f"{V1}/me/exports")).json() == []


# --- deleting the account -------------------------------------------------------------------


RANDOM_HEX = re.compile(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}|[0-9a-f]{32,}")


def names_ada(row: object) -> bool:
    """Whether the row holds her name or address. Random ids and hashes may spell "ada" too."""
    return "ada" in RANDOM_HEX.sub("", str(row)).lower()


def test_names_ada_sees_names_and_not_random_ids() -> None:
    assert names_ada({"display_name": "Ada"})
    assert names_ada({"details": {"to": "ada@example.com"}})
    assert not names_ada({"id": uuid.UUID("01a28fe7-fada-73be-b658-2f7d1415f9c7"), "hash": "ada0" * 16})


async def test_deleting_the_account_leaves_no_row_and_no_file(
    client: AsyncClient, connection: AsyncConnection, store: LocalStorage, session: AsyncSession, ada: User, eve: User
) -> None:
    await make_export(client, connection, store, include_audio=True)
    ada_id, files_of_eve = str(ada.id), stored(store, eve)
    assert len(stored(store, ada)) == 3
    waiting = enqueue(session, "session.evaluate", {"session_id": str(uuid.uuid4())}, user_id=ada.id)
    await f.add(
        session,
        waiting,
        AuditEntry(action="auth.login_failed", target_type="user", target_id=ada_id, details={"ip": "x"}),
        AuditEntry(actor_id=eve.id, action="admin.user_changed", target_type="user", target_id=ada_id),
    )
    tables = tables_of_a_learner()
    before = {name: await session.scalar(select(func.count()).select_from(t)) for name, t in tables.items()}
    assert all(before.values()), before

    assert (await send(client, "DELETE", "/me", {"password": PASSWORD})).status_code == 204
    assert (await me(client)).status_code == 401
    await work(connection, store)

    # Not one row anywhere says who it was; only file-deletion jobs name a folder. They are done, but
    # for the ones that look once more, hours later, for a file that arrived late.
    sweeps = select(Job.payload["prefix"].astext).where(Job.status == "queued", Job.run_after > func.now())
    assert set(await session.scalars(sweeps)) == {f"recordings/{ada_id}/", f"exports/{ada_id}/"}
    for name, table in Base.metadata.tables.items():
        rows = (await session.execute(select(table))).mappings().all()
        if name == "jobs":
            assert all(
                row["kind"] == "storage.delete" and row["status"] in ("done", "queued")
                for row in rows
                if ada_id in str(row)
            )
            continue
        assert not [row for row in rows if ada_id in str(dict(row)) or names_ada(dict(row))], name
    # Everything of the other learner is still there.
    for name, table in tables.items():
        assert await session.scalar(select(func.count()).select_from(table)), name
    assert stored(store, ada) == []
    assert stored(store, eve) == files_of_eve

    entries = (await session.scalars(select(AuditEntry).order_by(AuditEntry.created_at))).all()
    assert sorted(e.action for e in entries) == ["account.deleted", "admin.user_changed", "auth.login"]
    (gone,) = [e for e in entries if e.action == "account.deleted"]
    assert (gone.actor_id, gone.target_type, gone.target_id, gone.details) == (None, None, None, {})


async def test_an_export_being_made_when_the_account_goes_leaves_no_file(
    client: AsyncClient,
    connection: AsyncConnection,
    store: LocalStorage,
    ada: User,
    session: AsyncSession,
) -> None:
    export = (await send(client, "POST", "/me/export", {})).json()

    class GoesMeanwhile(LocalStorage):
        """Storage that is so slow that the account is gone before the file arrives."""

        def put_file(self, key: str, source: Path, *, content_type: str, sha256: str) -> None:
            super().put_file(key, source, content_type=content_type, sha256=sha256)
            arrived.set()
            assert gone.wait(10)

    arrived, gone = threading.Event(), threading.Event()
    slow = GoesMeanwhile(store.root, link_key=store.link_key)
    context = JobContext(ConnectionDatabase(connection), slow, make_settings())
    making = asyncio.create_task(build_export(context, {"export_id": export["id"]}))
    assert await asyncio.to_thread(arrived.wait, 10)
    assert len(stored(store, ada)) == 1
    assert (await send(client, "DELETE", "/me", {"password": PASSWORD})).status_code == 204
    gone.set()
    await making
    # The file arrived after the account was deleted, so the job asked for it to go as well.
    prefixes = [job.payload["prefix"] for job in await session.scalars(select(Job))]
    assert f"exports/{ada.id}/{export['id']}/" in prefixes
    await work(connection, store)
    assert stored(store, ada) == []


# --- how long recordings are kept -----------------------------------------------------------


async def test_old_recordings_go_when_the_learner_says_so(
    client: AsyncClient, connection: AsyncConnection, store: LocalStorage, session: AsyncSession, ada: User, eve: User
) -> None:
    long_ago = func.now() - timedelta(days=31)
    await session.execute(update(Recording).where(Recording.mime == "audio/webm").values(created_at=long_ago))
    await session.flush()
    worker = Worker(JobContext(ConnectionDatabase(connection), store, make_settings()))
    await worker.tidy()
    assert await session.scalar(select(func.count()).select_from(Recording)) == 4  # 0: kept until deleted

    changed = await send(client, "PATCH", "/me/settings", {"recording_retention_days": 30})
    assert changed.json()["recording_retention_days"] == 30
    await worker.tidy()
    await work(connection, store)
    left = await session.execute(select(Recording.user_id, Recording.mime).where(Recording.user_id == ada.id))
    assert [tuple(row) for row in left] == [(ada.id, "audio/mp4")]  # made today
    assert await session.scalar(select(func.count()).select_from(Recording).where(Recording.user_id == eve.id)) == 2
    assert await session.scalar(select(func.count()).select_from(Transcript)) == 1
    assert len(stored(store, ada)) == 1
    assert len(stored(store, eve)) == 2


async def test_the_security_log_is_forgotten_after_its_time(
    connection: AsyncConnection, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """TT-08: failed sign-ins for unknown addresses belong to nobody and used to stay for ever."""
    for action, days in (
        ("auth.login_failed", 91),
        ("auth.login_failed", 89),
        ("auth.login", 91),
        ("admin.role_changed", 91),
        ("account.deleted", 366),
        ("account.deleted", 364),
    ):
        session.add(AuditEntry(action=action, details={"days": days}, created_at=func.now() - timedelta(days=days)))
    await session.commit()
    settings = make_settings(signin_log_days=90, admin_log_days=365)
    worker = Worker(JobContext(ConnectionDatabase(connection), None, settings))

    async def left() -> set[tuple[str, int]]:
        session.expire_all()
        return {(e.action, e.details["days"]) for e in await session.scalars(select(AuditEntry))}

    # A few at a time, so that a long log is not deleted in one go.
    monkeypatch.setattr("thinktrace_api.privacy.housekeeping.LOG_ENTRIES_AT_A_TIME", 1)
    await worker.tidy()
    assert len(await left()) == 4
    await worker.tidy()
    assert await left() == {("auth.login_failed", 89), ("admin.role_changed", 91), ("account.deleted", 364)}


@pytest.mark.parametrize("days", [-1, 7, None, "soon"])
async def test_only_the_offered_times_are_accepted(client: AsyncClient, days: object) -> None:
    assert (await send(client, "PATCH", "/me/settings", {"recording_retention_days": days})).status_code == 422


async def test_ended_sign_ins_and_links_are_forgotten_after_a_month(
    connection: AsyncConnection, store: LocalStorage, session: AsyncSession, ada: User
) -> None:
    def ago(days: int) -> Any:
        return func.now() - timedelta(days=days)

    later = func.now() + timedelta(days=1)
    await f.add(
        session,
        AuthSession(user_id=ada.id, token_hash="expired", expires_at=ago(31)),
        AuthSession(user_id=ada.id, token_hash="ended", expires_at=later, revoked_at=ago(31)),
        AuthSession(user_id=ada.id, token_hash="just ended", expires_at=later, revoked_at=ago(1)),
        AuthSession(user_id=ada.id, token_hash="live", expires_at=later),
        EmailToken(user_id=ada.id, purpose="reset", token_hash="old", expires_at=ago(31)),
        EmailToken(user_id=ada.id, purpose="reset", token_hash="new", expires_at=ago(1)),
    )
    await Worker(JobContext(ConnectionDatabase(connection), store, make_settings())).tidy()
    assert set(await session.scalars(select(AuthSession.token_hash))) == {"just ended", "live"}
    assert set(await session.scalars(select(EmailToken.token_hash))) == {"new"}


# --- where you are signed in ----------------------------------------------------------------


async def test_sign_ins_are_listed_and_ended_one_by_one_or_all_at_once(
    api: FastAPI, client: AsyncClient, session: AsyncSession
) -> None:
    async with client_at(api, "203.0.113.20") as phone, client_at(api, "203.0.113.21") as laptop:
        phone.headers["User-Agent"] = "A phone"
        for one in (phone, laptop):
            assert (await login(one)).status_code == 200
        listed = (await client.get(f"{V1}/me/sessions")).json()
        assert [s["current"] for s in listed] == [True, False, False]
        assert set(listed[0]) == {"id", "current", "user_agent", "created_at", "last_seen_at"}
        (its_id,) = [s["id"] for s in listed if s["user_agent"] == "A phone"]

        assert (await send(client, "DELETE", f"/me/sessions/{its_id}")).status_code == 204
        assert code(await send(client, "DELETE", f"/me/sessions/{its_id}")) == (404, "sign_in_not_found")
        assert (await me(phone)).status_code == 401
        assert (await me(laptop)).status_code == 200

        kept = await send(client, "POST", "/me/sessions/sign-out", {"keep_this_one": True})
        assert kept.json() == {"signed_out": 1}
        assert (await me(laptop)).status_code == 401
        assert (await me(client)).status_code == 200

        assert (await login(laptop)).status_code == 200
        everywhere = await send(client, "POST", "/me/sessions/sign-out", {})
        assert everywhere.json() == {"signed_out": 2}
        assert "tt_session" not in client.cookies
        assert (await me(client)).status_code == 401
        assert (await me(laptop)).status_code == 401
    actions = [a for a in await session.scalars(select(AuditEntry.action)) if a.startswith("auth.s")]
    assert sorted(actions) == ["auth.session_ended", "auth.signed_out_everywhere", "auth.signed_out_everywhere"]


async def test_nobody_can_end_someone_elses_sign_in(client: AsyncClient, session: AsyncSession) -> None:
    other = f.user(email="eve@example.com")
    await f.add(session, other)
    theirs = AuthSession(user_id=other.id, token_hash="t", expires_at=datetime.now(UTC) + timedelta(days=1))
    await f.add(session, theirs)
    assert (await send(client, "DELETE", f"/me/sessions/{theirs.id}")).status_code == 404
    assert (await send(client, "POST", "/me/sessions/sign-out", {})).json() == {"signed_out": 1}
    await session.refresh(theirs)
    assert theirs.revoked_at is None


# --- the limit on changes -------------------------------------------------------------------


async def test_changes_are_limited_per_user_and_reads_are_not(
    connection: AsyncConnection, ada: User, monkeypatch: pytest.MonkeyPatch
) -> None:
    from thinktrace_api.auth import rate_limit

    monkeypatch.setattr(rate_limit, "WRITES_PER_USER", rate_limit.Rule("writes:user", 3, 60))
    monkeypatch.setattr(rate_limit, "clock", lambda: 1_000_000.0)
    app = make_app(connection, MemoryMailer())
    async with client_at(app) as client:
        assert (await login(client)).status_code == 200
        for _ in range(3):
            assert (await send(client, "PATCH", "/me/settings", {"theme": "dark"})).status_code == 200
        refused = await send(client, "PATCH", "/me/settings", {"theme": "dark"})
        assert code(refused) == (429, "rate_limited")
        assert int(refused.headers["retry-after"]) > 0
        assert (await client.get(f"{V1}/me/settings")).status_code == 200
