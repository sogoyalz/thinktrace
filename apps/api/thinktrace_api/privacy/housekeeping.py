"""Deleting what is past the time it is kept for. The worker calls it every few minutes."""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy import delete, func, literal, not_, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.config import Settings
from thinktrace_api.models import AuditEntry, AuthSession, DataExport, EmailToken, Recording, UserSettings
from thinktrace_api.recordings.remove import remove_recording

# At most this many recordings at a time; the rest go a few minutes later.
RECORDINGS_AT_A_TIME = 50
LOG_ENTRIES_AT_A_TIME = 5_000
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


async def delete_old_log_entries(db: AsyncSession, settings: Settings) -> int:
    """Forget security log entries past their time. Failed sign-ins for addresses that have no
    account belong to nobody, so nothing else would ever delete them."""
    signin = AuditEntry.action.like("auth.%")
    deleted = 0
    for which, days in ((signin, settings.signin_log_days), (not_(signin), settings.admin_log_days)):
        too_old = AuditEntry.created_at < func.now() - timedelta(days=days)
        oldest = (
            select(AuditEntry.id).where(which, too_old).order_by(AuditEntry.created_at).limit(LOG_ENTRIES_AT_A_TIME)
        )
        gone = await db.scalars(delete(AuditEntry).where(AuditEntry.id.in_(oldest)).returning(AuditEntry.id))
        deleted += len(gone.all())
    await db.commit()
    return deleted


async def keep_house(db: AsyncSession, settings: Settings) -> None:
    await delete_old_recordings(db)
    await delete_old_log_entries(db, settings)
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
