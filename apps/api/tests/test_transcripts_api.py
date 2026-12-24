"""Transcripts (Step 19): consent, the switch, the daily limit, the job and its retries,
corrections, and what happens to feedback when a recording goes. A stand-in does the listening;
the real model is tried in test_speech_engine.py."""

from __future__ import annotations

import asyncio
import threading
import uuid
from collections.abc import AsyncIterator, Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from tests import factories as f
from tests.conftest import ConnectionDatabase, client_for, make_settings
from tests.content_seed import V1, build_app, seed_content
from tests.test_feedback_api import by_criterion
from tests.test_recordings_api import Speaker, code, needs_ffmpeg, pieces, tone
from tests.test_sessions_api import event, started
from thinktrace_api.feedback import session_rules
from thinktrace_api.jobs.handlers import SLOW_KINDS
from thinktrace_api.jobs.queue import FINALIZE_RECORDING, TRANSCRIBE_RECORDING, JobContext
from thinktrace_api.jobs.worker import Worker
from thinktrace_api.models import (
    Consent,
    Evaluation,
    FeatureFlag,
    Finding,
    Job,
    PracticeSession,
    Rubric,
    Transcript,
    User,
)
from thinktrace_api.speech.engine import Passage, SpeechUnavailable
from thinktrace_api.storage import LocalStorage
from thinktrace_api.viewer import Viewer, get_viewer

pytestmark = [pytest.mark.anyio, needs_ffmpeg]

ASKED = Passage(400, 1800, "Can the lisp hold negative numbers?", 0.6)
TIMED = Passage(1900, 2000, "It takes linear time because each value is visited once.", 0.9)


class Listener:
    """Hears what it is told to, or fails."""

    engine = "stand-in"
    version = "1"

    def __init__(self, *passages: Passage, errors: int = 0, missing: bool = False) -> None:
        self.passages = list(passages)
        self.errors = errors
        self.missing = missing
        self.sizes: list[int] = []

    def ready(self) -> bool:
        return not self.missing

    def transcribe(self, samples: Path, should_stop: Callable[[], bool]) -> list[Passage]:
        self.sizes.append(samples.stat().st_size)
        if self.missing:
            raise SpeechUnavailable("not installed")
        if self.errors > 0:
            self.errors -= 1
            raise RuntimeError("the model stumbled over something private")
        return self.passages


SETTINGS: dict[str, Any] = {"transcription_enabled": True, "transcription_minutes_per_day": 1}


@pytest.fixture
def store(tmp_path: Path) -> LocalStorage:
    return LocalStorage(tmp_path / "store", link_key=b"a test signing key, not a secret")


@pytest.fixture
async def ada_user(session: AsyncSession) -> User:
    seeded = await seed_content(session)
    rubric = await session.get_one(Rubric, (seeded.release_id, "pair-sum"))
    rubric.criteria = [
        {"id": "assumptions", "name": "Understanding the problem", "expected_facts": ["negative numbers allowed"]},
        {"id": "complexity", "name": "Complexity", "expected_facts": ["O(n) time"]},
    ]
    user = f.user()
    await f.add(session, user)
    await f.add(
        session, *(Consent(user_id=user.id, kind=kind, version="v1") for kind in ("recording", "transcription"))
    )
    return user


@pytest.fixture
def api(connection: AsyncConnection, store: LocalStorage, ada_user: User) -> FastAPI:
    return build_app(connection, viewer=Viewer(user_id=ada_user.id), storage=store, **SETTINGS)


@pytest.fixture
async def ada(api: FastAPI, ada_user: User) -> AsyncIterator[Speaker]:
    async with client_for(api) as client:
        yield Speaker(client, ada_user)


Work = Callable[..., Any]


@pytest.fixture
def work(connection: AsyncConnection, store: LocalStorage) -> Work:
    async def run(listener: Listener | None, *, settings: dict[str, Any] = SETTINGS, **only: Any) -> None:
        context = JobContext(ConnectionDatabase(connection), store, make_settings(**settings), listener)
        worker = Worker(context, **only)
        while await worker.run_one():
            pass

    return run


async def spoken_session(ada: Speaker, folder: Path, *, finish: bool = True) -> tuple[str, str]:
    """A session with one two-second recording that starts at 2 s. Returns both ids."""
    session_id: str = (await ada.start())["id"]
    recording_id = await ada.record(pieces(tone(folder, "audio/webm")), session_id=session_id)
    mic = {"recording_id": recording_id, "segment_no": 1, "mime": "audio/webm"}
    await ada.post_events(session_id, [started(), event(2, "mic.segment.started", mic)])
    if finish:
        done = await ada.send("POST", f"/sessions/{session_id}/finish", {"last_seq": 2})
        assert done.status_code == 200, done.text
    return session_id, recording_id


async def transcript(ada: Speaker, recording_id: str) -> dict[str, Any]:
    body: dict[str, Any] = await ada.get(f"/recordings/{recording_id}/transcript")
    return body


async def test_a_spoken_session_gets_a_transcript_and_feedback_that_quotes_it(
    ada: Speaker, work: Work, tmp_path: Path
) -> None:
    session_id, recording_id = await spoken_session(ada, tmp_path)
    listener = Listener(ASKED, TIMED)
    await work(listener)
    body = await transcript(ada, recording_id)
    assert (body["status"], body["revision"], body["source"], body["signals"]) == ("ready", 1, "asr", [])
    assert [(s["start_ms"], s["end_ms"], s["text"], s["confidence"]) for s in body["segments"]] == [
        (400, 1800, ASKED.text, 0.6),
        (1900, 2000, TIMED.text, 0.9),
    ]
    # Two seconds of 16 kHz 16-bit sound.
    assert listener.sizes == [pytest.approx(64_000, abs=1_000)]
    evidence = by_criterion(await ada.get(f"/sessions/{session_id}/review"))["complexity"]["evidence"]
    assert [(e["kind"], e["t_ms"], e["quote"], e["source_id"]) for e in evidence] == [
        ("transcript", 3900, TIMED.text, body["segments"][1]["id"])
    ]
    basis = (await ada.get(f"/sessions/{session_id}/review"))["basis"]
    assert basis == {"written": 0, "spoken": 2, "code": False, "runs": 0}


async def test_nothing_is_transcribed_without_consent_and_asking_says_so(
    ada: Speaker, work: Work, session: AsyncSession, tmp_path: Path
) -> None:
    await session.execute(update(Consent).where(Consent.kind == "transcription").values(revoked_at=datetime.now(UTC)))
    await session.commit()
    session_id, recording_id = await spoken_session(ada, tmp_path)
    listener = Listener(ASKED)
    await work(listener)
    assert (await transcript(ada, recording_id))["status"] == "none"
    # The review says that none of the spoken words are in the feedback.
    basis = (await ada.get(f"/sessions/{session_id}/review"))["basis"]
    assert basis == {"written": 0, "spoken": 0, "code": False, "runs": 0}
    refused = await ada.send("POST", f"/recordings/{recording_id}/transcribe")
    assert code(refused) == (403, "transcription_consent_required")
    assert listener.sizes == []

    agreed = await ada.send("POST", "/me/consents", {"kind": "transcription", "version": "2026-12-20", "granted": True})
    assert agreed.status_code == 200
    asked = await ada.send("POST", f"/recordings/{recording_id}/transcribe")
    assert (asked.status_code, asked.json()["status"]) == (202, "working")
    # Taken back before the worker got to it.
    await ada.send("POST", "/me/consents", {"kind": "transcription", "version": "2026-12-20", "granted": False})
    await work(listener)
    assert listener.sizes == []
    assert (await transcript(ada, recording_id))["status"] == "none"


async def test_the_switch_stops_new_work_but_keeps_what_was_made(
    ada: Speaker, work: Work, session: AsyncSession, tmp_path: Path
) -> None:
    _, first = await spoken_session(ada, tmp_path)
    await work(Listener(ASKED))
    await f.add(session, FeatureFlag(key="TRANSCRIPTION", enabled=False))
    await session.commit()
    _, second = await spoken_session(ada, tmp_path)
    await work(Listener(ASKED))
    assert [(await transcript(ada, r))["status"] for r in (first, second)] == ["ready", "none"]
    assert code(await ada.send("POST", f"/recordings/{second}/transcribe")) == (409, "transcription_off")


async def test_a_failure_is_tried_again_and_a_stumble_does_not_show(
    ada: Speaker, work: Work, session: AsyncSession, tmp_path: Path
) -> None:
    _, recording_id = await spoken_session(ada, tmp_path)
    listener = Listener(ASKED, errors=1)
    await work(listener)
    assert (await transcript(ada, recording_id))["status"] == "working"
    job = await session.scalar(select(Job).where(Job.kind == TRANSCRIBE_RECORDING))
    assert job is not None
    assert (job.status, job.attempts, job.error_code) == ("queued", 1, "internal_error")
    assert "private" not in (job.error_detail or "")
    # The database's own clock: here it stands still, so a slow computer's clock would be ahead.
    await session.execute(update(Job).where(Job.id == job.id).values(run_after=func.now()))
    await session.commit()
    await work(listener)
    assert (await transcript(ada, recording_id))["status"] == "ready"


@pytest.mark.parametrize("listener", [None, Listener(missing=True)])
async def test_a_server_without_a_model_says_so_and_costs_the_learner_nothing(
    ada: Speaker, work: Work, tmp_path: Path, listener: Listener | None
) -> None:
    session_id, recording_id = await spoken_session(ada, tmp_path)
    await work(listener)
    body = await transcript(ada, recording_id)
    assert (body["status"], body["failure"]) == ("failed", "unavailable")
    # The rest of the review does not wait for it.
    assert (await ada.get(f"/sessions/{session_id}/review"))["status"] == "ready"
    for _ in range(40):  # 40 times 2 s is more than the minute allowed
        again = await ada.send("POST", f"/recordings/{recording_id}/transcribe")
        assert again.status_code == 202
        await work(listener)


async def test_the_minutes_in_a_day_are_limited(
    ada: Speaker, work: Work, session: AsyncSession, tmp_path: Path
) -> None:
    _, first = await spoken_session(ada, tmp_path)
    await work(Listener(ASKED))
    job = await session.scalar(select(Job).where(Job.kind == TRANSCRIBE_RECORDING))
    assert job is not None
    job.payload = {**job.payload, "duration_ms": 59_000}
    await session.commit()
    _, second = await spoken_session(ada, tmp_path)
    await work(Listener(ASKED))
    assert (await transcript(ada, second))["status"] == "none"
    refused = await ada.send("POST", f"/recordings/{second}/transcribe")
    assert code(refused) == (429, "transcription_limit_reached")
    assert refused.json()["error"]["details"] == {"used_minutes": 1, "limit_minutes": 1}
    # A recording that has its text already costs nothing to ask for.
    assert (await ada.send("POST", f"/recordings/{first}/transcribe")).json()["status"] == "ready"
    await session.execute(update(Job).values(created_at=datetime.now(UTC) - timedelta(days=1, minutes=1)))
    await session.commit()
    assert (await ada.send("POST", f"/recordings/{second}/transcribe")).status_code == 202


async def test_a_correction_makes_a_revision_and_new_feedback(
    ada: Speaker, work: Work, session: AsyncSession, tmp_path: Path
) -> None:
    session_id, recording_id = await spoken_session(ada, tmp_path)
    await work(Listener(ASKED, TIMED))
    heard = (await transcript(ada, recording_id))["segments"]

    async def fix(part: str, text: str | None) -> Any:
        return await ada.send("PATCH", f"/transcript-segments/{part}", {"corrected_text": text})

    # The same words are no correction.
    assert (await fix(heard[0]["id"], ASKED.text)).json()["revision"] == 1
    fixed = (await fix(heard[0]["id"], "  Can the list hold negative numbers? ")).json()
    assert (fixed["revision"], fixed["source"]) == (2, "corrected")
    assert [(s["text"], s["corrected_text"]) for s in fixed["segments"]] == [
        (ASKED.text, "Can the list hold negative numbers?"),
        (TIMED.text, None),
    ]
    assert (await ada.get(f"/sessions/{session_id}/review"))["status"] == "working"
    await work(None)
    quote = by_criterion(await ada.get(f"/sessions/{session_id}/review"))["assumptions"]["evidence"][0]["quote"]
    assert quote == "Can the list hold negative numbers?"

    # The old revision's parts cannot be changed any more.
    assert code(await fix(heard[1]["id"], "Something else.")) == (409, "transcript_changed")
    # Later corrections stay in the same revision. An empty one means nothing was said.
    silent = (await fix(fixed["segments"][1]["id"], "")).json()
    assert (silent["revision"], silent["segments"][1]["corrected_text"]) == (2, "")
    await work(None)
    assert by_criterion(await ada.get(f"/sessions/{session_id}/review"))["complexity"]["level"] == "not_observed"
    back = (await fix(fixed["segments"][1]["id"], None)).json()
    assert back["segments"][1]["corrected_text"] is None
    kept = (await session.scalars(select(Transcript.source).order_by(Transcript.revision))).all()
    assert kept == ["asr", "corrected"]


async def test_deleting_a_recording_takes_its_words_out_of_the_feedback(
    ada: Speaker, work: Work, session: AsyncSession, tmp_path: Path
) -> None:
    session_id, recording_id = await spoken_session(ada, tmp_path)
    await work(Listener(TIMED))
    assert by_criterion(await ada.get(f"/sessions/{session_id}/review"))["complexity"]["evidence"]
    assert (await ada.send("DELETE", f"/recordings/{recording_id}")).status_code == 204
    assert (await ada.get(f"/sessions/{session_id}/review"))["status"] == "working"
    await work(None)
    review = await ada.get(f"/sessions/{session_id}/review")
    assert review["status"] == "ready"
    assert all(finding["evidence"] == [] for finding in review["findings"])
    session.expire_all()
    assert await session.scalar(select(Transcript.id)) is None
    assert len((await session.scalars(select(Evaluation.id))).all()) == 1


async def test_deleting_a_recording_ends_the_work_that_waits_for_it(
    ada: Speaker, work: Work, session: AsyncSession, tmp_path: Path
) -> None:
    session_id, recording_id = await spoken_session(ada, tmp_path)
    await work(None, only=frozenset({FINALIZE_RECORDING}))
    assert (await transcript(ada, recording_id))["status"] == "working"
    assert (await ada.send("DELETE", f"/recordings/{recording_id}")).status_code == 204
    listener = Listener(TIMED)
    await work(listener)
    assert listener.sizes == []  # nobody listened to it
    assert await session.scalar(select(Transcript.id)) is None
    review = await ada.get(f"/sessions/{session_id}/review")
    assert (review["status"], review["basis"]["spoken"]) == ("ready", 0)


async def test_a_recording_deleted_while_it_is_listened_to_leaves_no_words(
    ada: Speaker, work: Work, session: AsyncSession, tmp_path: Path, connection: AsyncConnection
) -> None:
    session_id, recording_id = await spoken_session(ada, tmp_path)
    await work(None, only=frozenset({FINALIZE_RECORDING}))
    loop = asyncio.get_running_loop()

    class Slow(Listener):
        def transcribe(self, samples: Path, should_stop: Callable[[], bool]) -> list[Passage]:
            deleted = asyncio.run_coroutine_threadsafe(ada.send("DELETE", f"/recordings/{recording_id}"), loop)
            assert deleted.result(timeout=30).status_code == 204
            return super().transcribe(samples, should_stop)

    listener = Slow(TIMED)
    await work(listener)
    assert len(listener.sizes) == 1  # it was heard, and then thrown away
    session.expire_all()
    assert await session.scalar(select(Transcript.id)) is None
    assert TIMED.text not in str(await ada.get(f"/sessions/{session_id}/review"))


async def test_feedback_begun_before_there_were_words_is_deleted_with_them(
    ada: Speaker, work: Work, session: AsyncSession, tmp_path: Path
) -> None:
    """The job began, then the transcript was stored, and the job read it before it finished."""
    session_id, recording_id = await spoken_session(ada, tmp_path)
    await work(Listener(TIMED), only=SLOW_KINDS | {FINALIZE_RECORDING})
    # In these tests now() stands still, so it is when the job began.
    await session.execute(update(Transcript).values(created_at=func.clock_timestamp()))
    await session.commit()
    await work(None)
    assert TIMED.text in str((await session.scalars(select(Finding.evidence))).all())
    assert (await ada.send("DELETE", f"/recordings/{recording_id}")).status_code == 204
    session.expire_all()
    assert TIMED.text not in str((await session.scalars(select(Finding.evidence))).all())
    await work(None)
    assert (await ada.get(f"/sessions/{session_id}/review"))["status"] == "ready"


async def test_feedback_that_was_being_made_does_not_bring_deleted_words_back(
    ada: Speaker, work: Work, session: AsyncSession, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The recording is deleted after the job read its words, and before it stored the result."""
    session_id, recording_id = await spoken_session(ada, tmp_path)
    await work(Listener(TIMED), only=SLOW_KINDS | {FINALIZE_RECORDING})
    read, deleted = threading.Event(), threading.Event()
    judge = session_rules.evaluate

    def slowly(*args: Any) -> Any:
        read.set()
        assert deleted.wait(10)
        return judge(*args)

    monkeypatch.setattr(session_rules, "evaluate", slowly)
    judging = asyncio.create_task(work(None))
    assert await asyncio.to_thread(read.wait, 10)
    assert (await ada.send("DELETE", f"/recordings/{recording_id}")).status_code == 204
    deleted.set()
    await judging
    session.expire_all()
    kept = (await session.scalars(select(Finding.evidence))).all()
    assert kept
    assert TIMED.text not in str(kept)
    assert (await ada.get(f"/sessions/{session_id}/review"))["status"] == "ready"


async def test_only_the_owner_sees_or_changes_a_transcript(
    ada: Speaker, api: FastAPI, work: Work, session: AsyncSession, tmp_path: Path
) -> None:
    _, recording_id = await spoken_session(ada, tmp_path)
    await work(Listener(ASKED))
    part = (await transcript(ada, recording_id))["segments"][0]["id"]
    bob = f.user()
    await f.add(session, bob)
    api.dependency_overrides[get_viewer] = lambda: Viewer(user_id=bob.id, role="admin")
    response = await ada.client.get(f"{V1}/recordings/{recording_id}/transcript")
    assert code(response) == (404, "recording_not_found")
    assert code(await ada.send("POST", f"/recordings/{recording_id}/transcribe")) == (404, "recording_not_found")
    changed = await ada.send("PATCH", f"/transcript-segments/{part}", {"corrected_text": "Mine now"})
    assert code(changed) == (404, "segment_not_found")


async def test_a_running_interview_hears_about_words_that_matter(
    ada: Speaker, work: Work, session: AsyncSession, tmp_path: Path
) -> None:
    session_id, recording_id = await spoken_session(ada, tmp_path, finish=False)
    await session.execute(
        update(PracticeSession).where(PracticeSession.id == uuid.UUID(session_id)).values(mode="simulator")
    )
    await session.commit()
    await work(Listener(Passage(0, 900, "Sorry for the pause, I was thinking.", 0.9)))
    assert (await transcript(ada, recording_id))["signals"] == ["apologizes_for_pause"]


async def test_slow_jobs_have_their_own_worker(ada: Speaker, work: Work, tmp_path: Path) -> None:
    session_id, recording_id = await spoken_session(ada, tmp_path)
    listener = Listener(ASKED)
    await work(listener, without=SLOW_KINDS)
    assert listener.sizes == []
    assert (await ada.get(f"/sessions/{session_id}/review"))["status"] == "ready"
    await work(listener, only=SLOW_KINDS)
    assert (await transcript(ada, recording_id))["status"] == "ready"
