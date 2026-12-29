"""Attempts: one answer to one question (Step 11) or drill (Step 12), kept with the learner's
own check of it.

Saving an attempt also moves the item's next review (spaced_review.py) and counts towards the
learner's day, all in one transaction. The browser makes the attempt's id, so sending the same
attempt again after a lost reply changes nothing. The rules check the answer as it is saved
(feedback/answer_rules.py).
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
from thinktrace_api.auth import rate_limit as limits
from thinktrace_api.auth.sessions import now
from thinktrace_api.content_release import ActiveRelease
from thinktrace_api.db import DbSession
from thinktrace_api.deps import AppSettings
from thinktrace_api.errors import AppError
from thinktrace_api.feedback.service import evaluate_attempt
from thinktrace_api.models import Attempt, ContentItem, ItemProgress, Module, Recording, User
from thinktrace_api.pagination import Page, Paging
from thinktrace_api.routers.catalog import find_item
from thinktrace_api.routers.common import NOT_FOUND_ERRORS, ItemProgressOut, Slug, not_found
from thinktrace_api.routers.recordings import RecordingOut, recording_out
from thinktrace_api.spaced_review import NEW, STATUS_FOR_RATING, Schedule, next_schedule
from thinktrace_api.viewer import SignedIn, require_user_id

router = APIRouter(tags=["attempts"])

MAX_ANSWER = 20_000
MAX_DURATION_MS = 4 * 60 * 60 * 1000
MAX_CODE = 20_000
# The lists in an item's body that a learner checks their answer against, by item kind. Some
# drills have none: the learner compares their answer with a model and rates it.
CHECKLISTS = {
    "question": ("key_points",),
    "prompt": ("include",),
    "topic": ("clarify", "components", "trade_offs"),
    "exercise": ("required_concepts",),
    "gym_exercise": ("focus",),
    "drill": (),
    "scenario": ("expected_reasoning",),
    "challenge": (),
    "review": ("findings",),
    "comparison": (),
}
# What a drill takes besides an answer in words, by module kind.
RESPONSE_PARTS = {
    "debugging": frozenset({"code", "tests"}),
    "code_review": frozenset({"findings"}),
    "consistency": frozenset({"choice"}),
    "studio": frozenset({"choice"}),
}

PointIndex = Annotated[int, Field(ge=0, le=1000)]
Answer = Annotated[str, StringConstraints(strip_whitespace=True, max_length=MAX_ANSWER)]


class FindingIn(BaseModel):
    """Something the learner would change in a code review."""

    model_config = ConfigDict(extra="forbid")

    kind: Annotated[str, Field(min_length=1, max_length=40)]
    line: int | None = Field(default=None, ge=1, le=10_000)
    comment: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2_000)]


class TestCounts(BaseModel):
    """How many of a debugging challenge's cases the learner's code passed, as their browser
    reported it: learner code never runs on the server."""

    model_config = ConfigDict(extra="forbid")

    passed: int = Field(ge=0, le=1000)
    total: int = Field(ge=1, le=1000)


class DrillResponse(BaseModel):
    """What the learner did in a drill besides their words. Each kind of drill takes its own part."""

    model_config = ConfigDict(extra="forbid")

    # consistency: "consistent" or "inconsistent"; studio: the id of an approach.
    choice: Annotated[str, Field(min_length=1, max_length=120)] | None = None
    findings: Annotated[list[FindingIn], Field(max_length=20)] | None = None
    code: Annotated[str, Field(max_length=MAX_CODE)] | None = None
    tests: TestCounts | None = None


class ChoiceCheck(BaseModel):
    expected: str
    correct: bool


class PointFound(BaseModel):
    # The point's place in its list, from 0.
    point: int
    # The learner's own words that seem to cover it.
    quote: str


class PossibleMistake(BaseModel):
    mistake: str
    quote: str


class AutoCheck(BaseModel):
    """What the rules made of the answer. They compare words, so a match is a guess, and a point
    that was not found may still have been made in other words."""

    choice: ChoiceCheck | None = None
    # By list, as in self_check. None when the answer had no words to look at.
    points: dict[str, list[PointFound]] | None = None
    mistakes: list[PossibleMistake] = []
    # False when the words could not be read as sentences, so nothing was compared.
    readable: bool = True
    # Nothing but names in a row. Older checks do not have it.
    only_names: bool = False


class AttemptIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Made by the browser, so that a repeated request is the same attempt.
    id: uuid.UUID
    # Left out when the learner answered out loud.
    answer_text: Answer | None = None
    duration_ms: int | None = Field(default=None, ge=0, le=MAX_DURATION_MS)
    # The points the learner says they covered: positions, from 0, in each of the item's lists.
    covered: dict[str, Annotated[list[PointIndex], Field(max_length=100)]] = Field(default_factory=dict)
    response: DrillResponse | None = None
    # 0 could not answer, 1 got part of it, 2 got most of it, 3 could explain it well.
    rating: int = Field(ge=0, le=3)


class SelfCheckOut(BaseModel):
    covered: dict[str, list[int]]
    total: int


class AttemptOut(BaseModel):
    id: uuid.UUID
    module_id: str
    item_id: str
    # "typed", "spoken" (out loud, recorded or not) or "both" (typed, with a recording).
    answer_mode: str
    answer_text: str | None
    duration_ms: int | None
    response: DrillResponse | None
    self_check: SelfCheckOut | None
    auto_check: AutoCheck | None
    rating: int | None
    # Sent after the attempt is saved (POST /recordings).
    recording: RecordingOut | None
    created_at: datetime


class AttemptSaved(BaseModel):
    attempt: AttemptOut
    progress: ItemProgressOut


class AttemptPage(Page[AttemptOut]):
    pass


def _attempt_out(attempt: Attempt, recording: Recording | None) -> AttemptOut:
    return AttemptOut(
        id=attempt.id,
        module_id=attempt.module_id,
        item_id=attempt.item_id,
        answer_mode=attempt.answer_mode,
        answer_text=attempt.answer_text,
        duration_ms=attempt.duration_ms,
        response=DrillResponse(**attempt.response) if attempt.response else None,
        self_check=SelfCheckOut(**attempt.self_check) if attempt.self_check else None,
        auto_check=AutoCheck(**attempt.auto_check) if attempt.auto_check else None,
        rating=attempt.rating,
        recording=recording_out(recording) if recording else None,
        created_at=attempt.created_at,
    )


async def _recordings(db: AsyncSession, attempt_ids: list[uuid.UUID]) -> dict[uuid.UUID | None, Recording]:
    rows = await db.scalars(select(Recording).where(Recording.attempt_id.in_(attempt_ids)))
    return {row.attempt_id: row for row in rows}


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
            raise AppError(422, "unknown_point", "That is not one of the points in this list.")
    return {
        "covered": {name: sorted(set(points)) for name, points in covered.items() if points},
        "total": sum(sizes.values()),
    }


def _check_response(
    item: ContentItem, module: Module, response: DrillResponse | None
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """The response to store and the automatic check of it, or 422 if it does not fit the drill."""
    given = response.model_dump(exclude_none=True) if response else {}
    parts = RESPONSE_PARTS.get(module.kind, frozenset())
    if not given.keys() <= parts:
        raise AppError(422, "unexpected_response", "That does not belong to this kind of item.")
    body = item.body
    check = None
    if "choice" in parts:
        label = body.get("label") if module.kind == "consistency" else None
        choices = {"consistent", "inconsistent"} if label else {a["id"] for a in body.get("approaches") or []}
        if given.get("choice") not in choices:
            raise AppError(422, "choice_required", "Choose one of the options, then save.")
        if label:
            check = {"choice": {"expected": label, "correct": given["choice"] == label}}
    lines = len(str(body.get("submission") or "").splitlines())
    for finding in given.get("findings", []):
        if finding["kind"] not in (module.settings.get("finding_kinds") or []) or finding.get("line", 1) > lines:
            raise AppError(422, "unknown_finding", "A finding needs one of the listed kinds and a line of the code.")
    tests = given.get("tests")
    if tests and tests["passed"] > tests["total"]:
        raise AppError(422, "bad_test_counts", "More cases passed than there are.")
    return given or None, check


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
    settings: AppSettings,
) -> AttemptSaved:
    user_id = require_user_id(viewer)
    await limits.count_and_check(db, settings, (limits.ATTEMPTS_PER_USER, str(user_id)))
    item, module = await find_item(db, release_id, module_id, item_id)
    self_check = _self_check(item, body.covered)
    given, auto_check = _check_response(item, module, body.response)
    wrote = body.answer_text or (given and (given.get("findings") or given.get("code")))
    # One at a time for each learner, so two tabs cannot both build on the same old progress.
    await db.execute(select(User.id).where(User.id == user_id).with_for_update(key_share=True))
    saved = await db.get(Attempt, body.id)
    if saved is not None:
        progress = await db.get(ItemProgress, (user_id, module_id, item_id))
        if (saved.user_id, saved.module_id, saved.item_id) != (user_id, module_id, item_id) or progress is None:
            raise AppError(409, "attempt_id_in_use", "This attempt could not be saved. Try again.")
        response.status_code = 200
        return AttemptSaved(
            attempt=_attempt_out(saved, (await _recordings(db, [saved.id])).get(saved.id)),
            progress=_progress_out(progress),
        )

    moment = now()
    zone = await user_zone(db, user_id)
    await _count_towards_day(db, user_id, body.duration_ms or 0, moment, zone)
    attempt = Attempt(
        id=body.id,
        user_id=user_id,
        release_id=release_id,
        module_id=module_id,
        item_id=item_id,
        answer_mode="typed" if wrote else "spoken",
        answer_text=body.answer_text or None,
        duration_ms=body.duration_ms,
        response=given,
        self_check=self_check,
        auto_check=auto_check,
        rating=body.rating,
        created_at=moment,
    )
    db.add(attempt)
    await db.flush()
    await evaluate_attempt(db, attempt, item)
    progress = await _update_progress(db, user_id, item, body.rating, moment, zone)
    await db.commit()
    return AttemptSaved(attempt=_attempt_out(attempt, None), progress=_progress_out(progress))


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
    rows = (
        await db.scalars(
            select(Attempt)
            .where(*where)
            .order_by(Attempt.created_at.desc(), Attempt.id.desc())
            .offset(paging.offset)
            .limit(paging.page_size)
        )
    ).all()
    recordings = await _recordings(db, [row.id for row in rows])
    return AttemptPage(
        items=[_attempt_out(row, recordings.get(row.id)) for row in rows],
        page=paging.page,
        page_size=paging.page_size,
        total=total,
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
    return _attempt_out(attempt, (await _recordings(db, [attempt_id])).get(attempt_id))
