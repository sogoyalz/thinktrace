"""Drills: the exercises, gym, interruptions, pressure, debugging, code review, consistency and
solution studio modules (Step 12).

Lists, filters and bookmarks are the catalogue's, and answers are saved as attempts. These routes
add what the drill page needs: one drill with its module's parts, the problem it is about, its
clips and the drill after it, and a short set to work through.

A drill can be asked for by its number in the module as well as its id, because some ids give the
answer away: the two versions of a consistency drill end in "-buggy" and "-fixed".
"""

from __future__ import annotations

import uuid
from typing import Annotated, Literal, cast

from fastapi import APIRouter, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.content_release import ActiveRelease
from thinktrace_api.db import DbSession
from thinktrace_api.models import AudioClip, ContentItem, Module, Problem
from thinktrace_api.routers.catalog import ItemDetail, ShortFilter, item_detail
from thinktrace_api.routers.common import MAX_SLUG_LENGTH, NOT_FOUND_ERRORS, SLUG_PATTERN, Slug, not_found
from thinktrace_api.routers.questions import SetCount, SetPick, pick_items
from thinktrace_api.viewer import CurrentViewer, SignedIn, require_user_id

router = APIRouter(tags=["drills"])

DrillModuleKind = Literal[
    "exercises", "gym", "interruptions", "pressure", "debugging", "code_review", "consistency", "studio"
]
DRILL_MODULE_KINDS: tuple[DrillModuleKind, ...] = (
    "exercises",
    "gym",
    "interruptions",
    "pressure",
    "debugging",
    "code_review",
    "consistency",
    "studio",
)
MAX_NUMBER_DIGITS = 6


class DrillPlace(BaseModel):
    """Enough to link to a drill. Positions count from 0."""

    id: str
    position: int


class DrillProblem(BaseModel):
    """The coding problem a drill is about."""

    id: str
    title: str
    statement: str


class DrillDetail(ItemDetail):
    module_title: str
    module_kind: DrillModuleKind
    module_count: int
    # The drill after this one in the module; null for the last.
    next: DrillPlace | None
    problem: DrillProblem | None
    # How an answer to the challenge's cases is compared (debugging only).
    check_mode: str
    # What each focus of a gym exercise means.
    criteria: dict[str, str]
    # The kinds a code review finding can have.
    finding_kinds: list[str]
    # Clips with a stored file: the prompt, the hint, and what is said once the answer is shown.
    prompt_clip: str | None
    hint_clip: str | None
    reveal_clip: str | None
    # The words of the last of these, whether or not it can be played.
    reveal_text: str | None


class DrillSet(BaseModel):
    items: list[DrillPlace]


def _clip_ids(item: ContentItem, kind: str) -> dict[str, str | None]:
    body = item.body
    if kind == "debugging":
        clips = body.get("audio_clips") or {}
        return {"prompt": clips.get("question"), "hint": clips.get("hint"), "reveal": clips.get("explanation")}
    if kind == "consistency":
        return {"prompt": None, "hint": None, "reveal": body.get("reveal_audio")}
    if kind == "studio":  # the clip is the summary
        return {"prompt": None, "hint": None, "reveal": body.get("audio")}
    return {"prompt": body.get("audio"), "hint": None, "reveal": None}


async def _find(db: AsyncSession, release_id: uuid.UUID, module_id: str, ref: str) -> tuple[ContentItem, Module]:
    module = await db.scalar(
        select(Module).where(
            Module.release_id == release_id, Module.id == module_id, Module.kind.in_(DRILL_MODULE_KINDS)
        )
    )
    if module is None:
        raise not_found("drill module", "module_not_found")
    by_number = ref.isdecimal() and len(ref) <= MAX_NUMBER_DIGITS
    item = await db.scalar(
        select(ContentItem).where(
            ContentItem.release_id == release_id,
            ContentItem.module_id == module_id,
            ContentItem.position == int(ref) - 1 if by_number else ContentItem.id == ref,
        )
    )
    if item is None:
        raise not_found("drill", "drill_not_found")
    return item, module


@router.get("/drills/{module_id}/{ref}", response_model=DrillDetail, responses=NOT_FOUND_ERRORS)
async def get_drill(
    module_id: Slug, ref: Slug, db: DbSession, release_id: ActiveRelease, viewer: CurrentViewer
) -> DrillDetail:
    """One drill, by its id or its number in the module (from 1)."""
    item, module = await _find(db, release_id, module_id, ref)
    in_module = (ContentItem.release_id == release_id, ContentItem.module_id == module_id)
    count = int(await db.scalar(select(func.count()).select_from(ContentItem).where(*in_module)) or 0)
    after = (
        await db.execute(
            select(ContentItem.id, ContentItem.position)
            .where(*in_module, ContentItem.position > item.position)
            .order_by(ContentItem.position)
            .limit(1)
        )
    ).first()
    problem = await db.get(Problem, (release_id, item.problem_id)) if item.problem_id else None
    named = _clip_ids(item, module.kind)
    rows = await db.execute(
        select(AudioClip.asset_id, AudioClip.display_text, AudioClip.storage_key).where(
            AudioClip.release_id == release_id, AudioClip.asset_id.in_([clip for clip in named.values() if clip])
        )
    )
    clips = {row.asset_id: row for row in rows}
    playable = {name: clip if clip in clips and clips[clip].storage_key else None for name, clip in named.items()}
    reveal = clips.get(named["reveal"] or "")
    detail = await item_detail(db, viewer, item)
    return DrillDetail(
        **detail.model_dump(),
        module_title=module.title,
        module_kind=cast(DrillModuleKind, module.kind),
        module_count=count,
        next=DrillPlace(id=after.id, position=after.position) if after else None,
        problem=DrillProblem(id=problem.id, title=problem.title, statement=problem.statement) if problem else None,
        check_mode=problem.check_mode if problem else "exact",
        criteria=module.settings.get("criteria") or {},
        finding_kinds=module.settings.get("finding_kinds") or [],
        prompt_clip=playable["prompt"],
        hint_clip=playable["hint"],
        reveal_clip=playable["reveal"],
        reveal_text=reveal.display_text if reveal else None,
    )


@router.get("/drill-sets", response_model=DrillSet)
async def drill_set(
    db: DbSession,
    release_id: ActiveRelease,
    viewer: SignedIn,
    module: Annotated[str, Query(pattern=SLUG_PATTERN, max_length=MAX_SLUG_LENGTH)],
    pick: SetPick,
    count: SetCount = 5,
    level: ShortFilter = None,
) -> DrillSet:
    """Drills from one module to work through: any at random, or the reviews that are due,
    longest wait first."""
    user_id = require_user_id(viewer)
    picked = await pick_items(
        db, release_id, user_id, DRILL_MODULE_KINDS, pick=pick, count=count, module=module, level=level
    )
    return DrillSet(items=[DrillPlace(id=item_id, position=position) for item_id, position in picked])
