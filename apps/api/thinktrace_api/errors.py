"""One error shape for every failure the API returns.

    {"error": {"code": str, "message": str, "retryable": bool, "request_id": str}}

Validation errors (422) also carry "fields": a list of {"location", "message"} with no input
values, so nothing the user sent is echoed back or logged. Some errors add "details", an object
the client can act on (for example, the event numbers that conflict). Unexpected errors never include a
traceback in the response.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DataError, DBAPIError, InterfaceError, OperationalError
from sqlalchemy.exc import TimeoutError as PoolTimeoutError
from starlette.exceptions import HTTPException as StarletteHTTPException

from thinktrace_api.request_context import REQUEST_ID_HEADER, current_request_id

logger = logging.getLogger("thinktrace_api.errors")

# Stable, documented codes per status. Routes can raise AppError with a more specific code.
DEFAULT_CODES: dict[int, str] = {
    400: "bad_request",
    401: "not_authenticated",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
    413: "payload_too_large",
    415: "unsupported_media_type",
    422: "validation_error",
    429: "rate_limited",
    500: "internal_error",
    503: "unavailable",
}

RETRYABLE_STATUSES = frozenset({429, 503})


class AppError(Exception):
    """Raise this from routes and services for an expected failure with a stable code."""

    def __init__(
        self,
        status: int,
        code: str | None = None,
        message: str | None = None,
        *,
        retryable: bool | None = None,
        headers: dict[str, str] | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        self.status = status
        self.code = code or DEFAULT_CODES.get(status, "error")
        self.message = message or _default_message(status)
        self.retryable = status in RETRYABLE_STATUSES if retryable is None else retryable
        self.headers = headers
        self.details = details
        super().__init__(f"{self.status} {self.code}: {self.message}")


class PayloadTooLarge(AppError):
    def __init__(self, limit: int) -> None:
        super().__init__(413, message=f"The request body is larger than the {limit}-byte limit.")


def _default_message(status: int) -> str:
    try:
        return HTTPStatus(status).phrase + "."
    except ValueError:
        return "The request failed."


def error_body(
    status: int,
    code: str,
    message: str,
    *,
    retryable: bool,
    fields: Sequence[dict[str, str]] | None = None,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    error: dict[str, Any] = {
        "code": code,
        "message": message,
        "retryable": retryable,
        "request_id": current_request_id(),
    }
    if fields is not None:
        error["fields"] = list(fields)
    if details is not None:
        error["details"] = details
    return {"error": error}


def error_response(
    status: int,
    code: str,
    message: str,
    *,
    retryable: bool = False,
    fields: Sequence[dict[str, str]] | None = None,
    headers: dict[str, str] | None = None,
    details: dict[str, Any] | None = None,
) -> JSONResponse:
    response_headers = {REQUEST_ID_HEADER: current_request_id(), **(headers or {})}
    return JSONResponse(
        error_body(status, code, message, retryable=retryable, fields=fields, details=details),
        status_code=status,
        headers=response_headers,
    )


def internal_error_response() -> JSONResponse:
    return error_response(500, DEFAULT_CODES[500], "Something went wrong on our side. Try again later.")


async def _handle_app_error(_request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, AppError):  # registered only for this type
        raise TypeError(type(exc).__name__)
    return error_response(
        exc.status, exc.code, exc.message, retryable=exc.retryable, headers=exc.headers, details=exc.details
    )


async def _handle_http_exception(_request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, StarletteHTTPException):  # registered only for this type
        raise TypeError(type(exc).__name__)
    status = exc.status_code
    # Starlette's own detail strings ("Not Found") are fine to show; anything else is replaced
    # with the standard phrase so internal detail never leaks.
    message = exc.detail if isinstance(exc.detail, str) and exc.detail else _default_message(status)
    if not message.endswith("."):
        message += "."
    return error_response(
        status,
        DEFAULT_CODES.get(status, "error"),
        message,
        retryable=status in RETRYABLE_STATUSES,
        headers=dict(exc.headers) if exc.headers else None,
    )


def _location(loc: Sequence[int | str]) -> str:
    return ".".join(str(part) for part in loc)


async def _handle_data_error(request: Request, exc: Exception) -> JSONResponse:
    """The database refused a value (a number out of range, text it cannot store). Sending the
    same thing again cannot help, so the browser must not be told that the server is at fault.
    Logged as an error: a route should have refused the value itself."""
    if not isinstance(exc, DataError):  # registered only for this type
        raise TypeError(type(exc).__name__)
    logger.error(
        "the database refused a value",
        extra={"method": request.method, "path": request.url.path, "sqlstate": getattr(exc.orig, "sqlstate", None)},
    )
    return error_response(422, "unstorable_value", "Something in this request cannot be stored.")


# Asking for more than Postgres can do (too many columns, too deep). Waiting does not change that.
_LIMIT_CLASS = "54"


async def _handle_database_away(request: Request, exc: Exception) -> JSONResponse:
    """The database is stopped, starting, full or too busy. The same request works once it is
    back, so this is a 503: the web app then keeps the learner's work and goes on trying."""
    sqlstate = None
    if isinstance(exc, DBAPIError):
        sqlstate = getattr(exc.orig, "sqlstate", None)
        gone = isinstance(exc, OperationalError) or exc.connection_invalidated
        if not gone or (sqlstate or "").startswith(_LIMIT_CLASS):
            raise exc
    logger.error(
        "the database is not available",
        extra={
            "method": request.method,
            "path": request.url.path,
            "error_type": type(exc).__name__,
            "sqlstate": sqlstate,
        },
    )
    return error_response(
        503, "database_unavailable", "ThinkTrace cannot reach its data right now. Try again soon.", retryable=True
    )


async def _handle_validation_error(_request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, RequestValidationError):  # registered only for this type
        raise TypeError(type(exc).__name__)
    fields = [
        {"location": _location(err.get("loc", ())), "message": str(err.get("msg", "Invalid value"))}
        for err in exc.errors()
    ]
    return error_response(422, DEFAULT_CODES[422], "Some fields are missing or invalid.", fields=fields)


def install_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _handle_app_error)
    app.add_exception_handler(StarletteHTTPException, _handle_http_exception)
    app.add_exception_handler(DataError, _handle_data_error)
    for away in (OperationalError, InterfaceError, PoolTimeoutError):
        app.add_exception_handler(away, _handle_database_away)
    app.add_exception_handler(RequestValidationError, _handle_validation_error)
