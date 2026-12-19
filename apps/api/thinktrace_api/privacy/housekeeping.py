"""Deleting what is past the time it is kept for. The worker calls it every few minutes."""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy import delete, func, literal, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.models import AuthSession, DataExport, EmailToken, Recording, UserSettings
from thinktrace_api.recordings.remove import remove_recording

# At most this many recordings at a time; the rest go a few minutes later.
RECORDINGS_AT_A_TIME = 50
# Ended sign-ins and used e-mail links say where and when someone signed in: no need to keep them.
KEEP_ENDED = timedelta(days=30)


async def delete_old_recordings(db: AsyncSession) -> int:
    """Delete recordings older than their learner wants to keep them."""
    days = UserSettings.recording_retention_days
    rows = await db.scalars(
        select(Recording)
        .join(UserSettings, UserSettings.user_id == Recording.user_id)
        .where(days > 0, Recording.created_at < func.now() - days * literal(timedelta(days=1)))
        .order_by(Recording.created_at)
        .limit(RECORDINGS_AT_A_TIME)
        # Two workers may do this at once; each takes recordings the other does not hold.
        .with_for_update(of=Recording, skip_locked=True)
    )
    old = rows.all()
    for recording in old:
        await remove_recording(db, recording)
        await db.flush()
    await db.commit()
    return len(old)


async def keep_house(db: AsyncSession) -> None:
    await delete_old_recordings(db)
    # The file goes in a job of its own, queued when the export was made.
    await db.execute(
        update(DataExport)
        .where(DataExport.status == "ready", DataExport.expires_at < func.now())
        .values(status="expired", storage_key=None)
    )
    ended = func.now() - KEEP_ENDED
    await db.execute(delete(AuthSession).where(or_(AuthSession.expires_at < ended, AuthSession.revoked_at < ended)))
    await db.execute(delete(EmailToken).where(EmailToken.expires_at < ended))
    await db.commit()
