"""`thinktrace-api prepare`: what a host without a deploy step runs before every start."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import Engine, create_engine, delete, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from tests.conftest import make_settings
from thinktrace_api import cli, migrate
from thinktrace_api.config import REPO_ROOT, Settings
from thinktrace_api.db import normalise_url
from thinktrace_api.models import ContentRelease


@pytest.fixture
def engine(database_url: str) -> Iterator[Engine]:
    engine = create_engine(normalise_url(database_url), poolclass=NullPool)
    yield engine
    with engine.begin() as conn:
        conn.execute(delete(ContentRelease))
    engine.dispose()


@pytest.fixture
def settings(database_url: str) -> Settings:
    return make_settings(database_url=database_url)


def _releases(engine: Engine) -> list[tuple[str, str]]:
    with Session(engine) as session:
        return [(r.content_hash, r.status) for r in session.scalars(select(ContentRelease))]


def test_the_first_start_puts_the_content_in_and_the_next_changes_nothing(engine: Engine, settings: Settings) -> None:
    cli._prepare(settings)
    [(content_hash, status)] = _releases(engine)
    assert status == "active"

    # An admin took this release down. Waking up must not bring it back.
    with Session(engine) as session:
        session.scalars(select(ContentRelease)).one().status = "retired"
        session.commit()
    cli._prepare(settings)
    assert _releases(engine) == [(content_hash, "retired")]


def test_a_known_hash_from_the_build_means_that_no_content_is_read(
    engine: Engine, settings: Settings, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cli._prepare(settings)
    [(content_hash, _)] = _releases(engine)
    (tmp_path / cli.CONTENT_HASH_FILE).write_text(content_hash + "\n")

    def refuse(_root: Path) -> None:
        raise AssertionError("read the content although it is known")

    monkeypatch.setattr(cli, "load_content", refuse)
    monkeypatch.setattr(cli, "_load_or_exit", refuse)
    cli._prepare(settings, tmp_path)
    with pytest.raises(AssertionError):
        cli._prepare(settings, REPO_ROOT)


def test_tables_are_updated_only_when_they_are_behind(
    engine: Engine, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []
    monkeypatch.setattr(migrate, "upgrade", lambda *_: calls.append("upgrade"))
    cli._prepare(settings)
    assert calls == []
    monkeypatch.setattr(migrate, "current_revision", lambda *_: None)
    cli._prepare(settings)
    assert calls == ["upgrade"]
