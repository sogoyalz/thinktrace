"""`thinktrace-api create-admin`, `reset-second-step` and `create-invite` against the test database.

These commands commit, so each test deletes what it made."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from argon2 import PasswordHasher
from sqlalchemy import Engine, create_engine, delete, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool
from typer.testing import CliRunner

from thinktrace_api.cli import cli
from thinktrace_api.config import get_settings
from thinktrace_api.db import normalise_url
from thinktrace_api.models import AuditEntry, AuthSession, Invite, RecoveryCode, SecondStep, User
from thinktrace_api.security import sha256_hex

runner = CliRunner()
PASSWORD = "a long admin passphrase"


@pytest.fixture
def engine(database_url: str, monkeypatch: pytest.MonkeyPatch) -> Iterator[Engine]:
    monkeypatch.setenv("DATABASE_URL", database_url)
    get_settings.cache_clear()
    engine = create_engine(normalise_url(database_url), poolclass=NullPool)
    yield engine
    with engine.begin() as conn:
        conn.execute(delete(AuditEntry))
        conn.execute(delete(Invite))
        conn.execute(delete(User).where(User.email.like("%@cli.example.com")))
    engine.dispose()
    get_settings.cache_clear()


def _user(engine: Engine, email: str) -> User | None:
    with Session(engine) as session:
        return session.scalar(select(User).where(User.email == email))


def _actions(engine: Engine) -> list[tuple[str, dict[str, object]]]:
    with Session(engine) as session:
        return [(e.action, e.details) for e in session.scalars(select(AuditEntry))]


def test_create_admin_asks_for_the_password_twice_and_never_prints_it(engine: Engine) -> None:
    result = runner.invoke(cli, ["create-admin", "--email", "Owner@CLI.example.com"], input=f"{PASSWORD}\n{PASSWORD}\n")
    assert result.exit_code == 0, result.output
    assert "Created the admin account" in result.output
    assert PASSWORD not in result.output
    user = _user(engine, "owner@cli.example.com")
    assert user is not None
    assert (user.role, user.status) == ("admin", "active")
    assert user.email_verified_at is not None
    assert user.password_hash is not None
    assert PasswordHasher().verify(user.password_hash, PASSWORD)
    assert _actions(engine) == [("admin.created", {"via": "command line"})]


def test_create_admin_refuses_a_short_password(engine: Engine) -> None:
    result = runner.invoke(cli, ["create-admin", "--email", "short@cli.example.com"], input="too short\ntoo short\n")
    assert result.exit_code == 2
    assert _user(engine, "short@cli.example.com") is None


def test_create_admin_refuses_a_bad_address(engine: Engine) -> None:
    result = runner.invoke(cli, ["create-admin", "--email", "not-an-email"])
    assert result.exit_code == 2
    assert "Not a valid e-mail address" in result.output


def test_create_admin_promotes_an_existing_account_without_a_password(engine: Engine) -> None:
    with Session(engine) as session:
        session.add(
            User(
                email="learner@cli.example.com",
                password_hash="kept",
                display_name="Learner",
                email_verified_at=datetime.now(UTC),
            )
        )
        session.commit()
    result = runner.invoke(cli, ["create-admin", "--email", "learner@cli.example.com"])
    assert result.exit_code == 0, result.output
    assert "it is now an admin" in result.output
    user = _user(engine, "learner@cli.example.com")
    assert user is not None and (user.role, user.password_hash) == ("admin", "kept")
    assert _actions(engine) == [("admin.role_changed", {"from": "learner", "to": "admin", "via": "command line"})]
    again = runner.invoke(cli, ["create-admin", "--email", "learner@cli.example.com"])
    assert "already an admin" in again.output
    assert len(_actions(engine)) == 1


def test_create_admin_does_not_promote_an_address_nobody_confirmed(engine: Engine) -> None:
    """Anyone can sign up with the owner's address before the owner does."""
    with Session(engine) as session:
        session.add(User(email="squatted@cli.example.com", password_hash="a stranger's", display_name="Owner"))
        session.commit()
    result = runner.invoke(cli, ["create-admin", "--email", "squatted@cli.example.com"])
    assert result.exit_code == 1
    assert "has not been confirmed" in result.output
    user = _user(engine, "squatted@cli.example.com")
    assert user is not None and user.role == "learner"
    assert _actions(engine) == []


def test_create_invite_shows_the_code_once_and_stores_its_hash(engine: Engine) -> None:
    result = runner.invoke(cli, ["create-invite", "--uses", "3", "--days", "7"])
    assert result.exit_code == 0, result.output
    code = result.output.strip().splitlines()[-1]
    with Session(engine) as session:
        invite = session.scalar(select(Invite))
    assert invite is not None
    assert invite.code_hash == sha256_hex(code)
    assert invite.max_uses == 3
    assert invite.expires_at is not None
    assert abs(invite.expires_at - (datetime.now(UTC) + timedelta(days=7))) < timedelta(minutes=1)


def test_reset_second_step_lets_an_admin_without_phone_and_codes_start_again(engine: Engine) -> None:
    address = "locked@cli.example.com"
    now = datetime.now(UTC)
    with Session(engine) as session:
        user = User(email=address, password_hash="kept", display_name="Locked", role="admin")
        session.add(user)
        session.flush()
        session.add(SecondStep(user_id=user.id, key_salt="s", turned_on_at=now))
        session.add(RecoveryCode(user_id=user.id, code_hash="h"))
        session.add(AuthSession(user_id=user.id, token_hash="t", expires_at=now + timedelta(days=1)))
        session.commit()
    result = runner.invoke(cli, ["reset-second-step", "--email", address])
    assert result.exit_code == 0, result.output
    with Session(engine) as session:
        assert session.scalar(select(SecondStep)) is None
        assert session.scalar(select(RecoveryCode)) is None
        assert session.scalar(select(AuthSession.revoked_at)) is not None
    assert _actions(engine) == [("admin.second_step_off", {"via": "command line"})]

    again = runner.invoke(cli, ["reset-second-step", "--email", address])
    assert (again.exit_code, "is not on" in again.output) == (1, True)
    unknown = runner.invoke(cli, ["reset-second-step", "--email", "nobody@cli.example.com"])
    assert (unknown.exit_code, "no account" in unknown.output) == (1, True)
