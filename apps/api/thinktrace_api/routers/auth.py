"""Sign-up, sign-in, sign-out, e-mail verification and password reset (section 6, Auth).

Every route that changes state needs the CSRF token (auth/csrf.py) and writes an audit entry
without passwords or tokens. Sign-in failures look the same whether the e-mail or the password
was wrong, and password-reset requests always get the same answer. Sign-up does say that an
address has an account, because the person signing up needs to know; it is limited to a few
tries an hour. Changing a name or an address is in routers/profile.py.
"""

from __future__ import annotations

import unicodedata
import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Request, Response
from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, model_validator
from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api import audit
from thinktrace_api.activity import is_known_zone
from thinktrace_api.auth import rate_limit as limits
from thinktrace_api.auth.csrf import csrf_cookie_name, csrf_token_valid, new_csrf_token, set_csrf_cookie
from thinktrace_api.auth.passwords import MAX_LENGTH, MIN_LENGTH, hash_password, verify_password
from thinktrace_api.auth.sessions import (
    clear_session_cookie,
    client_ip,
    create_session,
    now,
    revoke_all,
    revoke_token,
    session_token,
    set_session_cookie,
)
from thinktrace_api.auth.tokens import cancel_tokens, issue_token, use_token
from thinktrace_api.config import Settings, SignupMode
from thinktrace_api.db import DbSession
from thinktrace_api.deps import AppMailer, AppSettings
from thinktrace_api.errors import AppError
from thinktrace_api.flags import Flags, load_flags
from thinktrace_api.legal import check_version
from thinktrace_api.mailer import Email, need_email, send_quietly
from thinktrace_api.models import AuthSession, Consent, GoogleAccount, Invite, User, UserSettings
from thinktrace_api.security import email_hash, ip_hash, sha256_hex
from thinktrace_api.viewer import SignedIn, Viewer

router = APIRouter(prefix="/auth", tags=["auth"])

Password = Annotated[str, Field(min_length=MIN_LENGTH, max_length=MAX_LENGTH)]
TokenText = Annotated[str, Field(min_length=1, max_length=128)]
MAX_EMAIL_LENGTH = 254


def clean_name(value: str) -> str:
    value = " ".join(value.split())
    if not value or any(unicodedata.category(ch).startswith("C") for ch in value):
        raise ValueError("The name contains characters that cannot be shown")
    return value


DisplayName = Annotated[str, Field(min_length=1, max_length=60), AfterValidator(clean_name)]


def _known_or_none(value: str | None) -> str | None:
    return value if value is not None and is_known_zone(value) else None


# The browser's time zone, so that the learner's day starts at their midnight from the first day on,
# also when they skip onboarding. A browser may name one this server does not know: that is no
# reason to refuse an account.
SignupZone = Annotated[str | None, Field(max_length=64), AfterValidator(_known_or_none)]


class CsrfOut(BaseModel):
    csrf_token: str


class UserOut(BaseModel):
    id: uuid.UUID
    email: str
    display_name: str
    role: str
    email_verified: bool
    # False for somebody who only signs in with Google.
    has_password: bool
    created_at: datetime
    # Whether /audio will play for this user (admins, testers, or everyone when audio is public).
    can_play_audio: bool


class RegisterIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr = Field(max_length=MAX_EMAIL_LENGTH)
    password: Password
    display_name: DisplayName
    # The version of the terms and privacy notice the person accepted.
    terms_version: str = Field(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9._-]+$")
    invite_code: str | None = Field(default=None, min_length=1, max_length=100)
    timezone: SignupZone = None

    @model_validator(mode="after")
    def _password_is_not_the_email(self) -> RegisterIn:
        if self.password.strip().lower() == str(self.email).lower():
            raise ValueError("The password cannot be your e-mail address")
        return self


class LoginIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=3, max_length=MAX_EMAIL_LENGTH)
    password: str = Field(min_length=1, max_length=MAX_LENGTH)


class TokenIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: TokenText


class ResetRequestIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=3, max_length=MAX_EMAIL_LENGTH)


class ResetIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: TokenText
    password: Password


class Accepted(BaseModel):
    message: str


class Verified(BaseModel):
    email_verified: bool


def user_out(user: User, flags: Flags) -> UserOut:
    viewer = Viewer(
        user_id=user.id, email=user.email, role=user.role, email_verified=user.email_verified_at is not None
    )
    return UserOut(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        role=user.role,
        email_verified=user.email_verified_at is not None,
        has_password=user.password_hash is not None,
        created_at=user.created_at,
        can_play_audio=flags.can_play_audio(viewer),
    )


def greeting(user: User) -> str:
    """With the name only when the address is known to be theirs. Otherwise a stranger could sign
    up with somebody's address and have us send them words of the stranger's choice."""
    return f"Hi {user.display_name}," if user.email_verified_at is not None else "Hello,"


def verification_email(settings: Settings, user: User, token: str) -> Email:
    link = f"{settings.web_origin}/verify#token={token}"
    return Email(
        to=user.email,
        subject="Confirm your e-mail for ThinkTrace",
        text=(
            f"{greeting(user)}\n\n"
            "Confirm your e-mail address by opening this link within 30 minutes:\n"
            f"{link}\n\n"
            "If you did not create a ThinkTrace account, you can ignore this e-mail."
        ),
    )


def _reset_email(settings: Settings, user: User, token: str) -> Email:
    link = f"{settings.web_origin}/reset/confirm#token={token}"
    return Email(
        to=user.email,
        subject="Reset your ThinkTrace password",
        text=(
            f"{greeting(user)}\n\n"
            "Choose a new password by opening this link within 30 minutes:\n"
            f"{link}\n\n"
            "If you did not ask for this, ignore this e-mail; your password stays the same."
        ),
    )


async def consume_invite(db: AsyncSession, code: str | None) -> None:
    if not code:
        raise AppError(403, "invite_required", "Sign-up needs an invite code right now.")
    used = await db.scalar(
        update(Invite)
        .where(
            Invite.code_hash == sha256_hex(code.strip()),
            Invite.uses < Invite.max_uses,
            (Invite.expires_at.is_(None)) | (Invite.expires_at > now()),
        )
        .values(uses=Invite.uses + 1)
        .returning(Invite.id)
    )
    if used is None:
        raise AppError(403, "invite_invalid", "This invite code is not valid or has been used up.")


def new_settings(user_id: uuid.UUID, zone: str | None) -> UserSettings:
    return UserSettings(user_id=user_id) if zone is None else UserSettings(user_id=user_id, timezone=zone)


def add_consents(db: AsyncSession, user_id: uuid.UUID, terms_version: str) -> None:
    for kind in ("terms", "privacy"):
        db.add(Consent(user_id=user_id, kind=kind, version=terms_version))


async def unchanged_since(db: AsyncSession, user: User) -> bool:
    """Whether the account still has the password and the status that were just checked, and hold
    it so. Checking takes a moment on purpose, and a password reset or a suspension in that moment
    ends every sign-in: one more must not slip in behind it."""
    held = (
        await db.execute(
            select(User.password_hash, User.status).where(User.id == user.id).with_for_update(key_share=True)
        )
    ).first()
    return held is not None and (held.password_hash, held.status) == (user.password_hash, user.status)


async def start_session(db: AsyncSession, settings: Settings, request: Request, user: User) -> tuple[str, AuthSession]:
    """Sign the user in on this browser; the caller commits and sets the cookie."""
    old = session_token(request, settings)
    if old:
        await revoke_token(db, old)  # never carry a session over a sign-in
    user.last_login_at = now()
    return await create_session(db, settings, user.id, request)


@router.get("/csrf", response_model=CsrfOut)
async def get_csrf(request: Request, response: Response, settings: AppSettings) -> CsrfOut:
    """The token to send in X-CSRF-Token with every POST, PUT, PATCH and DELETE."""
    token = request.cookies.get(csrf_cookie_name(settings))
    if token is None or not csrf_token_valid(settings, token):
        token = new_csrf_token(settings)
    set_csrf_cookie(response, settings, token)
    return CsrfOut(csrf_token=token)


@router.post("/register", response_model=UserOut, status_code=201)
async def register(
    body: RegisterIn,
    request: Request,
    response: Response,
    background: BackgroundTasks,
    db: DbSession,
    settings: AppSettings,
    mailer: AppMailer,
) -> UserOut:
    check_version("terms", body.terms_version)
    await limits.count_and_check(db, settings, (limits.REGISTER_PER_IP, client_ip(request)))
    flags = await load_flags(db, settings)
    if flags.signup_mode is SignupMode.CLOSED:
        raise AppError(403, "signup_closed", "Sign-up is closed at the moment.")
    if flags.signup_mode is SignupMode.INVITE:
        await consume_invite(db, body.invite_code)
    email = str(body.email)
    if await db.scalar(select(User.id).where(User.email == email)) is not None:
        raise AppError(409, "email_taken", "An account with this e-mail already exists. Sign in instead.")

    user = User(email=email, password_hash=await hash_password(body.password), display_name=body.display_name)
    db.add(user)
    try:
        await db.flush()
    except IntegrityError:  # the same e-mail registered a moment ago
        raise AppError(409, "email_taken", "An account with this e-mail already exists. Sign in instead.") from None
    db.add(new_settings(user.id, body.timezone))
    add_consents(db, user.id, body.terms_version)
    token, session = await start_session(db, settings, request, user)
    verify_token = await issue_token(db, user.id, "verify") if settings.sends_email else None
    audit.record(
        db,
        "auth.register",
        actor_id=user.id,
        target_type="user",
        target_id=user.id,
        details={"ip": ip_hash(settings, client_ip(request)), "signup_mode": flags.signup_mode.value},
    )
    await db.commit()
    await db.refresh(user)
    set_session_cookie(response, settings, token, session.expires_at)
    if verify_token is not None:
        background.add_task(send_quietly, mailer, verification_email(settings, user, verify_token))
    return user_out(user, flags)


@router.post("/login", response_model=UserOut)
async def login(body: LoginIn, request: Request, response: Response, db: DbSession, settings: AppSettings) -> UserOut:
    ip = client_ip(request)
    await limits.count_and_check(db, settings, (limits.LOGIN_PER_IP, ip), (limits.LOGIN_PER_EMAIL, body.email))
    user = await db.scalar(select(User).where(User.email == body.email.strip(), User.status != "deleted"))
    matches, new_hash = await verify_password(user.password_hash if user else None, body.password)
    details = {"ip": ip_hash(settings, ip)}
    if user is None:
        details |= {"reason": "unknown_email", "email": email_hash(settings, body.email)}
        audit.record(db, "auth.login_failed", details=details)
        await db.commit()
        raise AppError(401, "invalid_credentials", "The e-mail or password is not right.")
    if not matches:
        audit.record(
            db,
            "auth.login_failed",
            target_type="user",
            target_id=user.id,
            details=details | {"reason": "wrong_password"},
        )
        await db.commit()
        raise AppError(401, "invalid_credentials", "The e-mail or password is not right.")
    if user.status != "active":
        # Only reached with the right password, so this tells the owner nothing new.
        audit.record(
            db, "auth.login_failed", target_type="user", target_id=user.id, details=details | {"reason": "suspended"}
        )
        await db.commit()
        raise AppError(403, "account_suspended", "This account is suspended. Contact the site owner.")

    if not await unchanged_since(db, user):
        raise AppError(401, "invalid_credentials", "The e-mail or password is not right.")
    if new_hash is not None:
        user.password_hash = new_hash
    token, session = await start_session(db, settings, request, user)
    audit.record(db, "auth.login", actor_id=user.id, target_type="user", target_id=user.id, details=details)
    await db.commit()
    set_session_cookie(response, settings, token, session.expires_at)
    return user_out(user, await load_flags(db, settings))


@router.post("/logout", status_code=204)
async def logout(request: Request, response: Response, db: DbSession, settings: AppSettings) -> None:
    token = session_token(request, settings)
    if token:
        session = await revoke_token(db, token)
        if session is not None:
            audit.record(db, "auth.logout", actor_id=session.user_id, target_type="user", target_id=session.user_id)
        await db.commit()
    clear_session_cookie(response, settings)


@router.get("/me", response_model=UserOut, responses={401: {"description": "Not signed in"}})
async def me(request: Request, response: Response, viewer: SignedIn, db: DbSession, settings: AppSettings) -> UserOut:
    """The signed-in user, and whether audio plays for them."""
    user = await db.get(User, viewer.user_id)
    if user is None:
        raise AppError(401, message="Sign in to use this.")
    token = session_token(request, settings)
    session = await db.get(AuthSession, viewer.session_id) if viewer.session_id else None
    if token and session is not None:
        # Re-send the cookie so the browser's expiry slides along with the server's.
        set_session_cookie(response, settings, token, session.expires_at)
    return user_out(user, await load_flags(db, settings))


@router.post("/verify-email", response_model=Verified)
async def verify_email(body: TokenIn, request: Request, db: DbSession, settings: AppSettings) -> Verified:
    await limits.count_and_check(db, settings, (limits.TOKEN_PER_IP, client_ip(request)))
    token = await use_token(db, body.token, "verify")
    user = await db.get(User, token.user_id) if token else None
    if token is None or user is None:
        raise AppError(400, "invalid_token", "This link has expired or was already used. Ask for a new one.")
    if user.email_verified_at is None:
        user.email_verified_at = now()
    audit.record(db, "auth.email_verified", actor_id=user.id, target_type="user", target_id=user.id)
    await db.commit()
    return Verified(email_verified=True)


@router.post("/request-verification", response_model=Accepted, status_code=202)
async def request_verification(
    viewer: SignedIn, background: BackgroundTasks, db: DbSession, settings: AppSettings, mailer: AppMailer
) -> Accepted:
    """Send a new verification link to the signed-in user."""
    need_email(settings)
    user_id = viewer.user_id
    if user_id is None:  # SignedIn guarantees this; checked for the type
        raise AppError(401)
    await limits.count_and_check(db, settings, (limits.VERIFY_EMAIL_PER_USER, str(user_id)))
    user = await db.get(User, user_id)
    if user is not None and user.email_verified_at is None:
        token = await issue_token(db, user.id, "verify")
        await db.commit()
        background.add_task(send_quietly, mailer, verification_email(settings, user, token))
    return Accepted(message="If your address still needs confirming, a new link is on its way.")


@router.post("/request-reset", response_model=Accepted, status_code=202)
async def request_reset(
    body: ResetRequestIn,
    request: Request,
    background: BackgroundTasks,
    db: DbSession,
    settings: AppSettings,
    mailer: AppMailer,
) -> Accepted:
    need_email(settings)
    ip = client_ip(request)
    await limits.count_and_check(db, settings, (limits.RESET_PER_IP, ip), (limits.RESET_PER_EMAIL, body.email))
    user = await db.scalar(select(User).where(User.email == body.email.strip(), User.status == "active"))
    if user is not None:
        token = await issue_token(db, user.id, "reset")
        audit.record(
            db, "auth.reset_requested", target_type="user", target_id=user.id, details={"ip": ip_hash(settings, ip)}
        )
        await db.commit()
        background.add_task(send_quietly, mailer, _reset_email(settings, user, token))
    return Accepted(message="If an account uses that address, a link to reset the password is on its way.")


@router.post("/reset-password", status_code=204)
async def reset_password(
    body: ResetIn, request: Request, response: Response, db: DbSession, settings: AppSettings
) -> None:
    """Set a new password with an e-mailed token. Signs the user out everywhere."""
    await limits.count_and_check(db, settings, (limits.TOKEN_PER_IP, client_ip(request)))
    token = await use_token(db, body.token, "reset")
    # Held until the end, so that no sign-in with the old password can begin meanwhile.
    user = await db.get(User, token.user_id, with_for_update={"key_share": True}) if token else None
    if token is None or user is None:
        raise AppError(400, "invalid_token", "This link has expired or was already used. Ask for a new one.")
    if body.password.strip().lower() == user.email.lower():
        raise AppError(422, "weak_password", "The password cannot be your e-mail address.")
    if user.password_hash is not None or user.email_verified_at is None:
        # Whoever knew the old password, or signed up with an address that is not theirs, may have
        # connected their own Google account. Its owner connects theirs again with the new password.
        await db.execute(delete(GoogleAccount).where(GoogleAccount.user_id == user.id))
    user.password_hash = await hash_password(body.password)
    if user.email_verified_at is None:
        user.email_verified_at = now()  # the link proved the address
    await cancel_tokens(db, user.id, "reset")
    # Whoever knew the old password may have asked to move the account to their own address.
    await cancel_tokens(db, user.id, "change_email")
    await revoke_all(db, user.id)
    audit.record(
        db,
        "auth.password_reset",
        actor_id=user.id,
        target_type="user",
        target_id=user.id,
        details={"ip": ip_hash(settings, client_ip(request))},
    )
    await db.commit()
    clear_session_cookie(response, settings)
