"""When an item comes back for review (Step 11)."""

from __future__ import annotations

from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest

from thinktrace_api.activity import start_of_day_after
from thinktrace_api.spaced_review import MAX_EASE, MAX_INTERVAL_DAYS, MIN_EASE, NEW, Schedule, next_schedule


def gaps(*ratings: int) -> list[float]:
    """The gap after each rating, when every review is done on time."""
    current, days = NEW, []
    for rating in ratings:
        following = next_schedule(current, rating, due=True)
        assert following is not None
        current = following
        days.append(current.interval_days)
    return days


def test_good_answers_come_back_after_longer_and_longer_gaps() -> None:
    assert gaps(2, 2, 2, 2) == [1, 6, 15, 38]


def test_confident_answers_start_further_apart_and_grow_faster() -> None:
    assert gaps(3, 3, 3, 3) == [4, 6, 17, 49]


def test_no_answer_starts_again_tomorrow_and_slows_later_gaps() -> None:
    assert gaps(2, 2, 2, 0, 2, 2) == [1, 6, 15, 1, 6, 14]


def test_a_partial_answer_keeps_the_same_gap() -> None:
    assert gaps(1) == [1]
    assert gaps(2, 2, 2, 1) == [1, 6, 15, 15]


@pytest.mark.parametrize("rating", [1, 2, 3])
def test_extra_practice_before_the_review_is_due_changes_nothing(rating: int) -> None:
    assert next_schedule(Schedule(6, 2.5), rating, due=False) is None


def test_failing_before_the_review_is_due_starts_again() -> None:
    assert next_schedule(Schedule(15, 2.5), 0, due=False) == Schedule(1, 2.3)


def test_ease_and_gap_stay_within_their_limits() -> None:
    low = next_schedule(Schedule(1, MIN_EASE), 0, due=True)
    high = next_schedule(Schedule(170, MAX_EASE), 3, due=True)
    assert low == Schedule(1, MIN_EASE)
    assert high == Schedule(MAX_INTERVAL_DAYS, MAX_EASE)


def test_only_ratings_from_0_to_3_are_known() -> None:
    with pytest.raises(ValueError, match="not a rating"):
        next_schedule(NEW, 4, due=True)


def test_a_review_is_due_from_midnight_where_the_learner_is() -> None:
    # 20:00 UTC on the 18th is already 01:30 on the 19th in India.
    moment = datetime(2026, 12, 18, 20, 0, tzinfo=UTC)
    assert start_of_day_after(moment, UTC, 1) == datetime(2026, 12, 19, tzinfo=UTC)
    assert start_of_day_after(moment, ZoneInfo("Asia/Kolkata"), 1) == datetime(2026, 12, 19, 18, 30, tzinfo=UTC)


def test_midnight_is_right_across_a_clock_change() -> None:
    # London leaves summer time on 25 October 2026: midnight moves from 23:00 to 00:00 UTC.
    moment = datetime(2026, 10, 24, 12, 0, tzinfo=UTC)
    london = ZoneInfo("Europe/London")
    assert start_of_day_after(moment, london, 1) == datetime(2026, 10, 24, 23, 0, tzinfo=UTC)
    assert start_of_day_after(moment, london, 2) == datetime(2026, 10, 26, 0, 0, tzinfo=UTC)
