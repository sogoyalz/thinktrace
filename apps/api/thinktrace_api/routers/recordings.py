"""Recordings of the learner's voice (docs/WEBSITE_BUILD_PLAN.md, section 6).

The browser records in chunks of about five seconds and keeps each on the device until it is
stored here:

1. POST /recordings starts one, for a practice session or for one saved answer. It needs the
   learner's recording consent.
2. PUT /recordings/{id}/chunks/{idx} stores a chunk, checked against its sha256. Sending the
   same chunk again changes nothing.
3. POST /recordings/{id}/finalize says how many chunks there are. A job then joins and checks
   them (recordings/finalize.py), and the recording becomes "final".

Every route is for the owner only; anyone else, admins included, gets 404. The sound itself is
served through GET /recordings/{id}/audio, which redirects to a link that soon stops working.
"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import logging
import tempfile
import uuid
from datetime import datetime
from pathlib import Path
from typing import Annotated, Any, Literal, cast

from fastapi import APIRouter, Header, Request, Response
from fastapi import Path as PathParam
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.db import DbSession
from thinktrace_api.deps import AppSettings, AppStorage
from thinktrace_api.errors import AppError, PayloadTooLarge
from thinktrace_api.jobs.queue import FINALIZE_RECORDING, enqueue
from thinktrace_api.middleware import PLAYABLE
from thinktrace_api.models import Attempt, Consent, PracticeSession, Recording, RecordingChunk, User
from thinktrace_api.recordings import (
    MAX_CHUNK_BYTES,
    MAX_CHUNKS,
    MAX_RECORDING_BYTES,
    MAX_SEGMENTS,
    Mime,
    chunk_key,
)
from thinktrace_api.recordings.remove import remove_recording
from thinktrace_api.routers.common import not_found
from thinktrace_api.storage import Storage, StorageError
from thinktrace_api.storage.base import MAX_LINK_SECONDS
from thinktrace_api.viewer import SignedIn, require_user_id

logger = logging.getLogger("thinktrace_api.recordings")

router = APIRouter(tags=["recordings"])

CHUNK_SHA_HEADER = "X-Chunk-SHA256"
MIN_LINK_SECONDS = 300
NOT_FOUND: dict[int | str, dict[str, Any]] = {404: {"description": "No recording of yours with that id"}}


class RecordingOut(BaseModel):
    id: uuid.UUID
    session_id: uuid.UUID | None
    attempt_id: uuid.UUID | None
    # Recordings of one session are numbered from 1 in the order they were made.
    segment_no: int
    mime: str
    status: Literal["uploading", "processing", "final", "failed"]
    # When failed: "not_playable" (it held no sound) or "processing_failed" (finalize may be
    # asked for again).
    failure: str | None
    bytes: int
    # Measured from the finished file; null until then.
    duration_ms: int | None
    created_at: datetime


class RecordingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Made by the browser, so that a repeated request is the same recording.
    id: uuid.UUID
    session_id: uuid.UUID | None = None
    attempt_id: uuid.UUID | None = None
    segment_no: int = Field(default=1, ge=1, le=10_000)
    mime: Mime

    @model_validator(mode="after")
    def _one_owner(self) -> RecordingCreate:
        if (self.session_id is None) == (self.attempt_id is None):
            raise ValueError("Give either session_id or attempt_id.")
        return self


class FinalizeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # How many chunks the recording has: they must be numbered 0 to chunks - 1.
    chunks: int = Field(ge=1, le=MAX_CHUNKS)


class ChunkOut(BaseModel):
    idx: int
    # False when this chunk had already arrived.
    stored: bool


class StorageUsage(BaseModel):
    recordings: int
    used_bytes: int
    limit_bytes: int


def recording_out(recording: Recording) -> RecordingOut:
    return RecordingOut(
        id=recording.id,
        session_id=recording.session_id,
        attempt_id=recording.attempt_id,
        segment_no=recording.segment_no,
        mime=recording.mime,
        status=cast(Any, recording.status),
        failure=recording.failure,
        bytes=recording.bytes,
        duration_ms=recording.duration_ms,
        created_at=recording.created_at,
    )


async def _owned(db: AsyncSession, recording_id: uuid.UUID, user_id: uuid.UUID, *, lock: bool = False) -> Recording:
    query = select(Recording).where(Recording.id == recording_id, Recording.user_id == user_id)
    recording = await db.scalar(query.with_for_update() if lock else query)
    if recording is None:
        raise not_found("recording", "recording_not_found")
    return recording


async def _one_at_a_time(db: AsyncSession, user_id: uuid.UUID) -> None:
    """Hold the learner's row, so two uploads cannot both take the last of the space."""
    await db.execute(select(User.id).where(User.id == user_id).with_for_update(key_share=True))


async def _used(db: AsyncSession, user_id: uuid.UUID) -> tuple[int, int]:
    count, used = (
        await db.execute(
            select(func.count(), func.coalesce(func.sum(Recording.bytes), 0)).where(Recording.user_id == user_id)
        )
    ).one()
    return int(count), int(used)


async def _check_space(db: AsyncSession, settings: AppSettings, user_id: uuid.UUID, more: int) -> None:
    limit = settings.recording_quota_mb * 1024 * 1024
    _, used = await _used(db, user_id)
    if used + more > limit:
        raise AppError(
            413,
            "recording_quota_reached",
            "Your space for recordings is full. Delete some you no longer need, then try again.",
            details={"used_bytes": used, "limit_bytes": limit},
        )


async def _check_consent(db: AsyncSession, user_id: uuid.UUID) -> None:
    agreed = await db.scalar(
        select(Consent.id).where(Consent.user_id == user_id, Consent.kind == "recording", Consent.revoked_at.is_(None))
    )
    if agreed is None:
        raise AppError(403, "recording_consent_required", "Agree to keep recordings before you record.")


async def _claim_session(db: AsyncSession, session_id: uuid.UUID, user_id: uuid.UUID) -> None:
    session = await db.scalar(
        select(PracticeSession)
        .where(PracticeSession.id == session_id, PracticeSession.user_id == user_id)
        .with_for_update()
    )
    if session is None:
        raise not_found("session", "session_not_found")
    made = await db.scalar(select(func.count()).select_from(Recording).where(Recording.session_id == session_id))
    if int(made or 0) >= MAX_SEGMENTS:
        raise AppError(409, "too_many_recordings", f"A session can hold at most {MAX_SEGMENTS} recordings.")
    # A recording that arrives after the session ended (it was waiting for a connection).
    if session.status == "review_ready":
        session.status = "recorded"


async def _claim_attempt(db: AsyncSession, attempt_id: uuid.UUID, user_id: uuid.UUID) -> None:
    attempt = await db.scalar(
        select(Attempt).where(Attempt.id == attempt_id, Attempt.user_id == user_id).with_for_update()
    )
    if attempt is None:
        raise not_found("attempt", "attempt_not_found")
    if await db.scalar(select(Recording.id).where(Recording.attempt_id == attempt_id)) is not None:
        raise AppError(409, "attempt_has_recording", "This answer already has a recording.")
    if attempt.answer_mode == "typed":
        attempt.answer_mode = "both"


@router.post(
    "/recordings",
    status_code=201,
    response_model=RecordingOut,
    responses={
        200: {"model": RecordingOut, "description": "This recording was already started"},
        403: {"description": "No recording consent (code recording_consent_required)"},
        404: {"description": "No session or answer of yours with that id"},
        409: {"description": "The id is taken, or the answer already has a recording"},
        413: {"description": "No space left (code recording_quota_reached)"},
    },
)
async def start_recording(
    body: RecordingCreate, db: DbSession, settings: AppSettings, viewer: SignedIn, response: Response
) -> RecordingOut:
    user_id = require_user_id(viewer)
    await _one_at_a_time(db, user_id)
    known = await db.get(Recording, body.id)
    if known is not None:
        if (known.user_id, known.session_id, known.attempt_id) != (user_id, body.session_id, body.attempt_id):
            raise AppError(409, "recording_id_in_use", "This recording could not be started. Try again.")
        response.status_code = 200
        return recording_out(known)
    await _check_consent(db, user_id)
    if body.session_id is not None:
        await _claim_session(db, body.session_id, user_id)
    if body.attempt_id is not None:
        await _claim_attempt(db, body.attempt_id, user_id)
    await _check_space(db, settings, user_id, 1)
    recording = Recording(
        id=body.id,
        user_id=user_id,
        session_id=body.session_id,
        attempt_id=body.attempt_id,
        segment_no=body.segment_no,
        mime=body.mime,
    )
    db.add(recording)
    await db.flush()
    await db.refresh(recording)
    await db.commit()
    return recording_out(recording)


async def _place_for(
    db: AsyncSession,
    settings: AppSettings,
    user_id: uuid.UUID,
    recording_id: uuid.UUID,
    idx: int,
    size: int,
    sha256: str,
) -> Recording | None:
    """The recording, locked, if this chunk may be added to it. None when it is already there."""
    await _one_at_a_time(db, user_id)
    recording = await _owned(db, recording_id, user_id, lock=True)
    known = await db.scalar(
        select(RecordingChunk.sha256).where(RecordingChunk.recording_id == recording_id, RecordingChunk.idx == idx)
    )
    if known is not None:
        if known != sha256:
            raise AppError(409, "chunk_conflict", "A different part of the recording already has this number.")
        return None
    if recording.status != "uploading":
        raise AppError(409, "recording_closed", "This recording is already finished.")
    if recording.bytes + size > MAX_RECORDING_BYTES:
        raise AppError(413, "recording_too_large", "This recording is too large.")
    await _check_space(db, settings, user_id, size)
    return recording


def _store_chunk(storage: Storage, key: str, data: bytes, sha256: str) -> None:
    with tempfile.NamedTemporaryFile(prefix="thinktrace-chunk-") as file:
        file.write(data)
        file.flush()
        storage.put_file(key, Path(file.name), content_type="application/octet-stream", sha256=sha256)


@router.put(
    "/recordings/{recording_id}/chunks/{idx}",
    response_model=ChunkOut,
    responses={
        **NOT_FOUND,
        409: {"description": "Another chunk has this number, or the recording is already finished"},
        413: {"description": "The chunk is over 2 MB, or there is no space left"},
        422: {"description": "The chunk is empty or does not match its sha256"},
    },
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {"application/octet-stream": {"schema": {"type": "string", "format": "binary"}}},
        }
    },
)
async def put_chunk(
    recording_id: uuid.UUID,
    idx: Annotated[int, PathParam(ge=0, lt=MAX_CHUNKS)],
    request: Request,
    db: DbSession,
    settings: AppSettings,
    storage: AppStorage,
    viewer: SignedIn,
    sha256: Annotated[str, Header(alias=CHUNK_SHA_HEADER, pattern=r"^[0-9a-f]{64}$")],
) -> ChunkOut:
    """Store one chunk. Chunks may arrive in any order and more than once."""
    data = await request.body()
    if len(data) > MAX_CHUNK_BYTES:
        raise PayloadTooLarge(MAX_CHUNK_BYTES)
    if not data:
        raise AppError(422, "empty_chunk", "This part of the recording is empty.")
    if hashlib.sha256(data).hexdigest() != sha256:
        # Damaged on the way: the same chunk, sent again, should arrive whole.
        raise AppError(422, "chunk_hash_mismatch", "This part of the recording was damaged on the way.", retryable=True)
    user_id = require_user_id(viewer)
    # Checked before the piece is stored, and again after. In between nothing is locked and no
    # connection to the database is held, however slow the storage is.
    if await _place_for(db, settings, user_id, recording_id, idx, len(data), sha256) is None:
        return ChunkOut(idx=idx, stored=False)
    await db.commit()
    key = chunk_key(user_id, recording_id, idx, sha256)
    try:
        await asyncio.to_thread(_store_chunk, storage, key, data, sha256)
    except (StorageError, OSError):
        logger.warning("a recording chunk could not be stored", extra={"recording_id": str(recording_id)})
        raise AppError(503, "storage_unavailable", "Recordings cannot be saved right now.") from None
    try:
        recording = await _place_for(db, settings, user_id, recording_id, idx, len(data), sha256)
    except AppError:
        # Deleted, finished or full meanwhile: nothing will ever point at this piece.
        await db.rollback()
        with contextlib.suppress(StorageError, OSError):
            await asyncio.to_thread(storage.delete, key)
        raise
    if recording is None:
        return ChunkOut(idx=idx, stored=False)
    db.add(RecordingChunk(recording_id=recording_id, idx=idx, bytes=len(data), sha256=sha256))
    recording.bytes += len(data)
    await db.commit()
    return ChunkOut(idx=idx, stored=True)


@router.post(
    "/recordings/{recording_id}/finalize",
    status_code=202,
    response_model=RecordingOut,
    responses={**NOT_FOUND, 409: {"description": "Some chunks have not arrived (code chunks_missing)"}},
)
async def finalize(recording_id: uuid.UUID, body: FinalizeRequest, db: DbSession, viewer: SignedIn) -> RecordingOut:
    """Every chunk has been sent: join and check them in the background. Asking again is safe."""
    user_id = require_user_id(viewer)
    recording = await _owned(db, recording_id, user_id, lock=True)
    if recording.status in ("processing", "final") or recording.failure == "not_playable":
        return recording_out(recording)
    present = set(
        (await db.scalars(select(RecordingChunk.idx).where(RecordingChunk.recording_id == recording_id))).all()
    )
    missing = sorted(set(range(body.chunks)) - present)
    if missing or len(present) != body.chunks:
        raise AppError(
            409,
            "chunks_missing",
            "Some of this recording has not arrived yet.",
            details={"missing": missing[:50], "received": len(present)},
        )
    recording.status = "processing"
    recording.failure = None
    enqueue(db, FINALIZE_RECORDING, {"recording_id": str(recording_id)}, user_id=user_id)
    await db.commit()
    return recording_out(recording)


@router.get("/recordings/usage", response_model=StorageUsage)
async def recording_usage(db: DbSession, settings: AppSettings, viewer: SignedIn) -> StorageUsage:
    """How much of your space for recordings is used."""
    count, used = await _used(db, require_user_id(viewer))
    return StorageUsage(recordings=count, used_bytes=used, limit_bytes=settings.recording_quota_mb * 1024 * 1024)


@router.get("/recordings/{recording_id}", response_model=RecordingOut, responses=NOT_FOUND)
async def get_recording(recording_id: uuid.UUID, db: DbSession, viewer: SignedIn) -> RecordingOut:
    return recording_out(await _owned(db, recording_id, require_user_id(viewer)))


@router.get(
    "/recordings/{recording_id}/audio",
    status_code=302,
    response_class=RedirectResponse,
    responses={
        302: {"description": "Redirects to a link to the sound that soon stops working."},
        409: {"description": "The recording is not ready to play (code recording_not_ready)"},
        **NOT_FOUND,
    },
)
async def get_recording_audio(
    recording_id: uuid.UUID, db: DbSession, storage: AppStorage, viewer: SignedIn
) -> RedirectResponse:
    recording = await _owned(db, recording_id, require_user_id(viewer))
    if recording.status != "final" or recording.storage_key is None:
        raise AppError(409, "recording_not_ready", "This recording is not ready to play.")
    # Long enough to listen to all of it, with pauses: the player fetches it in pieces.
    seconds = min(MAX_LINK_SECONDS, MIN_LINK_SECONDS + 2 * (recording.duration_ms or 0) // 1000)
    try:
        url = storage.signed_url(recording.storage_key, expires_in=seconds)
    except StorageError:
        raise AppError(503, "storage_unavailable", "Recordings cannot be played right now.") from None
    return RedirectResponse(url, status_code=302, headers={"Cache-Control": "private, no-store", **PLAYABLE})


@router.delete("/recordings/{recording_id}", status_code=204, responses=NOT_FOUND)
async def delete_recording(recording_id: uuid.UUID, db: DbSession, viewer: SignedIn) -> Response:
    """Delete the recording, its files and its text. This cannot be undone. Feedback that may
    quote it goes too, and is made again from the rest of the session."""
    user_id = require_user_id(viewer)
    recording = await _owned(db, recording_id, user_id, lock=True)
    await remove_recording(db, recording)
    await db.commit()
    return Response(status_code=204)


@router.get(
    "/sessions/{session_id}/recordings",
    response_model=list[RecordingOut],
    responses={404: {"description": "No session of yours with that id"}},
)
async def list_session_recordings(session_id: uuid.UUID, db: DbSession, viewer: SignedIn) -> list[RecordingOut]:
    """The session's recordings, in the order they were made."""
    user_id = require_user_id(viewer)
    owner = await db.scalar(select(PracticeSession.user_id).where(PracticeSession.id == session_id))
    if owner != user_id:
        raise not_found("session", "session_not_found")
    rows = await db.scalars(
        select(Recording)
        .where(Recording.session_id == session_id)
        .order_by(Recording.segment_no, Recording.created_at, Recording.id)
    )
    return [recording_out(row) for row in rows]
