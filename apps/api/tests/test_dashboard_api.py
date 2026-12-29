"""The dashboard's routes, for a learner whose activity is known."""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest
from sqlalchemy import event as sa_event
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from tests import factories as f
from tests.conftest import client_for
from tests.content_seed import V1, Seeded, build_app
from tests.test_sessions_api import Learner, ada, content, learners
from thinktrace_api.feedback import ENGINE
from thinktrace_api.models import (
    Attempt,
    AudioClip,
    DailyActivity,
    Evaluation,
    Finding,
    ItemProgress,
    LessonProgress,
    PracticeSession,
    Rubric,
    Run,
    User,
    UserSettings,
)
from thinktrace_api.routers import dashboard

__all__ = ["ada", "content", "learners"]  # fixtures, used by name
pytestmark = pytest.mark.anyio

PANELS = ("summary", "activity", "skills", "review-queue", "recommendations")
TODAY = date(2026, 12, 16)  # a Wednesday
NOON = datetime(2026, 12, 16, 12, tzinfo=UTC)


@pytest.fixture(autouse=True)
def clock(monkeypatch: pytest.MonkeyPatch) -> dict[str, datetime]:
    time = {"now": NOON}
    monkeypatch.setattr(dashboard, "now", lambda: time["now"])
    return time


@contextmanager
def count_queries(connection: AsyncConnection) -> Iterator[list[str]]:
    seen: list[str] = []

    def note(_c: Any, _cur: Any, statement: str, *_: Any) -> None:
        if statement.startswith(("SELECT", "WITH")):
            seen.append(statement)

    sa_event.listen(connection.sync_connection, "before_cursor_execute", note)
    try:
        yield seen
    finally:
        sa_event.remove(connection.sync_connection, "before_cursor_execute", note)


async def active(session: AsyncSession, user: User, *days: date, minutes: int = 10) -> None:
    await f.add(session, *(DailyActivity(user_id=user.id, day=day, minutes=minutes) for day in days))


def ago(days: int) -> date:
    return TODAY - timedelta(days=days)


async def reviewed(
    session: AsyncSession,
    user: User,
    release_id: uuid.UUID,
    levels: dict[str, str],
    *,
    when: datetime = NOON,
    dispute: str = "none",
    drill: bool = False,
) -> PracticeSession:
    """A finished session on pair-sum with feedback."""
    made = f.practice_session(user.id, release_id, status="review_ready", created_at=when)
    await f.add(session, made)
    evaluation = Evaluation(session_id=made.id, engine=ENGINE, input_digest="d", output={}, evaluated_at=when)
    await f.add(session, evaluation)
    await f.add(
        session,
        *(
            Finding(
                evaluation_id=evaluation.id,
                position=at,
                criterion_id=criterion,
                kind="unobserved" if level == "not_observed" else "observed-gap",
                level=level,
                explanation="e",
                dispute_status=dispute,
                suggested_module_id="pressure" if drill else None,
                suggested_item_id="greedy-coins" if drill else None,
            )
            for at, (criterion, level) in enumerate(levels.items())
        ),
    )
    return made


# --- someone new ----------------------------------------------------------------------------


async def test_a_new_learner_has_an_empty_dashboard_with_somewhere_to_start(ada: Learner) -> None:
    summary = await ada.get("/dashboard/summary")
    assert summary["today"] == {
        "day": "2026-12-16",
        "minutes": 0,
        "attempts": 0,
        "sessions": 0,
        "goal_minutes": 15,
    }
    assert (summary["streak"], summary["resume"], summary["recent"]) == ({"current": 0, "best": 0}, None, [])
    assert (summary["problems"]["solved"], summary["problems"]["attempted"], summary["problems"]["total"]) == (0, 0, 3)
    assert (await ada.get("/dashboard/skills")) == {"sessions": 0, "skills": []}
    assert (await ada.get("/dashboard/review-queue")) == {"total": 0, "items": [], "next_at": None}
    assert (await ada.get("/dashboard/activity"))["days"] == []
    found = await ada.get("/dashboard/recommendations")
    assert [r["rule"] for r in found] == ["next_chapter", "new_topic"]
    assert found[1]["target"]["id"] == "pair-sum"  # the easiest


@pytest.mark.parametrize("panel", PANELS)
async def test_the_dashboard_is_for_its_learner(panel: str, ada: Learner, connection: AsyncConnection) -> None:
    response = await ada.client.get(f"{V1}/dashboard/{panel}")
    assert response.headers["cache-control"] == "private, no-store"
    async with client_for(build_app(connection)) as stranger:
        assert (await stranger.get(f"{V1}/dashboard/{panel}")).status_code == 401


# --- days -----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("days", "current", "best"),
    [
        ([0], 1, 1),
        ([1], 1, 1),  # today is not over
        ([2], 0, 1),
        ([0, 1, 2], 3, 3),
        ([1, 2, 4, 5, 6, 7], 2, 4),
        ([-1, 0, 1], 3, 3),  # flew west: "tomorrow" is already in there
    ],
)
async def test_the_streak(ada: Learner, session: AsyncSession, days: list[int], current: int, best: int) -> None:
    await active(session, ada.user, *(ago(d) for d in days))
    await f.add(session, DailyActivity(user_id=ada.user.id, day=ago(3)))  # a row with nothing in it
    assert (await ada.get("/dashboard/summary"))["streak"] == {"current": current, "best": best}


@pytest.mark.parametrize(
    ("zone", "today", "current"),
    [("UTC", "2026-12-16", 0), ("America/Los_Angeles", "2026-12-15", 1), ("Pacific/Auckland", "2026-12-16", 0)],
)
async def test_today_is_the_learners_own_day(
    ada: Learner, session: AsyncSession, clock: dict[str, datetime], zone: str, today: str, current: int
) -> None:
    clock["now"] = datetime(2026, 12, 16, 2, tzinfo=UTC)
    settings = await session.get_one(UserSettings, ada.user.id)
    settings.timezone, settings.daily_goal_minutes = zone, 0
    await session.flush()
    await active(session, ada.user, date(2026, 12, 14))
    summary = await ada.get("/dashboard/summary")
    assert (summary["today"]["day"], summary["streak"]["current"]) == (today, current)
    assert summary["today"]["goal_minutes"] == 0  # no goal, as they chose


async def test_activity_is_twelve_whole_weeks_by_default(ada: Learner, session: AsyncSession) -> None:
    await active(session, ada.user, TODAY, date(2026, 9, 28), date(2026, 9, 27))
    found = await ada.get("/dashboard/activity")
    assert (found["start"], found["end"]) == ("2026-09-28", "2026-12-16")
    assert date.fromisoformat(found["start"]).weekday() == 0
    assert [d["day"] for d in found["days"]] == ["2026-09-28", "2026-12-16"]
    one = await ada.get("/dashboard/activity?from=2026-09-27&to=2026-09-27")
    assert [d["minutes"] for d in one["days"]] == [10]


@pytest.mark.parametrize("dates", ["from=2026-12-02&to=2026-12-01", "from=2020-01-01&to=2026-12-01", "to=0001-01-20"])
async def test_wrong_dates(ada: Learner, dates: str) -> None:
    assert (await ada.get(f"/dashboard/activity?{dates}", 422))["error"]["code"] == "bad_dates"


# --- progress -------------------------------------------------------------------------------


async def test_progress_counts_each_thing_once(ada: Learner, session: AsyncSession, content: Seeded) -> None:
    me, r = ada.user.id, content.release_id
    solved = f.practice_session(me, r, "pair-sum", status="review_ready")
    await f.add(
        session,
        solved,
        f.practice_session(me, r, "pair-sum", status="active"),
        f.practice_session(me, r, "word-ladder", status="review_ready"),
        LessonProgress(user_id=me, module_id="course", item_id="course-01", completed_at=NOON),
        ItemProgress(user_id=me, module_id="os", item_id="os-processes", attempts_count=2),
        ItemProgress(user_id=me, module_id="os", item_id="gone-from-the-content", attempts_count=1),
    )
    run = {"session_id": solved.id, "revision": 1, "results": [], "elapsed_ms": 1, "runner_version": "1", "t_ms": 1}
    await f.add(
        session,
        *(Run(client_run_id=str(n), kind="submit", status="pass", passed=2, total=2, **run) for n in range(2)),
    )
    summary = await ada.get("/dashboard/summary")
    totals = {m["module_id"]: (m["done"], m["total"]) for m in summary["modules"]}
    assert totals == {"course": (1, 1), "os": (1, 3), "pressure": (0, 1), "debugging": (0, 1)}
    problems = summary["problems"]
    assert (problems["solved"], problems["attempted"], problems["total"]) == (1, 1, 3)
    assert problems["by_difficulty"] == [
        {"name": "easy", "solved": 1, "attempted": 0, "total": 1},
        {"name": "medium", "solved": 0, "attempted": 0, "total": 1},
        {"name": "hard", "solved": 0, "attempted": 1, "total": 1},
    ]
    assert [t["name"] for t in problems["by_topic"]] == ["backtracking", "graphs", "hashing"]
    # The course is finished and two topics are tried, so the third is what is new.
    (new,) = await ada.get("/dashboard/recommendations")
    assert (new["target"]["id"], new["reason"]) == (
        "all-subsets",
        "you have not tried a problem on backtracking yet.",
    )


async def test_the_reason_for_a_chapter_names_the_one_right_before_it(
    ada: Learner, session: AsyncSession, content: Seeded
) -> None:
    for at in (2, 3):
        chapter = f.item(content.release_id, f"course-0{at}", "course", kind="chapter", title=f"Ch {at}", position=at)
        await f.add(session, chapter)

    async def finish(at: int) -> tuple[str, str]:
        lesson = LessonProgress(user_id=ada.user.id, module_id="course", item_id=f"course-0{at}", completed_at=NOON)
        await f.add(session, lesson)
        found = next(r for r in await ada.get("/dashboard/recommendations") if r["rule"] == "next_chapter")
        return found["target"]["id"], found["reason"]

    # Somebody who begins with the third is still offered the first, but it does not come after it.
    offered, reason = await finish(3)
    assert offered == "course-01"
    assert "comes after" not in reason
    offered, reason = await finish(1)
    assert offered == "course-02"
    assert reason == "it comes after “Course 1: technical interviews”, which you finished."


async def test_the_newest_unfinished_thing_is_the_one_to_continue(
    ada: Learner, session: AsyncSession, content: Seeded
) -> None:
    me = ada.user.id
    await f.add(session, LessonProgress(user_id=me, module_id="course", item_id="course-01", updated_at=NOON))
    resume = (await ada.get("/dashboard/summary"))["resume"]
    assert (resume["kind"], resume["id"], resume["detail"]) == ("lesson", "course-01", "course")
    open_one = f.practice_session(me, content.release_id, status="active", updated_at=NOON + timedelta(hours=1))
    await f.add(session, open_one)
    resume = (await ada.get("/dashboard/summary"))["resume"]
    assert (resume["kind"], resume["id"], resume["title"]) == ("session", str(open_one.id), "Pair Sum")


async def test_recent_work_is_sessions_and_answers_together(
    ada: Learner, session: AsyncSession, content: Seeded, learners: Any
) -> None:
    me, r = ada.user.id, content.release_id
    other = (await learners()).user.id

    def answer(user_id: uuid.UUID, hours: int) -> Attempt:
        when = NOON - timedelta(hours=hours)
        return Attempt(
            user_id=user_id,
            release_id=r,
            module_id="os",
            item_id="os-deadlock",
            answer_mode="typed",
            answer_text="private words",
            rating=2,
            created_at=when,
        )

    await f.add(
        session,
        *(answer(me, 2 * n + 1) for n in range(7)),
        *(f.practice_session(me, r, status="review_ready", created_at=NOON - timedelta(hours=2 * n)) for n in range(7)),
        answer(other, 0),
    )
    recent = (await ada.get("/dashboard/summary"))["recent"]
    assert [x["kind"] for x in recent] == ["session", "answer"] * 5
    assert (recent[1]["title"], recent[1]["module_title"], recent[1]["rating"]) == (
        "What is a deadlock?",
        "Operating systems",
        2,
    )
    assert "private words" not in str(recent)


async def test_reviews_are_the_longest_overdue_first(ada: Learner, session: AsyncSession) -> None:
    me = ada.user.id
    due = {"os-processes": -1, "os-deadlock": -5, "os-scheduling": 24, "gone-from-the-content": -9}
    await f.add(
        session,
        *(
            ItemProgress(user_id=me, module_id="os", item_id=item, next_review_at=NOON + timedelta(hours=h))
            for item, h in due.items()
        ),
    )
    queue = await ada.get("/dashboard/review-queue?limit=1")
    assert (queue["total"], [i["id"] for i in queue["items"]]) == (2, ["os-deadlock"])
    assert datetime.fromisoformat(queue["next_at"]) == NOON + timedelta(hours=24)
    first = (await ada.get("/dashboard/recommendations"))[0]
    assert (first["rule"], first["title"]) == ("reviews_due", "Review 2 answers")


# --- feedback -------------------------------------------------------------------------------


async def test_skills_show_each_part_over_time(ada: Learner, session: AsyncSession, content: Seeded) -> None:
    me, r = ada.user, content.release_id
    rubric = await session.get_one(Rubric, (r, "pair-sum"))
    rubric.criteria = [{"id": "approach", "name": "Approach"}, {"id": "testing", "name": "Testing"}]
    lately = [{"approach": "found", "testing": "not_observed"}, {"approach": "found", "testing": "partly"}]
    for days, levels in enumerate(lately):
        await reviewed(session, me, r, levels, when=NOON - timedelta(days=days), drill=True)
    await reviewed(session, me, r, {"approach": "conflict"}, when=NOON - timedelta(days=3), dispute="accepted")
    found = await ada.get("/dashboard/skills")
    assert found["sessions"] == 2
    assert [(s["name"], [p["level"] for p in s["points"]], s["not_observed"]) for s in found["skills"]] == [
        ("Approach", ["found", "found"], 0),
        ("Testing", ["partly", "not_observed"], 1),
    ]
    first = (await ada.get("/dashboard/recommendations"))[0]
    assert (first["rule"], first["target"]["module_id"], first["target"]["id"]) == (
        "weakest_part",
        "pressure",
        "greedy-coins",
    )
    assert first["reason"].startswith("feedback found less for testing")


async def test_only_the_current_feedback_of_the_newest_sessions_counts(
    ada: Learner, session: AsyncSession, content: Seeded
) -> None:
    for days in range(12):
        made = await reviewed(
            session, ada.user, content.release_id, {"assumptions": "partly"}, when=NOON - timedelta(days=days)
        )
        newer = Evaluation(
            session_id=made.id, engine=ENGINE, input_digest="e", output={}, evaluated_at=NOON + timedelta(days=1)
        )
        await f.add(session, newer)
        await f.add(
            session,
            Finding(
                evaluation_id=newer.id,
                position=0,
                criterion_id="assumptions",
                kind="observed-gap",
                level="found",
                explanation="e",
            ),
        )
    found = await ada.get("/dashboard/skills")
    assert (found["sessions"], [p["level"] for p in found["skills"][0]["points"]]) == (10, ["found"] * 10)


@pytest.mark.parametrize("engine", ["rules-v1", "rules-v2"])
async def test_feedback_from_the_earlier_rules_is_not_counted(
    ada: Learner, session: AsyncSession, content: Seeded, engine: str
) -> None:
    """The first gave scores, the second praised reasons that nobody had checked."""
    made = await reviewed(session, ada.user, content.release_id, {"approach": "found"})
    await session.execute(update(Evaluation).values(engine=engine))
    await session.commit()
    assert (await ada.get("/dashboard/skills"))["sessions"] == 0
    review = await ada.get(f"/sessions/{made.id}/review")
    assert (review["status"], review["findings"]) == ("outdated", [])


# --- lessons, speed -------------------------------------------------------------------------


async def test_finishing_a_lesson_counts_towards_the_day(
    ada: Learner, session: AsyncSession, content: Seeded, clock: dict[str, datetime]
) -> None:
    clock["now"] = datetime.now(UTC)
    clip = await session.get_one(AudioClip, (content.release_id, "course-01-01"))
    clip.duration_ms = 200_000
    await session.flush()
    for done in (False, True, True):
        await ada.send("POST", "/lessons/course-01/progress", {"last_turn_index": 0, "completed": done})
    assert (await ada.get("/dashboard/summary"))["today"]["minutes"] == 3


async def test_the_number_of_queries_does_not_grow_with_the_learners_work(
    ada: Learner, session: AsyncSession, content: Seeded, connection: AsyncConnection
) -> None:
    async def counts() -> dict[str, int]:
        found = {}
        for panel in PANELS:
            with count_queries(connection) as seen:
                await ada.get(f"/dashboard/{panel}")
            found[panel] = len(seen)
        return found

    # The app reads the maintenance switch once and keeps it for a few seconds: not a panel's query.
    await ada.get("/dashboard/summary")
    before = await counts()
    assert max(before.values()) <= 12
    me = ada.user.id
    await active(session, ada.user, *(ago(d) for d in range(30)))
    for days in range(6):
        await reviewed(
            session, ada.user, content.release_id, {"assumptions": "partly"}, when=NOON - timedelta(days=days)
        )
    await f.add(
        session,
        *(
            ItemProgress(user_id=me, module_id="os", item_id=item, next_review_at=NOON)
            for item in ("os-processes", "os-deadlock", "os-scheduling")
        ),
    )
    assert await counts() == before
