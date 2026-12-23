"""The signed-in user's data and sign-ins: a copy of everything kept about them, where they are
signed in, and signing out of those places. Deleting the account is in routers/account.py."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal, cast

from fastapi import APIRouter, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, ConfigDict
from sqlalchemy import ColumnElement, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api import audit
from thinktrace_api.auth import rate_limit as limits
from thinktrace_api.auth.sessions import clear_session_cookie, now
from thinktrace_api.db import DbSession
from thinktrace_api.deps import AppSettings, AppStorage
from thinktrace_api.errors import AppError
from thinktrace_api.jobs.queue import BUILD_EXPORT, delete_files_for_good, enqueue
from thinktrace_api.models import AuthSession, DataExport
from thinktrace_api.privacy.export import export_prefix
from thinktrace_api.routers.common import not_found
from thinktrace_api.storage import StorageError
from thinktrace_api.viewer import SignedIn, require_user_id

router = APIRouter(prefix="/me", tags=["account"])

DOWNLOAD_LINK_SECONDS = 300
MAX_LISTED = 50
WAITING = ("queued", "running")

ExportStatus = Literal["queued", "running", "ready", "failed", "expired"]


class ExportIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    include_audio: bool = False


class ExportOut(BaseModel):
    id: uuid.UUID
    status: ExportStatus
    include_audio: bool
    bytes: int | None
    created_at: datetime
    # When the download stops working; null until it is ready.
    expires_at: datetime | None


def _export_out(export: DataExport) -> ExportOut:
    over = export.status == "ready" and export.expires_at is not None and export.expires_at <= now()
    return ExportOut(
        id=export.id,
        status="expired" if over else cast(ExportStatus, export.status),
        include_audio=export.include_audio,
        bytes=export.bytes,
        created_at=export.created_at,
        expires_at=export.expires_at,
    )


async def _owned_export(db: AsyncSession, export_id: uuid.UUID, user_id: uuid.UUID) -> DataExport:
    export = await db.scalar(select(DataExport).where(DataExport.id == export_id, DataExport.user_id == user_id))
    if export is None:
        raise not_found("export", "export_not_found")
    return export


@router.post(
    "/export",
    status_code=202,
    response_model=ExportOut,
    responses={429: {"description": "More than five in a day"}},
)
async def start_export(body: ExportIn, viewer: SignedIn, db: DbSession, settings: AppSettings) -> ExportOut:
    """Make a copy of everything kept about you, in the background. It replaces the one before.
    While one is being made, asking again answers with that one."""
    user_id = require_user_id(viewer)
    # One at a time per user, also when the button is pressed twice.
    one_at_a_time = select(func.pg_advisory_xact_lock(func.hashtextextended(f"export:{user_id}", 0)))
    waiting = select(DataExport).where(DataExport.user_id == user_id, DataExport.status.in_(WAITING)).limit(1)
    if (known := await db.scalar(waiting)) is not None:
        return _export_out(known)
    await limits.count_and_check(db, settings, (limits.EXPORT_PER_USER, str(user_id)))
    await db.execute(one_at_a_time)
    if (known := await db.scalar(waiting)) is not None:
        return _export_out(known)
    for old in await db.scalars(select(DataExport).where(DataExport.user_id == user_id, DataExport.status == "ready")):
        old.status = "expired"
        old.storage_key = None
        delete_files_for_good(db, export_prefix(user_id, old.id))
    export = DataExport(user_id=user_id, include_audio=body.include_audio)
    db.add(export)
    await db.flush()
    enqueue(db, BUILD_EXPORT, {"export_id": str(export.id)}, user_id=user_id, max_attempts=3)
    audit.record(
        db,
        "account.export_requested",
        actor_id=user_id,
        target_type="user",
        target_id=user_id,
        details={"include_audio": body.include_audio},
    )
    await db.commit()
    await db.refresh(export)
    return _export_out(export)


@router.get("/exports", response_model=list[ExportOut])
async def list_exports(viewer: SignedIn, db: DbSession) -> list[ExportOut]:
    """The copies you asked for, the newest first."""
    rows = await db.scalars(
        select(DataExport)
        .where(DataExport.user_id == require_user_id(viewer))
        .order_by(DataExport.created_at.desc(), DataExport.id.desc())
        .limit(MAX_LISTED)
    )
    return [_export_out(row) for row in rows]


@router.get(
    "/exports/{export_id}",
    response_model=ExportOut,
    responses={404: {"description": "No export of yours with that id"}},
)
async def get_export(export_id: uuid.UUID, viewer: SignedIn, db: DbSession) -> ExportOut:
    return _export_out(await _owned_export(db, export_id, require_user_id(viewer)))


@router.get(
    "/exports/{export_id}/download",
    status_code=302,
    response_class=RedirectResponse,
    responses={
        302: {"description": "Redirects to a link to the file that works for five minutes."},
        404: {"description": "No export of yours with that id"},
        409: {"description": "Not ready yet, or failed (code export_not_ready)"},
        410: {"description": "Older than 24 hours (code export_expired)"},
    },
)
async def download_export(
    export_id: uuid.UUID, viewer: SignedIn, db: DbSession, storage: AppStorage
) -> RedirectResponse:
    """The file, for 24 hours after it was made. Only its owner gets a link."""
    export = await _owned_export(db, export_id, require_user_id(viewer))
    status = _export_out(export).status
    if status == "expired":
        raise AppError(410, "export_expired", "This copy has been deleted. Ask for a new one.")
    if status != "ready" or export.storage_key is None or export.expires_at is None:
        raise AppError(409, "export_not_ready", "This copy is not ready.")
    left = int((export.expires_at - now()).total_seconds())
    try:
        url = storage.signed_url(export.storage_key, expires_in=max(1, min(DOWNLOAD_LINK_SECONDS, left)))
    except StorageError:
        raise AppError(503, "storage_unavailable", "The copy cannot be downloaded right now.") from None
    return RedirectResponse(url, status_code=302, headers={"Cache-Control": "private, no-store"})


# --- where you are signed in ----------------------------------------------------------------


class SignInOut(BaseModel):
    id: uuid.UUID
    # The one this request was made with.
    current: bool
    # What the browser says it is; the web app turns it into a few words.
    user_agent: str | None
    created_at: datetime
    last_seen_at: datetime


class SignOutIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    keep_this_one: bool = False


class SignedOut(BaseModel):
    signed_out: int


def _live(user_id: uuid.UUID) -> tuple[ColumnElement[bool], ...]:
    return AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None), AuthSession.expires_at > now()


@router.get("/sessions", response_model=list[SignInOut])
async def list_sign_ins(viewer: SignedIn, db: DbSession) -> list[SignInOut]:
    """Where you are signed in: this browser first, then the one used last."""
    rows = (
        await db.scalars(
            select(AuthSession)
            .where(*_live(require_user_id(viewer)))
            .order_by((AuthSession.id == viewer.session_id).desc(), AuthSession.last_seen_at.desc())
            .limit(MAX_LISTED)
        )
    ).all()
    return [
        SignInOut(
            id=row.id,
            current=row.id == viewer.session_id,
            user_agent=row.user_agent,
            created_at=row.created_at,
            last_seen_at=row.last_seen_at,
        )
        for row in rows
    ]


@router.delete(
    "/sessions/{session_id}", status_code=204, responses={404: {"description": "No sign-in of yours with that id"}}
)
async def end_sign_in(
    session_id: uuid.UUID, response: Response, viewer: SignedIn, db: DbSession, settings: AppSettings
) -> None:
    """Sign out in one place."""
    user_id = require_user_id(viewer)
    ended = await db.scalar(
        update(AuthSession)
        .where(AuthSession.id == session_id, *_live(user_id))
        .values(revoked_at=now())
        .returning(AuthSession.id)
    )
    if ended is None:
        raise not_found("sign-in", "sign_in_not_found")
    audit.record(db, "auth.session_ended", actor_id=user_id, target_type="user", target_id=user_id)
    await db.commit()
    if session_id == viewer.session_id:
        clear_session_cookie(response, settings)


@router.post("/sessions/sign-out", response_model=SignedOut)
async def sign_out_everywhere(
    body: SignOutIn, response: Response, viewer: SignedIn, db: DbSession, settings: AppSettings
) -> SignedOut:
    """Sign out everywhere, or everywhere but here."""
    user_id = require_user_id(viewer)
    others = [AuthSession.id != viewer.session_id] if body.keep_this_one and viewer.session_id else []
    ended = await db.scalars(
        update(AuthSession).where(*_live(user_id), *others).values(revoked_at=now()).returning(AuthSession.id)
    )
    count = len(ended.all())
    audit.record(
        db,
        "auth.signed_out_everywhere",
        actor_id=user_id,
        target_type="user",
        target_id=user_id,
        details={"count": count, "kept_this_one": body.keep_this_one},
    )
    await db.commit()
    if not body.keep_this_one:
        clear_session_cookie(response, settings)
    return SignedOut(signed_out=count)
