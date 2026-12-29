"""ASGI middleware: request IDs and access logs, security headers, host check and body limit.

Plain ASGI classes (not BaseHTTPMiddleware) so streaming bodies and uploads in later steps
pass through untouched. Order, outermost first (see main.create_app):

    RequestContext -> SecurityHeaders -> CORS -> HostCheck -> BodySizeLimit -> Deadline
        -> UnhandledError -> routes

CORS sits outside the host check and body limit so a browser can read those error responses too,
and UnhandledError sits innermost so a 500 still gets CORS and security headers.
"""

from __future__ import annotations

import asyncio
import logging
import re
import time
from collections.abc import Iterable

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from thinktrace_api.db import leave_behind
from thinktrace_api.errors import DEFAULT_CODES, PayloadTooLarge, error_response, internal_error_response
from thinktrace_api.request_context import REQUEST_ID_HEADER, choose_request_id, request_id_var
from thinktrace_api.vitals import Vitals

access_logger = logging.getLogger("thinktrace_api.access")
error_logger = logging.getLogger("thinktrace_api.errors")


def forwarded_by_stranger(scope: Scope) -> str | None:
    """The address of a proxy that TRUSTED_PROXIES does not list, if the request came through one.

    The server has already replaced the address with the visitor's when the proxy is trusted. So
    an address that the proxy itself did not write into X-Forwarded-For is the proxy's own."""
    client = scope.get("client")
    forwarded = ",".join(Headers(scope=scope).getlist("x-forwarded-for"))
    if not client or not forwarded:
        return None
    address = str(client[0])
    named = (part.strip() for part in forwarded.split(","))
    # Some proxies add a port: 192.0.2.1:5000, or [2001:db8::1]:5000.
    if any(part == address or part.startswith((f"{address}:", f"[{address}]")) for part in named):
        return None
    return address


class RequestContextMiddleware:
    """Give every request an ID, echo it in X-Request-ID and log one access line. Also the last
    resort for an exception raised by the middleware itself (UnhandledErrorMiddleware handles
    errors from routes)."""

    def __init__(self, app: ASGIApp, *, vitals: Vitals | None = None) -> None:
        self.app = app
        self.vitals = vitals
        self._warned = False

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        if not self._warned and (proxy := forwarded_by_stranger(scope)):
            self._warned = True
            access_logger.warning(
                "a proxy is not listed in TRUSTED_PROXIES, so all visitors share its sign-in limits",
                extra={"proxy": proxy},
            )
        request_id = choose_request_id(Headers(scope=scope).get(REQUEST_ID_HEADER))
        token = request_id_var.set(request_id)
        started = time.perf_counter()
        status = 500
        response_started = False

        async def send_with_id(message: Message) -> None:
            nonlocal status, response_started
            if message["type"] == "http.response.start":
                response_started = True
                status = message["status"]
                MutableHeaders(scope=message)[REQUEST_ID_HEADER] = request_id
            await send(message)

        try:
            await self.app(scope, receive, send_with_id)
        except Exception:
            error_logger.exception("unhandled error", extra={"method": scope["method"], "path": scope["path"]})
            if response_started:
                raise
            await internal_error_response()(scope, receive, send_with_id)
        finally:
            took = round((time.perf_counter() - started) * 1000, 1)
            # Uptime checks come often and cost nothing: they would hide how learners fare.
            if self.vitals is not None and not scope["path"].startswith("/health"):
                self.vitals.note(took, status)
            access_logger.info(
                "request",
                extra={
                    "method": scope["method"],
                    # Path only: query strings can hold search text and other user input.
                    "path": scope["path"],
                    "status": status,
                    "duration_ms": took,
                },
            )
            request_id_var.reset(token)


DOCS_PATH_PREFIX = "/api/docs"
# For answers that an <audio> element on the web app's origin loads. They are still given only to
# someone signed in, or with a signed link.
PLAYABLE = {"Cross-Origin-Resource-Policy": "cross-origin"}
# What a page may use of the device. The API serves no pages, so nothing.
API_PERMISSIONS = "camera=(), geolocation=(), microphone=(), payment=(), usb=()"
API_CSP = "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"


class SecurityHeadersMiddleware:
    """Headers for a JSON API that browsers should never frame, sniff or cache by accident."""

    def __init__(self, app: ASGIApp, *, hsts: bool) -> None:
        self.app = app
        self.hsts = hsts

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        is_docs = scope["path"].startswith(DOCS_PATH_PREFIX) or scope["path"] == "/api/openapi.json"

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers.setdefault("X-Content-Type-Options", "nosniff")
                headers.setdefault("X-Frame-Options", "DENY")
                headers.setdefault("Referrer-Policy", "no-referrer")
                headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
                # No page may load an answer as if it were its own file. The web app reads them
                # with CORS, which this does not touch; sound says otherwise (PLAYABLE).
                headers.setdefault("Cross-Origin-Resource-Policy", "same-origin")
                headers.setdefault("Permissions-Policy", API_PERMISSIONS)
                headers.setdefault("Cache-Control", "no-store")
                if not is_docs:
                    # The interactive docs page (development only) loads its own scripts.
                    headers.setdefault("Content-Security-Policy", API_CSP)
                if self.hsts:
                    headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
            await send(message)

        await self.app(scope, receive, send_with_headers)


def _host_allowed(host: str, allowed: Iterable[str]) -> bool:
    for pattern in allowed:
        if pattern.startswith("*.") and host.endswith(pattern[1:]) and host != pattern[2:]:
            return True
        if host == pattern:
            return True
    return False


def _host_without_port(raw: str) -> str:
    raw = raw.strip().lower()
    if raw.startswith("["):  # IPv6 literal, e.g. [::1]:8765
        return raw.split("]", 1)[0] + "]"
    return raw.rsplit(":", 1)[0] if raw.count(":") == 1 else raw


class HostCheckMiddleware:
    """Reject requests whose Host header is not an expected API host (DNS rebinding defence).
    Same job as Starlette's TrustedHostMiddleware, but answers in the standard error shape."""

    def __init__(self, app: ASGIApp, *, allowed_hosts: Iterable[str]) -> None:
        self.app = app
        self.allowed_hosts = tuple(host.lower() for host in allowed_hosts)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        host = _host_without_port(Headers(scope=scope).get("host", ""))
        if not _host_allowed(host, self.allowed_hosts):
            response = error_response(400, "invalid_host", "This host name is not served here.")
            await response(scope, receive, send)
            return
        await self.app(scope, receive, send)


class BodySizeLimitMiddleware:
    """Refuse bodies over the limit: at once when Content-Length says so, and while reading
    when the body is streamed without a length (raises PayloadTooLarge -> 413). Paths that match
    a pattern in `larger` have their own limit."""

    def __init__(self, app: ASGIApp, *, max_bytes: int, larger: Iterable[tuple[re.Pattern[str], int]] = ()) -> None:
        self.app = app
        self.max_bytes = max_bytes
        self.larger = tuple(larger)

    def _limit(self, path: str) -> int:
        return max([self.max_bytes, *(limit for pattern, limit in self.larger if pattern.fullmatch(path))])

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        max_bytes = self._limit(scope["path"])
        declared = Headers(scope=scope).get("content-length")
        if declared is not None:
            try:
                too_large = int(declared) > max_bytes
            except ValueError:
                response = error_response(400, DEFAULT_CODES[400], "The Content-Length header is not a number.")
                await response(scope, receive, send)
                return
            if too_large:
                error = PayloadTooLarge(max_bytes)
                await error_response(error.status, error.code, error.message)(scope, receive, send)
                return

        received = 0

        async def limited_receive() -> Message:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > max_bytes:
                    raise PayloadTooLarge(max_bytes)
            return message

        await self.app(scope, limited_receive, send)


class DeadlineMiddleware:
    """Answer 503 when the work behind a request does not end in time, so that a database or a
    bucket that hangs gives learners an error they can act on, not a page that loads for ever.

    The clock starts when the whole body has arrived: a slow connection is not our delay. An
    answer that has begun, such as a long download, may go on. Paths that match a pattern in
    `longer` have their own limit."""

    def __init__(self, app: ASGIApp, *, seconds: float, longer: Iterable[tuple[re.Pattern[str], float]] = ()) -> None:
        self.app = app
        self.seconds = seconds
        self.longer = tuple(longer)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        seconds = max([self.seconds, *(limit for path, limit in self.longer if path.fullmatch(scope["path"]))])
        begun = given_up = False
        arrived = asyncio.Event()
        headers = Headers(scope=scope)
        if headers.get("content-length", "0") == "0" and "transfer-encoding" not in headers:
            arrived.set()  # there is no body, and the route may never ask for one

        async def watched_receive() -> Message:
            message = await receive()
            if not message.get("more_body", False):
                arrived.set()
            return message

        async def watched_send(message: Message) -> None:
            nonlocal begun
            if not given_up:
                begun = True
                await send(message)

        work = asyncio.ensure_future(self.app(scope, watched_receive, watched_send))
        body = asyncio.ensure_future(arrived.wait())
        try:
            await asyncio.wait({work, body}, return_when=asyncio.FIRST_COMPLETED)
            await asyncio.wait({work}, timeout=seconds)
            if work.done() or begun:
                await work
                return
        except asyncio.CancelledError:
            leave_behind(work)
            raise
        finally:
            body.cancel()
        given_up = True
        leave_behind(work)
        error_logger.error(
            "a request took too long", extra={"method": scope["method"], "path": scope["path"], "seconds": seconds}
        )
        answer = error_response(503, "too_slow", "This took too long. Try again in a moment.", retryable=True)
        await answer(scope, receive, send)


class UnhandledErrorMiddleware:
    """Turn an exception no handler claimed into the standard 500 shape, with no traceback in
    the response. The traceback goes to the log only where settings allow it."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        response_started = False

        async def tracking_send(message: Message) -> None:
            nonlocal response_started
            if message["type"] == "http.response.start":
                response_started = True
            await send(message)

        try:
            await self.app(scope, receive, tracking_send)
        except Exception:
            error_logger.exception("unhandled error", extra={"method": scope["method"], "path": scope["path"]})
            if response_started:
                raise
            await internal_error_response()(scope, receive, send)
