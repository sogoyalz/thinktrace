"""Deleting an account: nothing that belongs to the learner stays, in the database or in storage.

What is left is one audit entry, "account.deleted", that does not say whose account it was, and
what administrators did to the account, with nothing that points at it.
"""

from __future__ import annotations

from sqlalchemy import delete, or_, update
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api import audit
from thinktrace_api.config import Settings
from thinktrace_api.jobs.queue import DELETE_FILES, delete_files_for_good
from thinktrace_api.models import AuditEntry, Job, User
from thinktrace_api.privacy.export import exports_prefix
from thinktrace_api.recordings import user_prefix
from thinktrace_api.security import email_hash


async def forget_user(db: AsyncSession, settings: Settings, user: User) -> None:
    """Delete the user and everything they own; the caller commits."""
    about_them = (AuditEntry.target_type == "user") & (AuditEntry.target_id == str(user.id))
    own = (AuditEntry.actor_id == user.id) | AuditEntry.actor_id.is_(None)
    # Their sign-ins and account changes hold a scrambled address, so they go altogether.
    await db.execute(
        delete(AuditEntry).where(
            or_(about_them & own, AuditEntry.details["email"].astext == email_hash(settings, user.email))
        )
    )
    # What an administrator did to the account stays, without saying to whom.
    await db.execute(update(AuditEntry).where(about_them).values(target_id=None))
    # Every row they own goes with them (ON DELETE CASCADE), their waiting jobs included. A job
    # that is running finds its subject gone, and deletes any file it had just made.
    await db.execute(delete(User).where(User.id == user.id))
    for prefix in (user_prefix(user.id), exports_prefix(user.id)):
        # This replaces what was already planned for a part of the folder, such as deleting an
        # export after its 24 hours.
        planned = Job.payload["prefix"].astext.startswith(prefix, autoescape=True)
        await db.execute(delete(Job).where(Job.kind == DELETE_FILES, Job.status != "running", planned))
        delete_files_for_good(db, prefix)
    audit.record(db, "account.deleted")
