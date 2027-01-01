"""What practice sessions may store (TT-04): events and bytes in one session, bytes in all of a
learner's sessions, open sessions, and requests that arrive twice or at the same time."""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncIterator, Callable
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import func, select, text, update
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, AsyncSession

from tests import factories as f
from tests.conftest import client_for, make_settings
from tests.content_seed import build_app, seed_content
from tests.test_sessions_api import Learner, event, note, started
from thinktrace_api.auth import rate_limit
from thinktrace_api.db import Database
from thinktrace_api.main import create_app
from thinktrace_api.models import DailyActivity, Job, PracticeSession, Recording, RecordingChunk, SessionEvent
from thinktrace_api.sessions.events import ENDING_EVENTS, Limits
from thinktrace_api.viewer import Viewer, get_viewer

pytestmark = pytest.mark.anyio

MB = 1024 * 1024
Make = Callable[..., Any]


@pytest.fixture
async def learner(connection: AsyncConnection, session: AsyncSession) -> AsyncIterator[Make]:
    """A learner on a server with the given settings; the same learner each time."""
    await seed_content(session)
    user = f.user()
    await f.add(session, user)
    clients = []

    async def make(**settings: Any) -> Learner:
        app = build_app(connection, viewer=Viewer(user_id=user.id, role="learner"), **settings)
        client = client_for(app)
        clients.append(client)
        return Learner(client, user)

    yield make
    for client in clients:
        await client.aclose()


def ended(seq: int) -> dict[str, Any]:
    return event(seq, "session.ended", {"reason": "finished"})


def lost(seq: int) -> dict[str, Any]:
    return event(seq, "session.events_lost", {"count": 5, "types": ["candidate.note"]})


async def stored(session: AsyncSession, session_id: str) -> PracticeSession:
    session.expire_all()
    found = await session.get(PracticeSession, uuid.UUID(session_id))
    assert found is not None
    return found


async def test_a_session_counts_what_it_holds(learner: Make, session: AsyncSession) -> None:
    ada = await learner()
    sid = (await ada.start())["id"]
    batch = [started(), note(2, "caf\u00e9")]
    await ada.post_events(sid, batch)
    row = await stored(session, sid)
    assert row.event_count == 2
    size = row.event_bytes
    assert 300 < size < 700
    await ada.post_events(sid, batch)  # duplicates cost nothing
    row = await stored(session, sid)
    assert (row.event_count, row.event_bytes) == (2, size)


async def test_a_full_session_refuses_more_but_can_be_ended(learner: Make, session: AsyncSession) -> None:
    ada = await learner(session_max_events=100)
    sid = (await ada.start())["id"]
    await ada.post_events(sid, [started(), *(note(n, "x") for n in range(2, 101))])
    refused = await ada.post_events(sid, [note(101, "x")], status=413)
    assert refused["error"]["code"] == "session_full"
    assert refused["error"]["retryable"] is False
    assert (await stored(session, sid)).event_count == 100
    # The last code and notes may come with the end.
    await ada.post_events(sid, [lost(101), note(102, "my last words"), ended(103)])
    assert (await ada.send("POST", f"/sessions/{sid}/finish", {"last_seq": 103})).status_code == 200


async def test_calling_every_batch_the_last_one_does_not_help(learner: Make, session: AsyncSession) -> None:
    ada = await learner(session_max_events=100)
    sid = (await ada.start())["id"]
    seq, statuses = 1, []
    for _ in range(8):
        batch = [note(n, "x") for n in range(seq, seq + 99)] + [ended(seq + 99)]
        statuses.append((await ada.send("POST", f"/sessions/{sid}/events", {"events": batch})).status_code)
        seq += 100
    assert statuses == [200] * 5 + [413] * 3
    assert (await stored(session, sid)).event_count == 100 + ENDING_EVENTS


async def test_a_session_has_a_size_limit(learner: Make, session: AsyncSession) -> None:
    ada = await learner(session_quota_mb=1)
    sid = (await ada.start())["id"]
    await session.execute(update(PracticeSession).values(event_bytes=MB - 100))
    await session.commit()
    refused = await ada.post_events(sid, [note(1, "x" * 500)], status=413)
    assert refused["error"]["code"] == "session_full"
    await ada.post_events(sid, [note(1, "x" * 500), ended(2)])


async def test_all_sessions_together_have_a_size_limit(learner: Make, session: AsyncSession) -> None:
    ada = await learner(practice_quota_mb=1)
    old, new = (await ada.start())["id"], (await ada.start())["id"]
    await session.execute(update(PracticeSession).where(PracticeSession.id == uuid.UUID(old)).values(event_bytes=MB))
    await session.commit()
    refused = await ada.post_events(new, [started()], status=413)
    assert refused["error"]["code"] == "practice_storage_full"
    refused = (await ada.send("POST", "/sessions", {"problem_id": "pair-sum", "mode": "practice"})).json()
    assert refused["error"]["code"] == "practice_storage_full"
    # Ending still works, and deleting the old session makes room.
    await ada.post_events(new, [started(), ended(2)])
    assert (await ada.send("POST", f"/sessions/{new}/finish", {"last_seq": 2})).status_code == 200
    assert (await ada.send("DELETE", f"/sessions/{old}")).status_code == 204
    await ada.start()


async def test_only_so_many_sessions_can_be_open(learner: Make) -> None:
    ada = await learner(max_open_sessions=2)
    first = (await ada.start())["id"]
    await ada.start()
    response = await ada.send("POST", "/sessions", {"problem_id": "pair-sum", "mode": "practice"})
    assert (response.status_code, response.json()["error"]["code"]) == (409, "too_many_open_sessions")
    await ada.post_events(first, [started(), ended(2)])
    await ada.send("POST", f"/sessions/{first}/finish", {"last_seq": 2})
    await ada.start()


async def test_starting_twice_with_one_id_starts_one_session(learner: Make, session: AsyncSession) -> None:
    ada = await learner(max_open_sessions=1)
    body = {"id": str(uuid.uuid4()), "problem_id": "pair-sum", "mode": "practice"}
    answers = [await ada.send("POST", "/sessions", body) for _ in range(3)]
    assert [a.status_code for a in answers] == [201, 200, 200]
    assert {a.json()["id"] for a in answers} == {body["id"]}
    other = await ada.send("POST", "/sessions", {**body, "mode": "explain_only"})
    assert (other.status_code, other.json()["error"]["code"]) == (409, "session_id_in_use")
    assert await session.scalar(select(func.count()).select_from(PracticeSession)) == 1


async def test_someone_elses_session_id_gives_nothing_away(
    learner: Make, connection: AsyncConnection, session: AsyncSession
) -> None:
    ada = await learner()
    body = {"id": str(uuid.uuid4()), "problem_id": "pair-sum", "mode": "practice"}
    assert (await ada.send("POST", "/sessions", body)).status_code == 201
    eve = f.user()
    await f.add(session, eve)
    async with client_for(build_app(connection, viewer=Viewer(user_id=eve.id, role="learner"))) as client:
        response = await Learner(client, eve).send("POST", "/sessions", body)
    assert (response.status_code, response.json()["error"]["code"]) == (409, "session_id_in_use")


async def test_a_day_has_a_limit_on_new_sessions(learner: Make, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(rate_limit, "SESSIONS_PER_USER", rate_limit.Rule("sessions:user", 2, 86_400))
    ada = await learner()
    await ada.start()
    await ada.start()
    response = await ada.send("POST", "/sessions", {"problem_id": "pair-sum", "mode": "practice"})
    assert response.status_code == 429


# --- requests at the same time, on connections of their own ------------------------------------


@pytest.fixture
async def crowd(db_engine: AsyncEngine) -> AsyncIterator[Callable[..., Any]]:
    """An app on the real engine: every request has its own connection and really commits. The
    rows are removed afterwards."""
    async with AsyncSession(db_engine, expire_on_commit=False) as db:
        await seed_content(db)
        user = f.user()
        await f.add(db, user)
        await db.commit()
    apps: list[FastAPI] = []

    async def make(**settings: Any) -> Learner:
        app = create_app(make_settings(**settings), database=Database(db_engine))
        app.dependency_overrides[get_viewer] = lambda: Viewer(user_id=user.id, role="learner")
        apps.append(app)
        one = Learner(client_for(app), user)
        await one.start()  # also fetches the CSRF token
        return one

    try:
        yield make
    finally:
        async with db_engine.begin() as conn:
            await conn.execute(text("TRUNCATE users, content_releases, rate_limits CASCADE"))


async def test_sessions_started_at_once_cannot_pass_the_limit(crowd: Make, db_engine: AsyncEngine) -> None:
    ada = await crowd(max_open_sessions=5)
    body = {"problem_id": "pair-sum", "mode": "practice"}
    answers = await asyncio.gather(*(ada.send("POST", "/sessions", body) for _ in range(12)))
    assert sorted(a.status_code for a in answers) == [201] * 4 + [409] * 8


async def test_one_id_sent_at_once_starts_one_session(crowd: Make, db_engine: AsyncEngine) -> None:
    ada = await crowd()
    body = {"id": str(uuid.uuid4()), "problem_id": "pair-sum", "mode": "practice"}
    answers = await asyncio.gather(*(ada.send("POST", "/sessions", body) for _ in range(8)))
    assert sorted(a.status_code for a in answers) == [200] * 7 + [201]


async def test_a_recording_finished_many_times_at_once_is_joined_once(crowd: Make, db_engine: AsyncEngine) -> None:
    """Two tabs, or a reply that was lost: every request is answered, and one job is made."""
    ada = await crowd()
    session_id = uuid.UUID((await ada.start())["id"])
    recording = Recording(id=uuid.uuid4(), user_id=ada.user.id, session_id=session_id, mime="audio/webm", bytes=3)
    async with AsyncSession(db_engine, expire_on_commit=False) as db:
        await f.add(db, recording)
        await f.add(db, RecordingChunk(recording_id=recording.id, idx=0, bytes=3, sha256="s"))
        await db.commit()
    path = f"/recordings/{recording.id}/finalize"
    answers = await asyncio.gather(*(ada.send("POST", path, {"chunks": 1}) for _ in range(8)))
    assert [a.status_code for a in answers] == [202] * 8
    async with AsyncSession(db_engine) as db:
        assert await db.scalar(select(func.count()).select_from(Job)) == 1


async def test_batches_sent_at_once_cannot_pass_the_account_limit(
    crowd: Make, db_engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Different sessions, so locking only the session would let every batch through."""
    ada = await crowd()
    ids = [(await ada.start())["id"] for _ in range(8)]
    small = Limits(session_events=1000, session_bytes=MB, account_bytes=25_000)
    monkeypatch.setattr(Limits, "of", classmethod(lambda cls, settings: small))
    answers = await asyncio.gather(
        *(ada.send("POST", f"/sessions/{sid}/events", {"events": [note(1, "x" * 8_000)]}) for sid in ids)
    )
    assert sorted(a.status_code for a in answers) == [200] * 3 + [413] * 5
    async with AsyncSession(db_engine) as db:
        assert await db.scalar(select(func.count()).select_from(SessionEvent)) == 3
        assert int(await db.scalar(select(func.sum(PracticeSession.event_bytes))) or 0) <= 25_000


async def test_ending_at_once_counts_the_session_once(crowd: Make, db_engine: AsyncEngine) -> None:
    """The page tries again when an answer is lost, and a second device can end it too."""
    ada = await crowd()
    sid = (await ada.start())["id"]
    await ada.post_events(sid, [started(), note(2, "kept"), ended(3)])
    answers = await asyncio.gather(*(ada.send("POST", f"/sessions/{sid}/finish", {"last_seq": 3}) for _ in range(8)))
    assert [a.status_code for a in answers] == [200] * 8
    assert len({a.text for a in answers}) == 1
    async with AsyncSession(db_engine) as db:
        assert (await db.scalars(select(DailyActivity.sessions))).all() == [1]
        assert await db.scalar(select(func.count()).select_from(Job)) == 1


async def test_a_lesson_finished_many_times_at_once_counts_once(crowd: Make, db_engine: AsyncEngine) -> None:
    """A double click, or the same lesson open in two tabs."""
    ada = await crowd()
    lesson = (await ada.client.get("/api/v1/lessons")).json()[0]["id"]
    body = {"last_turn_index": 0, "completed": True}
    answers = await asyncio.gather(*(ada.send("POST", f"/lessons/{lesson}/progress", body) for _ in range(8)))
    assert [a.status_code for a in answers] == [200] * 8
    async with AsyncSession(db_engine) as db:
        assert (await db.scalars(select(DailyActivity.minutes))).all() == [1]


async def test_one_batch_sent_at_once_is_stored_once(crowd: Make, db_engine: AsyncEngine) -> None:
    ada = await crowd()
    sid = (await ada.start())["id"]
    batch = {"events": [started(), note(2, "one"), note(3, "two")]}
    answers = [
        a.json() for a in await asyncio.gather(*(ada.send("POST", f"/sessions/{sid}/events", batch) for _ in range(8)))
    ]
    assert sorted(len(a["stored"]) for a in answers) == [0] * 7 + [3]
    assert all(sorted(a["stored"] + a["duplicates"]) == [1, 2, 3] for a in answers)


async def test_work_that_arrives_while_a_session_ends_is_kept_whole_or_refused(
    crowd: Make, db_engine: AsyncEngine
) -> None:
    """A late batch either makes the end wait for it, or is refused: it is never half in."""
    ada = await crowd()
    for _ in range(6):
        sid = (await ada.start())["id"]
        await ada.post_events(sid, [started(), ended(2)])
        finish, late = await asyncio.gather(
            ada.send("POST", f"/sessions/{sid}/finish", {"last_seq": 2}),
            ada.send("POST", f"/sessions/{sid}/events", {"events": [note(3, "late"), note(4, "later")]}),
        )
        assert (finish.status_code, late.status_code) in {(200, 409), (409, 200)}
        async with AsyncSession(db_engine) as db:
            held = await db.scalar(
                select(func.count()).select_from(SessionEvent).where(SessionEvent.session_id == uuid.UUID(sid))
            )
        assert held == (2 if finish.status_code == 200 else 4)
