"""FastAPI dependencies shared by routers."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request

from thinktrace_api.config import Settings


def get_app_settings(request: Request) -> Settings:
    settings = request.app.state.settings
    if not isinstance(settings, Settings):  # set by create_app
        raise TypeError("app.state.settings is not configured")
    return settings


AppSettings = Annotated[Settings, Depends(get_app_settings)]
