"""Audio clips: a short-lived link for each clip, given only to people allowed to play audio.

GET /audio/{asset_id} answers 302 with a link that works for five minutes, or 403 with code
"audio_unavailable" (decision D1: audio is off for the public until the owner confirms the
rights). Allowed: admins, everyone while AUDIO_PUBLIC is on, and the testers listed in
AUDIO_TESTERS (see flags.py). Links are secrets while they last, so they are never logged
(the access log records the path only).

With local storage (development) the link points at GET /storage/{key} on this API, which
checks the link's signature and serves the file with range requests. With a bucket the link
goes straight to the bucket and this route answers 404.
"""

from __future__ import annotations

import logging
import time
from typing import Annotated

from fastapi import APIRouter, Query
from fastapi.responses import FileResponse, RedirectResponse
from sqlalchemy import select

from thinktrace_api.content_release import active_release_id
from thinktrace_api.db import DbSession
from thinktrace_api.deps import AppSettings, AppStorage
from thinktrace_api.errors import AppError
from thinktrace_api.flags import load_flags
from thinktrace_api.models import AudioClip
from thinktrace_api.routers.common import Slug, not_found
from thinktrace_api.storage import LocalStorage, StorageError
from thinktrace_api.viewer import CurrentViewer

logger = logging.getLogger("thinktrace_api.audio")

router = APIRouter(tags=["audio"])

AUDIO_LINK_SECONDS = 300
MEDIA_TYPES = {".mp3": "audio/mpeg", ".webm": "audio/webm", ".ogg": "audio/ogg", ".m4a": "audio/mp4"}


@router.get(
    "/audio/{asset_id}",
    status_code=302,
    response_class=RedirectResponse,
    responses={
        302: {"description": "Redirects to a link to the clip that works for five minutes."},
        403: {"description": "Audio is not available to this user (code audio_unavailable)."},
        404: {"description": "No clip with that id."},
    },
)
async def get_audio(
    asset_id: Slug, db: DbSession, settings: AppSettings, storage: AppStorage, viewer: CurrentViewer
) -> RedirectResponse:
    flags = await load_flags(db, settings)
    if not flags.can_play_audio(viewer):
        raise AppError(403, "audio_unavailable", "Audio is not available yet. The captions have the same words.")
    release_id = await active_release_id(db)
    key = await db.scalar(
        select(AudioClip.storage_key).where(AudioClip.release_id == release_id, AudioClip.asset_id == asset_id)
    )
    if key is None:
        raise not_found("audio clip", "audio_not_found")
    try:
        url = storage.signed_url(key, expires_in=AUDIO_LINK_SECONDS)
    except StorageError:
        logger.warning("could not sign an audio link", extra={"asset_id": asset_id})
        raise AppError(503, "storage_unavailable", "Audio storage is not available right now.") from None
    return RedirectResponse(url, status_code=302, headers={"Cache-Control": "private, no-store"})


@router.get("/storage/{key:path}", include_in_schema=False)
def get_stored_file(
    key: str,
    storage: AppStorage,
    expires: Annotated[int, Query()],
    sig: Annotated[str, Query(max_length=128)],
) -> FileResponse:
    """The file behind a local storage link (development only)."""
    if not isinstance(storage, LocalStorage):
        raise AppError(404)
    if not storage.link_is_valid(key, expires, sig):
        raise AppError(403, "invalid_link", "This link is not valid or has expired.")
    path = storage.path_for(key)
    if not path.is_file():
        raise AppError(404, "file_not_found", "The file for this link is missing.")
    # A browser must not keep a copy of a recording that its owner may delete.
    private = key.startswith("recordings/")
    remaining = max(0, expires - int(time.time()))
    return FileResponse(
        path,
        media_type=MEDIA_TYPES.get(path.suffix, "application/octet-stream"),
        headers={"Cache-Control": "private, no-store" if private else f"private, max-age={remaining}"},
    )
