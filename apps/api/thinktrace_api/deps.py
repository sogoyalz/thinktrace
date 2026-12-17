"""FastAPI dependencies shared by routers."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request

from thinktrace_api.config import Settings
from thinktrace_api.errors import AppError
from thinktrace_api.mailer import Mailer
from thinktrace_api.storage import Storage


def get_app_settings(request: Request) -> Settings:
    settings = request.app.state.settings
    if not isinstance(settings, Settings):  # set by create_app
        raise TypeError("app.state.settings is not configured")
    return settings


AppSettings = Annotated[Settings, Depends(get_app_settings)]


def get_storage(request: Request) -> Storage:
    storage: Storage | None = getattr(request.app.state, "storage", None)
    if storage is None:
        raise AppError(503, "storage_unavailable", "File storage is not configured.")
    return storage


AppStorage = Annotated[Storage, Depends(get_storage)]


def get_mailer(request: Request) -> Mailer:
    mailer: Mailer | None = getattr(request.app.state, "mailer", None)
    if mailer is None:  # set by create_app
        raise TypeError("app.state.mailer is not configured")
    return mailer


AppMailer = Annotated[Mailer, Depends(get_mailer)]
