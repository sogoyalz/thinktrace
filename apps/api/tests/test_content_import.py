"""Writing content releases to Postgres: counts, idempotency, activation and search."""

from __future__ import annotations

import dataclasses
import uuid

import pytest
from sqlalchemy import Text, cast, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.config import REPO_ROOT
from thinktrace_api.content_import import ContentBundle, activate_release, import_bundle, load_content
from thinktrace_api.models import AudioClip, ContentItem, ContentRelease, Problem, ProblemTest

pytestmark = pytest.mark.anyio


@pytest.fixture(scope="module")
def bundle() -> ContentBundle:
    return load_content(REPO_ROOT)


def _changed(bundle: ContentBundle, marker: str) -> ContentBundle:
    """The same rows under a different content hash, as if a file had changed."""
    return dataclasses.replace(bundle, content_hash=marker * 64)


async def _count(session: AsyncSession, model: type, release_id: uuid.UUID) -> int:
    query = select(func.count()).select_from(model).where(model.release_id == release_id)  # type: ignore[attr-defined]
    return int(await session.scalar(query) or 0)


async def test_import_writes_every_row(session: AsyncSession, bundle: ContentBundle) -> None:
    result = await import_bundle(session, bundle, git_commit="abc", imported_by="test")
    assert result.created
    assert result.status == "staged"
    assert not result.activated
    assert await _count(session, Problem, result.release_id) == 30
    assert await _count(session, ProblemTest, result.release_id) == 209
    assert await _count(session, ContentItem, result.release_id) == 890
    assert await _count(session, AudioClip, result.release_id) == 2282
    release = await session.get(ContentRelease, result.release_id)
    assert release is not None
    assert release.counts == bundle.counts()
    assert (release.git_commit, release.imported_by) == ("abc", "test")


async def test_importing_twice_creates_one_release(session: AsyncSession, bundle: ContentBundle) -> None:
    first = await import_bundle(session, bundle, git_commit="abc")
    second = await import_bundle(session, bundle, git_commit="def")
    assert second.release_id == first.release_id
    assert not second.created
    assert await session.scalar(select(func.count()).select_from(ContentRelease)) == 1


async def test_activate_now_or_later(session: AsyncSession, bundle: ContentBundle) -> None:
    staged = await import_bundle(session, bundle, git_commit=None)
    again = await import_bundle(session, bundle, git_commit=None, activate=True)
    assert again.release_id == staged.release_id
    assert again.activated
    assert again.status == "active"
    assert not (await import_bundle(session, bundle, git_commit=None, activate=True)).activated


async def test_activating_a_new_release_retires_the_old_one(session: AsyncSession, bundle: ContentBundle) -> None:
    old = await import_bundle(session, bundle, git_commit=None, activate=True)
    new = await import_bundle(session, _changed(bundle, "a"), git_commit=None, activate=True)
    assert new.created
    assert new.previous_active == old.release_id
    assert new.previous_counts == bundle.counts()
    statuses = dict((await session.execute(select(ContentRelease.id, ContentRelease.status))).all())
    assert statuses == {old.release_id: "retired", new.release_id: "active"}

    await activate_release(session, old.release_id)  # roll back
    statuses = dict((await session.execute(select(ContentRelease.id, ContentRelease.status))).all())
    assert statuses == {old.release_id: "active", new.release_id: "retired"}


async def test_activating_an_unknown_release_fails(session: AsyncSession) -> None:
    with pytest.raises(LookupError):
        await activate_release(session, uuid.uuid4())


async def test_a_staged_release_leaves_the_active_one_alone(session: AsyncSession, bundle: ContentBundle) -> None:
    active = await import_bundle(session, bundle, git_commit=None, activate=True)
    staged = await import_bundle(session, _changed(bundle, "b"), git_commit=None)
    assert staged.status == "staged"
    current = await session.scalar(select(ContentRelease.id).where(ContentRelease.status == "active"))
    assert current == active.release_id


async def test_search_finds_items_by_title_and_key_points(session: AsyncSession, bundle: ContentBundle) -> None:
    result = await import_bundle(session, bundle, git_commit=None)
    rows = await session.execute(
        text(
            "SELECT module_id, id FROM content_items"
            " WHERE release_id = :r AND search @@ websearch_to_tsquery('english', :q)"
            " ORDER BY ts_rank(search, websearch_to_tsquery('english', :q)) DESC LIMIT 3"
        ),
        {"r": result.release_id, "q": "deadlock"},
    )
    found = [tuple(row) for row in rows.all()]
    assert ("concurrency", "cc-deadlock") in found
    missing = await session.scalar(
        select(func.count())
        .select_from(ContentItem)
        .where(ContentItem.release_id == result.release_id, ContentItem.search.is_(None))
    )
    assert missing == 0


async def test_hidden_tests_and_reference_code_stay_where_they_belong(
    session: AsyncSession, bundle: ContentBundle
) -> None:
    result = await import_bundle(session, bundle, git_commit=None)
    visible = await session.scalar(
        select(func.count())
        .select_from(ProblemTest)
        .where(ProblemTest.release_id == result.release_id, ProblemTest.visible)
    )
    assert visible == 49
    reference = (REPO_ROOT / "content/problems/pair-sum/reference.py").read_text()
    body_line = "seen[value] = i"
    assert body_line in reference
    leaked = await session.scalar(
        select(func.count())
        .select_from(Problem)
        .where(Problem.release_id == result.release_id, cast(Problem.body, Text).contains(body_line))
    )
    assert leaked == 0
