"""Continue with Google: /auth/google.

1. POST /start gives the address at Google, and leaves a signed cookie that says which sign-in
   this browser has begun.
2. Google sends the browser to GET /callback. It goes on only with that same browser's cookie,
   once. It asks Google who this is (auth/google.py), then either signs them in or leaves a second
   signed cookie with what Google said, and sends them to /google on the website.
3. There, somebody new agrees to the terms (POST /signup), and somebody whose address already has
   an account types its password (POST /link). GET /pending says which of the two it is.

An account is found by Google's number for the person, never by the address alone: otherwise
whoever gets hold of an address later would get the account with it.
"""

from __future__ import annotations

import hmac
import logging
import uuid
from typing import Annotated, Literal
from urllib.parse import quote

from fastapi import APIRouter, BackgroundTasks, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api import audit
from thinktrace_api.auth import google
from thinktrace_api.auth import rate_limit as limits
from thinktrace_api.auth.passwords import MAX_LENGTH, verify_password
from thinktrace_api.auth.sealed import seal, unseal
from thinktrace_api.auth.sessions import SECURE_PREFIX, client_ip, now, set_session_cookie
from thinktrace_api.auth.tokens import issue_token
from thinktrace_api.config import Settings, SignupMode
from thinktrace_api.db import DbSession
from thinktrace_api.deps import AppMailer, AppSettings
from thinktrace_api.errors import AppError
from thinktrace_api.flags import load_flags
from thinktrace_api.legal import check_version
from thinktrace_api.mailer import Email, send_quietly
from thinktrace_api.models import GoogleAccount, User
from thinktrace_api.routers.auth import (
    DisplayName,
    SignupZone,
    UserOut,
    add_consents,
    clean_name,
    consume_invite,
    new_settings,
    start_session,
    unchanged_since,
    user_out,
    verification_email,
)
from thinktrace_api.security import ip_hash, new_token

logger = logging.getLogger("thinktrace_api.google")

router = APIRouter(prefix="/auth/google", tags=["auth"])

CALLBACK_PATH = "/api/v1/auth/google/callback"
# The sign-in this browser has begun, and what Google said about somebody who is not done yet.
STARTED_COOKIE, STARTED_SECONDS = "tt_google", 10 * 60
PENDING_COOKIE, PENDING_SECONDS = "tt_google_pending", 30 * 60
MAX_NEXT = 1000
MAX_CODE = 2048
NAME_LENGTH = 60

# Why the website shows its sign-in page again: /login?google=<one of these>.
Problem = Literal["cancelled", "expired", "failed", "busy", "unverified", "closed", "suspended"]


class StartIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # The page on the website to go to afterwards.
    next: Annotated[str, Field(max_length=MAX_NEXT)] = "/"


class StartOut(BaseModel):
    url: str


class PendingOut(BaseModel):
    # "none": nothing is waiting, or it took too long.
    step: Literal["none", "signup", "link"]
    email: str | None = None
    # What Google calls them, to start with. They can change it.
    display_name: str | None = None


class GoogleSignupIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: DisplayName
    terms_version: str = Field(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9._-]+$")
    invite_code: str | None = Field(default=None, min_length=1, max_length=100)
    timezone: SignupZone = None


class GoogleLinkIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    password: str = Field(min_length=1, max_length=MAX_LENGTH)


def _need_google(settings: Settings) -> None:
    if not settings.google_sign_in:
        raise AppError(404, "google_off", "Signing in with Google is not available here.")


def _set_cookie(response: Response, settings: Settings, name: str, note: dict[str, str], seconds: int) -> None:
    response.set_cookie(
        _cookie_name(settings, name),
        seal(settings, name, note, lifetime_seconds=seconds),
        max_age=seconds,
        httponly=True,
        secure=settings.secure_cookies,
        samesite="lax",  # Google sends the browser back with a link, and Lax goes along with those
        path="/",
    )


def _cookie_name(settings: Settings, name: str) -> str:
    return SECURE_PREFIX + name if settings.secure_cookies else name


def _read_cookie(request: Request, settings: Settings, name: str) -> dict[str, str] | None:
    return unseal(settings, name, request.cookies.get(_cookie_name(settings, name)))


def _drop_cookie(response: Response, settings: Settings, name: str) -> None:
    response.delete_cookie(
        _cookie_name(settings, name), path="/", secure=settings.secure_cookies, httponly=True, samesite="lax"
    )


def redirect_uri(request: Request, settings: Settings) -> str:
    """This API's address for Google to send people back to, exactly as it is registered there.
    The host is one of ALLOWED_HOSTS (middleware.py)."""
    scheme = "https" if settings.is_deployed else request.url.scheme
    return f"{scheme}://{request.url.netloc}{CALLBACK_PATH}"


def clean_next(value: str) -> str:
    """A path on the website, or "/"."""
    fine = value.isascii() and value.isprintable() and "\\" not in value
    return value if fine and value.startswith("/") and not value.startswith("//") else "/"


def suggested_name(name: str) -> str:
    try:
        return clean_name(name)[:NAME_LENGTH].strip()
    except ValueError:
        return ""


@router.post("/start", response_model=StartOut)
async def start(body: StartIn, request: Request, response: Response, db: DbSession, settings: AppSettings) -> StartOut:
    """Begin a sign-in: the address at Google to send this browser to."""
    _need_google(settings)
    await limits.count_and_check(db, settings, (limits.GOOGLE_START_PER_IP, client_ip(request)))
    note = {"state": new_token(), "nonce": new_token(), "verifier": new_token(48), "next": clean_next(body.next)}
    _set_cookie(response, settings, STARTED_COOKIE, note, STARTED_SECONDS)
    return StartOut(
        url=google.sign_in_address(
            settings,
            redirect_uri=redirect_uri(request, settings),
            state=note["state"],
            nonce=note["nonce"],
            verifier=note["verifier"],
        )
    )


def _to_website(settings: Settings, path: str) -> RedirectResponse:
    answer = RedirectResponse(f"{settings.web_origin}{path}", status_code=303)
    _drop_cookie(answer, settings, STARTED_COOKIE)  # one try for each sign-in that was begun
    return answer


def _problem(settings: Settings, problem: Problem, next_page: str = "/") -> RedirectResponse:
    after = f"&next={quote(next_page, safe='')}" if next_page != "/" else ""
    return _to_website(settings, f"/login?google={problem}{after}")


@router.get("/callback", include_in_schema=False)
async def callback(request: Request, db: DbSession, settings: AppSettings) -> RedirectResponse:
    """Where Google sends people back to. They see this address in their browser, so every answer
    sends them on to a page of the website."""
    if not settings.google_sign_in:
        return _problem(settings, "failed")
    ip = client_ip(request)
    try:
        await limits.count_and_check(db, settings, (limits.GOOGLE_RETURN_PER_IP, ip))
    except limits.RateLimited:
        return _problem(settings, "busy")

    started = _read_cookie(request, settings, STARTED_COOKIE)
    state = request.query_params.get("state", "")
    if started is None or not hmac.compare_digest(started["state"].encode(), state.encode()):
        # Not begun in this browser, begun too long ago, or already used.
        return _problem(settings, "expired")
    next_page = started["next"]
    if request.query_params.get("error") == "access_denied":
        return _problem(settings, "cancelled", next_page)
    code = request.query_params.get("code", "")
    if not 0 < len(code) <= MAX_CODE:
        logger.warning("Google sent nobody back with a code")
        return _problem(settings, "failed", next_page)
    try:
        token = await google.fetch_id_token(
            settings, code=code, verifier=started["verifier"], redirect_uri=redirect_uri(request, settings)
        )
        person = google.check_id_token(settings, token, nonce=started["nonce"])
    except google.GoogleError as error:
        logger.warning("a sign-in with Google failed: %s", error)
        return _problem(settings, "failed", next_page)
    if not person.email_verified:
        return _problem(settings, "unverified", next_page)
    return await _continue_as(db, settings, request, person, next_page)


async def _continue_as(
    db: AsyncSession, settings: Settings, request: Request, person: google.GooglePerson, next_page: str
) -> RedirectResponse:
    details = {"ip": ip_hash(settings, client_ip(request)), "with": "google"}
    after = f"/google?next={quote(next_page, safe='')}"
    user = await db.scalar(
        select(User)
        .join(GoogleAccount, GoogleAccount.user_id == User.id)
        .where(GoogleAccount.subject == person.subject)
    )
    if user is not None:
        if user.status != "active":
            audit.record(
                db,
                "auth.login_failed",
                target_type="user",
                target_id=user.id,
                details=details | {"reason": "suspended"},
            )
            await db.commit()
            return _problem(settings, "suspended")
        token, session = await start_session(db, settings, request, user)
        audit.record(db, "auth.login", actor_id=user.id, target_type="user", target_id=user.id, details=details)
        await db.commit()
        answer = _to_website(settings, after)
        _drop_cookie(answer, settings, PENDING_COOKIE)
        set_session_cookie(answer, settings, token, session.expires_at)
        return answer

    known = await db.scalar(select(User.id).where(User.email == person.email))
    if known is None and (await load_flags(db, settings)).signup_mode is SignupMode.CLOSED:
        return _problem(settings, "closed")
    answer = _to_website(settings, after)
    note = {
        "step": "signup" if known is None else "link",
        "subject": person.subject,
        "email": person.email,
        "name": suggested_name(person.name),
        "theirs_now": "yes" if person.google_runs_mailbox else "",
    }
    _set_cookie(answer, settings, PENDING_COOKIE, note, PENDING_SECONDS)
    return answer


@router.get("/pending", response_model=PendingOut)
async def pending(request: Request, settings: AppSettings) -> PendingOut:
    """What is left to do after coming back from Google."""
    note = _read_cookie(request, settings, PENDING_COOKIE)
    if note is None or not settings.google_sign_in:
        return PendingOut(step="none")
    return PendingOut(
        step="link" if note["step"] == "link" else "signup", email=note["email"], display_name=note["name"]
    )


def _need_pending(request: Request, settings: Settings, step: str) -> dict[str, str]:
    _need_google(settings)
    note = _read_cookie(request, settings, PENDING_COOKIE)
    if note is None or note["step"] != step:
        raise AppError(400, "google_expired", "This took too long. Continue with Google again.")
    return note


async def _connect(db: AsyncSession, user_id: uuid.UUID, subject: str) -> None:
    db.add(GoogleAccount(subject=subject, user_id=user_id))
    try:
        await db.flush()
    except IntegrityError:  # connected in another tab, or this account has another Google account
        raise AppError(
            409, "google_taken", "This account or this Google account is already connected to another one."
        ) from None


@router.post("/signup", response_model=UserOut, status_code=201)
async def signup(
    body: GoogleSignupIn,
    request: Request,
    response: Response,
    background: BackgroundTasks,
    db: DbSession,
    settings: AppSettings,
    mailer: AppMailer,
) -> UserOut:
    """Create the account of somebody new, once they agree to the terms."""
    note = _need_pending(request, settings, "signup")
    check_version("terms", body.terms_version)
    await limits.count_and_check(db, settings, (limits.REGISTER_PER_IP, client_ip(request)))
    flags = await load_flags(db, settings)
    if flags.signup_mode is SignupMode.CLOSED:
        raise AppError(403, "signup_closed", "Sign-up is closed at the moment.")
    if flags.signup_mode is SignupMode.INVITE:
        await consume_invite(db, body.invite_code)

    theirs_now = bool(note["theirs_now"])
    user = User(email=note["email"], display_name=body.display_name, email_verified_at=now() if theirs_now else None)
    db.add(user)
    try:
        await db.flush()
    except IntegrityError:
        raise AppError(
            409, "email_taken", "An account with this e-mail already exists. Continue with Google again."
        ) from None
    await _connect(db, user.id, note["subject"])
    db.add(new_settings(user.id, body.timezone))
    add_consents(db, user.id, body.terms_version)
    token, session = await start_session(db, settings, request, user)
    verify_token = None if theirs_now or not settings.sends_email else await issue_token(db, user.id, "verify")
    audit.record(
        db,
        "auth.register",
        actor_id=user.id,
        target_type="user",
        target_id=user.id,
        details={
            "ip": ip_hash(settings, client_ip(request)),
            "signup_mode": flags.signup_mode.value,
            "with": "google",
        },
    )
    await db.commit()
    await db.refresh(user)
    set_session_cookie(response, settings, token, session.expires_at)
    _drop_cookie(response, settings, PENDING_COOKIE)
    if verify_token is not None:
        background.add_task(send_quietly, mailer, verification_email(settings, user, verify_token))
    return user_out(user, flags)


def _connected_email(settings: Settings, user: User) -> Email:
    return Email(
        to=user.email,
        subject="You can now sign in to ThinkTrace with Google",
        text=(
            f"Hi {user.display_name},\n\n"
            "Your ThinkTrace account is now connected to the Google account with this address. "
            "Your password still works too.\n\n"
            "If this was not you, choose a new password now, which signs everyone out:\n"
            f"{settings.web_origin}/reset"
        ),
    )


@router.post("/link", response_model=UserOut)
async def link(
    body: GoogleLinkIn,
    request: Request,
    response: Response,
    background: BackgroundTasks,
    db: DbSession,
    settings: AppSettings,
    mailer: AppMailer,
) -> UserOut:
    """Connect Google to the account that already has this address, once its password is typed."""
    note = _need_pending(request, settings, "link")
    ip = client_ip(request)
    # The same counts as signing in: this is one more place to try passwords.
    await limits.count_and_check(db, settings, (limits.LOGIN_PER_IP, ip), (limits.LOGIN_PER_EMAIL, note["email"]))
    user = await db.scalar(select(User).where(User.email == note["email"]))
    matches, new_hash = await verify_password(user.password_hash if user else None, body.password)
    details = {"ip": ip_hash(settings, ip), "with": "google"}
    if user is None or not matches or user.status != "active":
        reason = "wrong_password" if user is None or not matches else "suspended"
        audit.record(
            db,
            "auth.login_failed",
            target_type="user",
            target_id=user.id if user else None,
            details=details | {"reason": reason},
        )
        await db.commit()
        if reason == "suspended":
            raise AppError(403, "account_suspended", "This account is suspended. Contact the site owner.")
        raise AppError(403, "wrong_password", "The password is not right.")
    if not await unchanged_since(db, user):
        raise AppError(403, "wrong_password", "The password is not right.")
    await _connect(db, user.id, note["subject"])
    if new_hash is not None:
        user.password_hash = new_hash
    if note["theirs_now"] and user.email_verified_at is None:
        user.email_verified_at = now()
    token, session = await start_session(db, settings, request, user)
    for action in ("auth.google_connected", "auth.login"):
        audit.record(db, action, actor_id=user.id, target_type="user", target_id=user.id, details=details)
    await db.commit()
    set_session_cookie(response, settings, token, session.expires_at)
    _drop_cookie(response, settings, PENDING_COOKIE)
    background.add_task(send_quietly, mailer, _connected_email(settings, user))
    return user_out(user, await load_flags(db, settings))
