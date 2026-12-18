"""Questions: the knowledge, resume, behavioural and system design modules (Step 11).

Lists and filters are the catalogue's (/modules/{id}/items). These routes add what the answer
page needs: a question found by its id alone, since ids are unique across the question modules
(a test on the real content checks it), and a short set of questions to work through.
"""

from __future__ import annotations

from typing import Annotated, Literal, cast

from fastapi import APIRouter, Query
from pydantic import BaseModel
from sqlalchemy import ColumnElement, and_, func, select

from thinktrace_api.content_release import ActiveRelease
from thinktrace_api.db import DbSession
from thinktrace_api.models import AudioClip, ContentItem, ItemProgress, Module
from thinktrace_api.routers.catalog import ItemDetail, ShortFilter, item_detail, mine
from thinktrace_api.routers.common import NOT_FOUND_ERRORS, Slug, SlugFilter, not_found
from thinktrace_api.viewer import CurrentViewer, SignedIn, require_user_id

router = APIRouter(tags=["questions"])

QUESTION_MODULE_KINDS = ("knowledge", "resume", "behavioral", "system_design")
QuestionModuleKind = Literal["knowledge", "resume", "behavioral", "system_design"]
MAX_SET = 20


class QuestionDetail(ItemDetail):
    module_title: str
    module_kind: QuestionModuleKind
    # A way to order an answer, for questions about the learner's own experience.
    structure: list[str]
    # General advice for the whole module.
    framing: str | None
    # Clips with a stored file: the question read out, and a spoken example answer.
    question_clip: str | None
    walkthrough_clip: str | None


class QuestionSet(BaseModel):
    ids: list[str]


@router.get("/questions/{item_id}", response_model=QuestionDetail, responses=NOT_FOUND_ERRORS)
async def get_question(
    item_id: Slug, db: DbSession, release_id: ActiveRelease, viewer: CurrentViewer
) -> QuestionDetail:
    found = (
        await db.execute(
            select(ContentItem, Module)
            .join(Module, and_(Module.release_id == ContentItem.release_id, Module.id == ContentItem.module_id))
            .where(
                ContentItem.release_id == release_id,
                ContentItem.id == item_id,
                Module.kind.in_(QUESTION_MODULE_KINDS),
            )
            .order_by(Module.position)
            .limit(1)
        )
    ).first()
    if found is None:
        raise not_found("question", "question_not_found")
    item, module = found
    named = {key: item.body.get(key) for key in ("audio", "walkthrough_audio")}
    stored = set(
        await db.scalars(
            select(AudioClip.asset_id).where(
                AudioClip.release_id == release_id,
                AudioClip.asset_id.in_([clip for clip in named.values() if clip]),
                AudioClip.storage_key.is_not(None),
            )
        )
    )
    detail = await item_detail(db, viewer, item)
    return QuestionDetail(
        **detail.model_dump(),
        module_title=module.title,
        module_kind=cast(QuestionModuleKind, module.kind),
        structure=item.body.get("structure") or module.settings.get("structure") or [],
        framing=module.settings.get("framing"),
        question_clip=named["audio"] if named["audio"] in stored else None,
        walkthrough_clip=named["walkthrough_audio"] if named["walkthrough_audio"] in stored else None,
    )


@router.get("/question-sets", response_model=QuestionSet)
async def question_set(
    db: DbSession,
    release_id: ActiveRelease,
    viewer: SignedIn,
    pick: Literal["random", "due"],
    count: Annotated[int, Query(ge=1, le=MAX_SET)] = 5,
    module: SlugFilter = None,
    level: ShortFilter = None,
) -> QuestionSet:
    """Question ids to work through: any at random, or the reviews that are due, longest wait
    first. From one module, or from all of them. Fewer than `count` when there are not enough."""
    user_id = require_user_id(viewer)
    where: list[ColumnElement[bool]] = [
        ContentItem.release_id == release_id,
        Module.kind.in_(QUESTION_MODULE_KINDS),
    ]
    if module is not None:
        where.append(ContentItem.module_id == module)
    if level is not None:
        where.append(ContentItem.level == level)
    query = select(ContentItem.id).join(
        Module, and_(Module.release_id == ContentItem.release_id, Module.id == ContentItem.module_id)
    )
    if pick == "due":
        query = query.join(
            ItemProgress,
            and_(
                ItemProgress.user_id == user_id,
                ItemProgress.module_id == ContentItem.module_id,
                ItemProgress.item_id == ContentItem.id,
            ),
        ).order_by(ItemProgress.next_review_at, Module.position, ContentItem.position)
        where.append(mine("due", user_id))
    else:
        query = query.order_by(func.random())
    return QuestionSet(ids=list(await db.scalars(query.where(*where).limit(count))))
