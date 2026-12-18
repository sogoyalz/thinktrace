"""When to practise an item again: a simple variant of the SM-2 method.

The learner rates each answer from 0 to 3. The gap before the next review is in whole days:

- 0 (could not answer): start again tomorrow, and later gaps grow more slowly.
- 1 (got part of it): keep the same gap, at least a day, and later gaps grow a little more slowly.
- 2 (got most of it): 1 day, then 6, then the last gap times the item's ease.
- 3 (could explain it well): the same, but the first gap is 4 days and later gaps grow faster.

Answering again before the review is due is extra practice. Remembering something seen an hour
ago says little about next week, so it never lengthens the gap; a 0 still starts it again.
"""

from __future__ import annotations

from dataclasses import dataclass

START_EASE = 2.5
MIN_EASE = 1.3
MAX_EASE = 3.0
MAX_INTERVAL_DAYS = 180
SECOND_INTERVAL_DAYS = 6
FIRST_INTERVAL_DAYS = {2: 1, 3: 4}
EASE_CHANGE = {0: -0.2, 1: -0.15, 2: 0.0, 3: 0.1}

# What the learner sees, from their latest rating.
STATUS_FOR_RATING = {0: "seen", 1: "practised", 2: "practised", 3: "confident"}


@dataclass(frozen=True)
class Schedule:
    interval_days: float
    ease: float


NEW = Schedule(interval_days=0, ease=START_EASE)


def next_schedule(current: Schedule, rating: int, *, due: bool) -> Schedule | None:
    """The item's new gap, counted from today, or None to leave its next review where it is.
    `due` is False when the learner answered before the review was due."""
    if rating not in EASE_CHANGE:
        raise ValueError(f"not a rating: {rating}")
    if rating > 0 and not due:
        return None
    ease = min(MAX_EASE, max(MIN_EASE, round(current.ease + EASE_CHANGE[rating], 2)))
    last = current.interval_days
    if rating == 0:
        days = 1.0
    elif rating == 1:
        days = max(1.0, last)
    elif last <= 0:
        days = float(FIRST_INTERVAL_DAYS[rating])
    elif last < SECOND_INTERVAL_DAYS:
        days = float(SECOND_INTERVAL_DAYS)
    else:
        days = float(round(last * ease))
    return Schedule(interval_days=min(days, float(MAX_INTERVAL_DAYS)), ease=ease)
