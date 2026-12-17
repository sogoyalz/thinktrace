from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from typing import Any

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from thinktrace_api.config import Environment, Settings
from thinktrace_api.main import create_app

WEB_ORIGIN = "http://127.0.0.1:5173"
BASE_URL = "http://127.0.0.1:8765"


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


def make_settings(**overrides: Any) -> Settings:
    """Settings for tests: never read the developer's .env file."""
    values: dict[str, Any] = {"app_env": Environment.TEST, "web_origin": WEB_ORIGIN, **overrides}
    return Settings(_env_file=None, **values)  # type: ignore[call-arg]


@pytest.fixture
def settings() -> Settings:
    return make_settings()


@pytest.fixture
def app(settings: Settings) -> FastAPI:
    return create_app(settings)


ClientFactory = Callable[[FastAPI], AsyncClient]


def client_for(app: FastAPI) -> AsyncClient:
    # raise_app_exceptions=False: let the app's own 500 handling answer, as a real server would.
    return AsyncClient(transport=ASGITransport(app=app, raise_app_exceptions=False), base_url=BASE_URL)


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    async with client_for(app) as c:
        yield c
