"""Write a loaded content bundle to the database as a release, and activate releases.

An import with the same content hash as an existing release reuses that release instead of
writing a copy, so running the import twice creates one release. Imports and activations hold
a transaction-level advisory lock, so two at once cannot race.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy import func, insert, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.content_import.loaders import TABLES, ContentBundle
from thinktrace_api.db import transaction
from thinktrace_api.ids import uuid7
from thinktrace_api.models import (
    AudioClip,
    AudioGroup,
    ContentItem,
    ContentRelease,
    Module,
    Problem,
    ProblemTest,
    ReplayDemo,
    Rubric,
    SimulatorPolicy,
)
from thinktrace_api.models.base import Base

MODELS: dict[str, type[Base]] = {
    "problems": Problem,
    "problem_tests": ProblemTest,
    "rubrics": Rubric,
    "modules": Module,
    "audio_groups": AudioGroup,
    "audio_clips": AudioClip,
    "content_items": ContentItem,
    "replay_demos": ReplayDemo,
    "simulator_policies": SimulatorPolicy,
}
if tuple(MODELS) != TABLES:  # both lists must name the same tables in the same order
    raise RuntimeError("writer.MODELS and loaders.TABLES disagree")

# Any constant works; it only has to be the same for every importer.
_IMPORT_LOCK = 7_301_120_001
_BATCH = 500

_SEARCH_UPDATE = text(
    "UPDATE content_items SET search ="
    " setweight(to_tsvector('english'::regconfig, :title), 'A')"
    " || setweight(to_tsvector('english'::regconfig, :body), 'B')"
    " WHERE release_id = :release_id AND module_id = :module_id AND id = :item_id"
)


@dataclass(frozen=True)
class ImportResult:
    release_id: uuid.UUID
    created: bool  # False when an identical release already existed
    activated: bool  # True when this call made the release active
    status: str
    counts: dict[str, Any]
    previous_active: uuid.UUID | None
    previous_counts: dict[str, Any] | None


async def _lock(session: AsyncSession) -> None:
    await session.execute(select(func.pg_advisory_xact_lock(_IMPORT_LOCK)))


async def _active(session: AsyncSession) -> ContentRelease | None:
    return await session.scalar(select(ContentRelease).where(ContentRelease.status == "active"))


async def import_bundle(
    session: AsyncSession,
    bundle: ContentBundle,
    *,
    git_commit: str | None,
    imported_by: str | None = None,
    activate: bool = False,
    audio_budget: dict[str, Any] | None = None,
) -> ImportResult:
    async with transaction(session):
        await _lock(session)
        active = await _active(session)
        previous = (active.id, active.counts) if active else (None, None)

        release = await session.scalar(
            select(ContentRelease)
            .where(ContentRelease.content_hash == bundle.content_hash)
            .order_by(ContentRelease.created_at.desc())
            .limit(1)
        )
        created = release is None
        if release is None:
            release = ContentRelease(
                id=uuid7(),
                git_commit=git_commit,
                content_hash=bundle.content_hash,
                counts=bundle.counts(),
                imported_by=imported_by,
            )
            session.add(release)
            await session.flush()
            await _write_rows(session, release.id, bundle)

        if audio_budget is not None:
            # Not part of the content, so a release that is used again gets the newest numbers.
            release.audio_budget = audio_budget
            await session.flush()

        activated = False
        if activate and release.status != "active":
            await _activate(session, release.id)
            activated = True
        status = await session.scalar(select(ContentRelease.status).where(ContentRelease.id == release.id))

    return ImportResult(
        release_id=release.id,
        created=created,
        activated=activated,
        status=str(status),
        counts=release.counts,
        previous_active=previous[0],
        previous_counts=previous[1],
    )


async def _write_rows(session: AsyncSession, release_id: uuid.UUID, bundle: ContentBundle) -> None:
    for table in TABLES:
        rows = [{**row, "release_id": release_id} for row in bundle.tables[table]]
        for start in range(0, len(rows), _BATCH):
            await session.execute(insert(MODELS[table]), rows[start : start + _BATCH])
    search = [
        {"release_id": release_id, "module_id": module_id, "item_id": item_id, "title": title, "body": body}
        for (module_id, item_id), (title, body) in bundle.search.items()
    ]
    if search:
        await session.execute(_SEARCH_UPDATE, search)


async def activate_release(session: AsyncSession, release_id: uuid.UUID) -> None:
    """Make `release_id` the active release and retire the one it replaces, atomically."""
    async with transaction(session):
        await _lock(session)
        await _activate(session, release_id)


async def _activate(session: AsyncSession, release_id: uuid.UUID) -> None:
    exists = await session.scalar(select(ContentRelease.id).where(ContentRelease.id == release_id))
    if exists is None:
        raise LookupError(f"no content release {release_id}")
    # Retire first: the partial unique index allows one active release at a time.
    await session.execute(
        update(ContentRelease)
        .where(ContentRelease.status == "active", ContentRelease.id != release_id)
        .values(status="retired")
    )
    await session.execute(
        update(ContentRelease).where(ContentRelease.id == release_id).values(status="active", activated_at=func.now())
    )
