from __future__ import annotations

from typing import Any

import pytest
from pydantic import ValidationError

from tests.conftest import make_settings
from thinktrace_api.config import Environment, Settings

SAFE_DEPLOYED: dict[str, Any] = {
    "web_origin": "https://thinktrace.example",
    "allowed_hosts": "api.thinktrace.example",
    "database_url": "postgresql://db/x",
    "session_secret": "s" * 40,
    "storage_backend": "s3",
    "s3_endpoint": "https://s3.example",
    "s3_bucket": "b",
    "s3_access_key": "a",
    "s3_secret_key": "k",
    "email_backend": "provider",
}


def test_development_defaults_need_no_env_file() -> None:
    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    assert settings.app_env is Environment.DEVELOPMENT
    assert settings.api_port == 8765
    assert settings.audio_public is False
    assert settings.docs_enabled


def test_reads_environment_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUDIO_PUBLIC", "true")
    monkeypatch.setenv("ALLOWED_HOSTS", "a.example, b.example")
    monkeypatch.setenv("SIGNUP_MODE", "invite")
    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    assert settings.audio_public is True
    assert settings.allowed_hosts == ["a.example", "b.example"]
    assert settings.signup_mode.value == "invite"


def test_ignores_unrelated_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ELEVENLABS_API_KEY", "should-never-be-read")
    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    assert "should-never-be-read" not in repr(settings.model_dump())


def test_empty_secret_counts_as_unset() -> None:
    assert make_settings(session_secret="", database_url="").session_secret is None


@pytest.mark.parametrize("origin", ["127.0.0.1:5173", "http://x/path", "ftp://x", "http://"])
def test_web_origin_must_be_scheme_and_host(origin: str) -> None:
    with pytest.raises(ValidationError):
        make_settings(web_origin=origin)


@pytest.mark.parametrize("env", ["staging", "production"])
def test_deployed_settings_accept_a_complete_config(env: str) -> None:
    settings = make_settings(app_env=env, **SAFE_DEPLOYED)
    assert settings.is_deployed
    assert settings.docs_enabled is (env == "staging")
    assert settings.tracebacks_in_logs is False


@pytest.mark.parametrize(
    ("override", "problem"),
    [
        ({"database_url": None}, "DATABASE_URL"),
        ({"session_secret": "short"}, "SESSION_SECRET"),
        ({"web_origin": "http://thinktrace.example"}, "https"),
        ({"allowed_hosts": "localhost"}, "ALLOWED_HOSTS"),
        ({"allowed_hosts": "*"}, "ALLOWED_HOSTS"),
        ({"storage_backend": "local"}, "STORAGE_BACKEND"),
        ({"s3_bucket": None}, "S3_BUCKET"),
        ({"email_backend": "console"}, "EMAIL_BACKEND"),
        ({"cookie_secure": False}, "COOKIE_SECURE"),
    ],
)
def test_deployed_settings_fail_fast(override: dict[str, Any], problem: str) -> None:
    with pytest.raises(ValidationError, match=problem):
        make_settings(app_env="production", **{**SAFE_DEPLOYED, **override})


def test_redacted_hides_secrets() -> None:
    settings = make_settings(session_secret="x" * 40, database_url="postgresql://u:pw@db/x")
    shown = repr(settings.redacted())
    assert "x" * 40 not in shown and "pw@db" not in shown
    assert settings.redacted()["session_secret"] == "set (hidden)"


def test_dev_session_secret_is_random_but_stable_per_process() -> None:
    settings = make_settings()
    assert settings.session_secret_value() == make_settings().session_secret_value()
    assert len(settings.session_secret_value()) >= 32


def test_docs_disabled_in_production() -> None:
    assert make_settings(app_env="production", **SAFE_DEPLOYED).docs_enabled is False


def test_env_example_is_a_valid_development_config() -> None:
    # Copying .env.example to .env must give a working local setup.
    from thinktrace_api.config import REPO_ROOT

    settings = Settings(_env_file=REPO_ROOT / ".env.example")  # type: ignore[call-arg]
    assert settings.app_env is Environment.DEVELOPMENT
    assert settings.log_tracebacks is None
    assert settings.allowed_hosts == ["127.0.0.1", "localhost"]


def test_env_example_lists_every_setting() -> None:
    from thinktrace_api.config import REPO_ROOT

    names = {
        line.split("=", 1)[0]
        for line in (REPO_ROOT / ".env.example").read_text().splitlines()
        if "=" in line and not line.startswith("#")
    }
    assert {field.upper() for field in Settings.model_fields} <= names


def test_cookies_are_secure_when_deployed_unless_set_locally() -> None:
    assert make_settings().secure_cookies is False
    assert make_settings(cookie_secure=True).secure_cookies is True
    assert make_settings(cookie_secure="").cookie_secure is None
    assert make_settings(app_env="production", **SAFE_DEPLOYED).secure_cookies is True


def test_relative_outbox_folder_is_taken_from_the_repo_root() -> None:
    from thinktrace_api.config import REPO_ROOT

    assert make_settings().outbox_root() == REPO_ROOT / ".local/outbox"
