"""The job that turns a recording's chunks into one playable file.

It joins the chunks in order, checks each against its stored sha256, checks that the result is
sound, stores it, and only then marks the recording "final" and removes the chunks. Running it
again after a failure, or twice, is safe.
"""

from __future__ import annotations

import asyncio
import hashlib
import tempfile
import uuid
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.jobs.queue import JobContext, JobError, Payload, delete_files
from thinktrace_api.models import Recording, RecordingChunk
from thinktrace_api.recordings import SUFFIXES, audio_key, chunk_key, chunks_prefix, recording_prefix
from thinktrace_api.recordings.media import NotPlayable, ToolMissing, make_playable
from thinktrace_api.speech.service import transcribe_if_allowed
from thinktrace_api.storage import Storage

PROCESSING = "processing"
NOT_PLAYABLE = "not_playable"


@dataclass(frozen=True)
class Stored:
    key: str
    bytes: int
    sha256: str
    duration_ms: int


def _sha256_file(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def _build(storage: Storage, recording: Recording, chunks: list[tuple[int, str]]) -> Stored:
    """Join, check and store the recording. Blocking: runs in a thread."""
    suffix = SUFFIXES[recording.mime]
    with tempfile.TemporaryDirectory(prefix="thinktrace-recording-") as folder:
        joined = Path(folder) / f"joined{suffix}"
        with joined.open("wb") as out:
            for idx, sha256 in chunks:
                data = storage.read_bytes(chunk_key(recording.user_id, recording.id, idx, sha256))
                if hashlib.sha256(data).hexdigest() != sha256:
                    raise JobError("chunk_damaged", "A stored part of the recording is damaged.")
                out.write(data)
        playable = Path(folder) / f"audio{suffix}"
        duration_ms = make_playable(joined, playable, recording.mime)
        digest = _sha256_file(playable)
        key = audio_key(recording.user_id, recording.id, recording.mime)
        storage.put_file(key, playable, content_type=recording.mime, sha256=digest)
        return Stored(key, playable.stat().st_size, digest, duration_ms)


async def finalize_recording(context: JobContext, payload: Payload) -> Payload | None:
    recording_id = uuid.UUID(payload["recording_id"])
    storage = context.need_storage()
    async with context.database.sessions() as db:
        recording = await db.get(Recording, recording_id)
        if recording is None or recording.status != PROCESSING:
            return None  # deleted meanwhile, or already done
        rows = await db.execute(
            select(RecordingChunk.idx, RecordingChunk.sha256)
            .where(RecordingChunk.recording_id == recording_id)
            .order_by(RecordingChunk.idx)
        )
        chunks = [(row.idx, row.sha256) for row in rows]
    try:
        stored = await asyncio.to_thread(_build, storage, recording, chunks)
    except NotPlayable:
        raise JobError(NOT_PLAYABLE, "The recording holds no sound that can be played.", retry=False) from None
    except ToolMissing as error:
        raise JobError("tool_missing", f"{error} is not installed on the server.") from None

    async with context.database.sessions() as db:
        current = await db.get(Recording, recording_id, with_for_update=True)
        if current is None:
            # Deleted while this ran: the file just stored must go as well.
            delete_files(db, recording_prefix(recording.user_id, recording_id))
        elif current.status == PROCESSING:
            current.status = "final"
            current.storage_key = stored.key
            current.bytes = stored.bytes
            current.sha256 = stored.sha256
            current.duration_ms = stored.duration_ms
            await _drop_chunks(db, current)
            await transcribe_if_allowed(db, context.settings, current)
        await db.commit()
    return {"duration_ms": stored.duration_ms, "bytes": stored.bytes}


async def _drop_chunks(db: AsyncSession, recording: Recording) -> None:
    await db.execute(delete(RecordingChunk).where(RecordingChunk.recording_id == recording.id))
    delete_files(db, chunks_prefix(recording.user_id, recording.id))


async def finalize_failed(context: JobContext, payload: Payload, code: str) -> None:
    """The last try failed. A recording that is not sound is dropped; for any other reason the
    chunks stay, so that finishing it can be asked for again."""
    async with context.database.sessions() as db:
        recording = await db.get(Recording, uuid.UUID(payload["recording_id"]), with_for_update=True)
        if recording is None or recording.status != PROCESSING:
            return
        recording.status = "failed"
        recording.failure = NOT_PLAYABLE if code == NOT_PLAYABLE else "processing_failed"
        if code == NOT_PLAYABLE:
            recording.bytes = 0
            await _drop_chunks(db, recording)
        await db.commit()


async def reopen_recording(db: AsyncSession, payload: Payload) -> None:
    """Let a recording that failed be prepared again. Its pieces are still stored."""
    recording = await db.get(Recording, uuid.UUID(str(payload["recording_id"])), with_for_update=True)
    if recording is not None and recording.status == "failed" and recording.failure != NOT_PLAYABLE:
        recording.status = PROCESSING
        recording.failure = None
