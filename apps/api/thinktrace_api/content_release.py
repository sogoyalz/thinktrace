"""The active content release, and HTTP caching keyed by it.

Content only changes when the owner activates a new release, so every content response carries
an ETag made of the release id and the build of the API: a new build may shape the same content
differently. Anonymous responses may be cached publicly for five minutes; a client that sends the
ETag back in If-None-Match gets 304 Not Modified without the content being read again. Responses
for a signed-in user include their progress, so they are private and carry no ETag.
"""

from __future__ import annotations

import os
import uuid
from typing import Annotated

from fastapi import Depends, Request, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api import __version__
from thinktrace_api.db import DbSession
from thinktrace_api.errors import AppError
from thinktrace_api.models import ContentRelease
from thinktrace_api.viewer import CurrentViewer, Viewer

CONTENT_MAX_AGE_SECONDS = 300
RELEASE_HEADER = "X-Content-Release"


class NotModified(Exception):
    """Answered with 304 and these headers (see main.create_app)."""

    def __init__(self, headers: dict[str, str]) -> None:
        super().__init__("not modified")
        self.headers = headers


async def active_release_id(db: AsyncSession) -> uuid.UUID:
    release_id = await db.scalar(select(ContentRelease.id).where(ContentRelease.status == "active"))
    if release_id is None:
        raise AppError(
            503,
            "no_active_release",
            "No content has been published yet. Import and activate a content release first.",
        )
    return release_id


def content_etag(release_id: uuid.UUID) -> str:
    # Two deployments can have the same version, so the commit counts when it is known.
    build = "-".join(part for part in (__version__, os.environ.get("SOURCE_COMMIT", "")[:12]) if part)
    return f'"{release_id.hex}-{build}"'


def etag_matches(if_none_match: str | None, etag: str) -> bool:
    if not if_none_match:
        return False
    for candidate in if_none_match.split(","):
        candidate = candidate.strip()
        if candidate == "*" or candidate.removeprefix("W/") == etag:
            return True
    return False


def cache_headers(release_id: uuid.UUID, viewer: Viewer) -> dict[str, str]:
    headers = {RELEASE_HEADER: str(release_id), "Vary": "Cookie"}
    if viewer.signed_in:
        headers["Cache-Control"] = "private, no-cache"
    else:
        headers["Cache-Control"] = f"public, max-age={CONTENT_MAX_AGE_SECONDS}"
        headers["ETag"] = content_etag(release_id)
    return headers


async def get_content_release(request: Request, response: Response, db: DbSession, viewer: CurrentViewer) -> uuid.UUID:
    """The active release id for a content route. Sets the cache headers, and answers 304 at
    once when the client already has this release's copy."""
    release_id = await active_release_id(db)
    headers = cache_headers(release_id, viewer)
    if "ETag" in headers and etag_matches(request.headers.get("if-none-match"), headers["ETag"]):
        raise NotModified(headers)
    response.headers.update(headers)
    return release_id


ActiveRelease = Annotated[uuid.UUID, Depends(get_content_release)]


async def not_modified_handler(_request: Request, exc: Exception) -> Response:
    if not isinstance(exc, NotModified):  # registered only for this type
        raise TypeError(type(exc).__name__)
    return Response(status_code=304, headers=exc.headers)
