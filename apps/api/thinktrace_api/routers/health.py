"""GET /health: is the API up, which version, and which public switches are on. No secrets."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from thinktrace_api import __version__
from thinktrace_api.deps import AppSettings

router = APIRouter(tags=["health"])


class PublicFlags(BaseModel):
    audio_public: bool
    signup_mode: Literal["open", "invite", "closed"]
    transcription_enabled: bool


class Health(BaseModel):
    status: Literal["ok"]
    version: str
    # "unknown" until the database layer exists (Step 2 of docs/WEBSITE_BUILD_PLAN.md).
    database: Literal["ok", "unreachable", "unknown"]
    flags: PublicFlags


@router.get("/health", response_model=Health)
async def health(settings: AppSettings) -> Health:
    return Health(
        status="ok",
        version=__version__,
        database="unknown",
        flags=PublicFlags.model_validate(settings.public_flags()),
    )
