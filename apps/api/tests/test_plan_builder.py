"""The rules that spread a plan over its weeks, without a database."""

from __future__ import annotations

from dataclasses import replace
from datetime import date, timedelta
from typing import get_args

import pytest

from thinktrace_api.plan.builder import (
    FOCUS_AREAS,
    LAST_WEEK,
    MAX_WEEK_MINUTES,
    MAX_WEEKS,
    PLANNED,
    SHARES,
    WEEKS_WITHOUT_DATE,
    Aim,
    Area,
    Focus,
    Item,
    Kind,
    Step,
    Supply,
    Week,
    Wish,
    build,
    current_week,
    last_day,
    shares,
)

START = date(2026, 12, 16)
WISH = Wish("internship", START, None, days_a_week=5, minutes_a_day=60)


def steps(area: Area, count: int, minutes: int) -> list[Step]:
    kind: Kind = "problem" if area == "problems" else "lesson" if area == "lessons" else "questions"
    return [Step(kind, f"{area} {n}", minutes, (Item(f"{area}-{n}", area, n),)) for n in range(count)]


PLENTY = Supply(
    {
        "problems": steps("problems", 80, 30),
        "lessons": steps("lessons", 80, 10),
        "knowledge": steps("knowledge", 80, 15),
        "about_you": steps("about_you", 80, 15),
        "design": steps("design", 80, 30),
        "drills": steps("drills", 80, 15),
    }
)


def on(days: int) -> date:
    return START + timedelta(days=days)


def minutes(week: Week) -> int:
    return sum(step.minutes for step in week.steps)


def in_area(weeks: list[Week], area: Area) -> int:
    return sum(step.minutes for week in weeks for step in week.steps if step.title.startswith(area))


@pytest.mark.parametrize(
    ("interview", "weeks", "end"),
    [
        (None, WEEKS_WITHOUT_DATE, on(55)),
        (0, 1, START),  # today
        (1, 1, START),
        (7, 1, on(6)),
        (8, 2, on(7)),
        (28, 4, on(27)),
        (400, MAX_WEEKS, on(MAX_WEEKS * 7 - 1)),  # too far away for one plan
    ],
)
def test_the_weeks_end_the_day_before_the_interview(interview: int | None, weeks: int, end: date) -> None:
    wish = replace(WISH, interview_on=None if interview is None else on(interview))
    found = build(wish, PLENTY)
    assert (len(found), last_day(wish), found[-1].ends_on) == (weeks, end, end)
    assert [week.number for week in found] == list(range(1, weeks + 1))
    # Every day belongs to one week.
    assert found[0].starts_on == START
    assert all(a.ends_on + timedelta(days=1) == b.starts_on for a, b in zip(found, found[1:], strict=False))


@pytest.mark.parametrize("aim", get_args(Aim))
@pytest.mark.parametrize(("days", "a_day"), [(2, 5), (3, 15), (5, 60), (7, 240)])
def test_no_week_is_empty_or_asks_for_more_than_there_is_time(aim: Aim, days: int, a_day: int) -> None:
    found = build(replace(WISH, aim=aim, days_a_week=days, minutes_a_day=a_day, interview_on=on(60)), PLENTY)
    time = min(MAX_WEEK_MINUTES, days * a_day)
    assert all(week.steps for week in found)
    # What a short week left over is used later, so all of them together keep to the time. With almost
    # no time a week still has one step.
    longest = max(step.minutes for week in found for step in week.steps)
    assert sum(minutes(week) for week in found) <= max(PLANNED * time, longest) * len(found)


def test_the_time_goes_where_the_aim_says() -> None:
    found = build(replace(WISH, minutes_a_day=90), PLENTY)
    areas = {area: in_area(found, area) for area in SHARES["internship"]}
    total = sum(areas.values())
    for area, share in SHARES["internship"].items():
        assert areas[area] / total == pytest.approx(share / 100, abs=0.05), area
    assert areas["design"] == 0


def test_what_the_learner_asks_for_gets_more() -> None:
    assert set(FOCUS_AREAS) == set(get_args(Focus))
    plain = build(WISH, PLENTY)
    asked = build(replace(WISH, focus=frozenset({"knowledge", "design"})), PLENTY)
    assert in_area(asked, "knowledge") > 1.3 * in_area(plain, "knowledge")
    assert in_area(asked, "design") > 0  # not part of this aim otherwise
    assert shares(replace(WISH, focus=frozenset({"mock"}))) == shares(WISH)


def test_mock_interviews_come_after_the_basics_and_the_last_week_is_light() -> None:
    found = build(replace(WISH, interview_on=on(63)), PLENTY)
    mocks = [sum(step.kind == "mock" for step in week.steps) for week in found]
    assert mocks == [0, 0, 0, 1, 1, 1, 1, 1, 1]
    assert [week.phase for week in found] == [*["basics"] * 3, *["practice"] * 3, *["interviews"] * 2, "last"]
    assert minutes(found[-1]) <= minutes(found[-2]) * (LAST_WEEK + 0.15)
    eager = build(replace(WISH, focus=frozenset({"mock"}), interview_on=on(63)), PLENTY)
    assert [sum(step.kind == "mock" for step in week.steps) for week in eager] == [0, 1, 1, 2, 2, 2, 2, 2, 1]
    # After what prepares for them.
    assert all(step.kind != "mock" for step in eager[3].steps[:-2])
    # With an hour a week, a mock interview every week would leave time for nothing else.
    busy = build(replace(WISH, days_a_week=2, minutes_a_day=30, interview_on=on(63)), PLENTY)
    assert [sum(step.kind == "mock" for step in week.steps) for week in busy] == [0, 0, 0, 0, 1, 0, 1, 0, 1]


def test_mock_interviews_are_ticked_in_order() -> None:
    found = build(replace(WISH, interview_on=on(28)), replace(PLENTY, mocks_done=2))
    assert [step.done for week in found for step in week.steps if step.kind == "mock"] == [1, 1, 0]


def test_each_step_is_planned_once_and_in_order() -> None:
    found = build(WISH, PLENTY)
    problems = [step.title for week in found for step in week.steps if step.kind == "problem"]
    assert problems == [f"problems {n}" for n in range(len(problems))]


def test_doing_a_step_does_not_move_the_others() -> None:
    done = [replace(step, items=(replace(step.items[0], done=True),)) for step in PLENTY.steps["problems"]]
    after = build(WISH, Supply({**PLENTY.steps, "problems": done}))
    assert [[s.title for s in w.steps] for w in after] == [[s.title for s in w.steps] for w in build(WISH, PLENTY)]
    assert all(step.done == 1 for week in after for step in week.steps if step.kind == "problem")


def test_when_everything_is_planned_the_later_weeks_have_only_mock_interviews() -> None:
    found = build(WISH, Supply({"problems": steps("problems", 3, 30)}))
    assert sum(step.kind == "problem" for week in found for step in week.steps) == 3
    assert {step.kind for week in found[3:] for step in week.steps} == {"mock"}


def test_this_week() -> None:
    found = build(replace(WISH, interview_on=on(10)), PLENTY)
    assert [current_week(found, on(day)) for day in (-1, 0, 6, 7, 9, 10)] == [1, 1, 1, 2, 2, None]
    assert current_week([], START) is None
