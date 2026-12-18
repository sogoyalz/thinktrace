"""Attempts: one answer to one question, kept with the learner's own check of it (Step 11).

Saving an attempt also moves the item's next review (spaced_review.py) and counts towards the
learner's day, all in one transaction. The browser makes the attempt's id, so sending the same
attempt again after a lost reply changes nothing. The automatic check arrives in Step 15.
"""

from __future__ import annotations

import uuid
from datetime import datetime, tzinfo
from typing import Annotated, Any

from fastapi import APIRouter, Response
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.activity import add_activity, local_day, start_of_day, start_of_day_after, user_zone
from thinktrace_api.auth.sessions import now
from thinktrace_api.content_release import ActiveRelease
from thinktrace_api.db import DbSession
from thinktrace_api.errors import AppError
from thinktrace_api.models import Attempt, ContentItem, ItemProgress, User
from thinktrace_api.pagination import Page, Paging
from thinktrace_api.routers.catalog import find_item
from thinktrace_api.routers.common import NOT_FOUND_ERRORS, ItemProgressOut, Slug, not_found
from thinktrace_api.spaced_review import NEW, STATUS_FOR_RATING, Schedule, next_schedule
from thinktrace_api.viewer import SignedIn, require_user_id

router = APIRouter(tags=["attempts"])

MAX_ANSWER = 20_000
MAX_DURATION_MS = 4 * 60 * 60 * 1000
# The lists in an item's body that a learner checks their answer against, by item kind.
CHECKLISTS = {
    "question": ("key_points",),
    "prompt": ("include",),
    "topic": ("clarify", "components", "trade_offs"),
}

PointIndex = Annotated[int, Field(ge=0, le=1000)]
Answer = Annotated[str, StringConstraints(strip_whitespace=True, max_length=MAX_ANSWER)]


class AttemptIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Made by the browser, so that a repeated request is the same attempt.
    id: uuid.UUID
    # Left out when the learner answered out loud.
    answer_text: Answer | None = None
    duration_ms: int | None = Field(default=None, ge=0, le=MAX_DURATION_MS)
    # The points the learner says they covered: positions, from 0, in each of the item's lists.
    covered: dict[str, Annotated[list[PointIndex], Field(max_length=100)]] = Field(default_factory=dict)
    # 0 could not answer, 1 got part of it, 2 got most of it, 3 could explain it well.
    rating: int = Field(ge=0, le=3)


class SelfCheckOut(BaseModel):
    covered: dict[str, list[int]]
    total: int


class AttemptOut(BaseModel):
    id: uuid.UUID
    module_id: str
    item_id: str
    # "typed", or "spoken" for an answer given out loud (nothing is recorded before Step 14).
    answer_mode: str
    answer_text: str | None
    duration_ms: int | None
    self_check: SelfCheckOut | None
    rating: int | None
    created_at: datetime


class AttemptSaved(BaseModel):
    attempt: AttemptOut
    progress: ItemProgressOut


class AttemptPage(Page[AttemptOut]):
    pass


def _attempt_out(attempt: Attempt) -> AttemptOut:
    return AttemptOut(
        id=attempt.id,
        module_id=attempt.module_id,
        item_id=attempt.item_id,
        answer_mode=attempt.answer_mode,
        answer_text=attempt.answer_text,
        duration_ms=attempt.duration_ms,
        self_check=SelfCheckOut(**attempt.self_check) if attempt.self_check else None,
        rating=attempt.rating,
        created_at=attempt.created_at,
    )


def _progress_out(progress: ItemProgress) -> ItemProgressOut:
    return ItemProgressOut(
        status=progress.status,
        attempts_count=progress.attempts_count,
        best_rating=progress.best_rating,
        last_attempt_at=progress.last_attempt_at,
        next_review_at=progress.next_review_at,
    )


def _self_check(item: ContentItem, covered: dict[str, list[int]]) -> dict[str, Any]:
    lists = CHECKLISTS.get(item.kind)
    if lists is None:
        raise AppError(422, "attempts_not_supported", "Answers to this kind of item cannot be saved yet.")
    sizes = {name: len(item.body.get(name) or []) for name in lists}
    for name, points in covered.items():
        if name not in sizes or any(point >= sizes[name] for point in points):
            raise AppError(422, "unknown_point", "That is not one of this question's points.")
    return {
        "covered": {name: sorted(set(points)) for name, points in covered.items() if points},
        "total": sum(sizes.values()),
    }


async def _update_progress(
    db: AsyncSession, user_id: uuid.UUID, item: ContentItem, rating: int, moment: datetime, zone: tzinfo
) -> ItemProgress:
    progress = await db.get(ItemProgress, (user_id, item.module_id, item.id))
    if progress is None:
        progress = ItemProgress(
            user_id=user_id,
            module_id=item.module_id,
            item_id=item.id,
            attempts_count=0,
            interval_days=NEW.interval_days,
            ease=NEW.ease,
        )
        db.add(progress)
    due = progress.next_review_at is None or progress.next_review_at <= moment
    schedule = next_schedule(Schedule(progress.interval_days, progress.ease), rating, due=due)
    if schedule is not None:
        progress.interval_days = schedule.interval_days
        progress.ease = schedule.ease
        progress.next_review_at = start_of_day_after(moment, zone, int(schedule.interval_days))
    progress.status = STATUS_FOR_RATING[rating]
    progress.attempts_count += 1
    progress.best_rating = max(rating, progress.best_rating or 0)
    progress.last_attempt_at = moment
    progress.updated_at = moment
    return progress


async def _count_towards_day(
    db: AsyncSession, user_id: uuid.UUID, duration_ms: int, moment: datetime, zone: tzinfo
) -> None:
    """Minutes are whole numbers, so they come from the day's answers together: ten answers of
    30 seconds are five minutes, not none."""
    day = local_day(moment, zone)
    before = int(
        await db.scalar(
            select(func.coalesce(func.sum(Attempt.duration_ms), 0)).where(
                Attempt.user_id == user_id, Attempt.created_at >= start_of_day(day, zone)
            )
        )
        or 0
    )
    minutes = (before + duration_ms) // 60_000 - before // 60_000
    await add_activity(db, user_id, day, minutes=minutes, attempts=1)


@router.post(
    "/modules/{module_id}/items/{item_id}/attempts",
    response_model=AttemptSaved,
    status_code=201,
    responses={
        200: {"model": AttemptSaved, "description": "This attempt was already saved"},
        401: {"description": "Not signed in"},
        409: {"description": "Another attempt has this id"},
        **NOT_FOUND_ERRORS,
    },
)
async def save_attempt(
    module_id: Slug,
    item_id: Slug,
    body: AttemptIn,
    response: Response,
    db: DbSession,
    release_id: ActiveRelease,
    viewer: SignedIn,
) -> AttemptSaved:
    user_id = require_user_id(viewer)
    item, _ = await find_item(db, release_id, module_id, item_id)
    check = _self_check(item, body.covered)
    # One at a time for each learner, so two tabs cannot both build on the same old progress.
    await db.execute(select(User.id).where(User.id == user_id).with_for_update(key_share=True))
    saved = await db.get(Attempt, body.id)
    if saved is not None:
        progress = await db.get(ItemProgress, (user_id, module_id, item_id))
        if (saved.user_id, saved.module_id, saved.item_id) != (user_id, module_id, item_id) or progress is None:
            raise AppError(409, "attempt_id_in_use", "This attempt could not be saved. Try again.")
        response.status_code = 200
        return AttemptSaved(attempt=_attempt_out(saved), progress=_progress_out(progress))

    moment = now()
    zone = await user_zone(db, user_id)
    await _count_towards_day(db, user_id, body.duration_ms or 0, moment, zone)
    attempt = Attempt(
        id=body.id,
        user_id=user_id,
        release_id=release_id,
        module_id=module_id,
        item_id=item_id,
        answer_mode="typed" if body.answer_text else "spoken",
        answer_text=body.answer_text or None,
        duration_ms=body.duration_ms,
        self_check=check,
        rating=body.rating,
        created_at=moment,
    )
    db.add(attempt)
    progress = await _update_progress(db, user_id, item, body.rating, moment, zone)
    await db.commit()
    return AttemptSaved(attempt=_attempt_out(attempt), progress=_progress_out(progress))


@router.get(
    "/modules/{module_id}/items/{item_id}/attempts",
    response_model=AttemptPage,
    responses={401: {"description": "Not signed in"}},
)
async def list_attempts(
    module_id: Slug, item_id: Slug, response: Response, db: DbSession, viewer: SignedIn, paging: Paging
) -> AttemptPage:
    """Your answers to one item, newest first."""
    response.headers["Cache-Control"] = "private, no-store"
    where = (
        Attempt.user_id == require_user_id(viewer),
        Attempt.module_id == module_id,
        Attempt.item_id == item_id,
    )
    total = int(await db.scalar(select(func.count()).select_from(Attempt).where(*where)) or 0)
    rows = await db.scalars(
        select(Attempt)
        .where(*where)
        .order_by(Attempt.created_at.desc(), Attempt.id.desc())
        .offset(paging.offset)
        .limit(paging.page_size)
    )
    return AttemptPage(
        items=[_attempt_out(row) for row in rows], page=paging.page, page_size=paging.page_size, total=total
    )


@router.get(
    "/attempts/{attempt_id}",
    response_model=AttemptOut,
    responses={401: {"description": "Not signed in"}, **NOT_FOUND_ERRORS},
)
async def get_attempt(attempt_id: uuid.UUID, response: Response, db: DbSession, viewer: SignedIn) -> AttemptOut:
    attempt = await db.get(Attempt, attempt_id)
    if attempt is None or attempt.user_id != require_user_id(viewer):
        raise not_found("attempt", "attempt_not_found")
    response.headers["Cache-Control"] = "private, no-store"
    return _attempt_out(attempt)
