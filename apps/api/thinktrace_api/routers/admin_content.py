"""Admin API: content releases, the content in them, audio clips, reports about them and the
audio budget (section 8.2). Administrators only; every change writes an audit entry.

A release is staged by `thinktrace-api import-content`, where the content files are. Here one
can be made active, and going back is making the one before active again. Nothing here calls the
audio provider or makes audio.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated, Any, Literal, cast

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, StringConstraints
from sqlalchemy import ColumnElement, Select, and_, case, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api import audit
from thinktrace_api.auth.sessions import now
from thinktrace_api.content_import import activate_release
from thinktrace_api.content_release import active_release_id
from thinktrace_api.db import DbSession
from thinktrace_api.models import (
    AudioClip,
    AudioGroup,
    ClipReport,
    ClipReview,
    ContentItem,
    ContentRelease,
    Module,
    Problem,
    ProblemTest,
    Rubric,
)
from thinktrace_api.pagination import Page, Paging
from thinktrace_api.routers.common import NOT_FOUND_ERRORS, SearchText, Slug, SlugFilter, not_found
from thinktrace_api.text_search import like_pattern
from thinktrace_api.viewer import Admin, require_admin, require_user_id

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])

ReviewStatus = Literal["unheard", "ok", "retake_wanted"]
Note = Annotated[str, StringConstraints(strip_whitespace=True, max_length=1_000)]

# Clips the owner asked to hear first, and the transcript checks that could not settle a clip.
LISTEN_FIRST = ("cc-events", "os-numa", "db-backups", "oop-duck-typing", "oop-factory")
LISTEN_STT = ("REVIEW_REQUIRED", "POSSIBLE_TECHNICAL_ERROR", "POSSIBLE_TRUNCATION")


# --- releases -------------------------------------------------------------------------------


class ReleaseOut(BaseModel):
    id: uuid.UUID
    status: Literal["staged", "active", "retired"]
    git_commit: str | None
    content_hash: str
    counts: dict[str, Any]
    imported_by: str | None
    created_at: datetime
    activated_at: datetime | None


def _release_out(release: ContentRelease) -> ReleaseOut:
    return ReleaseOut(
        id=release.id,
        status=cast(Literal["staged", "active", "retired"], release.status),
        git_commit=release.git_commit,
        content_hash=release.content_hash,
        counts=release.counts,
        imported_by=release.imported_by,
        created_at=release.created_at,
        activated_at=release.activated_at,
    )


async def _release(db: AsyncSession, release_id: uuid.UUID) -> ContentRelease:
    release = await db.get(ContentRelease, release_id)
    if release is None:
        raise not_found("content release", "release_not_found")
    return release


@router.get("/content/releases", response_model=list[ReleaseOut])
async def list_releases(db: DbSession) -> list[ReleaseOut]:
    """Every release, newest first, with what it holds."""
    return [
        _release_out(r)
        for r in await db.scalars(select(ContentRelease).order_by(ContentRelease.created_at.desc()).limit(50))
    ]


@router.post("/content/releases/{release_id}/activate", response_model=ReleaseOut, responses=NOT_FOUND_ERRORS)
async def activate(release_id: uuid.UUID, db: DbSession, viewer: Admin) -> ReleaseOut:
    """Show this release to learners, and retire the one it replaces. Sessions that have started
    keep the content they started with. Activating the active release changes nothing."""
    release = await _release(db, release_id)
    before = await db.scalar(select(ContentRelease.id).where(ContentRelease.status == "active"))
    if before != release_id:
        await activate_release(db, release_id)
        audit.record(
            db,
            "admin.release_activated",
            actor_id=require_user_id(viewer),
            target_type="content_release",
            target_id=release_id,
            details={"replaced": str(before) if before else None},
        )
        await db.commit()
        await db.refresh(release)
    return _release_out(release)


class ContentModuleOut(BaseModel):
    id: str
    kind: str
    title: str
    item_count: int


class ContentItemOut(BaseModel):
    module_id: str
    id: str
    kind: str
    title: str
    level: str | None
    problem_id: str | None
    review_status: str | None


class ContentItemDetail(ContentItemOut):
    body: dict[str, Any]


class ContentProblemOut(BaseModel):
    id: str
    title: str
    topic: str
    difficulty: str
    version: int
    visible_tests: int
    hidden_tests: int
    review_status: str
    rubric_review_status: str | None


class ContentTestOut(BaseModel):
    case_id: str
    kind: str
    visible: bool
    input: dict[str, Any]
    expected: Any


class ContentProblemDetail(BaseModel):
    id: str
    title: str
    body: dict[str, Any]
    tests: list[ContentTestOut]
    rubric: dict[str, Any] | None


RELEASE = "/content/releases/{release_id}"


@router.get(f"{RELEASE}/modules", response_model=list[ContentModuleOut], responses=NOT_FOUND_ERRORS)
async def release_modules(release_id: uuid.UUID, db: DbSession) -> list[ContentModuleOut]:
    await _release(db, release_id)
    rows = await db.execute(
        select(Module, func.count(ContentItem.id))
        .outerjoin(ContentItem, and_(ContentItem.release_id == Module.release_id, ContentItem.module_id == Module.id))
        .where(Module.release_id == release_id)
        .group_by(Module.release_id, Module.id)
        .order_by(Module.position)
    )
    return [ContentModuleOut(id=m.id, kind=m.kind, title=m.title, item_count=count) for m, count in rows]


def _item_fields(item: ContentItem) -> dict[str, Any]:
    status = item.body.get("review_status")
    return {
        "module_id": item.module_id,
        "id": item.id,
        "kind": item.kind,
        "title": item.title,
        "level": item.level,
        "problem_id": item.problem_id,
        "review_status": status if isinstance(status, str) else None,
    }


@router.get(f"{RELEASE}/items", response_model=Page[ContentItemOut], responses=NOT_FOUND_ERRORS)
async def release_items(
    release_id: uuid.UUID, db: DbSession, paging: Paging, module: SlugFilter = None, q: SearchText = None
) -> Page[ContentItemOut]:
    await _release(db, release_id)
    where = [ContentItem.release_id == release_id]
    if module:
        where.append(ContentItem.module_id == module)
    if q:
        pattern = like_pattern(q.strip())
        where.append(or_(ContentItem.title.ilike(pattern, escape="\\"), ContentItem.id.ilike(pattern, escape="\\")))
    total = await db.scalar(select(func.count()).select_from(ContentItem).where(*where)) or 0
    rows = await db.scalars(
        select(ContentItem)
        .join(Module, and_(Module.release_id == ContentItem.release_id, Module.id == ContentItem.module_id))
        .where(*where)
        .order_by(Module.position, ContentItem.position)
        .offset(paging.offset)
        .limit(paging.page_size)
    )
    return Page(
        items=[ContentItemOut(**_item_fields(i)) for i in rows],
        page=paging.page,
        page_size=paging.page_size,
        total=total,
    )


@router.get(
    f"{RELEASE}/modules/{{module_id}}/items/{{item_id}}", response_model=ContentItemDetail, responses=NOT_FOUND_ERRORS
)
async def release_item(release_id: uuid.UUID, module_id: Slug, item_id: Slug, db: DbSession) -> ContentItemDetail:
    """One item exactly as its content file has it."""
    item = await db.get(ContentItem, (release_id, module_id, item_id))
    if item is None:
        raise not_found("item", "item_not_found")
    return ContentItemDetail(**_item_fields(item), body=item.body)


@router.get(f"{RELEASE}/problems", response_model=list[ContentProblemOut], responses=NOT_FOUND_ERRORS)
async def release_problems(release_id: uuid.UUID, db: DbSession) -> list[ContentProblemOut]:
    await _release(db, release_id)
    tests = (
        select(
            ProblemTest.problem_id,
            func.count().filter(ProblemTest.visible).label("visible"),
            func.count().filter(~ProblemTest.visible).label("hidden"),
        )
        .where(ProblemTest.release_id == release_id)
        .group_by(ProblemTest.problem_id)
        .subquery()
    )
    rows = await db.execute(
        select(Problem, tests.c.visible, tests.c.hidden, Rubric.review_status)
        .outerjoin(tests, tests.c.problem_id == Problem.id)
        .outerjoin(Rubric, and_(Rubric.release_id == Problem.release_id, Rubric.problem_id == Problem.id))
        .where(Problem.release_id == release_id)
        .order_by(Problem.title)
    )
    return [
        ContentProblemOut(
            id=p.id,
            title=p.title,
            topic=p.topic,
            difficulty=p.difficulty,
            version=p.version,
            visible_tests=visible or 0,
            hidden_tests=hidden or 0,
            review_status=p.review_status,
            rubric_review_status=rubric,
        )
        for p, visible, hidden, rubric in rows
    ]


@router.get(f"{RELEASE}/problems/{{problem_id}}", response_model=ContentProblemDetail, responses=NOT_FOUND_ERRORS)
async def release_problem(release_id: uuid.UUID, problem_id: Slug, db: DbSession) -> ContentProblemDetail:
    """A problem with every test, hidden ones too, and its rubric."""
    problem = await db.get(Problem, (release_id, problem_id))
    if problem is None:
        raise not_found("problem", "problem_not_found")
    rubric = await db.get(Rubric, (release_id, problem_id))
    tests = await db.scalars(
        select(ProblemTest)
        .where(ProblemTest.release_id == release_id, ProblemTest.problem_id == problem_id)
        .order_by(ProblemTest.position)
    )
    return ContentProblemDetail(
        id=problem.id,
        title=problem.title,
        body=problem.body,
        tests=[
            ContentTestOut(case_id=t.case_id, kind=t.kind, visible=t.visible, input=t.input, expected=t.expected)
            for t in tests
        ],
        rubric=None
        if rubric is None
        else {
            "version": rubric.version,
            "levels": rubric.levels,
            "criteria": rubric.criteria,
            "common_mistakes": rubric.common_mistakes,
            "review_status": rubric.review_status,
        },
    )


# --- audio clips ----------------------------------------------------------------------------


class ClipReviewOut(BaseModel):
    status: ReviewStatus
    note: str | None
    updated_at: datetime | None


class AdminClipOut(BaseModel):
    asset_id: str
    group_id: str
    group_title: str
    category: str
    speaker_role: str
    # The script: exactly what should be said.
    display_text: str
    duration_ms: int | None
    has_audio: bool
    stt_status: str | None
    sha256: str | None
    review: ClipReviewOut
    open_reports: int
    needs_listening: bool


class ClipFilterOptions(BaseModel):
    categories: list[str]
    speakers: list[str]
    # Clips not heard yet, and how many of those should be heard first.
    unheard: int
    needs_listening: int
    retake_wanted: int


class ClipExport(BaseModel):
    """For the audio tools in this repository. Making a list here starts nothing."""

    exported_at: datetime
    release_id: uuid.UUID
    clips: list[AdminClipOut]


class ClipReviewPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: ReviewStatus
    note: Note | None = None


_review = func.coalesce(ClipReview.status, "unheard")
_open_reports = (
    select(func.count())
    .where(ClipReport.asset_id == AudioClip.asset_id, ClipReport.status == "open")
    .correlate(AudioClip)
    .scalar_subquery()
)


def _needs_listening() -> ColumnElement[bool]:
    """Not heard yet, and there is a reason to think something may be wrong."""
    return and_(
        _review == "unheard",
        or_(
            AudioClip.asset_id.in_(LISTEN_FIRST),
            func.coalesce(AudioClip.stt_status, "").in_(LISTEN_STT),
            _open_reports > 0,
        ),
    )


def _clips(release_id: uuid.UUID, *where: ColumnElement[bool]) -> Select[Any]:
    return (
        select(
            AudioClip,
            AudioGroup,
            ClipReview,
            _open_reports.label("open_reports"),
            _needs_listening().label("needs_listening"),
        )
        .join(
            AudioGroup,
            and_(AudioGroup.release_id == AudioClip.release_id, AudioGroup.group_id == AudioClip.group_id),
        )
        .outerjoin(ClipReview, ClipReview.asset_id == AudioClip.asset_id)
        .where(AudioClip.release_id == release_id, *where)
    )


def _in_order(query: Select[Any]) -> Select[Any]:
    """The clips the owner asked for come first, then the order of the lessons."""
    return query.order_by(
        case((AudioClip.asset_id.in_(LISTEN_FIRST), 0), else_=1),
        AudioGroup.category,
        AudioGroup.sequence,
        AudioGroup.group_id,
        AudioClip.position,
    )


def _clip_out(clip: AudioClip, group: AudioGroup, review: ClipReview | None, reports: int, needs: bool) -> AdminClipOut:
    return AdminClipOut(
        asset_id=clip.asset_id,
        group_id=clip.group_id,
        group_title=group.title,
        category=group.category,
        speaker_role=clip.speaker_role,
        display_text=clip.display_text,
        duration_ms=clip.duration_ms,
        has_audio=clip.storage_key is not None,
        stt_status=clip.stt_status,
        sha256=clip.sha256,
        review=ClipReviewOut(
            status=cast(ReviewStatus, review.status if review else "unheard"),
            note=review.note if review else None,
            updated_at=review.updated_at if review else None,
        ),
        open_reports=reports,
        needs_listening=needs,
    )


class ClipFilters:
    def __init__(
        self,
        category: SlugFilter = None,
        group: SlugFilter = None,
        speaker: SlugFilter = None,
        stt: Annotated[str | None, Query(pattern="^[A-Z_]+$", max_length=40)] = None,
        review: ReviewStatus | None = None,
        needs_listening: Annotated[bool, Query(description="Not heard yet, with a reason to check it.")] = False,
        q: SearchText = None,
    ) -> None:
        where: list[ColumnElement[bool]] = []
        if category:
            where.append(AudioGroup.category == category)
        if group:
            where.append(AudioClip.group_id == group)
        if speaker:
            where.append(AudioClip.speaker_role == speaker)
        if stt:
            where.append(AudioClip.stt_status == stt)
        if review:
            where.append(_review == review)
        if needs_listening:
            where.append(_needs_listening())
        if q:
            pattern = like_pattern(q.strip())
            where.append(
                or_(
                    AudioClip.asset_id.ilike(pattern, escape="\\"),
                    AudioClip.group_id.ilike(pattern, escape="\\"),
                    AudioClip.display_text.ilike(pattern, escape="\\"),
                )
            )
        self.where = where


Filters = Annotated[ClipFilters, Depends()]


@router.get("/clips", response_model=Page[AdminClipOut])
async def list_clips(db: DbSession, filters: Filters, paging: Paging) -> Page[AdminClipOut]:
    """Clips in the active release. To play one, ask for GET /audio/{asset_id}."""
    query = _clips(await active_release_id(db), *filters.where)
    total = await db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = await db.execute(_in_order(query).offset(paging.offset).limit(paging.page_size))
    return Page(items=[_clip_out(*row) for row in rows], page=paging.page, page_size=paging.page_size, total=total)


@router.get("/clips/filters", response_model=ClipFilterOptions)
async def clip_filters(db: DbSession) -> ClipFilterOptions:
    release_id = await active_release_id(db)
    unheard, needs, retake = (
        await db.execute(
            select(
                func.count().filter(_review == "unheard"),
                func.count().filter(_needs_listening()),
                func.count().filter(_review == "retake_wanted"),
            )
            .select_from(AudioClip)
            .outerjoin(ClipReview, ClipReview.asset_id == AudioClip.asset_id)
            .where(AudioClip.release_id == release_id)
        )
    ).one()
    categories = await db.scalars(
        select(AudioGroup.category).where(AudioGroup.release_id == release_id).distinct().order_by(AudioGroup.category)
    )
    speakers = await db.scalars(
        select(AudioClip.speaker_role)
        .where(AudioClip.release_id == release_id)
        .distinct()
        .order_by(AudioClip.speaker_role)
    )
    return ClipFilterOptions(
        categories=list(categories),
        speakers=list(speakers),
        unheard=unheard,
        needs_listening=needs,
        retake_wanted=retake,
    )


@router.get("/clips/export", response_model=ClipExport)
async def export_clips(db: DbSession, filters: Filters) -> ClipExport:
    """Every clip the filters match, with its note, for the audio tools."""
    release_id = await active_release_id(db)
    rows = await db.execute(_in_order(_clips(release_id, *filters.where)))
    return ClipExport(exported_at=now(), release_id=release_id, clips=[_clip_out(*row) for row in rows])


@router.patch("/clips/{asset_id}", response_model=AdminClipOut, responses=NOT_FOUND_ERRORS)
async def review_clip(asset_id: Slug, body: ClipReviewPatch, db: DbSession, viewer: Admin) -> AdminClipOut:
    """Keep what the owner decided after listening. It belongs to the clip's id, so a new
    content release does not lose it."""
    admin_id = require_user_id(viewer)
    release_id = await active_release_id(db)
    if await db.get(AudioClip, (release_id, asset_id)) is None:
        raise not_found("audio clip", "audio_not_found")
    review = await db.get(ClipReview, asset_id, with_for_update=True)
    before = review.status if review else "unheard"
    if review is None:
        review = ClipReview(asset_id=asset_id)
        db.add(review)
    review.status = body.status
    review.note = body.note or None
    review.reviewed_by = admin_id
    review.updated_at = now()
    audit.record(
        db,
        "admin.clip_reviewed",
        actor_id=admin_id,
        target_type="audio_clip",
        target_id=asset_id,
        details={"from": before, "to": body.status},
    )
    await db.commit()
    row = (await db.execute(_clips(release_id, AudioClip.asset_id == asset_id))).one()
    return _clip_out(*row)


# --- reports about clips --------------------------------------------------------------------


class ClipReportNote(BaseModel):
    reason: Literal["wrong_word", "quality", "other"]
    note: str | None
    created_at: datetime


class ReportedClip(BaseModel):
    """A clip and what was said about it. Who said it is not shown."""

    asset_id: str
    group_title: str | None
    display_text: str | None
    status: Literal["open", "resolved", "dismissed"]
    reports: list[ClipReportNote]


class ClipReportsPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["resolved", "dismissed"]


class ClipReportsAnswered(BaseModel):
    asset_id: str
    answered: int


@router.get("/clip-reports", response_model=Page[ReportedClip])
async def list_clip_reports(
    db: DbSession, paging: Paging, status: Literal["open", "resolved", "dismissed"] = "open"
) -> Page[ReportedClip]:
    """Reports grouped by clip, the most reported first."""
    release_id = await active_release_id(db)
    grouped = (
        select(ClipReport.asset_id, func.count().label("n"), func.max(ClipReport.created_at).label("newest"))
        .where(ClipReport.status == status)
        .group_by(ClipReport.asset_id)
        .subquery()
    )
    total = await db.scalar(select(func.count()).select_from(grouped)) or 0
    clips = (
        await db.execute(
            select(grouped.c.asset_id, AudioGroup.title, AudioClip.display_text)
            .outerjoin(AudioClip, and_(AudioClip.release_id == release_id, AudioClip.asset_id == grouped.c.asset_id))
            .outerjoin(AudioGroup, and_(AudioGroup.release_id == release_id, AudioGroup.group_id == AudioClip.group_id))
            .order_by(grouped.c.n.desc(), grouped.c.newest.desc(), grouped.c.asset_id)
            .offset(paging.offset)
            .limit(paging.page_size)
        )
    ).all()
    notes: dict[str, list[ClipReportNote]] = {}
    for report in await db.scalars(
        select(ClipReport)
        .where(ClipReport.status == status, ClipReport.asset_id.in_([c.asset_id for c in clips]))
        .order_by(ClipReport.created_at.desc())
    ):
        reason = cast(Literal["wrong_word", "quality", "other"], report.reason)
        notes.setdefault(report.asset_id, []).append(
            ClipReportNote(reason=reason, note=report.note, created_at=report.created_at)
        )
    return Page(
        items=[
            ReportedClip(
                asset_id=c.asset_id,
                group_title=c.title,
                display_text=c.display_text,
                status=status,
                reports=notes.get(c.asset_id, []),
            )
            for c in clips
        ],
        page=paging.page,
        page_size=paging.page_size,
        total=total,
    )


@router.patch("/clip-reports/{asset_id}", response_model=ClipReportsAnswered, responses=NOT_FOUND_ERRORS)
async def answer_clip_reports(
    asset_id: Slug, body: ClipReportsPatch, db: DbSession, viewer: Admin
) -> ClipReportsAnswered:
    """Close every open report about one clip."""
    answered = (
        await db.scalars(
            update(ClipReport)
            .where(ClipReport.asset_id == asset_id, ClipReport.status == "open")
            .values(status=body.status)
            .returning(ClipReport.id)
        )
    ).all()
    if not answered:
        raise not_found("open report about a clip", "reports_not_found")
    audit.record(
        db,
        "admin.clip_reports_answered",
        actor_id=require_user_id(viewer),
        target_type="audio_clip",
        target_id=asset_id,
        details={"status": body.status, "reports": len(answered)},
    )
    await db.commit()
    return ClipReportsAnswered(asset_id=asset_id, answered=len(answered))


# --- the audio budget -----------------------------------------------------------------------


class BudgetRow(BaseModel):
    item: str
    value: str


class Budget(BaseModel):
    cap: int
    used: int | None
    reserve: int
    # Credits planned for each category.
    categories: dict[str, int]
    # The heading of the status file's newest table, which has its date.
    as_of: str | None
    status: list[BudgetRow]


class BudgetOut(BaseModel):
    """Read when content was imported. The website never asks the audio provider."""

    budget: Budget | None


@router.get("/budget", response_model=BudgetOut)
async def audio_budget(db: DbSession) -> BudgetOut:
    stored = await db.scalar(select(ContentRelease.audio_budget).where(ContentRelease.status == "active"))
    return BudgetOut(budget=Budget.model_validate(stored) if stored else None)
