"""The learner's own plan (plan/builder.py): make it, change it, tick things off, remove it."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta
from typing import Annotated, Literal, cast

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.activity import local_day, user_zone
from thinktrace_api.auth.sessions import now
from thinktrace_api.content_release import active_release_id
from thinktrace_api.db import DbSession
from thinktrace_api.errors import AppError
from thinktrace_api.models import PracticePlan, UserSettings
from thinktrace_api.plan.builder import Aim, Focus, Kind, Phase, Wish, build, current_week, last_day
from thinktrace_api.plan.supply import read_supply
from thinktrace_api.routers.account import settings_row
from thinktrace_api.viewer import SignedIn, require_user_id

# For somebody who switched the daily goal off after making a plan.
DEFAULT_MINUTES = 15
FARTHEST = timedelta(days=730)

# Things to do outside the site. The website has their words (features/plan/tasks.ts).
Task = Literal["cv", "projects", "cv_checked", "roles", "applied", "stories", "questions", "setup"]


def _private(response: Response) -> None:
    response.headers["Cache-Control"] = "private, no-store"


router = APIRouter(prefix="/me/plan", tags=["plan"], dependencies=[Depends(_private)])


class PlanIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    aim: Aim
    interview_on: date | None = None
    days_a_week: int = Field(ge=1, le=7)
    # Also the daily goal on the dashboard: there is one, kept in the settings.
    minutes_a_day: int = Field(ge=5, le=240)
    focus: Annotated[list[Focus], Field(max_length=6)] = []
    # Begin again today, without what is done by now. A first plan always begins today.
    start_again: bool = False


class TaskIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    done: bool


class PlanItemOut(BaseModel):
    id: str
    title: str
    position: int
    done: bool


class PlanStepOut(BaseModel):
    kind: Kind
    title: str
    minutes: int
    module_id: str | None
    module_kind: str | None
    items: list[PlanItemOut]
    done: int


class PlanWeekOut(BaseModel):
    number: int
    starts_on: date
    ends_on: date
    phase: Phase
    steps: list[PlanStepOut]


class PlanOut(BaseModel):
    aim: Aim
    interview_on: date | None
    days_a_week: int
    minutes_a_day: int
    focus: list[Focus]
    ticked: list[Task]
    # The learner's own day.
    today: date
    starts_on: date
    # The last day it covers. An interview more than twelve weeks away is after it.
    ends_on: date
    # The number of this week; none once the plan is over.
    current: int | None
    weeks: list[PlanWeekOut]


async def _plan_out(db: AsyncSession, plan: PracticePlan) -> PlanOut:
    zone = await user_zone(db, plan.user_id)
    today = local_day(now(), zone)
    goal = await db.scalar(select(UserSettings.daily_goal_minutes).where(UserSettings.user_id == plan.user_id))
    wish = Wish(
        aim=cast(Aim, plan.aim),
        starts_on=local_day(plan.started_at, zone),
        interview_on=plan.interview_on,
        days_a_week=plan.days_a_week,
        minutes_a_day=goal or DEFAULT_MINUTES,
        focus=frozenset(cast(list[Focus], plan.focus)),
    )
    weeks = build(wish, await read_supply(db, plan.user_id, await active_release_id(db), plan.started_at))
    return PlanOut(
        aim=wish.aim,
        interview_on=wish.interview_on,
        days_a_week=wish.days_a_week,
        minutes_a_day=wish.minutes_a_day,
        focus=cast(list[Focus], plan.focus),
        ticked=cast(list[Task], plan.ticked),
        today=today,
        starts_on=wish.starts_on,
        ends_on=last_day(wish),
        current=current_week(weeks, today),
        weeks=[
            PlanWeekOut(
                number=week.number,
                starts_on=week.starts_on,
                ends_on=week.ends_on,
                phase=week.phase,
                steps=[
                    PlanStepOut(
                        kind=step.kind,
                        title=step.title,
                        minutes=step.minutes,
                        module_id=step.module_id,
                        module_kind=step.module_kind,
                        items=[
                            PlanItemOut(id=i.id, title=i.title, position=i.position, done=i.done) for i in step.items
                        ],
                        done=step.done,
                    )
                    for step in week.steps
                ],
            )
            for week in weeks
        ],
    )


async def _own_plan(db: AsyncSession, user_id: uuid.UUID) -> PracticePlan:
    # Locked, so that two ticks in a row do not undo each other.
    plan = await db.get(PracticePlan, user_id, with_for_update=True)
    if plan is None:
        raise AppError(404, "no_plan", "You have no plan yet.")
    return plan


@router.get("", response_model=PlanOut | None)
async def get_plan(viewer: SignedIn, db: DbSession) -> PlanOut | None:
    """The plan with its weeks, or null while there is none."""
    plan = await db.get(PracticePlan, require_user_id(viewer))
    return None if plan is None else await _plan_out(db, plan)


@router.put("", response_model=PlanOut, responses={422: {"description": "The interview is in the past or years away"}})
async def save_plan(body: PlanIn, viewer: SignedIn, db: DbSession) -> PlanOut:
    user_id = require_user_id(viewer)
    moment: datetime = now()
    today = local_day(moment, await user_zone(db, user_id))
    if body.interview_on is not None and not today <= body.interview_on <= today + FARTHEST:
        raise AppError(422, "bad_date", "Choose a date from today up to two years from now.")
    settings = await settings_row(db, user_id)
    settings.daily_goal_minutes = body.minutes_a_day
    first = {"user_id": user_id, "aim": body.aim, "days_a_week": body.days_a_week, "started_at": moment}
    # Saved twice at once, the second one finds the first.
    await db.execute(insert(PracticePlan).values(first).on_conflict_do_nothing())
    plan = await _own_plan(db, user_id)
    if body.start_again:
        plan.started_at = moment
    plan.aim = body.aim
    plan.interview_on = body.interview_on
    plan.days_a_week = body.days_a_week
    plan.focus = list(dict.fromkeys(body.focus))
    await db.commit()
    await db.refresh(plan)
    return await _plan_out(db, plan)


@router.put("/tasks/{task}", response_model=list[Task], responses={404: {"description": "There is no plan"}})
async def tick_task(task: Task, body: TaskIn, viewer: SignedIn, db: DbSession) -> list[Task]:
    """Tick something done outside the site, or take the tick back. Returns what is ticked."""
    plan = await _own_plan(db, require_user_id(viewer))
    others = [name for name in plan.ticked if name != task]
    plan.ticked = [*others, task] if body.done else others
    await db.commit()
    return cast(list[Task], plan.ticked)


@router.delete("", status_code=204)
async def remove_plan(viewer: SignedIn, db: DbSession) -> None:
    """Forget the plan. What the learner practised stays."""
    await db.execute(delete(PracticePlan).where(PracticePlan.user_id == require_user_id(viewer)))
    await db.commit()
