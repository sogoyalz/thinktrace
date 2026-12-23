"""Recordings (Step 14): uploading in chunks, joining them in a job, playing, limits and
deleting. The sound is a tone made by ffmpeg; tests that need it are skipped without ffmpeg."""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import uuid
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from httpx import AsyncClient, Response
from sqlalchemy import func, select, text, update
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from tests import factories as f
from tests.conftest import ConnectionDatabase, client_for
from tests.content_seed import V1, build_app, seed_content
from tests.test_sessions_api import Learner, event, started
from thinktrace_api.auth.passwords import hash_password
from thinktrace_api.jobs.queue import JobContext
from thinktrace_api.jobs.worker import Worker
from thinktrace_api.models import Consent, ContentRelease, Job, Recording, RecordingChunk, User
from thinktrace_api.recordings import MAX_CHUNK_BYTES, audio_key, media
from thinktrace_api.routers import recordings as recordings_router
from thinktrace_api.routers.common import not_found
from thinktrace_api.storage import LocalStorage
from thinktrace_api.viewer import Viewer, get_viewer

pytestmark = pytest.mark.anyio
needs_ffmpeg = pytest.mark.skipif(
    shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None, reason="ffmpeg is not installed"
)


def tone(folder: Path, mime: str, seconds: float = 2) -> bytes:
    """A tone, written the way a browser writes a recording: as a stream."""
    path = folder / "tone"
    formats = {
        "audio/webm": ["-c:a", "libopus", "-f", "webm", "-live", "1"],
        "audio/mp4": ["-c:a", "aac", "-f", "mp4", "-movflags", "frag_keyframe+empty_moov+default_base_moof"],
    }
    source = ["-f", "lavfi", "-i", f"sine=frequency=440:duration={seconds}"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", *source, *formats[mime], str(path)], check=True)  # noqa: S603, S607
    return path.read_bytes()


def pieces(data: bytes, count: int = 3) -> list[bytes]:
    size = len(data) // count + 1
    return [data[i : i + size] for i in range(0, len(data), size)]


class Speaker(Learner):
    """A learner who can also send recordings."""

    async def new(self, **body: Any) -> Response:
        return await self.send("POST", "/recordings", {"id": str(uuid.uuid4()), "mime": "audio/webm", **body})

    async def put(self, recording_id: str, idx: int, data: bytes, sha256: str | None = None) -> Response:
        if not self.token:
            self.token = (await self.client.get(f"{V1}/auth/csrf")).json()["csrf_token"]
        headers = {
            "X-CSRF-Token": self.token,
            "X-Chunk-SHA256": sha256 or hashlib.sha256(data).hexdigest(),
            "Content-Type": "application/octet-stream",
        }
        return await self.client.put(f"{V1}/recordings/{recording_id}/chunks/{idx}", content=data, headers=headers)

    async def finalize(self, recording_id: str, chunks: int) -> Response:
        return await self.send("POST", f"/recordings/{recording_id}/finalize", {"chunks": chunks})

    async def record(self, data: list[bytes], **owner: Any) -> str:
        created = await self.new(**owner)
        assert created.status_code == 201, created.text
        recording_id: str = created.json()["id"]
        for idx, chunk in enumerate(data):
            assert (await self.put(recording_id, idx, chunk)).status_code == 200
        assert (await self.finalize(recording_id, len(data))).status_code == 202
        return recording_id


def code(response: Response) -> tuple[int, str]:
    return response.status_code, response.json()["error"]["code"]


@pytest.fixture
def store(tmp_path: Path) -> LocalStorage:
    return LocalStorage(tmp_path / "store", link_key=b"a test signing key, not a secret")


@pytest.fixture
async def ada_user(session: AsyncSession) -> User:
    await seed_content(session)
    user = f.user()
    await f.add(session, user)
    await f.add(session, Consent(user_id=user.id, kind="recording", version="v1"))
    return user


@pytest.fixture
def api(connection: AsyncConnection, store: LocalStorage, ada_user: User) -> FastAPI:
    return build_app(connection, viewer=Viewer(user_id=ada_user.id), storage=store, recording_quota_mb=5)


@pytest.fixture
async def ada(api: FastAPI, ada_user: User) -> AsyncIterator[Speaker]:
    async with client_for(api) as client:
        yield Speaker(client, ada_user)


async def work(connection: AsyncConnection, store: LocalStorage) -> None:
    """Run every job that is due."""
    worker = Worker(JobContext(ConnectionDatabase(connection), store))
    while await worker.run_one():
        pass


def files(store: LocalStorage) -> list[str]:
    root = store.path_for("recordings")
    return sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()) if root.exists() else []


async def get_audio(client: AsyncClient, recording_id: str) -> Response:
    link = await client.get(f"{V1}/recordings/{recording_id}/audio")
    assert link.status_code == 302, link.text
    assert link.headers["cache-control"] == "private, no-store"
    # An <audio> element on the web app's origin has to be able to load both.
    assert link.headers["cross-origin-resource-policy"] == "cross-origin"
    return await client.get(link.headers["location"])


# --- the whole way --------------------------------------------------------------------------


@needs_ffmpeg
@pytest.mark.parametrize("mime", ["audio/webm", "audio/mp4"])
async def test_a_recording_is_joined_checked_and_playable(
    ada: Speaker, connection: AsyncConnection, store: LocalStorage, tmp_path: Path, mime: str
) -> None:
    session_id = (await ada.start())["id"]
    data = pieces(tone(tmp_path, mime))
    recording_id = await ada.record(data, session_id=session_id, mime=mime)
    waiting = await ada.get(f"/recordings/{recording_id}")
    assert (waiting["status"], waiting["bytes"]) == ("processing", sum(map(len, data)))
    assert code(await ada.client.get(f"{V1}/recordings/{recording_id}/audio")) == (409, "recording_not_ready")

    await work(connection, store)
    done = await ada.get(f"/recordings/{recording_id}")
    assert (done["status"], done["failure"], done["mime"]) == ("final", None, mime)
    assert 1900 <= done["duration_ms"] <= 2200
    assert (await ada.get(f"/sessions/{session_id}/recordings")) == [done]

    # The chunks are gone, and the one file left is what is played.
    (only,) = files(store)
    assert only.startswith(f"{ada.user.id}/{recording_id}/audio.")
    sound = await get_audio(ada.client, recording_id)
    assert (sound.status_code, sound.headers["content-type"], len(sound.content)) == (200, mime, done["bytes"])
    assert sound.headers["cache-control"] == "private, no-store"

    # Asking to finish again changes nothing.
    assert (await ada.finalize(recording_id, len(data))).json()["status"] == "final"


@needs_ffmpeg
async def test_something_that_is_not_sound_fails_and_frees_its_space(
    ada: Speaker, connection: AsyncConnection, store: LocalStorage, session: AsyncSession
) -> None:
    session_id = (await ada.start())["id"]
    recording_id = await ada.record([b"<html>", b"not sound"], session_id=session_id)
    await work(connection, store)
    failed = await ada.get(f"/recordings/{recording_id}")
    assert (failed["status"], failed["failure"], failed["bytes"]) == ("failed", "not_playable", 0)
    assert files(store) == []
    assert (await session.scalars(select(RecordingChunk))).all() == []
    assert (await ada.finalize(recording_id, 2)).json()["status"] == "failed"


@needs_ffmpeg
async def test_a_playlist_cannot_make_the_server_open_other_files(tmp_path: Path) -> None:
    trick = tmp_path / "trick.webm"
    trick.write_text("#EXTM3U\n#EXT-X-TARGETDURATION:1\n#EXTINF:1,\nfile:///etc/hosts\n#EXT-X-ENDLIST\n")
    with pytest.raises(media.NotPlayable):
        media.make_playable(trick, tmp_path / "out.webm", "audio/webm")


@needs_ffmpeg
async def test_a_failure_of_the_server_keeps_the_chunks_for_another_try(
    ada: Speaker,
    connection: AsyncConnection,
    store: LocalStorage,
    session: AsyncSession,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session_id = (await ada.start())["id"]
    data = pieces(tone(tmp_path, "audio/webm"))
    recording_id = await ada.record(data, session_id=session_id)
    with monkeypatch.context() as patch:
        patch.setattr("thinktrace_api.recordings.media.shutil.which", lambda _: None)
        for _ in range(5):
            await session.execute(text("UPDATE jobs SET run_after = now() - interval '1 second'"))
            await session.commit()
            await work(connection, store)
    failed = await ada.get(f"/recordings/{recording_id}")
    assert (failed["status"], failed["failure"]) == ("failed", "processing_failed")
    assert len(files(store)) == len(data)

    assert (await ada.finalize(recording_id, len(data))).json()["status"] == "processing"
    await work(connection, store)
    assert (await ada.get(f"/recordings/{recording_id}"))["status"] == "final"


# --- chunks ---------------------------------------------------------------------------------


async def test_sending_a_chunk_again_changes_nothing(ada: Speaker, store: LocalStorage) -> None:
    session_id = (await ada.start())["id"]
    recording_id = (await ada.new(session_id=session_id)).json()["id"]
    assert (await ada.put(recording_id, 0, b"one")).json() == {"idx": 0, "stored": True}
    assert (await ada.put(recording_id, 0, b"one")).json() == {"idx": 0, "stored": False}
    assert code(await ada.put(recording_id, 0, b"two")) == (409, "chunk_conflict")
    assert (await ada.get(f"/recordings/{recording_id}"))["bytes"] == 3
    assert files(store) == [f"{ada.user.id}/{recording_id}/chunks/00000-{hashlib.sha256(b'one').hexdigest()[:16]}"]


async def test_nothing_is_locked_while_a_chunk_is_stored(ada: Speaker, monkeypatch: pytest.MonkeyPatch) -> None:
    """Slow storage must not hold up everything else the learner does (TT-09)."""
    recording_id = (await ada.new(session_id=(await ada.start())["id"])).json()["id"]
    place, store_chunk = recordings_router._place_for, recordings_router._store_chunk
    used: list[AsyncSession] = []
    in_transaction: list[bool] = []

    async def seen(db: AsyncSession, *args: Any) -> Recording | None:
        used.append(db)
        return await place(db, *args)

    def watched(*args: Any) -> None:
        in_transaction.append(used[-1].in_transaction())
        store_chunk(*args)

    monkeypatch.setattr(recordings_router, "_place_for", seen)
    monkeypatch.setattr(recordings_router, "_store_chunk", watched)
    assert (await ada.put(recording_id, 0, b"sound")).status_code == 200
    assert in_transaction == [False]


async def test_a_recording_deleted_while_a_chunk_arrives_leaves_no_file(
    ada: Speaker, store: LocalStorage, monkeypatch: pytest.MonkeyPatch
) -> None:
    recording_id = (await ada.new(session_id=(await ada.start())["id"])).json()["id"]
    real = recordings_router._place_for
    calls = 0

    async def gone_the_second_time(*args: Any) -> Any:
        nonlocal calls
        calls += 1
        if calls == 2:
            raise not_found("recording", "recording_not_found")
        return await real(*args)

    monkeypatch.setattr(recordings_router, "_place_for", gone_the_second_time)
    assert (await ada.put(recording_id, 0, b"sound")).status_code == 404
    assert files(store) == []


async def test_a_damaged_empty_or_oversized_chunk_is_refused(ada: Speaker, store: LocalStorage) -> None:
    session_id = (await ada.start())["id"]
    recording_id = (await ada.new(session_id=session_id)).json()["id"]
    damaged = await ada.put(recording_id, 0, b"one", sha256=hashlib.sha256(b"two").hexdigest())
    assert code(damaged) == (422, "chunk_hash_mismatch")
    assert damaged.json()["error"]["retryable"] is True
    assert code(await ada.put(recording_id, 0, b"")) == (422, "empty_chunk")
    assert (await ada.put(recording_id, 0, b"one", sha256="nonsense")).status_code == 422
    assert (await ada.put(recording_id, 2000, b"one")).status_code == 422
    assert (await ada.put(recording_id, 0, bytes(MAX_CHUNK_BYTES + 1))).status_code == 413
    assert files(store) == []
    # Two megabytes is allowed here, though other requests may not be that large.
    assert (await ada.put(recording_id, 0, bytes(MAX_CHUNK_BYTES))).status_code == 200


async def test_finishing_needs_every_chunk(ada: Speaker) -> None:
    session_id = (await ada.start())["id"]
    recording_id = (await ada.new(session_id=session_id)).json()["id"]
    await ada.put(recording_id, 0, b"one")
    await ada.put(recording_id, 2, b"three")
    missing = await ada.finalize(recording_id, 3)
    assert code(missing) == (409, "chunks_missing")
    assert missing.json()["error"]["details"] == {"missing": [1], "received": 2}
    assert code(await ada.finalize(recording_id, 1)) == (409, "chunks_missing")  # more arrived than it has
    await ada.put(recording_id, 1, b"two")
    assert (await ada.finalize(recording_id, 3)).status_code == 202
    assert code(await ada.put(recording_id, 3, b"late")) == (409, "recording_closed")
    assert (await ada.put(recording_id, 1, b"two")).json()["stored"] is False


# --- limits and consent ---------------------------------------------------------------------


async def test_recording_needs_consent(ada: Speaker, session: AsyncSession) -> None:
    session_id = (await ada.start())["id"]
    withdrawn = await ada.send("POST", "/me/consents", {"kind": "recording", "version": "2026-12-20", "granted": False})
    assert withdrawn.status_code == 200
    assert code(await ada.new(session_id=session_id)) == (403, "recording_consent_required")
    assert (await session.scalars(select(Recording))).all() == []


async def test_the_space_for_recordings_is_limited(ada: Speaker) -> None:
    session_id = (await ada.start())["id"]
    recording_id = (await ada.new(session_id=session_id)).json()["id"]
    full = bytes(MAX_CHUNK_BYTES)
    assert (await ada.put(recording_id, 0, full)).status_code == 200
    assert (await ada.put(recording_id, 1, full)).status_code == 200
    refused = await ada.put(recording_id, 2, full)
    assert code(refused) == (413, "recording_quota_reached")
    assert refused.json()["error"]["details"] == {"used_bytes": 4 * 1024**2, "limit_bytes": 5 * 1024**2}
    assert await ada.get("/recordings/usage") == {
        "recordings": 1,
        "used_bytes": 4 * 1024**2,
        "limit_bytes": 5 * 1024**2,
    }
    assert (await ada.put(recording_id, 2, bytes(1024**2))).status_code == 200
    assert code(await ada.new(session_id=session_id)) == (413, "recording_quota_reached")
    # Deleting makes room.
    assert (await ada.send("DELETE", f"/recordings/{recording_id}")).status_code == 204
    assert (await ada.new(session_id=session_id)).status_code == 201


async def test_one_recording_has_a_largest_size(ada: Speaker, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("thinktrace_api.routers.recordings.MAX_RECORDING_BYTES", 4)
    recording_id = (await ada.new(session_id=(await ada.start())["id"])).json()["id"]
    assert (await ada.put(recording_id, 0, b"one")).status_code == 200
    assert code(await ada.put(recording_id, 1, b"two")) == (413, "recording_too_large")


async def test_what_a_recording_must_say(ada: Speaker) -> None:
    session_id = (await ada.start())["id"]
    both = await ada.new(session_id=session_id, attempt_id=str(uuid.uuid4()))
    assert both.status_code == 422
    assert (await ada.new()).status_code == 422
    assert (await ada.new(session_id=session_id, mime="audio/wav")).status_code == 422
    assert code(await ada.new(session_id=str(uuid.uuid4()))) == (404, "session_not_found")
    assert code(await ada.new(attempt_id=str(uuid.uuid4()))) == (404, "attempt_not_found")


async def test_starting_again_with_the_same_id_is_the_same_recording(ada: Speaker) -> None:
    session_id, other = (await ada.start())["id"], (await ada.start())["id"]
    known = str(uuid.uuid4())
    assert (await ada.new(id=known, session_id=session_id)).status_code == 201
    assert (await ada.new(id=known, session_id=session_id)).status_code == 200
    assert code(await ada.new(id=known, session_id=other)) == (409, "recording_id_in_use")


# --- who may see them -----------------------------------------------------------------------


async def test_nobody_else_can_reach_a_recording(ada: Speaker, api: FastAPI, session: AsyncSession) -> None:
    session_id = (await ada.start())["id"]
    recording_id = (await ada.new(session_id=session_id)).json()["id"]
    eve = f.user(role="admin")
    await f.add(session, eve)
    api.dependency_overrides[get_viewer] = lambda: Viewer(user_id=eve.id, role="admin")
    for response in (
        await ada.client.get(f"{V1}/recordings/{recording_id}"),
        await ada.client.get(f"{V1}/recordings/{recording_id}/audio"),
        await ada.put(recording_id, 0, b"one"),
        await ada.finalize(recording_id, 1),
        await ada.send("DELETE", f"/recordings/{recording_id}"),
    ):
        assert code(response) == (404, "recording_not_found")
    assert code(await ada.client.get(f"{V1}/sessions/{session_id}/recordings")) == (404, "session_not_found")
    api.dependency_overrides[get_viewer] = lambda: Viewer(user_id=None)
    assert (await ada.client.get(f"{V1}/recordings/{recording_id}")).status_code == 401


# --- sessions -------------------------------------------------------------------------------


def mic(seq: int, kind: str, recording_id: str, segment_no: int = 1, **payload: Any) -> dict[str, Any]:
    extra = {"mime": "audio/webm"} if kind == "started" else {"reason": "stopped"}
    return event(
        seq, f"mic.segment.{kind}", {"recording_id": recording_id, "segment_no": segment_no, **extra, **payload}
    )


async def test_a_session_with_a_recording_finishes_as_recorded(ada: Speaker) -> None:
    session_id = (await ada.start(answer_mode="mic"))["id"]
    recording_id = (await ada.new(session_id=session_id)).json()["id"]
    await ada.post_events(session_id, [started(), mic(2, "started", recording_id)])
    resume = (await ada.get(f"/sessions/{session_id}"))["resume"]
    assert resume["mic"] == {"last_segment_no": 1, "open": {"recording_id": recording_id, "segment_no": 1}}

    stored = {"recording_id": recording_id, "idx": 0, "bytes": 3, "sha256": "ab" * 32}
    await ada.post_events(
        session_id,
        [
            event(3, "mic.chunk.stored", stored),
            mic(4, "ended", recording_id),
            event(5, "session.ended", {"reason": "finished"}),
        ],
    )
    assert (await ada.get(f"/sessions/{session_id}"))["resume"]["mic"] == {"last_segment_no": 1, "open": None}
    finished = await ada.send("POST", f"/sessions/{session_id}/finish", {"last_seq": 5})
    assert (finished.json()["status"], finished.json()["recording_count"]) == ("recorded", 1)
    assert (await ada.get("/sessions"))["items"][0]["recording_count"] == 1

    assert (await ada.send("DELETE", f"/recordings/{recording_id}")).status_code == 204
    after = await ada.get(f"/sessions/{session_id}")
    assert (after["status"], after["recording_count"]) == ("review_ready", 0)


async def test_a_recording_may_arrive_after_its_session_ended(ada: Speaker) -> None:
    session_id = (await ada.start())["id"]
    await ada.post_events(session_id, [started(), event(2, "session.ended", {"reason": "finished"})])
    finished = await ada.send("POST", f"/sessions/{session_id}/finish", {"last_seq": 2})
    assert finished.json()["status"] == "review_ready"
    assert (await ada.new(session_id=session_id)).status_code == 201
    assert (await ada.get(f"/sessions/{session_id}"))["status"] == "recorded"


async def test_deleting_a_session_deletes_its_recordings_files(
    ada: Speaker, connection: AsyncConnection, store: LocalStorage
) -> None:
    kept, gone = (await ada.start())["id"], (await ada.start())["id"]
    for session_id in (kept, gone):
        recording_id = (await ada.new(session_id=session_id)).json()["id"]
        await ada.put(recording_id, 0, session_id.encode())
    assert len(files(store)) == 2
    assert (await ada.send("DELETE", f"/sessions/{gone}")).status_code == 204
    await work(connection, store)
    assert [store.path_for(f"recordings/{name}").read_text() for name in files(store)] == [kept]


@needs_ffmpeg
async def test_deleting_a_recording_while_it_is_joined_leaves_no_file(
    ada: Speaker, connection: AsyncConnection, store: LocalStorage, tmp_path: Path
) -> None:
    session_id = (await ada.start())["id"]
    recording_id = await ada.record(pieces(tone(tmp_path, "audio/webm")), session_id=session_id)
    assert (await ada.send("DELETE", f"/recordings/{recording_id}")).status_code == 204
    await work(connection, store)
    assert files(store) == []


@needs_ffmpeg
@pytest.mark.parametrize("whole_account", [False, True])
async def test_a_file_stored_after_everything_was_deleted_goes_as_well(
    ada: Speaker,
    connection: AsyncConnection,
    store: LocalStorage,
    session: AsyncSession,
    tmp_path: Path,
    whole_account: bool,
) -> None:
    """A job that ran out of time, or whose worker died, may still have a thread that is storing
    its file. By then the recording is gone, and the job that deletes its files has already run."""
    recording_id = await ada.record(pieces(tone(tmp_path, "audio/webm")), session_id=(await ada.start())["id"])
    if whole_account:
        ada.user.password_hash = await hash_password("a long enough password")
        await session.commit()
        deleted = await ada.send("DELETE", "/me", {"password": "a long enough password"})
    else:
        deleted = await ada.send("DELETE", f"/recordings/{recording_id}")
    assert deleted.status_code == 204, deleted.text
    await work(connection, store)
    assert files(store) == []
    late = tmp_path / "late"
    late.write_bytes(b"sound")
    key = audio_key(ada.user.id, uuid.UUID(recording_id), "audio/webm")
    store.put_file(key, late, content_type="audio/webm", sha256="")
    await session.execute(update(Job).values(run_after=func.now()))  # some hours later
    await session.commit()
    await work(connection, store)
    assert files(store) == []


async def test_deleting_the_account_deletes_every_file(
    ada: Speaker, connection: AsyncConnection, store: LocalStorage, session: AsyncSession
) -> None:
    recording_id = (await ada.new(session_id=(await ada.start())["id"])).json()["id"]
    await ada.put(recording_id, 0, b"one")
    ada.user.password_hash = await hash_password("a long enough password")
    await session.commit()
    deleted = await ada.send("DELETE", "/me", {"password": "a long enough password"})
    assert deleted.status_code == 204, deleted.text
    jobs = (await session.scalars(select(Job))).all()
    assert {job.payload["prefix"] for job in jobs} == {f"recordings/{ada.user.id}/", f"exports/{ada.user.id}/"}
    assert {job.user_id for job in jobs} == {None}
    await work(connection, store)
    assert files(store) == []


# --- spoken answers -------------------------------------------------------------------------


@needs_ffmpeg
async def test_a_spoken_answer_keeps_its_recording(
    ada: Speaker, connection: AsyncConnection, store: LocalStorage, session: AsyncSession, tmp_path: Path
) -> None:
    item = "/modules/os/items/os-threads/attempts"
    release_id = await session.scalar(select(ContentRelease.id))
    assert release_id is not None
    body = {"question": "What is a thread?", "key_points": ["a"]}
    await f.add(session, f.item(release_id, "os-threads", "os", position=9, title="What is a thread?", body=body))
    spoken, both = str(uuid.uuid4()), str(uuid.uuid4())
    for attempt_id, words in ((spoken, None), (both, "Threads share memory.")):
        saved = await ada.send("POST", item, {"id": attempt_id, "rating": 2, "answer_text": words})
        assert saved.status_code == 201, saved.text
        assert saved.json()["attempt"]["recording"] is None
        await ada.record(pieces(tone(tmp_path, "audio/webm")), attempt_id=attempt_id)
        assert code(await ada.new(attempt_id=attempt_id)) == (409, "attempt_has_recording")
    await work(connection, store)
    listed = {a["id"]: a for a in (await ada.get(item))["items"]}
    assert (listed[spoken]["answer_mode"], listed[both]["answer_mode"]) == ("spoken", "both")
    assert [listed[a]["recording"]["status"] for a in (spoken, both)] == ["final", "final"]

    assert (await ada.send("DELETE", f"/recordings/{listed[both]['recording']['id']}")).status_code == 204
    one = await ada.get(f"/attempts/{both}")
    assert (one["answer_mode"], one["recording"]) == ("typed", None)
