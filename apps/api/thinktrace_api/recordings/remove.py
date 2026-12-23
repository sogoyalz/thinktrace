"""Deleting a recording: when its learner asks, or when it is older than they want to keep."""

from __future__ import annotations

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.jobs.queue import delete_files_for_good
from thinktrace_api.models import Attempt, PracticeSession, Recording
from thinktrace_api.recordings import recording_prefix
from thinktrace_api.speech.service import forget_words


async def remove_recording(db: AsyncSession, recording: Recording) -> None:
    """Delete the recording, its text, the feedback that may quote it and (in a job) its files.
    The caller holds the recording's lock and commits."""
    session_id, attempt_id = recording.session_id, recording.attempt_id
    await forget_words(db, recording)
    await db.execute(delete(Recording).where(Recording.id == recording.id))
    delete_files_for_good(db, recording_prefix(recording.user_id, recording.id))
    if attempt_id is not None:
        attempt = await db.get(Attempt, attempt_id)
        if attempt is not None and attempt.answer_mode == "both":
            attempt.answer_mode = "typed"
    if session_id is not None:
        session = await db.get(PracticeSession, session_id)
        left = await db.scalar(select(func.count()).select_from(Recording).where(Recording.session_id == session_id))
        if session is not None and session.status == "recorded" and not left:
            session.status = "review_ready"
