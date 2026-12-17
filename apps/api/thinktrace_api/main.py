"""Application factory. `uvicorn --factory thinktrace_api.main:create_app` or `thinktrace-api serve`."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from starlette.middleware.cors import CORSMiddleware

from thinktrace_api import __version__
from thinktrace_api.config import Settings, get_settings
from thinktrace_api.db import Database
from thinktrace_api.errors import install_error_handlers
from thinktrace_api.logging_setup import configure_logging
from thinktrace_api.middleware import (
    BodySizeLimitMiddleware,
    HostCheckMiddleware,
    RequestContextMiddleware,
    SecurityHeadersMiddleware,
    UnhandledErrorMiddleware,
)
from thinktrace_api.request_context import REQUEST_ID_HEADER
from thinktrace_api.routers import health

API_PREFIX = "/api/v1"

CORS_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE"]
# X-CSRF-Token is used from Step 5 for every state-changing request.
CORS_HEADERS = ["Content-Type", "X-CSRF-Token", REQUEST_ID_HEADER]


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    yield
    database = getattr(app.state, "database", None)
    if isinstance(database, Database):
        await database.dispose()


def create_app(settings: Settings | None = None, *, database: Database | None = None) -> FastAPI:
    """Build the app. `database` overrides the one made from DATABASE_URL (used by tests)."""
    settings = settings or get_settings()
    configure_logging(settings.log_level, include_tracebacks=settings.tracebacks_in_logs)

    app = FastAPI(
        lifespan=lifespan,
        title="ThinkTrace API",
        version=__version__,
        docs_url="/api/docs" if settings.docs_enabled else None,
        redoc_url=None,
        openapi_url="/api/openapi.json" if settings.docs_enabled else None,
    )
    app.state.settings = settings
    if database is None and settings.database_url is not None:
        database = Database.from_url(settings.database_url.get_secret_value())
    # None means "not configured": /health says "unknown" and database routes answer 503.
    app.state.database = database

    install_error_handlers(app)

    app.include_router(health.router)
    v1 = APIRouter(prefix=API_PREFIX)
    # Step 4 onwards adds the content, auth, session and dashboard routers here.
    app.include_router(v1)

    # add_middleware wraps the app, so the last one added runs first (outermost).
    app.add_middleware(UnhandledErrorMiddleware)
    app.add_middleware(BodySizeLimitMiddleware, max_bytes=settings.max_body_bytes)
    app.add_middleware(HostCheckMiddleware, allowed_hosts=settings.allowed_hosts)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.web_origin],
        allow_credentials=True,
        allow_methods=CORS_METHODS,
        allow_headers=CORS_HEADERS,
        expose_headers=[REQUEST_ID_HEADER],
        max_age=600,
    )
    app.add_middleware(SecurityHeadersMiddleware, hsts=settings.is_deployed)
    app.add_middleware(RequestContextMiddleware)
    return app
