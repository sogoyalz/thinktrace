from __future__ import annotations

import json
import logging
import sys
from collections.abc import AsyncIterator

import pytest
from fastapi import FastAPI, Request
from httpx import ASGITransport, AsyncClient
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from tests.conftest import WEB_ORIGIN, StubDatabase, client_for, make_settings
from thinktrace_api.auth.sessions import client_ip
from thinktrace_api.logging_setup import JsonFormatter
from thinktrace_api.main import create_app

pytestmark = pytest.mark.anyio


# --- request IDs ---------------------------------------------------------------------------


async def test_request_id_is_generated(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert len(response.headers["X-Request-ID"]) == 32


async def test_safe_request_id_is_echoed(client: AsyncClient) -> None:
    response = await client.get("/health", headers={"X-Request-ID": "web-abc_123.4"})
    assert response.headers["X-Request-ID"] == "web-abc_123.4"


@pytest.mark.parametrize("unsafe", ["has space", "x" * 65, "line\nbreak", 'quote"s', ""])
async def test_unsafe_request_id_is_replaced(client: AsyncClient, unsafe: str) -> None:
    response = await client.get("/health", headers={"X-Request-ID": unsafe})
    assert response.headers["X-Request-ID"] != unsafe
    assert len(response.headers["X-Request-ID"]) == 32


# --- CORS ----------------------------------------------------------------------------------


async def test_cors_allows_the_web_origin_with_credentials(client: AsyncClient) -> None:
    response = await client.get("/health", headers={"Origin": WEB_ORIGIN})
    assert response.headers["access-control-allow-origin"] == WEB_ORIGIN
    assert response.headers["access-control-allow-credentials"] == "true"
    assert "X-Request-ID" in response.headers["access-control-expose-headers"]


async def test_cors_gives_other_origins_nothing(client: AsyncClient) -> None:
    response = await client.get("/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in response.headers


async def test_cors_preflight_rejects_other_origins(client: AsyncClient) -> None:
    response = await client.options(
        "/api/v1/anything",
        headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "POST"},
    )
    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


async def test_cors_preflight_allows_csrf_header_from_web_origin(client: AsyncClient) -> None:
    response = await client.options(
        "/api/v1/anything",
        headers={
            "Origin": WEB_ORIGIN,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "x-csrf-token, content-type",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == WEB_ORIGIN


# --- security headers ----------------------------------------------------------------------


async def test_security_headers_on_api_responses(client: AsyncClient) -> None:
    headers = (await client.get("/health")).headers
    assert headers["x-content-type-options"] == "nosniff"
    assert headers["x-frame-options"] == "DENY"
    assert headers["referrer-policy"] == "no-referrer"
    assert headers["cache-control"] == "no-store"
    assert headers["content-security-policy"] == (
        "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
    )
    assert headers["cross-origin-opener-policy"] == "same-origin"
    assert headers["cross-origin-resource-policy"] == "same-origin"
    assert "microphone=()" in headers["permissions-policy"]
    assert "strict-transport-security" not in headers  # local http
    assert "server" not in headers or "uvicorn" not in headers["server"].lower()


async def test_security_headers_on_errors(client: AsyncClient) -> None:
    headers = (await client.get("/nope")).headers
    for name in ("x-content-type-options", "x-frame-options", "content-security-policy", "permissions-policy"):
        assert name in headers


async def test_security_headers_cannot_be_lost_on_any_kind_of_answer(client: AsyncClient) -> None:
    refused = await client.post("/api/v1/auth/login", json={})  # no CSRF token
    assert refused.status_code == 403
    wrong_host = await client.get("/health", headers={"Host": "attacker.example"})
    preflight = await client.options("/health", headers={"Origin": WEB_ORIGIN, "Access-Control-Request-Method": "GET"})
    for response in (refused, wrong_host, preflight):
        assert response.headers["x-content-type-options"] == "nosniff"
        assert "default-src 'none'" in response.headers["content-security-policy"]


async def test_hsts_when_deployed() -> None:
    app = create_app(
        make_settings(
            app_env="staging",
            web_origin="https://thinktrace.example",
            allowed_hosts="api.thinktrace.example",
            database_url="postgresql://db/x",
            session_secret="s" * 40,
            storage_backend="s3",
            s3_endpoint="https://s3.example",
            s3_bucket="b",
            s3_access_key="a",
            s3_secret_key="k",
            email_backend="provider",
            email_from="no-reply@thinktrace.example",
            smtp_host="smtp.example",
            smtp_username="u",
            smtp_password="p",
        ),
        database=StubDatabase(),
    )
    async with AsyncClient(transport=ASGITransport(app=app), base_url="https://api.thinktrace.example") as client:
        response = await client.get("/health")
    assert response.status_code == 200
    assert response.headers["strict-transport-security"].startswith("max-age=")


# --- host check ----------------------------------------------------------------------------


async def test_unknown_host_is_rejected_with_error_shape(client: AsyncClient) -> None:
    response = await client.get("/health", headers={"Host": "attacker.example"})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_host"


async def test_localhost_with_port_is_allowed(client: AsyncClient) -> None:
    response = await client.get("/health", headers={"Host": "localhost:8765"})
    assert response.status_code == 200


async def test_wildcard_host_pattern() -> None:
    app = create_app(make_settings(allowed_hosts="*.thinktrace.example"))
    async with client_for(app) as client:
        ok = await client.get("/health", headers={"Host": "api.thinktrace.example"})
        bare = await client.get("/health", headers={"Host": "thinktrace.example"})
        other = await client.get("/health", headers={"Host": "thinktrace.example.evil"})
    assert ok.status_code == 200
    assert bare.status_code == 400
    assert other.status_code == 400


# --- body size -----------------------------------------------------------------------------


def app_with_echo(max_bytes: int) -> FastAPI:
    app = create_app(make_settings(max_body_bytes=max_bytes))

    @app.post("/api/v1/_test/echo")
    async def echo(request: Request) -> dict[str, int]:
        return {"bytes": len(await request.body())}

    return app


async def test_body_within_limit_is_accepted() -> None:
    async with client_for(app_with_echo(2048)) as client:
        response = await client.post("/api/v1/_test/echo", content=b"x" * 2048)
    assert response.status_code == 200
    assert response.json() == {"bytes": 2048}


async def test_declared_oversized_body_gets_413() -> None:
    async with client_for(app_with_echo(2048)) as client:
        response = await client.post("/api/v1/_test/echo", content=b"x" * 2049, headers={"Origin": WEB_ORIGIN})
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "payload_too_large"
    assert response.headers["access-control-allow-origin"] == WEB_ORIGIN


async def test_streamed_oversized_body_gets_413() -> None:
    async def chunks() -> AsyncIterator[bytes]:
        for _ in range(5):
            yield b"x" * 1000

    async with client_for(app_with_echo(2048)) as client:
        response = await client.post("/api/v1/_test/echo", content=chunks())  # chunked, no Content-Length
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "payload_too_large"


async def test_bad_content_length_gets_400() -> None:
    async with client_for(app_with_echo(2048)) as client:
        response = await client.post("/api/v1/_test/echo", content=b"x", headers={"Content-Length": "abc"})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "bad_request"


# --- logging -------------------------------------------------------------------------------


async def test_access_log_has_request_metadata_but_no_query_or_body(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    access = logging.getLogger("thinktrace_api.access")
    access.addHandler(caplog.handler)
    try:
        with caplog.at_level(logging.INFO, logger="thinktrace_api.access"):
            await client.get("/health?q=private+search", headers={"X-Request-ID": "trace-1"})
    finally:
        access.removeHandler(caplog.handler)
    records = [r for r in caplog.records if r.name == "thinktrace_api.access"]
    assert records, "expected one access line"
    line = json.loads(JsonFormatter(include_tracebacks=False).format(records[-1]))
    assert line["path"] == "/health"
    assert line["status"] == 200
    assert line["method"] == "GET"
    assert isinstance(line["duration_ms"], float)
    assert "private" not in json.dumps(line)


def test_json_formatter_hides_tracebacks_when_asked() -> None:
    try:
        raise ValueError("boom")
    except ValueError:
        record = logging.getLogger("t").makeRecord("t", logging.ERROR, "f", 1, "failed", (), exc_info=sys.exc_info())
    hidden = json.loads(JsonFormatter(include_tracebacks=False).format(record))
    shown = json.loads(JsonFormatter(include_tracebacks=True).format(record))
    assert hidden["error_type"] == "ValueError" and "traceback" not in hidden
    assert "Traceback" in shown["traceback"]


# --- the visitor's address behind a proxy --------------------------------------------------


async def ask_through_proxy(proxy: str, forwarded: str, trusted: str) -> tuple[str, list[str]]:
    """Whom the API takes the visitor for, and the warnings it logs."""
    app = create_app(make_settings(), database=StubDatabase())
    seen: list[str] = []

    @app.get("/who")
    async def who(request: Request) -> None:
        seen.append(client_ip(request))

    warnings: list[str] = []

    class Keep(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            warnings.append(str(getattr(record, "proxy", "")))

    keep = Keep(level=logging.WARNING)
    access = logging.getLogger("thinktrace_api.access")
    access.addHandler(keep)
    try:
        # As `thinktrace-api serve` runs it: uvicorn puts this around the app.
        behind = ProxyHeadersMiddleware(app, trusted_hosts=make_settings(trusted_proxies=trusted).trusted_proxies)  # type: ignore[arg-type]
        transport = ASGITransport(app=behind, client=(proxy, 1234))  # type: ignore[arg-type]
        async with AsyncClient(transport=transport, base_url="http://127.0.0.1") as visitor:
            for _ in range(2):
                answer = await visitor.get("/who", headers={"X-Forwarded-For": forwarded})
                assert answer.status_code == 200
    finally:
        access.removeHandler(keep)
    assert seen[0] == seen[1]
    return seen[0], warnings


@pytest.mark.parametrize(
    ("forwarded", "visitor"),
    [
        ("203.0.113.7", "203.0.113.7"),
        ("203.0.113.7:5555", "203.0.113.7"),
        ("[2001:db8::7]:5555", "2001:db8::/64"),
        # The visitor made up the first one; the proxy added the second.
        ("198.51.100.1, 203.0.113.7", "203.0.113.7"),
    ],
)
async def test_a_trusted_proxy_says_who_the_visitor_is(forwarded: str, visitor: str) -> None:
    assert await ask_through_proxy("10.0.0.1", forwarded, "10.0.0.0/8") == (visitor, [])


@pytest.mark.parametrize(
    ("address", "counted"),
    [
        ("203.0.113.10", "203.0.113.10"),
        ("2001:db8:1:2:3:4:5:6", "2001:db8:1:2::/64"),
        # IPv4 written as IPv6: each visitor still counts apart.
        ("::ffff:203.0.113.10", "203.0.113.10"),
        ("testclient", "testclient"),
    ],
)
def test_whose_tries_count_together(address: str, counted: str) -> None:
    assert client_ip(Request({"type": "http", "client": (address, 1), "headers": []})) == counted


async def test_any_other_is_not_believed_and_is_named_once_in_the_log() -> None:
    assert await ask_through_proxy("10.0.0.1", "203.0.113.7", "127.0.0.1") == ("10.0.0.1", ["10.0.0.1"])
    assert await ask_through_proxy("10.0.0.1", "10.0.0.12", "127.0.0.1") == ("10.0.0.1", ["10.0.0.1"])
