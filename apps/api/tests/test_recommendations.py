"""The suggestion rules, one at a time, without a database."""

from __future__ import annotations

from dataclasses import replace

from thinktrace_api.dashboard.recommendations import Facts, Part, Place, Seen, recommend

DRILL = Place("item", "Name the edge cases", module_id="exercises", module_kind="exercises", id="ex-1", position=0)
OTHER = replace(DRILL, title="Say the cost", id="ex-2", position=1)
CHAPTER = Place("lesson", "Course 2", module_id="course", module_kind="course", id="course-02")
PROBLEM = Place("problem", "Pair Sum", id="pair-sum")


def part(name: str, *ratings: int | None, drill: Place | None = DRILL) -> Part:
    return Part(name.lower(), name, [Seen(r, drill) for r in ratings])


def rules(facts: Facts) -> list[str]:
    return [r.rule for r in recommend(facts)]


def test_nothing_to_suggest() -> None:
    assert recommend(Facts()) == []


def test_reviews_come_first_and_count_themselves() -> None:
    (one,) = recommend(Facts(due=1))
    assert (one.title, one.target.kind) == ("Review one answer", "reviews")
    assert one.reason.startswith("one answer is due today.")
    assert recommend(Facts(due=4, next_chapter=CHAPTER))[0].title == "Review 4 answers"


def test_the_weakest_part_gets_its_own_drill() -> None:
    facts = Facts(parts=[part("Approach", 2, 2), part("Testing", 1, 2, drill=OTHER)])
    (found,) = recommend(facts)
    assert (found.rule, found.target) == ("weakest_part", OTHER)
    assert found.reason == "testing had the most room to improve in your recent sessions."


def test_a_part_that_goes_well_is_left_alone() -> None:
    assert recommend(Facts(parts=[part("Testing", 3, 3, 2, 3)])) == []


def test_only_recent_sessions_count() -> None:
    # Five good sessions since the bad ones.
    assert recommend(Facts(parts=[part("Testing", 3, 3, 3, 3, 3, 0, 0, 0)])) == []


def test_not_observed_is_never_read_as_a_low_rating() -> None:
    assert recommend(Facts(parts=[part("Testing", None, None)])) == []
    assert recommend(Facts(parts=[part("Testing", None, 3)])) == []


def test_a_part_unseen_three_times_is_suggested() -> None:
    (found,) = recommend(Facts(parts=[part("Testing", None, None, None, 1)]))
    # The 1 is recent enough to be the weakest part, and both lead to the same drill, once.
    assert found.rule == "weakest_part"
    (found,) = recommend(Facts(parts=[part("Testing", None, None, None)]))
    assert found.rule == "not_observed"
    assert found.reason == "your last 3 sessions had nothing to go on for testing."


def test_a_part_without_a_drill_is_passed_over() -> None:
    facts = Facts(parts=[part("Approach", 0, drill=None), part("Testing", 1)])
    assert recommend(facts)[0].reason.startswith("testing")


def test_the_next_chapter_says_what_it_follows() -> None:
    first = recommend(Facts(next_chapter=CHAPTER))[0]
    assert "one short chapter at a time" in first.reason
    later = recommend(Facts(next_chapter=CHAPTER, last_chapter="Course 1"))[0]
    assert later.reason == "it comes after “Course 1”, the last chapter you finished."


def test_a_new_topic() -> None:
    facts = Facts(new_problem=PROBLEM, new_topic="hash map")
    assert recommend(facts)[0].reason == "it is a good first problem to solve and explain."
    tried = recommend(replace(facts, tried_any_problem=True))[0]
    assert tried.reason == "you have not tried a problem on hash map yet."


def test_the_order_and_that_it_never_changes() -> None:
    facts = Facts(
        due=2,
        parts=[part("Approach", 1), part("Testing", None, None, None, drill=OTHER)],
        next_chapter=CHAPTER,
        new_problem=PROBLEM,
        new_topic="hash map",
    )
    assert rules(facts) == ["reviews_due", "weakest_part", "not_observed", "next_chapter", "new_topic"]
    assert recommend(facts) == recommend(facts)
