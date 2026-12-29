"""Settings, read from the environment and an optional repo-root `.env` file.

Every variable in the repo-root `.env.example` that the website uses is a field here. Unknown
variables (such as the audio tooling's key) are ignored, never read. Staging and production
refuse to start when a required setting is missing or unsafe; development has safe local
defaults so `pnpm dev` works without a `.env` file.
"""

from __future__ import annotations

import re
import secrets
from enum import StrEnum
from functools import lru_cache
from ipaddress import ip_network
from pathlib import Path
from typing import Annotated, Literal

from pydantic import EmailStr, Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

# apps/api/thinktrace_api/config.py -> repo root. In a container there is no repo root and no
# .env file; pydantic-settings skips a missing file, and the environment is used instead.
REPO_ROOT = Path(__file__).resolve().parents[3]

MIN_SESSION_SECRET_LENGTH = 32


class Environment(StrEnum):
    DEVELOPMENT = "development"
    TEST = "test"
    STAGING = "staging"
    PRODUCTION = "production"


class SignupMode(StrEnum):
    OPEN = "open"
    INVITE = "invite"
    CLOSED = "closed"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        # A refused setting is named in the log, but what was given is not: it may be a secret.
        hide_input_in_errors=True,
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
    )

    app_env: Environment = Environment.DEVELOPMENT

    # Server
    api_host: str = "127.0.0.1"
    api_port: int = Field(default=8765, ge=1, le=65535)
    web_origin: str = "http://127.0.0.1:5173"
    allowed_hosts: Annotated[list[str], NoDecode] = ["127.0.0.1", "localhost"]
    max_body_bytes: int = Field(default=1_048_576, ge=1024)
    # Addresses of the proxies in front of the API, as IPs or networks. Only these may say who the
    # visitor is (X-Forwarded-For); sign-in limits count by that address.
    trusted_proxies: Annotated[list[str], NoDecode] = ["127.0.0.1"]
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    log_tracebacks: bool | None = None  # None: on in development and test, off elsewhere

    # Database (used from Step 2)
    database_url: SecretStr | None = None

    # Accounts
    session_secret: SecretStr | None = None
    signup_mode: SignupMode = SignupMode.OPEN
    # Days a sign-in lasts without use; each visit extends it (sliding expiry).
    session_days: int = Field(default=30, ge=1, le=365)
    # Send cookies over https only. None: on in staging and production, off locally (http).
    cookie_secure: bool | None = None

    # Whether administrators must give a code from their phone before the admin pages open. None:
    # yes in staging and production. Whoever has turned it on is asked in any case.
    admin_second_step: bool | None = None

    # "Continue with Google": both from the project's page in the Google Cloud console. Without
    # them the button is not shown and the routes answer 404.
    google_client_id: str | None = None
    google_client_secret: SecretStr | None = None
    # For tests only: a stand-in for Google on this computer (tests/google_server.py).
    google_stand_in: str | None = None

    # Files
    storage_backend: Literal["local", "s3"] = "local"
    storage_local_dir: Path = Path(".local/storage")
    s3_endpoint: str | None = None
    s3_bucket: str | None = None
    # "auto" suits Cloudflare R2; Amazon S3 and some others need their own, such as eu-west-1.
    s3_region: str = "auto"
    s3_access_key: SecretStr | None = None
    s3_secret_key: SecretStr | None = None

    # Recordings: how much audio each learner may keep, in MB.
    recording_quota_mb: int = Field(default=500, ge=1)
    # Practice sessions: what one session, and all of a learner's sessions together, may store
    # (events only; recordings have their own quota), and how many may be open at once.
    session_max_events: int = Field(default=20_000, ge=100)
    session_quota_mb: int = Field(default=20, ge=1)
    practice_quota_mb: int = Field(default=200, ge=1)
    max_open_sessions: int = Field(default=20, ge=1)
    # Run background jobs inside the API process. None: yes in development, so nothing else has
    # to be started; elsewhere `thinktrace-api worker` runs on its own.
    worker_in_api: bool | None = None

    # Turning recordings into text (the TRANSCRIPTION switch): a model's name or folder, where it
    # runs ("auto": a graphics chip it can use, or else the CPU), the CPU threads it may use, and how
    # many minutes of recordings each learner may have done in a day.
    speech_model: str = "small.en"
    speech_device: Literal["auto", "cpu", "mps", "cuda"] = "auto"
    speech_threads: int = Field(default=4, ge=1, le=64)
    transcription_minutes_per_day: int = Field(default=60, ge=1)

    # How many days the security log is kept: sign-ins and failed tries, and everything else (what
    # admins did, changes to accounts). The privacy notice names both; change it there as well.
    signin_log_days: int = Field(default=90, ge=1, le=3650)
    admin_log_days: int = Field(default=365, ge=1, le=3650)

    # Email
    # "none": the site sends nothing and says so (docs/HOSTING.md); passwords cannot be reset.
    email_backend: Literal["console", "provider", "none"] = "console"
    email_from: str = "ThinkTrace <no-reply@thinktrace.invalid>"
    # Where the console backend writes each email as a file (development only).
    email_outbox_dir: Path = Path(".local/outbox")
    # The provider backend sends over SMTP, which every e-mail service offers. Port 465 is
    # encrypted from the start; any other port must switch to encryption before signing in.
    smtp_host: str | None = None
    smtp_port: int = Field(default=587, ge=1, le=65535)
    smtp_username: str | None = None
    smtp_password: SecretStr | None = None
    # Who gets an e-mail when something breaks (alerts.py). None: nobody; errors are only logged.
    alert_email: EmailStr | None = None

    # Feature switches
    audio_public: bool = True
    # On by itself this does nothing: a server without the speech model says so, and a learner's
    # recording is only read after they agree to it.
    transcription_enabled: bool = True

    @field_validator("allowed_hosts", "trusted_proxies", mode="before")
    @classmethod
    def _split_hosts(cls, value: object) -> object:
        if isinstance(value, str):
            return [host.strip() for host in value.split(",") if host.strip()]
        return value

    @field_validator("trusted_proxies")
    @classmethod
    def _proxies_are_addresses(cls, value: list[str]) -> list[str]:
        # "*" would believe whatever a visitor writes in X-Forwarded-For, so anyone could get
        # around the sign-in limits by making up addresses.
        for proxy in value:
            try:
                network = ip_network(proxy)
            except ValueError:
                raise ValueError(f"TRUSTED_PROXIES: {proxy!r} is not an IP address or network") from None
            if network.prefixlen == 0:
                raise ValueError("TRUSTED_PROXIES cannot trust every address")
        return value

    @field_validator("web_origin")
    @classmethod
    def _origin_has_no_path(cls, value: str) -> str:
        value = value.rstrip("/")
        scheme, sep, rest = value.partition("://")
        if scheme not in {"http", "https"} or not sep or not rest or "/" in rest:
            raise ValueError("WEB_ORIGIN must look like https://example.com (scheme and host, no path)")
        return value

    @field_validator(
        "database_url",
        "session_secret",
        "google_client_id",
        "google_client_secret",
        "google_stand_in",
        "s3_endpoint",
        "s3_bucket",
        "s3_access_key",
        "s3_secret_key",
        "smtp_host",
        "smtp_username",
        "smtp_password",
        "alert_email",
        "log_tracebacks",
        "cookie_secure",
        "admin_second_step",
        "worker_in_api",
        mode="before",
    )
    @classmethod
    def _empty_is_unset(cls, value: object) -> object:
        # .env.example leaves some values as `NAME=`; treat that as "not set", not as an empty value.
        return None if value == "" else value

    @field_validator("google_stand_in")
    @classmethod
    def _stand_in_is_on_this_computer(cls, value: str | None) -> str | None:
        # Whoever answers there decides who is signed in.
        if value is not None and not re.fullmatch(r"http://127\.0\.0\.1:\d{1,5}", value):
            raise ValueError("GOOGLE_STAND_IN must look like http://127.0.0.1:8767")
        return value

    @model_validator(mode="after")
    def _check_deployed_settings(self) -> Settings:
        if not self.is_deployed:
            return self
        problems: list[str] = []
        if self.database_url is None:
            problems.append("DATABASE_URL is required")
        if self.session_secret is None or len(self.session_secret.get_secret_value()) < MIN_SESSION_SECRET_LENGTH:
            problems.append(f"SESSION_SECRET must be set and at least {MIN_SESSION_SECRET_LENGTH} characters")
        if not self.web_origin.startswith("https://"):
            problems.append("WEB_ORIGIN must use https")
        if not self.allowed_hosts or any(host in {"*", "127.0.0.1", "localhost"} for host in self.allowed_hosts):
            problems.append("ALLOWED_HOSTS must list the public API host names (no wildcard or localhost)")
        if self.storage_backend == "s3" and not all(
            (self.s3_endpoint, self.s3_bucket, self.s3_access_key, self.s3_secret_key)
        ):
            problems.append("STORAGE_BACKEND=s3 needs S3_ENDPOINT, S3_BUCKET, S3_ACCESS_KEY and S3_SECRET_KEY")
        if self.storage_backend == "local":
            problems.append("STORAGE_BACKEND must be s3 outside development")
        if self.cookie_secure is False:
            problems.append("COOKIE_SECURE cannot be false in staging or production")
        if self.email_backend == "console":
            problems.append("EMAIL_BACKEND=console only prints emails; use a provider outside development")
        elif self.sends_email and not all((self.smtp_host, self.smtp_username, self.smtp_password)):
            problems.append("EMAIL_BACKEND=provider needs SMTP_HOST, SMTP_USERNAME and SMTP_PASSWORD")
        if self.sends_email and self.email_from.rstrip(">").endswith(".invalid"):
            problems.append("EMAIL_FROM must be an address on a domain you own")
        if (self.google_client_id is None) != (self.google_client_secret is None):
            problems.append("GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET go together: set both or neither")
        if self.google_stand_in is not None:
            problems.append("GOOGLE_STAND_IN is only for tests")
        if self.s3_endpoint is not None and not self.s3_endpoint.startswith("https://"):
            problems.append("S3_ENDPOINT must use https")
        if problems:
            raise ValueError(f"settings are not safe for {self.app_env.value}: " + "; ".join(problems))
        return self

    @property
    def is_deployed(self) -> bool:
        return self.app_env in {Environment.STAGING, Environment.PRODUCTION}

    @property
    def secure_cookies(self) -> bool:
        return self.cookie_secure if self.cookie_secure is not None else self.is_deployed

    @property
    def admins_need_second_step(self) -> bool:
        return self.admin_second_step if self.admin_second_step is not None else self.is_deployed

    @property
    def google_sign_in(self) -> bool:
        return self.google_client_id is not None and self.google_client_secret is not None

    @property
    def sends_email(self) -> bool:
        return self.email_backend != "none"

    @property
    def runs_worker(self) -> bool:
        return self.worker_in_api if self.worker_in_api is not None else self.app_env is Environment.DEVELOPMENT

    @property
    def docs_enabled(self) -> bool:
        # A deployed site is open to anyone, staging too.
        return self.app_env not in (Environment.STAGING, Environment.PRODUCTION)

    @property
    def tracebacks_in_logs(self) -> bool:
        if self.log_tracebacks is not None:
            return self.log_tracebacks
        return self.app_env in {Environment.DEVELOPMENT, Environment.TEST}

    def session_secret_value(self) -> str:
        """The configured secret, or a random one per process in development and test.

        A random secret means sessions do not survive a restart, which is fine locally.
        Deployed environments cannot get here without a real secret (see the validator).
        """
        if self.session_secret is not None:
            return self.session_secret.get_secret_value()
        return _process_secret()

    def storage_root(self) -> Path:
        """STORAGE_LOCAL_DIR as an absolute path; relative paths are taken from the repo root,
        so the API and the CLI agree whichever folder they run from."""
        root = self.storage_local_dir.expanduser()
        return root if root.is_absolute() else REPO_ROOT / root

    def outbox_root(self) -> Path:
        """EMAIL_OUTBOX_DIR as an absolute path (relative paths are taken from the repo root)."""
        root = self.email_outbox_dir.expanduser()
        return root if root.is_absolute() else REPO_ROOT / root

    def redacted(self) -> dict[str, object]:
        """All settings with secrets hidden, for `thinktrace-api show-config`."""
        out: dict[str, object] = {}
        for name, value in self.model_dump().items():
            if isinstance(value, SecretStr):
                out[name] = "set (hidden)"
            elif isinstance(value, StrEnum):
                out[name] = value.value
            elif isinstance(value, Path):
                out[name] = str(value)
            else:
                out[name] = value
        return out


@lru_cache(maxsize=1)
def _process_secret() -> str:
    return secrets.token_urlsafe(48)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
