"""Catalog: modules, their items, and full-text search across items (section 6).

Item ids are unique within a module only ("greedy-coins" is both a pressure scenario and a
debugging challenge), so an item is addressed as /modules/{module_id}/items/{item_id}.
"""

from __future__ import annotations

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Query
from pydantic import BaseModel
from sqlalchemy import ColumnElement, and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.content_release import ActiveRelease
from thinktrace_api.db import DbSession
from thinktrace_api.models import ContentItem, ItemProgress, Module
from thinktrace_api.pagination import Page, Paging
from thinktrace_api.routers.common import (
    HIDDEN_MODULE_KINDS,
    NOT_FOUND_ERRORS,
    ItemProgressOut,
    SearchText,
    Slug,
    SlugFilter,
    not_found,
)
from thinktrace_api.text_search import MAX_QUERY_LENGTH, SnippetPart, headline, item_text, like_pattern, snippet_parts
from thinktrace_api.text_search import ts_query as make_ts_query
from thinktrace_api.viewer import CurrentViewer, Viewer

router = APIRouter(tags=["catalog"])

ShortFilter = Annotated[str | None, Query(min_length=1, max_length=40)]


class ModuleSummary(BaseModel):
    id: str
    kind: str
    title: str
    about: str | None
    position: int
    item_count: int


class LevelCount(BaseModel):
    level: str
    count: int


class ModuleDetail(ModuleSummary):
    settings: dict[str, Any]
    # Levels in the order they first appear in the module, for the level filter.
    levels: list[LevelCount]


class ItemSummary(BaseModel):
    module_id: str
    id: str
    kind: str
    position: int
    title: str
    level: str | None
    problem_id: str | None
    has_audio: bool
    # The signed-in user's progress; null when signed out or not started.
    progress: ItemProgressOut | None = None


class ItemDetail(ItemSummary):
    audio_group_id: str | None
    # The full source object from the content file, plus derived fields (see the importer).
    body: dict[str, Any]


class ItemPage(Page[ItemSummary]):
    pass


class SearchHit(BaseModel):
    module_id: str
    module_title: str
    id: str
    kind: str
    title: str
    level: str | None
    snippet: list[SnippetPart]


class SearchPage(Page[SearchHit]):
    pass


def _module_join() -> ColumnElement[bool]:
    return and_(Module.release_id == ContentItem.release_id, Module.id == ContentItem.module_id)


def _visible_modules(release_id: uuid.UUID) -> ColumnElement[bool]:
    return and_(Module.release_id == release_id, Module.kind.not_in(HIDDEN_MODULE_KINDS))


async def _visible_module(db: AsyncSession, release_id: uuid.UUID, module_id: str) -> Module:
    module = await db.scalar(select(Module).where(_visible_modules(release_id), Module.id == module_id))
    if module is None:
        raise not_found("module", "module_not_found")
    return module


async def item_progress(
    db: AsyncSession, viewer: Viewer, module_id: str, item_ids: list[str]
) -> dict[str, ItemProgressOut]:
    if viewer.user_id is None or not item_ids:
        return {}
    rows = await db.scalars(
        select(ItemProgress).where(
            ItemProgress.user_id == viewer.user_id,
            ItemProgress.module_id == module_id,
            ItemProgress.item_id.in_(item_ids),
        )
    )
    return {
        row.item_id: ItemProgressOut(
            status=row.status,
            attempts_count=row.attempts_count,
            best_rating=row.best_rating,
            last_attempt_at=row.last_attempt_at,
            next_review_at=row.next_review_at,
        )
        for row in rows
    }


@router.get("/modules", response_model=list[ModuleSummary])
async def list_modules(db: DbSession, release_id: ActiveRelease, kind: ShortFilter = None) -> list[ModuleSummary]:
    """Every module learners can open, in course order, with its number of items."""
    counts = (
        select(ContentItem.module_id, func.count().label("n"))
        .where(ContentItem.release_id == release_id)
        .group_by(ContentItem.module_id)
        .subquery()
    )
    query = (
        select(Module, func.coalesce(counts.c.n, 0))
        .outerjoin(counts, counts.c.module_id == Module.id)
        .where(_visible_modules(release_id))
        .order_by(Module.position)
    )
    if kind is not None:
        query = query.where(Module.kind == kind)
    return [
        ModuleSummary(id=m.id, kind=m.kind, title=m.title, about=m.about, position=m.position, item_count=int(count))
        for m, count in (await db.execute(query)).all()
    ]


@router.get("/modules/{module_id}", response_model=ModuleDetail, responses=NOT_FOUND_ERRORS)
async def get_module(module_id: Slug, db: DbSession, release_id: ActiveRelease) -> ModuleDetail:
    module = await _visible_module(db, release_id, module_id)
    in_module = and_(ContentItem.release_id == release_id, ContentItem.module_id == module_id)
    item_count = int(await db.scalar(select(func.count()).select_from(ContentItem).where(in_module)) or 0)
    levels = (
        await db.execute(
            select(ContentItem.level, func.count())
            .where(in_module, ContentItem.level.is_not(None))
            .group_by(ContentItem.level)
            .order_by(func.min(ContentItem.position))
        )
    ).all()
    return ModuleDetail(
        id=module.id,
        kind=module.kind,
        title=module.title,
        about=module.about,
        position=module.position,
        item_count=item_count,
        settings=module.settings,
        levels=[LevelCount(level=str(level), count=int(count)) for level, count in levels],
    )


_SUMMARY_COLUMNS = (
    ContentItem.module_id,
    ContentItem.id,
    ContentItem.kind,
    ContentItem.position,
    ContentItem.title,
    ContentItem.level,
    ContentItem.problem_id,
    ContentItem.audio_group_id,
)


@router.get("/modules/{module_id}/items", response_model=ItemPage, responses=NOT_FOUND_ERRORS)
async def list_items(
    module_id: Slug,
    db: DbSession,
    release_id: ActiveRelease,
    viewer: CurrentViewer,
    paging: Paging,
    level: ShortFilter = None,
    q: SearchText = None,
) -> ItemPage:
    """A module's items in order. `q` matches the indexed text (whole words) or part of the title."""
    await _visible_module(db, release_id, module_id)
    where: list[ColumnElement[bool]] = [ContentItem.release_id == release_id, ContentItem.module_id == module_id]
    if level is not None:
        where.append(ContentItem.level == level)
    if q is not None:
        where.append(
            or_(
                ContentItem.search.bool_op("@@")(make_ts_query(q)),
                ContentItem.title.ilike(like_pattern(q), escape="\\"),
            )
        )
    total = int(await db.scalar(select(func.count()).select_from(ContentItem).where(*where)) or 0)
    rows = (
        await db.execute(
            select(*_SUMMARY_COLUMNS)
            .where(*where)
            .order_by(ContentItem.position)
            .offset(paging.offset)
            .limit(paging.page_size)
        )
    ).all()
    progress = await item_progress(db, viewer, module_id, [row.id for row in rows])
    items = [
        ItemSummary(
            module_id=row.module_id,
            id=row.id,
            kind=row.kind,
            position=row.position,
            title=row.title,
            level=row.level,
            problem_id=row.problem_id,
            has_audio=row.audio_group_id is not None,
            progress=progress.get(row.id),
        )
        for row in rows
    ]
    return ItemPage(items=items, page=paging.page, page_size=paging.page_size, total=total)


@router.get("/modules/{module_id}/items/{item_id}", response_model=ItemDetail, responses=NOT_FOUND_ERRORS)
async def get_item(
    module_id: Slug, item_id: Slug, db: DbSession, release_id: ActiveRelease, viewer: CurrentViewer
) -> ItemDetail:
    await _visible_module(db, release_id, module_id)
    item = await db.get(ContentItem, (release_id, module_id, item_id))
    if item is None:
        raise not_found("item in this module", "item_not_found")
    progress = await item_progress(db, viewer, module_id, [item.id])
    return ItemDetail(
        module_id=item.module_id,
        id=item.id,
        kind=item.kind,
        position=item.position,
        title=item.title,
        level=item.level,
        problem_id=item.problem_id,
        has_audio=item.audio_group_id is not None,
        progress=progress.get(item.id),
        audio_group_id=item.audio_group_id,
        body=item.body,
    )


@router.get("/search", response_model=SearchPage)
async def search(
    db: DbSession,
    release_id: ActiveRelease,
    paging: Paging,
    q: Annotated[str, Query(min_length=1, max_length=MAX_QUERY_LENGTH, description="Words to look for.")],
    module: SlugFilter = None,
) -> SearchPage:
    """Full-text search over every item learners can see, best matches first, each with a
    short snippet in which the matching words are marked."""
    ts_query = make_ts_query(q)
    where: list[ColumnElement[bool]] = [
        ContentItem.release_id == release_id,
        Module.kind.not_in(HIDDEN_MODULE_KINDS),
        ContentItem.search.bool_op("@@")(ts_query),
    ]
    if module is not None:
        where.append(ContentItem.module_id == module)
    total = int(
        await db.scalar(select(func.count()).select_from(ContentItem).join(Module, _module_join()).where(*where)) or 0
    )
    rank = func.ts_rank(ContentItem.search, ts_query)
    # Rank and cut the page first, then build snippets for that page only.
    best = (
        select(
            ContentItem.module_id,
            ContentItem.id,
            rank.label("rank"),
            Module.position.label("module_position"),
            ContentItem.position.label("item_position"),
        )
        .join(Module, _module_join())
        .where(*where)
        .order_by(rank.desc(), Module.position, ContentItem.position)
        .offset(paging.offset)
        .limit(paging.page_size)
        .subquery()
    )
    rows = (
        await db.execute(
            select(
                ContentItem.module_id,
                Module.title,
                ContentItem.id,
                ContentItem.kind,
                ContentItem.title,
                ContentItem.level,
                headline(item_text(), q),
            )
            .join(best, and_(best.c.module_id == ContentItem.module_id, best.c.id == ContentItem.id))
            .join(Module, _module_join())
            .where(ContentItem.release_id == release_id)
            .order_by(best.c.rank.desc(), best.c.module_position, best.c.item_position)
        )
    ).all()
    hits = [
        SearchHit(
            module_id=module_id,
            module_title=module_title,
            id=item_id,
            kind=kind,
            title=title,
            level=level,
            snippet=snippet_parts(snippet),
        )
        for module_id, module_title, item_id, kind, title, level, snippet in rows
    ]
    return SearchPage(items=hits, page=paging.page, page_size=paging.page_size, total=total)
