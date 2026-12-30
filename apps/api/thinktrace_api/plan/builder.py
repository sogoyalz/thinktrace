"""Spreads the site's lessons, problems, questions and drills over the weeks before an interview.

Fixed rules, without a database, a model or randomness: the same facts always give the same weeks.

- Each aim has shares: how much of the time goes to problems, lessons and so on. What the learner
  wants to work on gets twice its share.
- A week is filled step by step, always from the part that is furthest behind its share, until its
  time is used up. A part of the time is left free for answers that come back for review.
- Mock interviews start once a third of the weeks is over, or in the second week for those who want
  more of them. They stand at the end of their week. The last week is a light one.

What was done before the plan started is not planned again. Whatever is done after that is ticked.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Literal

Aim = Literal["internship", "new_grad", "job", "course"]
Focus = Literal["coding", "explaining", "knowledge", "about_you", "design", "mock"]
Kind = Literal["lesson", "problem", "questions", "drills", "mock"]
Phase = Literal["basics", "practice", "interviews", "last"]
Area = Literal["lessons", "problems", "knowledge", "about_you", "design", "drills"]

# Without a date the plan is this long, and with a far one it covers this much at most.
WEEKS_WITHOUT_DATE = 8
MAX_WEEKS = 12
# Nobody is asked for more than this in one week, whatever they typed in.
MAX_WEEK_MINUTES = 600
# The rest is for answers that come back for review.
PLANNED = 0.85
LAST_WEEK = 0.6
MOCK_MINUTES = 45

SHARES: Mapping[Aim, Mapping[Area, float]] = {
    "internship": {"problems": 40, "lessons": 15, "knowledge": 15, "about_you": 15, "design": 0, "drills": 15},
    "new_grad": {"problems": 40, "lessons": 10, "knowledge": 20, "about_you": 15, "design": 5, "drills": 10},
    "job": {"problems": 35, "lessons": 5, "knowledge": 15, "about_you": 15, "design": 20, "drills": 10},
    "course": {"problems": 20, "lessons": 25, "knowledge": 30, "about_you": 5, "design": 0, "drills": 20},
}
FOCUS_AREAS: Mapping[Focus, tuple[Area, ...]] = {
    "coding": ("problems",),
    "explaining": ("lessons", "drills"),
    "knowledge": ("knowledge",),
    "about_you": ("about_you",),
    "design": ("design",),
    "mock": (),
}
# The least an area gets once the learner asks for it.
ASKED_FOR = 15


@dataclass(frozen=True)
class Item:
    """One thing to open. `position` is there because some drills are addressed by number."""

    id: str
    title: str
    position: int
    done: bool = False


@dataclass(frozen=True)
class Step:
    kind: Kind
    title: str
    minutes: int
    items: tuple[Item, ...] = ()
    module_id: str | None = None
    module_kind: str | None = None

    @property
    def done(self) -> int:
        return sum(item.done for item in self.items)


@dataclass(frozen=True)
class Week:
    number: int
    starts_on: date
    # The last day that belongs to it.
    ends_on: date
    phase: Phase
    steps: tuple[Step, ...]


@dataclass(frozen=True)
class Wish:
    """What the learner asked for."""

    aim: Aim
    starts_on: date
    interview_on: date | None
    days_a_week: int
    minutes_a_day: int
    focus: frozenset[Focus] = frozenset()


@dataclass(frozen=True)
class Supply:
    """What there is to plan, in the order to take it, and how many mock interviews are done."""

    steps: Mapping[Area, Sequence[Step]] = field(default_factory=dict)
    mocks_done: int = 0


def shares(wish: Wish) -> dict[Area, float]:
    found = dict(SHARES[wish.aim])
    for focus in wish.focus:
        for area in FOCUS_AREAS[focus]:
            found[area] = max(found[area] * 2, ASKED_FOR)
    return {area: share for area, share in found.items() if share > 0}


def last_day(wish: Wish) -> date:
    """The last day to practise: the day before the interview, or the end of the last week."""
    longest = wish.starts_on + timedelta(weeks=MAX_WEEKS, days=-1)
    if wish.interview_on is None:
        return wish.starts_on + timedelta(weeks=WEEKS_WITHOUT_DATE, days=-1)
    # An interview today or tomorrow still leaves today.
    return min(longest, max(wish.starts_on, wish.interview_on - timedelta(days=1)))


def _mocks(number: int, weeks: int, minutes: float, wish: Wish) -> int:
    """How many mock interviews a week has. With little time a week, only every other week has one."""
    asked = "mock" in wish.focus
    basics = number <= weeks // 3
    if basics and (number == 1 or not asked):
        return 0
    if minutes < 2 * MOCK_MINUTES and (weeks - number) % 2 == 1:
        return 0
    return 2 if asked and not basics and minutes >= 4 * MOCK_MINUTES else 1


def _phase(number: int, weeks: int) -> Phase:
    if number == weeks and weeks > 2:
        return "last"
    if number <= weeks // 3:
        return "basics"
    return "practice" if number <= (2 * weeks) // 3 else "interviews"


def build(wish: Wish, supply: Supply) -> list[Week]:
    end = last_day(wish)
    count = (end - wish.starts_on).days // 7 + 1
    share = shares(wish)
    left = {area: list(supply.steps.get(area, ())) for area in share}
    spent = dict.fromkeys(share, 0.0)
    mocks = 0
    spare = 0.0
    weeks: list[Week] = []
    for number in range(1, count + 1):
        starts_on = wish.starts_on + timedelta(weeks=number - 1)
        ends_on = min(end, starts_on + timedelta(days=6))
        phase = _phase(number, count)
        # A week cut short by the interview has fewer days to practise on.
        days = max(1, round(wish.days_a_week * ((ends_on - starts_on).days + 1) / 7))
        minutes = min(MAX_WEEK_MINUTES, days * wish.minutes_a_day) * PLANNED
        if phase == "last":
            minutes *= LAST_WEEK
        budget = minutes + spare
        steps: list[Step] = []
        interviews: list[Step] = []
        for _ in range(_mocks(number, count, minutes, wish)):
            mocks += 1
            done = Item("mock", "Mock interview", mocks, done=mocks <= supply.mocks_done)
            interviews.append(Step("mock", "Mock interview", MOCK_MINUTES, (done,)))
            budget -= MOCK_MINUTES
        while True:
            open_areas = [area for area in left if left[area]]
            if not open_areas:
                break
            # The part furthest behind its share. The order of the shares settles a tie.
            behind = sorted(open_areas, key=lambda a: (spent[a] + left[a][0].minutes) / share[a])
            fitting = next((area for area in behind if left[area][0].minutes <= budget), None)
            if fitting is None:
                if steps or interviews:
                    break
                fitting = behind[0]  # a week always has something to do
            step = left[fitting].pop(0)
            spent[fitting] += step.minutes
            budget -= step.minutes
            steps.append(step)
        # Time too short for the next step is saved up for the week after, up to one week's worth.
        spare = max(0.0, min(budget, minutes))
        weeks.append(Week(number, starts_on, ends_on, phase, (*steps, *interviews)))
    return weeks


def current_week(weeks: Sequence[Week], today: date) -> int | None:
    """The number of the week `today` is in; None once they are all over."""
    if not weeks or today > weeks[-1].ends_on:
        return None
    return next((week.number for week in weeks if today <= week.ends_on), None)
