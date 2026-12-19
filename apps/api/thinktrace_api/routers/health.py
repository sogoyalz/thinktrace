"""GET /health: is the API up, which version, and which public switches are on. No secrets."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel

from thinktrace_api import __version__
from thinktrace_api.db import Database
from thinktrace_api.deps import AppSettings
from thinktrace_api.flags import Flags, load_flags_or_defaults

router = APIRouter(tags=["health"])


class PublicFlags(BaseModel):
    audio_public: bool
    signup_mode: Literal["open", "invite", "closed"]
    transcription_enabled: bool
    maintenance: bool


class Health(BaseModel):
    # "degraded" (with HTTP 503) when the database is configured but not answering, so uptime
    # checks notice; the body still says what works.
    status: Literal["ok", "degraded"]
    version: str
    # "unknown" when no DATABASE_URL is configured (allowed in development only).
    database: Literal["ok", "unreachable", "unknown"]
    flags: PublicFlags


@router.get("/health", response_model=Health, responses={503: {"model": Health}})
async def health(request: Request, response: Response, settings: AppSettings) -> Health:
    database = getattr(request.app.state, "database", None)
    db_state: Literal["ok", "unreachable", "unknown"] = "unknown"
    flags = Flags.from_settings(settings)
    if isinstance(database, Database):
        db_state = "ok" if await database.ping() else "unreachable"
        if db_state == "ok":
            # Switches the owner changed on the admin dashboard win over the environment.
            flags = await load_flags_or_defaults(database, settings)
    if db_state == "unreachable":
        response.status_code = 503
    return Health(
        status="degraded" if db_state == "unreachable" else "ok",
        version=__version__,
        database=db_state,
        flags=PublicFlags.model_validate(flags.public()),
    )
