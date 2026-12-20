"""Lessons (course chapters, AlgoHear lessons and interviews) and replay demos.

A lesson is the content item of a script group, plus the group's details and its turns in order:
the clip ids the player asks /audio for, and the caption text to show when audio is off or not
allowed. Interviews with a replay demo also carry the code and test runs recorded in it, each
tied to the turn it belongs to.

A signed-in learner's place in a lesson is kept in lesson_progress, without a release, so it
carries over when new content is activated (a turn number past the end is the client's to clamp).
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated, Any, Literal, cast

from fastapi import APIRouter, Query, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import ColumnElement, and_, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.activity import add_activity, local_day, user_zone
from thinktrace_api.auth.sessions import now
from thinktrace_api.content_release import ActiveRelease
from thinktrace_api.db import DbSession
from thinktrace_api.errors import AppError
from thinktrace_api.models import AudioClip, AudioGroup, ContentItem, LessonProgress, Module, Problem, ReplayDemo
from thinktrace_api.pagination import Page, Paging
from thinktrace_api.routers.common import NOT_FOUND_ERRORS, Slug, SlugFilter, not_found
from thinktrace_api.viewer import CurrentViewer, SignedIn, require_user_id

router = APIRouter(tags=["learn"])

LESSON_MODULE_KINDS = ("course", "algohear", "interviews")
LessonModuleKind = Literal["course", "algohear", "interviews"]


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


class TurnOut(BaseModel):
    """One turn of the script: what is said, by whom, and the clip to play for it."""

    id: str
    # A turn may reuse a clip from another lesson, so this can differ from the id.
    clip_id: str
    speaker_role: str
    text: str
    # What the turn is for, as the script says it ("exercise prompt", "flawed start (intentional)").
    note: str | None
    duration_ms: int | None
    has_audio: bool


class LessonCodeOut(BaseModel):
    """The code on screen from this turn on."""

    turn_id: str
    approach: str
    code: str
    # Where the code comes from, in words.
    basis: str


class LessonRunOut(BaseModel):
    """The recorded result of running the problem's tests, shown from this turn on."""

    turn_id: str
    passed: int
    total: int


class LessonProgressOut(BaseModel):
    last_turn_index: int
    completed_at: datetime | None


class LessonListProgress(LessonProgressOut):
    updated_at: datetime


class LessonProgressIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # The turn the learner is on, counted from 0.
    last_turn_index: int = Field(ge=0, le=10_000)
    # true: mark the lesson complete; false: take that back; left out: no change.
    completed: bool | None = None


class LessonSummary(BaseModel):
    module_id: str
    module_kind: LessonModuleKind
    id: str
    title: str
    # The kind of script: course, algohear, full-interview, recovery-interview, weak-variant...
    category: str
    position: int
    problem_id: str | None
    problem_title: str | None
    turn_count: int
    # The lesson's clips played one after the other, at normal speed.
    duration_ms: int
    has_code: bool
    # The signed-in user's place; null when signed out or not started.
    progress: LessonListProgress | None = None


class LessonOut(BaseModel):
    module_id: str
    module_kind: LessonModuleKind
    id: str
    kind: str
    title: str
    level: str | None
    position: int
    problem_id: str | None
    problem_title: str | None
    # The lesson to compare this one with, e.g. the strong version of a weak interview.
    compare_with: str | None
    turns: list[TurnOut]
    code: list[LessonCodeOut]
    runs: list[LessonRunOut]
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


async def _find_lesson(db: AsyncSession, release_id: uuid.UUID, lesson_id: str) -> tuple[ContentItem, str]:
    """The lesson's content item and its module's kind, or 404."""
    found = (
        await db.execute(
            select(ContentItem, Module.kind)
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
    ).first()
    if found is None:
        raise not_found("lesson", "lesson_not_found")
    item, kind = found
    return item, kind


async def _read_lessons(db: AsyncSession, release_id: uuid.UUID) -> list[LessonSummary]:
    """Every lesson of the release, without anyone's progress."""
    turns = ContentItem.body["turns"]
    # A turn can reuse another lesson's clip, so the length comes from the clips the turns name.
    turn = func.jsonb_array_elements(turns).table_valued("value").render_derived(name="turn")
    duration = (
        select(func.coalesce(func.sum(AudioClip.duration_ms), 0))
        .select_from(turn)
        .join(
            AudioClip,
            and_(AudioClip.release_id == release_id, AudioClip.asset_id == turn.c.value.op("->>")("clip_id")),
        )
        .correlate(ContentItem)
        .scalar_subquery()
    )
    has_code = (
        select(ReplayDemo.id)
        .where(ReplayDemo.release_id == release_id, ReplayDemo.group_id == ContentItem.audio_group_id)
        .correlate(ContentItem)
        .exists()
    )
    rows = (
        await db.execute(
            select(
                ContentItem.module_id,
                Module.kind.label("module_kind"),
                ContentItem.id,
                ContentItem.title,
                AudioGroup.category,
                ContentItem.position,
                ContentItem.problem_id,
                Problem.title.label("problem_title"),
                func.jsonb_array_length(turns).label("turn_count"),
                duration.label("duration_ms"),
                has_code.label("has_code"),
            )
            .join(Module, and_(Module.release_id == ContentItem.release_id, Module.id == ContentItem.module_id))
            .join(
                AudioGroup,
                and_(
                    AudioGroup.release_id == ContentItem.release_id, AudioGroup.group_id == ContentItem.audio_group_id
                ),
            )
            .outerjoin(
                Problem, and_(Problem.release_id == ContentItem.release_id, Problem.id == ContentItem.problem_id)
            )
            .where(ContentItem.release_id == release_id, Module.kind.in_(LESSON_MODULE_KINDS))
            .order_by(Module.position, ContentItem.position)
        )
    ).all()
    return [
        LessonSummary(
            module_id=row.module_id,
            module_kind=row.module_kind,
            id=row.id,
            title=row.title,
            category=row.category,
            position=row.position,
            problem_id=row.problem_id,
            problem_title=row.problem_title,
            turn_count=row.turn_count,
            duration_ms=int(row.duration_ms),
            has_code=row.has_code,
        )
        for row in rows
    ]


async def _lessons(request: Request, db: AsyncSession, release_id: uuid.UUID) -> list[LessonSummary]:
    """The release's lessons, read once and then kept in memory.

    Adding up the clips of every lesson is the slowest read of the site, and an imported release
    never changes: other content is another release, with another id. Only the last one is kept.
    """
    known: tuple[uuid.UUID, list[LessonSummary]] | None = getattr(request.app.state, "lessons", None)
    if known is None or known[0] != release_id:
        known = (release_id, await _read_lessons(db, release_id))
        request.app.state.lessons = known
    return known[1]


@router.get("/lessons", response_model=list[LessonSummary])
async def list_lessons(
    request: Request, db: DbSession, release_id: ActiveRelease, viewer: CurrentViewer
) -> list[LessonSummary]:
    """Every lesson, in module and lesson order. The list is short, so it is not paged."""
    lessons = await _lessons(request, db, release_id)
    if viewer.user_id is None:
        return lessons
    progress = {
        (saved.module_id, saved.item_id): LessonListProgress(
            last_turn_index=saved.last_turn_index, completed_at=saved.completed_at, updated_at=saved.updated_at
        )
        for saved in await db.scalars(select(LessonProgress).where(LessonProgress.user_id == viewer.user_id))
    }
    # Copies: the lessons in memory are shared by everyone, so nobody's progress may reach them.
    return [
        lesson.model_copy(update={"progress": place})
        if (place := progress.get((lesson.module_id, lesson.id)))
        else lesson
        for lesson in lessons
    ]


async def _turns(db: AsyncSession, item: ContentItem) -> list[TurnOut]:
    raw: list[dict[str, Any]] = item.body["turns"]
    clip_ids = {turn["clip_id"] for turn in raw}
    clips = {
        clip.asset_id: clip
        for clip in await db.scalars(
            select(AudioClip).where(AudioClip.release_id == item.release_id, AudioClip.asset_id.in_(clip_ids))
        )
    }
    turns: list[TurnOut] = []
    for turn in raw:
        clip = clips.get(turn["clip_id"])
        turns.append(
            TurnOut(
                id=turn["id"],
                clip_id=turn["clip_id"],
                speaker_role=turn.get("speaker") or (clip.speaker_role if clip else "narrator"),
                text=turn["text"],
                note=turn.get("note"),
                duration_ms=clip.duration_ms if clip else None,
                has_audio=clip is not None and clip.storage_key is not None,
            )
        )
    return turns


async def _code_and_runs(db: AsyncSession, item: ContentItem) -> tuple[list[LessonCodeOut], list[LessonRunOut]]:
    """The code and test runs in the lesson's replay demo, if it has one."""
    events = await db.scalar(
        select(ReplayDemo.events)
        .where(ReplayDemo.release_id == item.release_id, ReplayDemo.group_id == item.audio_group_id)
        .order_by(ReplayDemo.id)
        .limit(1)
    )
    code: list[LessonCodeOut] = []
    runs: list[LessonRunOut] = []
    for event in events or []:
        if event["type"] == "code_snapshot":
            code.append(
                LessonCodeOut(
                    turn_id=event["turn"], approach=event["approach"], code=event["code"], basis=event["basis"]
                )
            )
        elif event["type"] == "test_run":
            runs.append(LessonRunOut(turn_id=event["turn"], passed=event["passed"], total=event["total"]))
    return code, runs


@router.get("/lessons/{lesson_id}", response_model=LessonOut, responses=NOT_FOUND_ERRORS)
async def get_lesson(lesson_id: Slug, db: DbSession, release_id: ActiveRelease, viewer: CurrentViewer) -> LessonOut:
    item, module_kind = await _find_lesson(db, release_id, lesson_id)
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
    problem_title = None
    if item.problem_id is not None:
        problem_title = await db.scalar(
            select(Problem.title).where(Problem.release_id == release_id, Problem.id == item.problem_id)
        )
    code, runs = await _code_and_runs(db, item)
    progress = None
    if viewer.user_id is not None:
        row = await db.get(LessonProgress, (viewer.user_id, item.module_id, item.id))
        if row is not None:
            progress = LessonProgressOut(last_turn_index=row.last_turn_index, completed_at=row.completed_at)
    return LessonOut(
        module_id=item.module_id,
        module_kind=cast(LessonModuleKind, module_kind),
        id=item.id,
        kind=item.kind,
        title=item.title,
        level=item.level,
        position=item.position,
        problem_id=item.problem_id,
        problem_title=problem_title,
        compare_with=item.body.get("compare_with"),
        turns=await _turns(db, item),
        code=code,
        runs=runs,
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


@router.post(
    "/lessons/{lesson_id}/progress",
    response_model=LessonProgressOut,
    responses={
        401: {"description": "Sign in to save your place."},
        404: {"description": "Not found"},
        422: {"description": "Not a turn of this lesson (code turn_out_of_range), or a bad request."},
    },
)
async def save_progress(
    lesson_id: Slug, body: LessonProgressIn, db: DbSession, release_id: ActiveRelease, viewer: SignedIn
) -> LessonProgressOut:
    """Save the learner's place in a lesson, and whether they have finished it. Saving a place
    never changes whether the lesson is complete, and marking it complete twice keeps the first
    date."""
    user_id = require_user_id(viewer)
    item, _ = await _find_lesson(db, release_id, lesson_id)
    if body.last_turn_index >= len(item.body["turns"]):
        raise AppError(422, "turn_out_of_range", "This lesson has no turn with that number.")
    saved_at = now()
    before = await db.get(LessonProgress, (user_id, item.module_id, item.id))
    newly_complete = bool(body.completed) and (before is None or before.completed_at is None)
    statement = insert(LessonProgress).values(
        user_id=user_id,
        module_id=item.module_id,
        item_id=item.id,
        last_turn_index=body.last_turn_index,
        completed_at=saved_at if body.completed else None,
        updated_at=saved_at,
    )
    changes: dict[str, Any] = {
        "last_turn_index": statement.excluded.last_turn_index,
        "updated_at": statement.excluded.updated_at,
    }
    if body.completed is True:
        changes["completed_at"] = func.coalesce(LessonProgress.completed_at, statement.excluded.completed_at)
    elif body.completed is False:
        changes["completed_at"] = None
    row = (
        await db.execute(
            statement.on_conflict_do_update(index_elements=["user_id", "module_id", "item_id"], set_=changes).returning(
                LessonProgress.last_turn_index, LessonProgress.completed_at
            )
        )
    ).one()
    if newly_complete:
        # Finishing a lesson counts towards the day, with the lesson's length.
        turns = await _turns(db, item)
        minutes = max(1, round(sum(turn.duration_ms or 0 for turn in turns) / 60_000))
        await add_activity(db, user_id, local_day(saved_at, await user_zone(db, user_id)), minutes=minutes)
    await db.commit()
    return LessonProgressOut(last_turn_index=row.last_turn_index, completed_at=row.completed_at)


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
