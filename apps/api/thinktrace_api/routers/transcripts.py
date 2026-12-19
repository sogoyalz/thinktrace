"""Text made from a learner's recordings (docs/WEBSITE_BUILD_PLAN.md, Step 19, decision D4).

Owner only: anyone else, admins included, gets 404. A session's recordings are turned into text
by themselves once the learner has agreed to it; POST is for recordings made before that, and
for trying again.
"""

from __future__ import annotations

import uuid
from typing import Annotated, Any, Literal, cast

from fastapi import APIRouter, Response
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.db import DbSession
from thinktrace_api.deps import AppSettings
from thinktrace_api.models import Recording, Transcript, TranscriptSegment
from thinktrace_api.routers.common import not_found
from thinktrace_api.speech.service import (
    TranscriptStatus,
    ask_for_transcript,
    correct,
    segments_of,
    transcript_state,
)
from thinktrace_api.speech.signals import signals_for
from thinktrace_api.viewer import SignedIn, require_user_id

router = APIRouter(tags=["transcripts"])

NOT_FOUND: dict[int | str, dict[str, Any]] = {404: {"description": "No recording of yours with that id"}}
Signal = Literal["names_without_reason", "complexity_wrong", "apologizes_for_pause"]


class SegmentOut(BaseModel):
    id: uuid.UUID
    # Within the recording.
    start_ms: int
    end_ms: int
    # What was heard.
    text: str
    # What the learner says they said. An empty text means that nothing was said here.
    corrected_text: str | None
    # How sure the model was of the words, 0 to 1. It says nothing about the speaker.
    confidence: float | None


class TranscriptOut(BaseModel):
    recording_id: uuid.UUID
    status: TranscriptStatus
    # When failed: "unavailable" (this server has no speech model) or "failed".
    failure: Literal["unavailable", "failed"] | None
    revision: int | None
    source: Literal["asr", "typed", "corrected"] | None
    segments: list[SegmentOut]
    # While a mock interview is going on: what the interviewer may react to in these words.
    signals: list[Signal]


class CorrectionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    corrected_text: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2_000)] | None = Field(
        description="What was really said. Empty: nothing was said. Null: go back to what was heard."
    )


async def _owned(db: AsyncSession, recording_id: uuid.UUID, user_id: uuid.UUID, *, lock: bool = False) -> Recording:
    query = select(Recording).where(Recording.id == recording_id, Recording.user_id == user_id)
    recording = await db.scalar(query.with_for_update() if lock else query)
    if recording is None:
        raise not_found("recording", "recording_not_found")
    return recording


async def _out(db: AsyncSession, recording: Recording) -> TranscriptOut:
    status, failure, transcript = await transcript_state(db, recording)
    segments = await segments_of(db, transcript) if transcript is not None else []
    return TranscriptOut(
        recording_id=recording.id,
        status=status,
        failure=cast(Any, failure),
        revision=transcript.revision if transcript else None,
        source=cast(Any, transcript.source) if transcript else None,
        segments=[
            SegmentOut(
                id=s.id,
                start_ms=s.start_ms,
                end_ms=s.end_ms,
                text=s.text,
                corrected_text=s.corrected_text,
                confidence=s.confidence,
            )
            for s in segments
        ],
        signals=cast(Any, await signals_for(db, recording, segments)),
    )


@router.post(
    "/recordings/{recording_id}/transcribe",
    status_code=202,
    response_model=TranscriptOut,
    responses={
        **NOT_FOUND,
        403: {"description": "The learner has not agreed to it (code transcription_consent_required)"},
        409: {"description": "Switched off (transcription_off), or the recording is not ready"},
        429: {"description": "Too many minutes in a day (code transcription_limit_reached)"},
    },
)
async def transcribe(recording_id: uuid.UUID, db: DbSession, settings: AppSettings, viewer: SignedIn) -> TranscriptOut:
    """Turn a recording into text in the background. Asking again is safe. Poll GET
    /recordings/{id}/transcript until its status is no longer "working"."""
    recording = await _owned(db, recording_id, require_user_id(viewer), lock=True)
    await ask_for_transcript(db, settings, recording)
    await db.commit()
    return await _out(db, recording)


@router.get("/recordings/{recording_id}/transcript", response_model=TranscriptOut, responses=NOT_FOUND)
async def get_transcript(recording_id: uuid.UUID, db: DbSession, viewer: SignedIn, response: Response) -> TranscriptOut:
    recording = await _owned(db, recording_id, require_user_id(viewer))
    response.headers["Cache-Control"] = "private, no-store"
    return await _out(db, recording)


@router.patch(
    "/transcript-segments/{segment_id}",
    response_model=TranscriptOut,
    responses={
        404: {"description": "No transcript of yours with that part"},
        409: {"description": "The part is from an older revision (code transcript_changed)"},
    },
)
async def correct_segment(segment_id: uuid.UUID, body: CorrectionIn, db: DbSession, viewer: SignedIn) -> TranscriptOut:
    """Correct what was heard. The session's feedback is then made again. The first correction
    makes a new revision, so the parts have new ids in the answer."""
    user_id = require_user_id(viewer)
    recording_id = await db.scalar(
        select(Transcript.recording_id)
        .join(TranscriptSegment, TranscriptSegment.transcript_id == Transcript.id)
        .join(Recording, Recording.id == Transcript.recording_id)
        .where(TranscriptSegment.id == segment_id, Recording.user_id == user_id)
    )
    if recording_id is None:
        raise not_found("transcript part", "segment_not_found")
    recording = await _owned(db, recording_id, user_id, lock=True)
    segment = await db.get(TranscriptSegment, segment_id)
    if segment is None:
        raise not_found("transcript part", "segment_not_found")
    await correct(db, recording, segment, body.corrected_text)
    await db.commit()
    return await _out(db, recording)
