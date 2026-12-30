"""Application factory. `uvicorn --factory thinktrace_api.main:create_app` or `thinktrace-api serve`."""

from __future__ import annotations

import asyncio
import logging
import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, Depends, FastAPI
from starlette.middleware.cors import CORSMiddleware

from thinktrace_api import __version__
from thinktrace_api.alerts import alerts_from_settings
from thinktrace_api.auth.csrf import CSRF_HEADER, csrf_protect
from thinktrace_api.auth.write_limit import limit_writes
from thinktrace_api.config import Settings, get_settings
from thinktrace_api.content_release import RELEASE_HEADER, NotModified, not_modified_handler
from thinktrace_api.db import Database
from thinktrace_api.errors import install_error_handlers
from thinktrace_api.jobs.queue import JobContext
from thinktrace_api.jobs.worker import run_workers
from thinktrace_api.logging_setup import configure_logging
from thinktrace_api.mailer import Mailer, mailer_from_settings
from thinktrace_api.maintenance import closed_for_maintenance
from thinktrace_api.middleware import (
    BodySizeLimitMiddleware,
    DeadlineMiddleware,
    HostCheckMiddleware,
    RequestContextMiddleware,
    SecurityHeadersMiddleware,
    UnhandledErrorMiddleware,
)
from thinktrace_api.recordings import MAX_CHUNK_BYTES
from thinktrace_api.request_context import REQUEST_ID_HEADER
from thinktrace_api.routers import (
    account,
    admin,
    admin_content,
    admin_site,
    attempts,
    audio,
    auth,
    catalog,
    dashboard,
    drills,
    google,
    health,
    learn,
    plan,
    privacy,
    problems,
    profile,
    questions,
    recordings,
    review,
    second_step,
    sessions,
    simulator,
    transcripts,
)
from thinktrace_api.speech.engine import Whisper
from thinktrace_api.storage import Storage, StorageError, storage_from_settings
from thinktrace_api.storage.watch import StorageWatch
from thinktrace_api.text_safety import StorableTextMiddleware
from thinktrace_api.vitals import Vitals

API_PREFIX = "/api/v1"

logger = logging.getLogger("thinktrace_api.main")

CORS_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE"]
# X-CSRF-Token goes with every state-changing request (auth/csrf.py).
CORS_HEADERS = ["Content-Type", CSRF_HEADER, REQUEST_ID_HEADER, recordings.CHUNK_SHA_HEADER]
# Uploads that may be larger than MAX_BODY_BYTES.
# These clean the text themselves (text_safety.py says why).
CLEANED_BY_ROUTE = (re.compile(rf"{API_PREFIX}/sessions/[^/]+/events"),)
# Who somebody is, and how they sign in.
EXACT_TEXT = (re.compile(rf"{API_PREFIX}/(auth|me)(/.*)?"),)
# How long the server may work on one request. Checking a password is hard work on purpose, and
# on a small server many people who sign in at once wait for each other.
REQUEST_SECONDS = 30.0
LONGER_WORK = ((re.compile(rf"{API_PREFIX}/(auth|me)(/.*)?"), 90.0),)
LARGER_BODIES = ((re.compile(rf"{API_PREFIX}/recordings/[^/]+/chunks/[^/]+"), MAX_CHUNK_BYTES),)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    database = getattr(app.state, "database", None)
    stop = asyncio.Event()
    worker: asyncio.Task[None] | None = None
    if isinstance(database, Database) and app.state.settings.runs_worker:
        settings = app.state.settings
        context = JobContext(database, app.state.storage, settings, Whisper(settings))
        worker = asyncio.create_task(run_workers(context, stop))
    yield
    stop.set()
    if worker is not None:
        await worker
    if isinstance(database, Database):
        await database.dispose()


def _storage(settings: Settings) -> Storage | None:
    try:
        return storage_from_settings(settings)
    except StorageError as error:
        # Content still works; audio routes answer 503 until storage is configured.
        logger.warning("file storage is not configured: %s", error)
        return None


def create_app(
    settings: Settings | None = None,
    *,
    database: Database | None = None,
    storage: Storage | None = None,
    mailer: Mailer | None = None,
) -> FastAPI:
    """Build the app. `database`, `storage` and `mailer` override the ones made from the
    settings (used by tests)."""
    settings = settings or get_settings()
    mailer = mailer if mailer is not None else mailer_from_settings(settings)
    configure_logging(
        settings.log_level,
        include_tracebacks=settings.tracebacks_in_logs,
        alerts=alerts_from_settings(settings, mailer),
    )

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
    app.state.storage = storage if storage is not None else _storage(settings)
    app.state.storage_watch = StorageWatch(app.state.storage)
    app.state.vitals = Vitals()
    app.state.mailer = mailer

    install_error_handlers(app)
    app.add_exception_handler(NotModified, not_modified_handler)

    app.include_router(health.router)
    # Every POST, PUT, PATCH and DELETE under /api/v1 needs the CSRF token.
    v1 = APIRouter(
        prefix=API_PREFIX,
        dependencies=[Depends(csrf_protect), Depends(closed_for_maintenance), Depends(limit_writes)],
    )
    for router in (
        auth.router,
        google.router,
        account.router,
        profile.router,
        second_step.router,
        privacy.router,
        admin.router,
        admin_content.router,
        admin_site.router,
        catalog.router,
        problems.router,
        learn.router,
        questions.router,
        drills.router,
        attempts.router,
        audio.router,
        sessions.router,
        recordings.router,
        transcripts.router,
        simulator.router,
        review.router,
        dashboard.router,
        plan.router,
    ):
        v1.include_router(router)
    app.include_router(v1)

    # add_middleware wraps the app, so the last one added runs first (outermost).
    app.add_middleware(UnhandledErrorMiddleware)
    app.add_middleware(DeadlineMiddleware, seconds=REQUEST_SECONDS, longer=LONGER_WORK)
    app.add_middleware(StorableTextMiddleware, leave=CLEANED_BY_ROUTE, refuse=EXACT_TEXT)
    app.add_middleware(BodySizeLimitMiddleware, max_bytes=settings.max_body_bytes, larger=LARGER_BODIES)
    app.add_middleware(HostCheckMiddleware, allowed_hosts=settings.allowed_hosts)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.web_origin],
        allow_credentials=True,
        allow_methods=CORS_METHODS,
        allow_headers=CORS_HEADERS,
        expose_headers=[REQUEST_ID_HEADER, RELEASE_HEADER],
        max_age=600,
    )
    app.add_middleware(SecurityHeadersMiddleware, hsts=settings.is_deployed)
    app.add_middleware(RequestContextMiddleware, vitals=app.state.vitals)
    return app
