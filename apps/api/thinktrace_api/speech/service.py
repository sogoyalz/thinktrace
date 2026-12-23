"""Transcripts: asking for one, the job that makes it, and the learner's corrections.

A recording's first transcript (source "asr") is what the model heard, and never changes. The
learner's first correction copies it to a second revision (source "corrected"), which then holds
every correction next to the words that were heard. The newest revision is the one that counts.
"""

from __future__ import annotations

import asyncio
import tempfile
import threading
import uuid
from collections.abc import Sequence
from datetime import timedelta
from pathlib import Path
from typing import Any, Literal

from sqlalchemy import BigInteger, delete, func, or_, select
from sqlalchemy import cast as sql_cast
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.auth.sessions import now
from thinktrace_api.config import Settings
from thinktrace_api.errors import AppError
from thinktrace_api.feedback.service import ask_for_evaluation
from thinktrace_api.flags import load_flags
from thinktrace_api.jobs.queue import TRANSCRIBE_RECORDING, JobContext, JobError, Payload, enqueue
from thinktrace_api.models import (
    Consent,
    Evaluation,
    Job,
    PracticeSession,
    Recording,
    Transcript,
    TranscriptSegment,
    User,
)
from thinktrace_api.recordings import SUFFIXES
from thinktrace_api.recordings.media import NotPlayable, ToolMissing, write_samples
from thinktrace_api.speech.engine import Passage, SpeechUnavailable, Stopped, Transcriber
from thinktrace_api.storage import Storage
from thinktrace_api.text_safety import storable

TranscriptStatus = Literal["none", "working", "ready", "failed"]

HEARD = "asr"
CORRECTED = "corrected"
UNAVAILABLE = "speech_unavailable"
MAX_ATTEMPTS = 3
WINDOW = timedelta(days=1)
# Sessions that have ended, and so have feedback (sessions/lifecycle.py).
OPEN_SESSIONS = ("draft", "active", "finalizing")


# --- asking ---------------------------------------------------------------------------------


async def agreed(db: AsyncSession, user_id: uuid.UUID) -> bool:
    return (
        await db.scalar(
            select(Consent.id)
            .where(Consent.user_id == user_id, Consent.kind == "transcription", Consent.revoked_at.is_(None))
            .limit(1)
        )
        is not None
    )


async def _used_ms(db: AsyncSession, user_id: uuid.UUID) -> int:
    """How much was transcribed, or is waiting to be, in the last day. Work that could not start,
    because the server has no model, costs the learner nothing."""
    used = await db.scalar(
        select(func.coalesce(func.sum(sql_cast(Job.payload["duration_ms"].astext, BigInteger)), 0)).where(
            Job.kind == TRANSCRIBE_RECORDING,
            Job.user_id == user_id,
            Job.created_at > now() - WINDOW,
            Job.status != "cancelled",
            or_(Job.status != "failed", Job.error_code != UNAVAILABLE),
        )
    )
    return int(used or 0)


def _last_job(recording: Recording) -> Any:
    return (
        select(Job)
        .where(
            Job.kind == TRANSCRIBE_RECORDING,
            Job.user_id == recording.user_id,
            Job.payload["recording_id"].astext == str(recording.id),
        )
        .order_by(Job.created_at.desc(), Job.id.desc())
        .limit(1)
    )


async def newest(db: AsyncSession, recording_id: uuid.UUID) -> Transcript | None:
    transcript: Transcript | None = await db.scalar(
        select(Transcript).where(Transcript.recording_id == recording_id).order_by(Transcript.revision.desc()).limit(1)
    )
    return transcript


async def transcript_state(
    db: AsyncSession, recording: Recording
) -> tuple[TranscriptStatus, str | None, Transcript | None]:
    """How far a recording's transcript is, why it failed, and the newest revision."""
    transcript = await newest(db, recording.id)
    if transcript is not None:
        return "ready", None, transcript
    job = await db.scalar(_last_job(recording))
    if job is None or job.status in ("done", "cancelled"):
        return "none", None, None
    if job.status == "failed":
        return "failed", "unavailable" if job.error_code == UNAVAILABLE else "failed", None
    return "working", None, None


async def ask_for_transcript(db: AsyncSession, settings: Settings, recording: Recording) -> None:
    """Queue a recording's transcript. The caller holds the recording's lock. Asking again while
    one is being made, or after it was made, changes nothing."""
    status, _, _ = await transcript_state(db, recording)
    if status in ("working", "ready"):
        return
    if not (await load_flags(db, settings)).transcription_enabled:
        raise AppError(409, "transcription_off", "Turning recordings into text is switched off right now.")
    if recording.status != "final":
        raise AppError(409, "recording_not_ready", "This recording is not ready yet.")
    if not await agreed(db, recording.user_id):
        raise AppError(403, "transcription_consent_required", "Agree to have your recordings turned into text first.")
    # One at a time, so that two requests cannot both take the last of the day's minutes.
    await db.execute(select(User.id).where(User.id == recording.user_id).with_for_update(key_share=True))
    length = recording.duration_ms or 0
    used = await _used_ms(db, recording.user_id)
    limit = settings.transcription_minutes_per_day * 60_000
    if used + length > limit:
        raise AppError(
            429,
            "transcription_limit_reached",
            f"You can turn {settings.transcription_minutes_per_day} minutes of recordings into text in a day. "
            "Try again tomorrow.",
            details={"used_minutes": round(used / 60_000), "limit_minutes": settings.transcription_minutes_per_day},
        )
    enqueue(
        db,
        TRANSCRIBE_RECORDING,
        {"recording_id": str(recording.id), "duration_ms": length},
        user_id=recording.user_id,
        max_attempts=MAX_ATTEMPTS,
    )


async def transcribe_if_allowed(db: AsyncSession, settings: Settings, recording: Recording) -> None:
    """After a session's recording is ready: make its transcript, for a learner who agreed."""
    if recording.session_id is None:
        return
    try:
        await ask_for_transcript(db, settings, recording)
    except AppError:
        # Switched off, not agreed to, or too much for today. The review page offers it.
        return


# --- the job --------------------------------------------------------------------------------


def _listen(storage: Storage, recording: Recording, speech: Transcriber, stop: threading.Event) -> list[Passage]:
    """Decode and transcribe. Blocking: runs in a thread."""
    if recording.storage_key is None:
        raise NotPlayable
    with tempfile.TemporaryDirectory(prefix="thinktrace-speech-") as folder:
        source = Path(folder) / f"audio{SUFFIXES[recording.mime]}"
        with source.open("wb") as file:
            storage.copy_to(recording.storage_key, file)
        samples = Path(folder) / "samples.raw"
        write_samples(source, samples, recording.mime)
        return speech.transcribe(samples, stop.is_set)


async def _wanted(db: AsyncSession, context: JobContext, recording: Recording | None) -> bool:
    return (
        recording is not None
        and recording.status == "final"
        and await newest(db, recording.id) is None
        and (await load_flags(db, context.settings)).transcription_enabled
        and await agreed(db, recording.user_id)
    )


async def transcribe_recording(context: JobContext, payload: Payload) -> Payload | None:
    recording_id = uuid.UUID(payload["recording_id"])
    storage = context.need_storage()
    async with context.database.sessions() as db:
        recording = await db.get(Recording, recording_id)
        if recording is None or not await _wanted(db, context, recording):
            return None  # deleted, switched off or no longer agreed to since it was asked for
    if context.speech is None:
        raise JobError(UNAVAILABLE, "This server cannot turn speech into text.", retry=False)
    stop = threading.Event()
    try:
        passages = await asyncio.to_thread(_listen, storage, recording, context.speech, stop)
    except (SpeechUnavailable, ToolMissing):
        raise JobError(UNAVAILABLE, "The speech model is not installed on the server.", retry=False) from None
    except NotPlayable:
        raise JobError("not_playable", "The recording's sound could not be read.", retry=False) from None
    except Stopped:
        raise JobError("stopped", "The job was stopped.") from None
    finally:
        # When the job runs out of time, the thread has to be told.
        stop.set()

    async with context.database.sessions() as db:
        current = await db.get(Recording, recording_id, with_for_update=True)
        if current is None or not await _wanted(db, context, current):
            return None
        transcript = Transcript(
            recording_id=recording_id,
            revision=1,
            source=HEARD,
            engine=context.speech.engine,
            engine_version=context.speech.version,
        )
        db.add(transcript)
        await db.flush()
        db.add_all(
            TranscriptSegment(
                transcript_id=transcript.id,
                start_ms=p.start_ms,
                end_ms=p.end_ms,
                text=storable(p.text),
                confidence=p.confidence,
            )
            for p in passages
        )
        await _feedback_again(db, current.session_id)
        await db.commit()
    return {"passages": len(passages)}


async def _feedback_again(db: AsyncSession, session_id: uuid.UUID | None) -> None:
    """The words of a finished session changed, so its feedback has to be made again."""
    if session_id is None:
        return
    session = await db.get(PracticeSession, session_id, with_for_update=True)
    if session is not None and session.status not in OPEN_SESSIONS and session.ended_at is not None:
        await ask_for_evaluation(db, session)


# --- correcting and forgetting --------------------------------------------------------------


async def segments_of(db: AsyncSession, transcript: Transcript) -> Sequence[TranscriptSegment]:
    return (
        await db.scalars(
            select(TranscriptSegment)
            .where(TranscriptSegment.transcript_id == transcript.id)
            .order_by(TranscriptSegment.start_ms, TranscriptSegment.id)
        )
    ).all()


async def correct(db: AsyncSession, recording: Recording, segment: TranscriptSegment, text: str | None) -> None:
    """Keep what the learner says they said; None goes back to what was heard. The caller holds
    the recording's lock."""
    latest = await newest(db, recording.id)
    if latest is None or latest.id != segment.transcript_id:
        raise AppError(409, "transcript_changed", "This text has been changed since you opened it. Load it again.")
    wanted = None if text == segment.text else text
    if wanted == segment.corrected_text:
        return
    if latest.source == HEARD:
        revised = Transcript(
            recording_id=recording.id,
            revision=latest.revision + 1,
            source=CORRECTED,
            engine=latest.engine,
            engine_version=latest.engine_version,
        )
        db.add(revised)
        await db.flush()
        db.add_all(
            TranscriptSegment(
                transcript_id=revised.id,
                start_ms=old.start_ms,
                end_ms=old.end_ms,
                text=old.text,
                corrected_text=wanted if old.id == segment.id else old.corrected_text,
                confidence=old.confidence,
            )
            for old in await segments_of(db, latest)
        )
    else:
        segment.corrected_text = wanted
    await _feedback_again(db, recording.session_id)


async def forget_words(db: AsyncSession, recording: Recording) -> None:
    """Before a recording is deleted: drop the feedback that may quote it, and make it again from
    what is left. Feedback from before there were any words cannot quote them, so it stays."""
    since = await db.scalar(select(func.min(Transcript.created_at)).where(Transcript.recording_id == recording.id))
    if since is None or recording.session_id is None:
        return
    # Held first, so that feedback being stored right now is seen, and deleted, below.
    await db.execute(select(PracticeSession.id).where(PracticeSession.id == recording.session_id).with_for_update())
    await db.execute(
        delete(Evaluation).where(Evaluation.session_id == recording.session_id, Evaluation.created_at >= since)
    )
    await _feedback_again(db, recording.session_id)
