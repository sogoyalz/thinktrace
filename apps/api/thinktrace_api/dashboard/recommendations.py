"""What to practise next: fixed rules over what the learner has done, each with its reason.

No model and no randomness: the same facts always give the same suggestions. The rules look at
the same things a tutor would, in this order:

1. reviews that are due;
2. the part of explaining where feedback found least lately, with the drill it suggested;
3. a part that the feedback could not see in any of the last few sessions;
4. the next course chapter;
5. a problem on a topic the learner has not tried.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Literal

from thinktrace_api.feedback.session_rules import FOUND, NOT_OBSERVED, UNCHECKED

RuleName = Literal["reviews_due", "weakest_part", "not_observed", "next_chapter", "new_topic"]
TargetKind = Literal["reviews", "item", "lesson", "problem"]

# How many recent sessions count as "lately".
RECENT = 5
# A part is worth a suggestion while what the rules look for was found in fewer sessions than this.
OFTEN_ENOUGH = 0.7
# Nothing to see in this many sessions in a row is a habit, not one quiet session.
UNSEEN = 3


@dataclass(frozen=True)
class Place:
    """Something the learner can open. A module is the item's, or the lesson's."""

    kind: TargetKind
    title: str
    module_id: str | None = None
    module_kind: str | None = None
    id: str | None = None
    position: int | None = None


@dataclass(frozen=True)
class Seen:
    """One part of one session's feedback, with its level (feedback/session_rules.py)."""

    level: str
    drill: Place | None = None


@dataclass(frozen=True)
class Part:
    """One rubric criterion, over the learner's sessions, newest first."""

    id: str
    name: str
    seen: Sequence[Seen]


@dataclass(frozen=True)
class Facts:
    due: int = 0
    parts: Sequence[Part] = ()
    next_chapter: Place | None = None
    # The finished one right before it. None when the next chapter is the first.
    previous_chapter: str | None = None
    new_problem: Place | None = None
    new_topic: str | None = None
    tried_any_problem: bool = False


@dataclass(frozen=True)
class Recommendation:
    rule: RuleName
    title: str
    # Follows "Because" on the page.
    reason: str
    target: Place


def _times(count: int, word: str) -> str:
    return f"{count} {word}s" if count != 1 else f"one {word}"


def _lower(name: str) -> str:
    return name[:1].lower() + name[1:]


def reviews_due(facts: Facts) -> Recommendation | None:
    if facts.due == 0:
        return None
    what = _times(facts.due, "answer")
    return Recommendation(
        "reviews_due",
        f"Review {what}",
        f"{what} {'is' if facts.due == 1 else 'are'} due today. Coming back to them now helps you remember them.",
        Place("reviews", "Due for review"),
    )


def weakest_part(facts: Facts) -> Recommendation | None:
    rated: list[tuple[float, int, Part, list[Seen]]] = []
    for at, part in enumerate(facts.parts):
        # What nobody could check says nothing about how the part went.
        lately = [s for s in part.seen[:RECENT] if s.level not in (NOT_OBSERVED, UNCHECKED)]
        if lately:
            rated.append((sum(s.level == FOUND for s in lately) / len(lately), at, part, lately))
    for found, _, part, lately in sorted(rated, key=lambda r: r[:2]):
        if found >= OFTEN_ENOUGH:
            return None
        drill = next((s.drill for s in lately if s.drill is not None), None)
        if drill is not None:
            others = [r[0] for r in rated if r[2] is not part]
            if others and found < min(others):
                reason = (
                    f"feedback found less for {_lower(part.name)} than for the other parts of your recent sessions."
                )
            else:
                # Nothing to compare with, or another part went as badly and has no drill.
                gaps = sum(s.level != FOUND for s in lately)
                reason = f"feedback found gaps in {_lower(part.name)} in {_times(gaps, 'recent session')}."
            return Recommendation("weakest_part", drill.title, reason, drill)
    return None


def not_observed(facts: Facts) -> Recommendation | None:
    for part in facts.parts:
        lately = part.seen[:UNSEEN]
        if len(lately) < UNSEEN or any(s.level != NOT_OBSERVED for s in lately):
            continue
        drill = next((s.drill for s in lately if s.drill is not None), None)
        if drill is not None:
            return Recommendation(
                "not_observed",
                drill.title,
                f"your last {UNSEEN} sessions had nothing to go on for {_lower(part.name)}.",
                drill,
            )
    return None


def next_chapter(facts: Facts) -> Recommendation | None:
    if facts.next_chapter is None:
        return None
    reason = (
        "the course teaches how to explain your thinking, one short chapter at a time."
        if facts.previous_chapter is None
        else f"it comes after “{facts.previous_chapter}”, which you finished."
    )
    return Recommendation("next_chapter", facts.next_chapter.title, reason, facts.next_chapter)


def new_topic(facts: Facts) -> Recommendation | None:
    if facts.new_problem is None or facts.new_topic is None:
        return None
    reason = (
        f"you have not tried a problem on {facts.new_topic} yet."
        if facts.tried_any_problem
        else "it is a good first problem to solve and explain."
    )
    return Recommendation("new_topic", facts.new_problem.title, reason, facts.new_problem)


RULES: tuple[Callable[[Facts], Recommendation | None], ...] = (
    reviews_due,
    weakest_part,
    not_observed,
    next_chapter,
    new_topic,
)


def recommend(facts: Facts) -> list[Recommendation]:
    """Every rule's suggestion, in order, without sending the learner to one place twice."""
    chosen: list[Recommendation] = []
    for rule in RULES:
        suggestion = rule(facts)
        if suggestion is not None and all(suggestion.target != other.target for other in chosen):
            chosen.append(suggestion)
    return chosen
