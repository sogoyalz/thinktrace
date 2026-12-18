"""Catalog: modules, their items, and full-text search across items (section 6).

Item ids are unique within a module only ("greedy-coins" is both a pressure scenario and a
debugging challenge), so an item is addressed as /modules/{module_id}/items/{item_id}.
"""

from __future__ import annotations

import uuid
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Query
from pydantic import BaseModel
from sqlalchemy import ColumnElement, and_, delete, exists, func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.auth.sessions import now
from thinktrace_api.content_release import ActiveRelease
from thinktrace_api.db import DbSession
from thinktrace_api.models import Bookmark, ContentItem, ItemProgress, Module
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
from thinktrace_api.viewer import CurrentViewer, SignedIn, Viewer, require_user_id

router = APIRouter(tags=["catalog"])

ShortFilter = Annotated[str | None, Query(min_length=1, max_length=40)]
# Items by what the signed-in learner has done with them.
MineFilter = Literal["new", "due", "bookmarked"]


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
    bookmarked: bool = False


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


async def bookmarked_ids(db: AsyncSession, viewer: Viewer, module_id: str, item_ids: list[str]) -> set[str]:
    if viewer.user_id is None or not item_ids:
        return set()
    rows = await db.scalars(
        select(Bookmark.item_id).where(
            Bookmark.user_id == viewer.user_id, Bookmark.module_id == module_id, Bookmark.item_id.in_(item_ids)
        )
    )
    return set(rows)


def mine(which: MineFilter, user_id: uuid.UUID) -> ColumnElement[bool]:
    """Items this learner has not answered yet, has a review due for, or has bookmarked."""
    if which == "bookmarked":
        saved = and_(
            Bookmark.user_id == user_id,
            Bookmark.module_id == ContentItem.module_id,
            Bookmark.item_id == ContentItem.id,
        )
        return exists().where(saved).correlate(ContentItem)
    answered = and_(
        ItemProgress.user_id == user_id,
        ItemProgress.module_id == ContentItem.module_id,
        ItemProgress.item_id == ContentItem.id,
    )
    if which == "new":
        return ~exists().where(answered).correlate(ContentItem)
    return exists().where(answered, ItemProgress.next_review_at <= now()).correlate(ContentItem)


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
    show: MineFilter | None = None,
) -> ItemPage:
    """A module's items in order. `q` matches the indexed text (whole words) or part of the title.
    `show` keeps the signed-in learner's new, due or bookmarked items."""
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
    if show is not None:
        where.append(mine(show, require_user_id(viewer)))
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
    ids = [row.id for row in rows]
    progress = await item_progress(db, viewer, module_id, ids)
    bookmarked = await bookmarked_ids(db, viewer, module_id, ids)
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
            bookmarked=row.id in bookmarked,
        )
        for row in rows
    ]
    return ItemPage(items=items, page=paging.page, page_size=paging.page_size, total=total)


@router.get("/modules/{module_id}/items/{item_id}", response_model=ItemDetail, responses=NOT_FOUND_ERRORS)
async def get_item(
    module_id: Slug, item_id: Slug, db: DbSession, release_id: ActiveRelease, viewer: CurrentViewer
) -> ItemDetail:
    item, _ = await find_item(db, release_id, module_id, item_id)
    return await item_detail(db, viewer, item)


async def find_item(
    db: AsyncSession, release_id: uuid.UUID, module_id: str, item_id: str
) -> tuple[ContentItem, Module]:
    """An item learners can open and its module, or 404."""
    module = await _visible_module(db, release_id, module_id)
    item = await db.get(ContentItem, (release_id, module_id, item_id))
    if item is None:
        raise not_found("item in this module", "item_not_found")
    return item, module


async def item_detail(db: AsyncSession, viewer: Viewer, item: ContentItem) -> ItemDetail:
    progress = await item_progress(db, viewer, item.module_id, [item.id])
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
        bookmarked=item.id in await bookmarked_ids(db, viewer, item.module_id, [item.id]),
        audio_group_id=item.audio_group_id,
        body=item.body,
    )


BOOKMARK_ERRORS: dict[int | str, dict[str, Any]] = {401: {"description": "Not signed in"}, **NOT_FOUND_ERRORS}


@router.put("/modules/{module_id}/items/{item_id}/bookmark", status_code=204, responses=BOOKMARK_ERRORS)
async def add_bookmark(
    module_id: Slug, item_id: Slug, db: DbSession, release_id: ActiveRelease, viewer: SignedIn
) -> None:
    user_id = require_user_id(viewer)
    await find_item(db, release_id, module_id, item_id)
    await db.execute(
        insert(Bookmark).values(user_id=user_id, module_id=module_id, item_id=item_id).on_conflict_do_nothing()
    )
    await db.commit()


@router.delete("/modules/{module_id}/items/{item_id}/bookmark", status_code=204, responses=BOOKMARK_ERRORS)
async def remove_bookmark(module_id: Slug, item_id: Slug, db: DbSession, viewer: SignedIn) -> None:
    """Also works for an item that is no longer in the content. Removing it twice is fine."""
    await db.execute(
        delete(Bookmark).where(
            Bookmark.user_id == require_user_id(viewer), Bookmark.module_id == module_id, Bookmark.item_id == item_id
        )
    )
    await db.commit()


class ModuleProgress(BaseModel):
    module_id: str
    # Items the learner has answered at least once, and those they last rated 3.
    answered: int
    confident: int
    # Reviews due now.
    due: int
    bookmarked: int


@router.get("/progress/modules", response_model=list[ModuleProgress])
async def modules_progress(db: DbSession, release_id: ActiveRelease, viewer: SignedIn) -> list[ModuleProgress]:
    """The learner's progress in each module they have started or bookmarked something in.
    Items no longer in the content are not counted."""
    user_id = require_user_id(viewer)
    saved = and_(Bookmark.module_id == ContentItem.module_id, Bookmark.item_id == ContentItem.id)
    answered = and_(ItemProgress.module_id == ContentItem.module_id, ItemProgress.item_id == ContentItem.id)
    rows = (
        await db.execute(
            select(
                ContentItem.module_id,
                func.count(ItemProgress.item_id).label("answered"),
                func.count().filter(ItemProgress.status == "confident").label("confident"),
                func.count().filter(ItemProgress.next_review_at <= now()).label("due"),
                func.count(Bookmark.item_id).label("bookmarked"),
            )
            .join(Module, _module_join())
            .outerjoin(ItemProgress, and_(ItemProgress.user_id == user_id, answered))
            .outerjoin(Bookmark, and_(Bookmark.user_id == user_id, saved))
            .where(
                ContentItem.release_id == release_id,
                Module.kind.not_in(HIDDEN_MODULE_KINDS),
                or_(ItemProgress.item_id.is_not(None), Bookmark.item_id.is_not(None)),
            )
            .group_by(ContentItem.module_id, Module.position)
            .order_by(Module.position)
        )
    ).all()
    return [
        ModuleProgress(
            module_id=row.module_id,
            answered=row.answered,
            confident=row.confident,
            due=row.due,
            bookmarked=row.bookmarked,
        )
        for row in rows
    ]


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
