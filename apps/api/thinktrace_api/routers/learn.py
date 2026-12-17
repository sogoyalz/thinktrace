"""Lessons (course chapters, AlgoHear lessons and interviews) and replay demos.

A lesson is the content item of a script group, plus the group's details and its clips in
order: the clip ids the player asks /audio for, and the caption text to show when audio is off
or not allowed.
"""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Query
from pydantic import BaseModel
from sqlalchemy import ColumnElement, and_, func, select

from thinktrace_api.content_release import ActiveRelease
from thinktrace_api.db import DbSession
from thinktrace_api.models import AudioClip, AudioGroup, ContentItem, LessonProgress, Module, ReplayDemo
from thinktrace_api.pagination import Page, Paging
from thinktrace_api.routers.common import NOT_FOUND_ERRORS, Slug, SlugFilter, not_found
from thinktrace_api.viewer import CurrentViewer

router = APIRouter(tags=["learn"])

LESSON_MODULE_KINDS = ("course", "algohear", "interviews")


class GroupOut(BaseModel):
    group_id: str
    title: str
    category: str
    sequence: int
    objective: str | None
    disclosure: str | None
    review_status: str


class ClipOut(BaseModel):
    asset_id: str
    position: int
    speaker_role: str
    # The caption: exactly what is said in the clip.
    display_text: str
    duration_ms: int | None
    # False when the clip has no stored file; the caption is still shown.
    has_audio: bool


class LessonProgressOut(BaseModel):
    last_turn_index: int
    completed_at: datetime | None


class LessonOut(BaseModel):
    module_id: str
    id: str
    kind: str
    title: str
    level: str | None
    position: int
    problem_id: str | None
    # The script: its turns in order, each with the clip_id to play.
    body: dict[str, Any]
    group: GroupOut
    clips: list[ClipOut]
    progress: LessonProgressOut | None = None


class DemoSummary(BaseModel):
    id: str
    title: str
    category: str
    problem_id: str | None
    group_id: str | None
    duration_ms: int


class DemoDetail(DemoSummary):
    # Timed events (speech, code, runs, annotations), in time order.
    events: list[Any]
    feedback: list[Any]


class DemoPage(Page[DemoSummary]):
    pass


@router.get("/lessons/{lesson_id}", response_model=LessonOut, responses=NOT_FOUND_ERRORS)
async def get_lesson(lesson_id: Slug, db: DbSession, release_id: ActiveRelease, viewer: CurrentViewer) -> LessonOut:
    item = await db.scalar(
        select(ContentItem)
        .join(Module, and_(Module.release_id == ContentItem.release_id, Module.id == ContentItem.module_id))
        .where(
            ContentItem.release_id == release_id,
            ContentItem.id == lesson_id,
            ContentItem.audio_group_id.is_not(None),
            Module.kind.in_(LESSON_MODULE_KINDS),
        )
        .order_by(Module.position)
        .limit(1)
    )
    if item is None or item.audio_group_id is None:
        raise not_found("lesson", "lesson_not_found")
    group = await db.get(AudioGroup, (release_id, item.audio_group_id))
    if group is None:  # the foreign key makes this impossible; checked for the type
        raise not_found("lesson", "lesson_not_found")
    clips = (
        await db.scalars(
            select(AudioClip)
            .where(AudioClip.release_id == release_id, AudioClip.group_id == group.group_id)
            .order_by(AudioClip.position)
        )
    ).all()
    progress = None
    if viewer.user_id is not None:
        row = await db.get(LessonProgress, (viewer.user_id, item.module_id, item.id))
        if row is not None:
            progress = LessonProgressOut(last_turn_index=row.last_turn_index, completed_at=row.completed_at)
    return LessonOut(
        module_id=item.module_id,
        id=item.id,
        kind=item.kind,
        title=item.title,
        level=item.level,
        position=item.position,
        problem_id=item.problem_id,
        body=item.body,
        group=GroupOut(
            group_id=group.group_id,
            title=group.title,
            category=group.category,
            sequence=group.sequence,
            objective=group.objective,
            disclosure=group.disclosure,
            review_status=group.review_status,
        ),
        clips=[
            ClipOut(
                asset_id=c.asset_id,
                position=c.position,
                speaker_role=c.speaker_role,
                display_text=c.display_text,
                duration_ms=c.duration_ms,
                has_audio=c.storage_key is not None,
            )
            for c in clips
        ],
        progress=progress,
    )


@router.get("/demos", response_model=DemoPage)
async def list_demos(
    db: DbSession,
    release_id: ActiveRelease,
    paging: Paging,
    category: Annotated[str | None, Query(min_length=1, max_length=40)] = None,
    problem_id: SlugFilter = None,
) -> DemoPage:
    where: list[ColumnElement[bool]] = [ReplayDemo.release_id == release_id]
    if category is not None:
        where.append(ReplayDemo.category == category)
    if problem_id is not None:
        where.append(ReplayDemo.problem_id == problem_id)
    total = int(await db.scalar(select(func.count()).select_from(ReplayDemo).where(*where)) or 0)
    rows = (
        await db.execute(
            select(
                ReplayDemo.id,
                ReplayDemo.title,
                ReplayDemo.category,
                ReplayDemo.problem_id,
                ReplayDemo.group_id,
                ReplayDemo.duration_ms,
            )
            .where(*where)
            .order_by(ReplayDemo.category, ReplayDemo.title)
            .offset(paging.offset)
            .limit(paging.page_size)
        )
    ).all()
    items = [
        DemoSummary(
            id=row.id,
            title=row.title,
            category=row.category,
            problem_id=row.problem_id,
            group_id=row.group_id,
            duration_ms=row.duration_ms,
        )
        for row in rows
    ]
    return DemoPage(items=items, page=paging.page, page_size=paging.page_size, total=total)


@router.get("/demos/{demo_id}", response_model=DemoDetail, responses=NOT_FOUND_ERRORS)
async def get_demo(demo_id: Slug, db: DbSession, release_id: ActiveRelease) -> DemoDetail:
    demo = await db.get(ReplayDemo, (release_id, demo_id))
    if demo is None:
        raise not_found("replay demo", "demo_not_found")
    return DemoDetail(
        id=demo.id,
        title=demo.title,
        category=demo.category,
        problem_id=demo.problem_id,
        group_id=demo.group_id,
        duration_ms=demo.duration_ms,
        events=demo.events,
        feedback=demo.feedback,
    )
