from __future__ import annotations

import pytest
from httpx import AsyncClient

from tests.conftest import StubDatabase, client_for, make_settings
from thinktrace_api import __version__
from thinktrace_api.main import create_app

pytestmark = pytest.mark.anyio


async def test_health_reports_version_and_public_flags(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "version": __version__,
        "database": "unknown",
        "flags": {
            "audio_public": False,
            "signup_mode": "open",
            "transcription_enabled": False,
            "transcription_ready": False,
            "maintenance": False,
            "google_sign_in": False,
            "sends_email": True,
        },
    }


async def test_health_matches_what_the_web_app_expects(client: AsyncClient) -> None:
    # apps/web/src/lib/health.ts accepts a body with status "ok" and a string version.
    body = (await client.get("/health")).json()
    assert body["status"] == "ok"
    assert isinstance(body["version"], str)


async def test_health_reflects_feature_switches() -> None:
    app = create_app(make_settings(audio_public=True, signup_mode="invite", transcription_enabled=True))
    async with client_for(app) as client:
        flags = (await client.get("/health")).json()["flags"]
    assert flags == {
        "audio_public": True,
        "signup_mode": "invite",
        "transcription_enabled": True,
        "transcription_ready": False,
        "maintenance": False,
        "google_sign_in": False,
        "sends_email": True,
    }


async def test_health_never_contains_secrets() -> None:
    app = create_app(
        make_settings(session_secret="s" * 40, database_url="postgresql://u:topsecretpw@db/x"),
        database=StubDatabase(),
    )
    async with client_for(app) as client:
        text = (await client.get("/health")).text
    assert "topsecretpw" not in text
    assert "s" * 40 not in text


async def test_docs_are_served_on_a_developers_computer(client: AsyncClient) -> None:
    assert (await client.get("/api/openapi.json")).status_code == 200
    assert (await client.get("/api/docs")).status_code == 200


@pytest.mark.parametrize("app_env", ["staging", "production"])
async def test_docs_are_hidden_once_deployed(app_env: str) -> None:
    from tests.test_config import SAFE_DEPLOYED

    app = create_app(make_settings(app_env=app_env, **SAFE_DEPLOYED), database=StubDatabase())
    async with client_for(app) as client:
        headers = {"Host": "api.thinktrace.example"}
        assert (await client.get("/api/docs", headers=headers)).status_code == 404
        assert (await client.get("/api/openapi.json", headers=headers)).status_code == 404
        assert (await client.get("/health", headers=headers)).status_code == 200


async def test_health_reports_a_working_database() -> None:
    async with client_for(create_app(make_settings(), database=StubDatabase(up=True))) as client:
        response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["database"] == "ok"


async def test_health_is_503_when_the_database_is_down() -> None:
    async with client_for(create_app(make_settings(), database=StubDatabase(up=False))) as client:
        response = await client.get("/health")
    assert response.status_code == 503
    assert response.json()["status"] == "degraded"
    assert response.json()["database"] == "unreachable"
    assert response.json()["version"]
