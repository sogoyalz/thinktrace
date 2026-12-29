from __future__ import annotations

from typing import Any

import psycopg
import pytest
from fastapi import FastAPI
from pydantic import BaseModel
from sqlalchemy.exc import InterfaceError, OperationalError
from sqlalchemy.exc import TimeoutError as PoolTimeoutError

from tests.conftest import client_for, make_settings
from thinktrace_api.db import Database
from thinktrace_api.errors import AppError
from thinktrace_api.main import create_app

pytestmark = pytest.mark.anyio


class Item(BaseModel):
    title: str
    size: int


def app_with_test_routes(**settings: Any) -> FastAPI:
    app = create_app(make_settings(**settings))

    @app.post("/api/v1/_test/items")
    async def create_item(item: Item) -> Item:
        return item

    @app.get("/api/v1/_test/conflict")
    async def conflict() -> None:
        raise AppError(409, "revision_conflict", "The session changed since you loaded it.")

    @app.get("/api/v1/_test/busy")
    async def busy() -> None:
        raise AppError(503, message="Transcription is unavailable right now.")

    @app.get("/api/v1/_test/boom")
    async def boom() -> None:
        raise RuntimeError("secret internal detail")

    return app


def assert_error_shape(body: dict[str, Any], code: str, *, retryable: bool = False) -> None:
    error = body["error"]
    assert error["code"] == code
    assert isinstance(error["message"], str) and error["message"]
    assert error["retryable"] is retryable
    assert isinstance(error["request_id"], str) and error["request_id"] != "-"


async def test_unknown_route_returns_404_error_shape() -> None:
    async with client_for(app_with_test_routes()) as client:
        response = await client.get("/api/v1/nothing-here")
    assert response.status_code == 404
    assert_error_shape(response.json(), "not_found")
    assert response.json()["error"]["request_id"] == response.headers["X-Request-ID"]


async def test_wrong_method_returns_405_error_shape() -> None:
    async with client_for(app_with_test_routes()) as client:
        response = await client.delete("/health")
    assert response.status_code == 405
    assert_error_shape(response.json(), "method_not_allowed")


async def test_validation_error_lists_fields_without_echoing_input() -> None:
    async with client_for(app_with_test_routes()) as client:
        response = await client.post("/api/v1/_test/items", json={"title": "private words", "size": "not-a-number"})
    assert response.status_code == 422
    body = response.json()
    assert_error_shape(body, "validation_error")
    assert {"location": "body.size", "message": body["error"]["fields"][0]["message"]} in body["error"]["fields"]
    assert "not-a-number" not in response.text
    assert "private words" not in response.text


async def test_missing_body_is_a_validation_error() -> None:
    async with client_for(app_with_test_routes()) as client:
        response = await client.post("/api/v1/_test/items")
    assert response.status_code == 422
    assert_error_shape(response.json(), "validation_error")


async def test_app_error_keeps_its_code_and_message() -> None:
    async with client_for(app_with_test_routes()) as client:
        response = await client.get("/api/v1/_test/conflict")
    assert response.status_code == 409
    assert_error_shape(response.json(), "revision_conflict")
    assert response.json()["error"]["message"] == "The session changed since you loaded it."


async def test_unavailable_is_retryable() -> None:
    async with client_for(app_with_test_routes()) as client:
        response = await client.get("/api/v1/_test/busy")
    assert response.status_code == 503
    assert_error_shape(response.json(), "unavailable", retryable=True)


@pytest.mark.parametrize(
    "away",
    [
        OperationalError("SELECT secret", {}, psycopg.errors.AdminShutdown("stopping")),
        OperationalError("SELECT secret", {}, psycopg.errors.TooManyConnections("full")),
        InterfaceError("SELECT secret", {}, psycopg.InterfaceError("closed"), connection_invalidated=True),
        PoolTimeoutError("every connection is in use"),
    ],
)
async def test_a_database_that_is_away_is_worth_trying_again(away: Exception) -> None:
    app = app_with_test_routes()

    @app.get("/api/v1/_test/away")
    async def ask() -> None:
        raise away

    async with client_for(app) as client:
        response = await client.get("/api/v1/_test/away")
    assert response.status_code == 503
    assert_error_shape(response.json(), "database_unavailable", retryable=True)
    assert "secret" not in response.text


@pytest.mark.parametrize(
    "fault",
    [
        OperationalError("SELECT 1", {}, psycopg.errors.ProgramLimitExceeded("too large")),
        InterfaceError("SELECT 1", {}, psycopg.InterfaceError("used wrongly")),
    ],
)
async def test_a_fault_in_a_query_is_not_called_an_outage(fault: Exception) -> None:
    app = app_with_test_routes()

    @app.get("/api/v1/_test/fault")
    async def ask() -> None:
        raise fault

    async with client_for(app) as client:
        response = await client.get("/api/v1/_test/fault")
    assert response.status_code == 500
    assert_error_shape(response.json(), "internal_error")


async def test_a_page_asked_for_while_the_database_is_down() -> None:
    # Nothing listens on port 1.
    app = create_app(make_settings(), database=Database.from_url("postgresql://nobody@127.0.0.1:1/none"))
    async with client_for(app) as client:
        response = await client.get("/api/v1/modules")
    assert response.status_code == 503
    assert_error_shape(response.json(), "database_unavailable", retryable=True)


async def test_unexpected_error_returns_500_without_internal_detail() -> None:
    async with client_for(app_with_test_routes()) as client:
        response = await client.get("/api/v1/_test/boom", headers={"Origin": "http://127.0.0.1:5173"})
    assert response.status_code == 500
    assert_error_shape(response.json(), "internal_error")
    assert "secret internal detail" not in response.text
    assert "Traceback" not in response.text
    # The 500 still carries CORS and security headers, so the browser can read it.
    assert response.headers["access-control-allow-origin"] == "http://127.0.0.1:5173"
    assert response.headers["x-content-type-options"] == "nosniff"
