"""The plan's routes, for a learner whose work is known."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from tests import factories as f
from tests.conftest import client_for
from tests.content_seed import V1, Seeded, build_app
from tests.test_sessions_api import Learner, ada, content, learners
from thinktrace_api.models import Attempt, LessonProgress, PracticePlan, Run, UserSettings
from thinktrace_api.routers import plan as routes

__all__ = ["ada", "content", "learners"]  # fixtures, used by name
pytestmark = pytest.mark.anyio

NOON = datetime(2026, 12, 16, 12, tzinfo=UTC)
WANTED: dict[str, Any] = {
    "aim": "internship",
    "interview_on": "2027-01-13",
    "days_a_week": 5,
    "minutes_a_day": 60,
    "focus": ["coding"],
}


@pytest.fixture(autouse=True)
def clock(monkeypatch: pytest.MonkeyPatch) -> dict[str, datetime]:
    time = {"now": NOON}
    monkeypatch.setattr(routes, "now", lambda: time["now"])
    return time


async def save(learner: Learner, status: int = 200, **changes: Any) -> Any:
    response = await learner.send("PUT", "/me/plan", {**WANTED, **changes})
    assert response.status_code == status, response.text
    return response.json()


def step(plan: Any, kind: str, module_id: str | None = None) -> Any:
    return next(s for week in plan["weeks"] for s in week["steps"] if (s["kind"], s["module_id"]) == (kind, module_id))


async def test_a_plan_is_made_kept_and_removed(ada: Learner, session: AsyncSession) -> None:
    assert await ada.get("/me/plan") is None
    made = await save(ada)
    assert {key: made[key] for key in WANTED} == WANTED
    assert (made["today"], made["starts_on"], made["ends_on"], made["current"]) == (
        "2026-12-16",
        "2026-12-16",
        "2027-01-12",
        1,
    )
    assert len(made["weeks"]) == 4
    assert await ada.get("/me/plan") == made
    # There is one daily goal, and the plan sets it.
    assert (await ada.get("/me/settings"))["daily_goal_minutes"] == 60
    assert (await ada.send("DELETE", "/me/plan")).status_code == 204
    assert await ada.get("/me/plan") is None
    assert (await ada.send("DELETE", "/me/plan")).status_code == 204


async def test_the_steps_open_what_is_in_the_content(ada: Learner) -> None:
    made = await save(ada, focus=["knowledge"])
    questions = step(made, "questions", "os")
    assert (questions["title"], questions["module_kind"], len(questions["items"])) == (
        "Operating systems",
        "knowledge",
        3,
    )
    assert step(made, "lesson", "course")["items"][0]["id"] == "course-01"
    # The easiest problem is the first one.
    assert step(made, "problem")["items"][0] == {"id": "pair-sum", "title": "Pair Sum", "position": 0, "done": False}
    # What feeds the feedback is not for learners.
    assert "coaching" not in str(made)


async def test_what_is_done_is_ticked_and_what_was_done_before_is_left_out(
    ada: Learner, session: AsyncSession, content: Seeded, clock: dict[str, datetime]
) -> None:
    me, r = ada.user.id, content.release_id

    def answer(item: str, when: datetime) -> Attempt:
        return Attempt(
            user_id=me,
            release_id=r,
            module_id="os",
            item_id=item,
            answer_mode="typed",
            answer_text="a",
            created_at=when,
        )

    await f.add(session, answer("os-processes", NOON - timedelta(days=1)))
    await save(ada)
    clock["now"] = NOON + timedelta(days=2)
    later = NOON + timedelta(days=1)
    solved = f.practice_session(me, r, "pair-sum", status="review_ready", created_at=later)
    mock = f.practice_session(me, r, "word-ladder", status="review_ready", mode="simulator", created_at=later)
    await f.add(
        session,
        answer("os-processes", later),  # again: it was done before the plan
        answer("os-deadlock", later),
        solved,
        mock,
        f.practice_session(me, r, "word-ladder", status="active", mode="simulator", created_at=later),
        LessonProgress(user_id=me, module_id="course", item_id="course-01", completed_at=later),
    )
    run = {"revision": 1, "results": [], "elapsed_ms": 1, "runner_version": "1", "t_ms": 1, "passed": 2, "total": 2}
    await f.add(
        session,
        Run(session_id=solved.id, client_run_id="1", kind="submit", status="pass", created_at=later, **run),
    )
    plan = await ada.get("/me/plan")
    questions = step(plan, "questions", "os")
    assert [(i["id"], i["done"]) for i in questions["items"]] == [("os-deadlock", True), ("os-scheduling", False)]
    assert questions["done"] == 1
    assert step(plan, "lesson", "course")["done"] == 1
    assert step(plan, "problem")["done"] == 1
    mocks = [s["done"] for week in plan["weeks"] for s in week["steps"] if s["kind"] == "mock"]
    assert (mocks[0], sum(mocks)) == (1, 1)

    # Changing it keeps the start and the ticks. Beginning again leaves out what is done.
    same = await save(ada, days_a_week=3)
    assert (same["starts_on"], step(same, "problem")["done"]) == ("2026-12-16", 1)
    again = await save(ada, start_again=True)
    assert again["starts_on"] == "2026-12-18"
    assert "pair-sum" not in str(again)
    assert not any(s["done"] for week in again["weeks"] for s in week["steps"])


async def test_the_days_are_the_learners_own(ada: Learner, session: AsyncSession, clock: dict[str, datetime]) -> None:
    settings = await session.get_one(UserSettings, ada.user.id)
    settings.timezone = "America/Los_Angeles"
    await session.flush()
    clock["now"] = datetime(2026, 12, 16, 2, tzinfo=UTC)
    made = await save(ada, interview_on="2026-12-15")  # still today there
    assert (made["today"], made["ends_on"], made["current"]) == ("2026-12-15", "2026-12-15", 1)
    clock["now"] += timedelta(days=3)
    assert (await ada.get("/me/plan"))["current"] is None


@pytest.mark.parametrize(
    "wrong",
    [
        {"interview_on": "2026-12-15"},
        {"interview_on": "2029-01-01"},
        {"aim": "fame"},
        {"days_a_week": 0},
        {"days_a_week": 8},
        {"minutes_a_day": 0},
        {"focus": ["luck"]},
        {"extra": 1},
    ],
)
async def test_a_wrong_answer_saves_nothing(ada: Learner, wrong: dict[str, Any]) -> None:
    await save(ada, 422, **wrong)
    assert await ada.get("/me/plan") is None
    assert (await ada.get("/me/settings"))["daily_goal_minutes"] == 15


async def test_without_a_daily_goal_the_plan_uses_the_usual_one(ada: Learner) -> None:
    await save(ada, focus=["coding", "coding"])
    assert (await ada.send("PATCH", "/me/settings", {"daily_goal_minutes": 0})).status_code == 200
    plan = await ada.get("/me/plan")
    assert (plan["minutes_a_day"], plan["focus"]) == (15, ["coding"])


async def test_things_outside_the_site_are_ticked_by_hand(ada: Learner) -> None:
    assert (await ada.send("PUT", "/me/plan/tasks/cv", {"done": True})).status_code == 404
    await save(ada)
    assert (await ada.send("PUT", "/me/plan/tasks/cv", {"done": True})).json() == ["cv"]
    assert (await ada.send("PUT", "/me/plan/tasks/stories", {"done": True})).json() == ["cv", "stories"]
    assert (await ada.send("PUT", "/me/plan/tasks/cv", {"done": True})).json() == ["stories", "cv"]
    assert (await ada.send("PUT", "/me/plan/tasks/stories", {"done": False})).json() == ["cv"]
    assert (await ada.send("PUT", "/me/plan/tasks/fame", {"done": True})).status_code == 422
    # A resume that is ready stays ready.
    assert (await save(ada, start_again=True))["ticked"] == ["cv"]


async def test_a_plan_is_for_its_learner(
    ada: Learner, learners: Any, session: AsyncSession, connection: AsyncConnection
) -> None:
    await save(ada)
    assert (await ada.client.get(f"{V1}/me/plan")).headers["cache-control"] == "private, no-store"
    eve = await learners()
    assert await eve.get("/me/plan") is None
    await eve.send("DELETE", "/me/plan")
    assert (await session.get_one(PracticePlan, ada.user.id)).interview_on == date(2027, 1, 13)
    async with client_for(build_app(connection)) as stranger:
        assert (await stranger.get(f"{V1}/me/plan")).status_code == 401
