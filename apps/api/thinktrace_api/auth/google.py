"""Signing in with a Google account (OpenID Connect, the authorization code flow with PKCE).

What this module does: writes the address that sends somebody to Google, swaps the code they come
back with for Google's statement about who they are, and checks that statement. What happens then
is in routers/google.py.

The statement (the "ID token") comes straight from Google over https, in answer to a request that
only we can make, because it needs the client secret. Google's documentation says that its
signature then needs no check of its own. Everything it says is still checked: who wrote it, for
whom, until when, and for which sign-in.

Google also sends a key to the person's profile. It is dropped at once: nothing here can read or
change anything in their Google account.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, NoReturn

import anyio.to_thread
from email_validator import EmailNotValidError, validate_email

from thinktrace_api.config import Settings

SIGN_IN_ADDRESS = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_ADDRESS = "https://oauth2.googleapis.com/token"  # noqa: S105  (an address, not a secret)
ISSUERS = frozenset({"https://accounts.google.com", "accounts.google.com"})
# The person's number, address and name. Asking for more would need a review by Google.
SCOPE = "openid email profile"

TIMEOUT_SECONDS = 10
MAX_ANSWER_BYTES = 64 * 1024
CLOCK_SKEW_SECONDS = 60
MAX_SUBJECT = 255
MAX_EMAIL = 254


class GoogleError(Exception):
    """Google could not be asked, or its answer cannot be trusted. The text goes to the log, so
    it never holds a code, a token or anything about the person."""


def clock() -> float:
    """Seconds since the epoch; tests replace it."""
    return time.time()


@dataclass(frozen=True)
class GooglePerson:
    # Google's own number for the account. It never changes and is never given to anyone else,
    # which cannot be said of an address.
    subject: str
    email: str
    email_verified: bool
    # Google runs the mailbox, so the address is theirs today. For any other address Google only
    # knows that it was theirs once.
    google_runs_mailbox: bool
    name: str


def challenge_for(verifier: str) -> str:
    """PKCE: Google sees this first and the verifier later, so a stolen code is worth nothing."""
    return base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")


def _addresses(settings: Settings) -> tuple[str, str]:
    if settings.google_stand_in is not None:  # never in staging or production (config.py)
        return f"{settings.google_stand_in}/auth", f"{settings.google_stand_in}/token"
    return SIGN_IN_ADDRESS, TOKEN_ADDRESS


def sign_in_address(settings: Settings, *, redirect_uri: str, state: str, nonce: str, verifier: str) -> str:
    query = {
        "client_id": settings.google_client_id or "",
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": SCOPE,
        "state": state,
        "nonce": nonce,
        "code_challenge": challenge_for(verifier),
        "code_challenge_method": "S256",
        # Always ask which account: somebody else may be signed in to Google on this computer.
        "prompt": "select_account",
    }
    return f"{_addresses(settings)[0]}?{urllib.parse.urlencode(query)}"


class _NoRedirects(urllib.request.HTTPRedirectHandler):
    """The request holds the client secret, so it goes to one address and nowhere else."""

    def redirect_request(self, *_: Any, **__: Any) -> None:
        return None


def _post(address: str, form: Mapping[str, str]) -> bytes:
    request = urllib.request.Request(  # noqa: S310  (a fixed address, see _addresses)
        address,
        data=urllib.parse.urlencode(form).encode(),
        headers={"Accept": "application/json", "Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urllib.request.build_opener(_NoRedirects).open(request, timeout=TIMEOUT_SECONDS) as answer:
            body: bytes = answer.read(MAX_ANSWER_BYTES + 1)
    except urllib.error.HTTPError as error:
        raise GoogleError(f"Google refused the code (HTTP {error.code}, {_reason(error)})") from None
    except (OSError, ValueError) as error:
        raise GoogleError(f"Google could not be reached ({type(error).__name__})") from None
    if len(body) > MAX_ANSWER_BYTES:
        raise GoogleError("Google's answer is too long")
    return body


# What Google may answer, so that the log can say which setting is wrong and nothing else.
KNOWN_REASONS = frozenset(
    {"invalid_client", "invalid_grant", "invalid_request", "redirect_uri_mismatch", "unauthorized_client"}
)


def _reason(error: urllib.error.HTTPError) -> str:
    try:
        reason = json.loads(error.read(MAX_ANSWER_BYTES))["error"]
    except (OSError, ValueError, KeyError, TypeError):
        return "no reason given"
    return reason if isinstance(reason, str) and reason in KNOWN_REASONS else "another reason"


async def fetch_id_token(settings: Settings, *, code: str, verifier: str, redirect_uri: str) -> str:
    """Swap the code for Google's statement. A code works once, for a few minutes."""
    if settings.google_client_id is None or settings.google_client_secret is None:
        raise GoogleError("Google sign-in is not set up")
    form = {
        "grant_type": "authorization_code",
        "code": code,
        "code_verifier": verifier,
        "redirect_uri": redirect_uri,
        "client_id": settings.google_client_id,
        "client_secret": settings.google_client_secret.get_secret_value(),
    }
    body = await anyio.to_thread.run_sync(_post, _addresses(settings)[1], form)
    try:
        token = json.loads(body)["id_token"]
    except (ValueError, KeyError, TypeError):
        raise GoogleError("Google's answer has no ID token") from None
    if not isinstance(token, str):
        raise GoogleError("Google's answer has no ID token")
    return token


def _claims(token: str) -> dict[str, Any]:
    parts = token.split(".")
    if len(parts) != 3:
        raise GoogleError("the ID token has the wrong shape")
    try:
        claims = json.loads(base64.urlsafe_b64decode(parts[1] + "=" * (-len(parts[1]) % 4)))
    except (binascii.Error, ValueError):
        raise GoogleError("the ID token cannot be read") from None
    if not isinstance(claims, dict):
        raise GoogleError("the ID token cannot be read")
    return claims


def _refuse(what: str) -> NoReturn:
    raise GoogleError(f"the ID token was refused: {what}")


def check_id_token(settings: Settings, token: str, *, nonce: str) -> GooglePerson:
    """Who Google says this is, once it is certain that Google said it to us, now, for this sign-in."""
    claims = _claims(token)
    if claims.get("iss") not in ISSUERS:
        _refuse("it is not from Google")
    if settings.google_client_id is None or claims.get("aud") != settings.google_client_id:
        _refuse("it is for another app")
    until = claims.get("exp")
    if isinstance(until, bool) or not isinstance(until, int | float) or until <= clock() - CLOCK_SKEW_SECONDS:
        _refuse("it has expired")
    if not nonce or claims.get("nonce") != nonce:
        _refuse("it is for another sign-in")
    subject = claims.get("sub")
    if not isinstance(subject, str) or not 0 < len(subject) <= MAX_SUBJECT or not subject.isascii():
        _refuse("it does not say which account")
    given = claims.get("email")
    try:
        email = validate_email(given if isinstance(given, str) else "", check_deliverability=False).normalized
    except EmailNotValidError:
        _refuse("it has no usable address")
    if len(email) > MAX_EMAIL:
        _refuse("it has no usable address")
    verified = claims.get("email_verified") is True
    name = claims.get("name")
    return GooglePerson(
        subject=subject,
        email=email,
        email_verified=verified,
        google_runs_mailbox=verified and (email.lower().endswith("@gmail.com") or bool(claims.get("hd"))),
        name=name if isinstance(name, str) else "",
    )
