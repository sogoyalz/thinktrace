"""Schema tests against real Postgres: migrations, constraints and cascades."""

from __future__ import annotations

import json
import uuid
from collections.abc import Iterator
from typing import Any

import pytest
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from sqlalchemy import CheckConstraint, create_engine, func, inspect, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from tests import factories as f
from tests.conftest import _server_url
from thinktrace_api import migrate
from thinktrace_api.db import normalise_url
from thinktrace_api.ids import uuid7
from thinktrace_api.models import (
    Attempt,
    AuditEntry,
    AuthSession,
    Base,
    ClipReview,
    CodeSnapshot,
    ContentItem,
    ContentRelease,
    Evaluation,
    Finding,
    PracticeSession,
    Problem,
    Recording,
    Run,
    SessionEvent,
    User,
    UserSettings,
)
from thinktrace_api.models.practice import MAX_SNAPSHOT_BYTES

# 42 with second_steps and recovery_codes (0019).
EXPECTED_TABLE_COUNT = 42


async def rejected(session: AsyncSession, *rows: object) -> bool:
    """True if inserting the rows violates a constraint. The failed insert is undone."""
    try:
        async with session.begin_nested():
            session.add_all(rows)
            await session.flush()
    except IntegrityError:
        return True
    return False


# --- migrations ----------------------------------------------------------------------------


def test_migrated_schema_matches_the_models(database_url: str) -> None:
    assert migrate.current_revision(database_url) == migrate.head_revision()
    engine = create_engine(normalise_url(database_url), poolclass=NullPool)
    with engine.connect() as conn:
        tables = set(inspect(conn).get_table_names()) - {"alembic_version"}
        assert tables == set(Base.metadata.tables)
        assert len(tables) == EXPECTED_TABLE_COUNT
        context = MigrationContext.configure(conn, opts={"compare_type": True, "compare_server_default": True})
        assert compare_metadata(context, Base.metadata) == []
        # Autogenerate compares neither primary keys nor CHECK constraints; compare them here.
        inspector = inspect(conn)
        for name, table in Base.metadata.tables.items():
            pk = inspector.get_pk_constraint(name)
            assert pk["constrained_columns"] == [column.name for column in table.primary_key.columns], name
            in_db = {check["name"] for check in inspector.get_check_constraints(name)}
            in_models = {str(c.name) for c in table.constraints if isinstance(c, CheckConstraint)}
            assert in_db == in_models, name
    engine.dispose()


@pytest.fixture
def scratch_database(database_url: str) -> Iterator[str]:
    admin = create_engine(normalise_url(_server_url("postgres")), poolclass=NullPool, isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        conn.execute(text('DROP DATABASE IF EXISTS "thinktrace_test_cycle" WITH (FORCE)'))
        conn.execute(text('CREATE DATABASE "thinktrace_test_cycle"'))
    yield _server_url("thinktrace_test_cycle")
    with admin.connect() as conn:
        conn.execute(text('DROP DATABASE IF EXISTS "thinktrace_test_cycle" WITH (FORCE)'))
    admin.dispose()


def test_upgrade_downgrade_upgrade(scratch_database: str) -> None:
    migrate.upgrade(scratch_database)
    migrate.downgrade(scratch_database, "base")
    engine = create_engine(normalise_url(scratch_database), poolclass=NullPool)
    with engine.connect() as conn:
        assert set(inspect(conn).get_table_names()) <= {"alembic_version"}
    engine.dispose()
    assert migrate.current_revision(scratch_database) is None
    migrate.upgrade(scratch_database)
    assert migrate.current_revision(scratch_database) == migrate.head_revision()


def test_the_depth_of_an_interview_moves_out_of_the_settings_and_back(scratch_database: str) -> None:
    migrate.upgrade(scratch_database, "0019")
    engine = create_engine(normalise_url(scratch_database), poolclass=NullPool)
    ids = [uuid.uuid4() for _ in range(3)]
    before = [{"timer_minutes": 30, "follow_ups": "deep"}, {"timer_minutes": 30, "follow_ups": None}, {}]
    with Session(engine) as db:
        user, rel = f.user(), f.release()
        db.add_all([user, rel])
        db.flush()
        db.add(f.problem(rel.id))
        db.flush()
        for sid, settings in zip(ids, before, strict=True):
            db.execute(
                text(
                    "INSERT INTO practice_sessions (id, user_id, mode, release_id, problem_id, problem_version, "
                    "status, settings) VALUES (:id, :user, 'simulator', :release, 'pair-sum', 1, 'active', :settings)"
                ),
                {"id": sid, "user": user.id, "release": rel.id, "settings": json.dumps(settings)},
            )
        db.commit()
    read = text("SELECT settings, follow_ups FROM practice_sessions WHERE id = :id")
    migrate.upgrade(scratch_database, "0020")
    with engine.connect() as conn:
        after = [tuple(conn.execute(read, {"id": sid}).one()) for sid in ids]
    assert after == [({"timer_minutes": 30}, "deep"), ({"timer_minutes": 30}, None), ({}, None)]
    migrate.downgrade(scratch_database, "0019")
    with engine.connect() as conn:
        kept = conn.execute(text("SELECT settings FROM practice_sessions WHERE id = :id"), {"id": ids[0]}).scalar_one()
    assert kept == before[0]
    engine.dispose()
    migrate.upgrade(scratch_database)


def test_going_back_leaves_only_what_the_version_before_can_read(scratch_database: str) -> None:
    migrate.upgrade(scratch_database)
    engine = create_engine(normalise_url(scratch_database), poolclass=NullPool)
    with Session(engine) as db:
        user, rel = f.user(), f.release()
        db.add_all([user, rel])
        db.flush()
        db.add(f.problem(rel.id))
        db.flush()
        for mode in ("both", "text"):
            practice = f.practice_session(user.id, rel.id, settings={"answer_mode": mode, "timer_minutes": 30})
            db.add(practice)
            db.flush()
            evaluation = Evaluation(session_id=practice.id, engine="rules-v3", input_digest=mode, output={})
            db.add(evaluation)
            db.flush()
            db.add(
                Finding(
                    evaluation_id=evaluation.id,
                    position=0,
                    criterion_id="correctness",
                    kind="observed-gap",
                    level="unchecked" if mode == "both" else "found",
                    explanation="e",
                )
            )
        db.commit()
    migrate.downgrade(scratch_database, "0016")
    with engine.connect() as conn:
        kept = conn.execute(text("SELECT settings FROM practice_sessions")).scalars()
        assert sorted((s["answer_mode"], s["timer_minutes"]) for s in kept) == [("mic", 30), ("text", 30)]
        assert set(conn.execute(text("SELECT level FROM findings")).scalars()) == {"found", "not_observed"}
    engine.dispose()
    migrate.upgrade(scratch_database)


def test_every_foreign_key_has_an_index(database_url: str) -> None:
    """Otherwise deleting a row reads every table that points at it (TT-10)."""
    engine = create_engine(normalise_url(database_url), poolclass=NullPool)
    without = []
    with engine.connect() as conn:
        inspector = inspect(conn)
        for name in Base.metadata.tables:
            leads: list[list[Any]] = [inspector.get_pk_constraint(name)["constrained_columns"]]
            leads += [list(index["column_names"]) for index in inspector.get_indexes(name)]
            leads += [unique["column_names"] for unique in inspector.get_unique_constraints(name)]
            for key in inspector.get_foreign_keys(name):
                columns = key["constrained_columns"]
                if not any(set(lead[: len(columns)]) == set(columns) for lead in leads):
                    without.append(f"{name}: {', '.join(columns)}")
    engine.dispose()
    assert without == []


# --- constraints ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_duplicate_event_sequence_is_rejected(session: AsyncSession) -> None:
    user, rel = f.user(), f.release()
    await f.add(session, user, rel)
    await f.add(session, f.problem(rel.id))
    practice = f.practice_session(user.id, rel.id)
    await f.add(session, practice)

    def event(seq: int) -> SessionEvent:
        return SessionEvent(
            id=uuid7(), session_id=practice.id, seq=seq, t_ms=0, type="session.started", payload={}, digest="d"
        )

    assert not await rejected(session, event(1))
    assert await rejected(session, event(1))
    assert not await rejected(session, event(2))


@pytest.mark.anyio
@pytest.mark.parametrize(("rating", "allowed"), [(None, True), (0, True), (3, True), (4, False), (-1, False)])
async def test_ratings_are_0_to_3_or_not_observed(session: AsyncSession, rating: int | None, allowed: bool) -> None:
    user, rel = f.user(), f.release()
    await f.add(session, user, rel)
    await f.add(session, f.module(rel.id))
    await f.add(session, f.item(rel.id))
    attempt = Attempt(user_id=user.id, release_id=rel.id, item_id="os-processes", module_id="os", answer_mode="typed")
    await f.add(session, attempt)
    evaluation = Evaluation(attempt_id=attempt.id, engine="rules-v1", input_digest="x", output={})
    await f.add(session, evaluation)
    finding = Finding(
        evaluation_id=evaluation.id,
        position=0,
        criterion_id="clarify",
        kind="observed-gap",
        rating=rating,
        explanation="e",
    )
    assert await rejected(session, finding) is not allowed
    other = Attempt(
        user_id=user.id, release_id=rel.id, item_id="os-processes", module_id="os", answer_mode="typed", rating=rating
    )
    assert await rejected(session, other) is not allowed


@pytest.mark.anyio
async def test_unknown_enum_values_are_rejected(session: AsyncSession) -> None:
    assert await rejected(session, f.user(role="superuser"))
    assert await rejected(session, f.user(status="frozen"))
    rel = f.release(status="published")
    assert await rejected(session, rel)
    good = f.release()
    await f.add(session, good)
    assert await rejected(session, f.problem(good.id, check_mode="fuzzy"))
    assert await rejected(session, f.problem(good.id, "p2", difficulty="extreme"))


@pytest.mark.anyio
async def test_emails_are_unique_ignoring_case(session: AsyncSession) -> None:
    await f.add(session, f.user(email="Ada@Example.com"))
    assert await rejected(session, f.user(email="ada@example.com"))
    found = await session.scalar(select(func.count()).select_from(User).where(User.email == "ADA@EXAMPLE.COM"))
    assert found == 1


@pytest.mark.anyio
async def test_only_one_active_release(session: AsyncSession) -> None:
    await f.add(session, f.release(status="active"))
    assert await rejected(session, f.release(status="active"))
    assert not await rejected(session, f.release(status="staged"), f.release(status="retired"))


@pytest.mark.anyio
async def test_same_content_is_not_imported_twice(session: AsyncSession) -> None:
    await f.add(session, f.release(content_hash="abc", git_commit=None))
    # NULLS NOT DISTINCT: a second release with the same hash and no commit is a duplicate.
    assert await rejected(session, f.release(content_hash="abc", git_commit=None))
    assert not await rejected(session, f.release(content_hash="abc", git_commit="1234567"))


@pytest.mark.anyio
async def test_code_snapshots_are_limited_to_64_kib(session: AsyncSession) -> None:
    user, rel = f.user(), f.release()
    await f.add(session, user, rel)
    await f.add(session, f.problem(rel.id))
    practice = f.practice_session(user.id, rel.id)
    await f.add(session, practice)

    def snapshot(revision: int, source: str) -> CodeSnapshot:
        return CodeSnapshot(session_id=practice.id, revision=revision, t_ms=0, sha256="h", source=source)

    assert not await rejected(session, snapshot(1, "x" * MAX_SNAPSHOT_BYTES))
    assert await rejected(session, snapshot(2, "x" * (MAX_SNAPSHOT_BYTES + 1)))
    # The limit is in bytes: 2-byte characters count twice.
    assert await rejected(session, snapshot(3, "é" * (MAX_SNAPSHOT_BYTES // 2 + 1)))


@pytest.mark.anyio
async def test_runs_cannot_pass_more_cases_than_they_have(session: AsyncSession) -> None:
    user, rel = f.user(), f.release()
    await f.add(session, user, rel)
    await f.add(session, f.problem(rel.id))
    practice = f.practice_session(user.id, rel.id)
    await f.add(session, practice)

    def run(client_id: str, passed: int, total: int) -> Run:
        return Run(
            session_id=practice.id,
            client_run_id=client_id,
            revision=1,
            kind="run",
            status="fail",
            passed=passed,
            total=total,
            results=[],
            elapsed_ms=5,
            runner_version="test",
            t_ms=10,
        )

    assert not await rejected(session, run("a", 2, 3))
    assert await rejected(session, run("b", 4, 3))
    assert await rejected(session, run("a", 1, 3))  # the same client run id twice


@pytest.mark.anyio
async def test_a_recording_belongs_to_exactly_one_owner(session: AsyncSession) -> None:
    user, rel = f.user(), f.release()
    await f.add(session, user, rel)
    await f.add(session, f.problem(rel.id))
    practice = f.practice_session(user.id, rel.id)
    await f.add(session, practice)
    assert await rejected(session, Recording(user_id=user.id, mime="audio/webm"))
    assert not await rejected(session, Recording(user_id=user.id, session_id=practice.id, mime="audio/webm"))


@pytest.mark.anyio
async def test_settings_ranges(session: AsyncSession) -> None:
    user = f.user()
    await f.add(session, user)
    assert await rejected(session, UserSettings(user_id=user.id, playback_rate=3.0))
    assert await rejected(session, UserSettings(user_id=user.id, theme="neon"))
    assert not await rejected(session, UserSettings(user_id=user.id))
    stored = await session.get(UserSettings, user.id)
    assert stored is not None
    await session.refresh(stored)
    assert (stored.theme, stored.daily_goal_minutes, stored.audio_enabled) == ("system", 15, True)


# --- cascades and restrictions -------------------------------------------------------------


@pytest.mark.anyio
async def test_deleting_a_user_deletes_what_they_own(session: AsyncSession) -> None:
    learner, admin, rel = f.user(), f.user(role="admin"), f.release()
    await f.add(session, learner, admin, rel)
    await f.add(session, f.problem(rel.id), f.module(rel.id))
    await f.add(session, f.item(rel.id))
    practice = f.practice_session(learner.id, rel.id)
    await f.add(session, practice)
    await f.add(
        session,
        SessionEvent(id=uuid7(), session_id=practice.id, seq=0, t_ms=0, type="session.started", payload={}, digest="d"),
        Attempt(user_id=learner.id, release_id=rel.id, item_id="os-processes", module_id="os", answer_mode="typed"),
        UserSettings(user_id=learner.id),
        AuthSession(user_id=learner.id, token_hash="h", expires_at=func.now()),
        AuditEntry(actor_id=learner.id, action="login"),
        ClipReview(asset_id="cc-events-01", status="ok", reviewed_by=learner.id),
    )

    admin_id = admin.id  # read before expire_all: expired attributes cannot lazy-load in async code
    await session.delete(learner)
    await session.flush()
    session.expire_all()

    for model in (PracticeSession, SessionEvent, Attempt, UserSettings, AuthSession):
        assert await session.scalar(select(func.count()).select_from(model)) == 0, model.__name__
    audit = (await session.scalars(select(AuditEntry))).one()
    assert audit.actor_id is None  # the audit entry stays, unlinked
    review = await session.get(ClipReview, "cc-events-01")
    assert review is not None and review.reviewed_by is None
    assert await session.get(User, admin_id) is not None


@pytest.mark.anyio
async def test_a_release_in_use_cannot_be_deleted(session: AsyncSession) -> None:
    user, rel = f.user(), f.release()
    await f.add(session, user, rel)
    await f.add(session, f.problem(rel.id))
    await f.add(session, f.practice_session(user.id, rel.id))
    with pytest.raises(IntegrityError):
        async with session.begin_nested():
            await session.execute(text("DELETE FROM content_releases WHERE id = :id"), {"id": rel.id})


@pytest.mark.anyio
async def test_deleting_an_unused_release_deletes_its_content(session: AsyncSession) -> None:
    rel = f.release()
    await f.add(session, rel)
    await f.add(session, f.problem(rel.id), f.module(rel.id))
    await f.add(session, f.item(rel.id, problem_id="pair-sum"))
    await session.execute(text("DELETE FROM content_releases WHERE id = :id"), {"id": rel.id})
    session.expire_all()
    for model in (ContentRelease, Problem, ContentItem):
        assert await session.scalar(select(func.count()).select_from(model)) == 0, model.__name__
