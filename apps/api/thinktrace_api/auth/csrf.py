"""CSRF protection for every POST, PUT, PATCH and DELETE under /api/v1 (double-submit cookie).

GET /api/v1/auth/csrf sets a readable `tt_csrf` cookie and returns the same token in its body
(the web app's origin cannot read the API's cookies in production, so it keeps the token from
the body). A state-changing request must send the token in X-CSRF-Token; it must equal the
cookie and carry a valid signature. A browser request from another origin is refused outright.
Over https the cookie is `__Host-tt_csrf` (see auth/sessions.py).
"""

from __future__ import annotations

import hmac

from fastapi import Request, Response

from thinktrace_api.auth.sessions import SECURE_PREFIX
from thinktrace_api.config import Settings
from thinktrace_api.deps import AppSettings
from thinktrace_api.errors import AppError
from thinktrace_api.security import derive_key, keyed_hash, new_token

CSRF_COOKIE = "tt_csrf"
CSRF_HEADER = "X-CSRF-Token"
SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
COOKIE_MAX_AGE = 30 * 24 * 3600
MAX_TOKEN_LENGTH = 128


def csrf_cookie_name(settings: Settings) -> str:
    return SECURE_PREFIX + CSRF_COOKIE if settings.secure_cookies else CSRF_COOKIE


def _signature(settings: Settings, nonce: str) -> str:
    return keyed_hash(derive_key(settings, "thinktrace csrf v1"), nonce)[:32]


def new_csrf_token(settings: Settings) -> str:
    nonce = new_token(18)
    return f"{nonce}.{_signature(settings, nonce)}"


def csrf_token_valid(settings: Settings, token: str | None) -> bool:
    if not token or len(token) > MAX_TOKEN_LENGTH:
        return False
    nonce, _, signature = token.partition(".")
    return bool(nonce) and hmac.compare_digest(signature, _signature(settings, nonce))


def set_csrf_cookie(response: Response, settings: Settings, token: str) -> None:
    # Readable by scripts on purpose (the double-submit pattern); not a credential on its own.
    response.set_cookie(
        csrf_cookie_name(settings),
        token,
        max_age=COOKIE_MAX_AGE,
        httponly=False,
        secure=settings.secure_cookies,
        samesite="lax",
        path="/",
    )


def _failed() -> AppError:
    return AppError(403, "csrf_failed", "The security check failed. Reload the page and try again.")


async def csrf_protect(request: Request, settings: AppSettings) -> None:
    """Router dependency: passes safe methods, checks everything else."""
    if request.method in SAFE_METHODS:
        return
    origin = request.headers.get("origin")
    if origin is not None and origin.rstrip("/") != settings.web_origin:
        raise _failed()
    cookie = request.cookies.get(csrf_cookie_name(settings))
    header = request.headers.get(CSRF_HEADER)
    if not cookie or not header or not hmac.compare_digest(cookie, header) or not csrf_token_valid(settings, cookie):
        raise _failed()
