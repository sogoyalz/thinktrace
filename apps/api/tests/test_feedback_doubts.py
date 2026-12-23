"""When the rules ask for a second look: only with something definite on both sides."""

from dataclasses import replace

import pytest

from thinktrace_api.feedback.check_rules import load_facts, record_of
from thinktrace_api.feedback.code_facts import loops_over_itself
from thinktrace_api.feedback.doubts import doubted_assumption, doubted_reason
from thinktrace_api.feedback.evidence import CodeVersion, RunFact
from thinktrace_api.feedback.session_rules import evaluate

FACTS = [
    "Checking before inserting means that a value never pairs with itself.",
    "It evicts the least recently used key.",
]
MISTAKES = ["greedy choice of the largest coin", "moving both pointers at once", "pushing right before left"]


@pytest.mark.parametrize(
    "words",
    [
        "I always insert before I check.",
        "I always evict the most recently used key.",
        "Taking the largest coin first is always best.",
        "I am moving both pointers at once, always.",
        "I always push the right child before the left one.",
    ],
)
def test_a_statement_that_turns_a_fact_round_is_doubted(words: str) -> None:
    assert doubted_reason(words, FACTS, MISTAKES)


@pytest.mark.parametrize(
    "words",
    [
        "I always check before I insert.",
        "I always evict the least recently used key.",
        "The key that is evicted is never the most recently used one, it is the least recently used one.",
        "Taking the largest coin first can fail, so I always try every coin.",
        "I can't just insert before I check, because a value would pair with itself.",
        "Moving both pointers at once would skip a pair.",
        "I always push the left child before the right one.",
        "Should I evict the most recently used key?",
        "The bigger the list, the longer it always takes.",
    ],
)
def test_the_right_statement_or_one_that_rejects_the_mistake_is_not(words: str) -> None:
    assert doubted_reason(words, FACTS, MISTAKES) is None


@pytest.mark.parametrize(
    ("words", "problem", "doubted"),
    [
        ("I assume the list is sorted.", ["Given a list of integers."], True),
        ("I assume the list is sorted.", ["Given a list sorted in ascending order."], False),
        ("I assume the list is not sorted.", ["Given a list sorted in ascending order."], True),
        ("I assume the list is not sorted.", ["Given a list of integers."], False),
        ("I don't assume the list is sorted.", ["Given a list of integers."], False),
        ("I assume the list may be sorted.", ["Given a list of integers."], False),
        ("Is the list sorted?", ["Given a list of integers."], False),
        ("I assume all numbers are positive.", ["Given integers.", "negative values"], True),
        ("I assume all numbers are positive.", ["Given integers."], False),  # nothing speaks against it
        ("I assume it is a search tree.", ["The tree is not necessarily a search tree."], True),
        ("I assume the values are distinct.", ["Given a list of distinct integers.", "duplicate"], False),
    ],
)
def test_an_assumption_is_doubted_only_when_the_problem_speaks_against_it(
    words: str, problem: list[str], doubted: bool
) -> None:
    assert (doubted_assumption(words, problem) is not None) is doubted


def test_a_mistake_that_the_learner_takes_back_is_left_alone() -> None:
    facts = load_facts("fewest-coins")
    wrong = "I always take the largest coin first, because a big coin covers more of the amount."
    back = " Actually, that is wrong for some coins, so I will change to a table of the fewest coins for each amount."

    def level(words: str) -> str:
        return next(f.level for f in evaluate(facts, record_of(words)) if f.criterion_id == "correctness")

    assert level(wrong) == "conflict"
    assert level(wrong + back) != "conflict"


def _cost(problem: str, words: str) -> str:
    return next(f.level for f in evaluate(load_facts(problem), record_of(words)) if f.criterion_id == "complexity")


@pytest.mark.parametrize(
    ("problem", "words", "level"),
    [
        ("pair-sum", "The map makes it O(n) time, and O(1) space, because each lookup is constant.", "conflict"),
        ("pair-sum", "The map makes it O(n) time, and O(n) space, because it can hold every value.", "found"),
        ("pair-sum", "Checking every pair is O(n^2) time and O(1) space, because nothing is stored.", "found"),
        ("sorted-pair-sum", "The two pointers cross the list once, so O(n) time and O(1) space, with no map.", "found"),
        ("anagram-check", "The map holds at most 26 letters, so it is O(n) time and O(1) space.", "found"),
        (
            "sorted-search",
            "Binary search on a closed range is O(n) time because it reads half, and O(1) space.",
            "conflict",
        ),
        ("sorted-search", "Binary search halves the range every time, so O(log n) time and O(1) space.", "found"),
        ("fewest-coins", "For every amount I try every coin, so O(amount times coins) time, O(amount) space.", "found"),
        ("pair-sum", "O(n) time, O(n) space.", "partly"),
        ("pair-sum", "I am not sure if it is linear.", "not_observed"),
        ("pair-sum", "I am sure it is linear, because each value is looked up once.", "partly"),
    ],
)
def test_a_cost_is_doubted_only_when_it_does_not_go_with_what_was_named(problem: str, words: str, level: str) -> None:
    assert _cost(problem, words) == level


@pytest.mark.parametrize(
    ("loops", "over_itself"),
    [
        ("for i in range(len(nums)):\n        for j in range(i + 1, len(nums)):\n            pass", True),
        ("for a in nums:\n        for b in nums:\n            pass", True),
        ("for a in nums:\n        pass\n    for b in nums:\n        pass", False),  # one after the other
        ("for row in nums:\n        for cell in row:\n            pass", False),  # every cell once
        ("for a in nums:\n        for b in nums:\n            break", False),  # may stop early
        ("for a in nums:\n        while seen:\n            seen.pop()", False),  # often linear in all
        ("for a in nums:\n        for b in sorted(seen):\n            pass", False),
        ("for a in nums", False),  # cannot be read
    ],
)
def test_a_loop_over_the_same_list_inside_itself(loops: str, over_itself: bool) -> None:
    assert loops_over_itself(f"def f(nums, seen):\n    {loops}\n") is over_itself


def test_a_linear_time_is_set_beside_the_code() -> None:
    words = "It is O(n) time, because I go over the values once, and O(1) space."
    nested = "def pair_sum(nums, target):\n    for i in range(len(nums)):\n        for j in range(i + 1, len(nums)):\n"
    nested += "            if nums[i] + nums[j] == target:\n                return [i, j]\n    return []\n"
    facts = load_facts("pair-sum")

    def level(code: str | None) -> str:
        record = replace(record_of(words), code=[CodeVersion(1, 0)] if code else [], final_code=code)
        return next(f.level for f in evaluate(facts, record) if f.criterion_id == "complexity")

    assert level(None) == "found"
    assert level(nested) == "conflict"


def test_a_way_that_the_rules_do_not_know_counts_only_when_the_tests_passed() -> None:
    facts = load_facts("top-k-frequent")
    record = record_of("I count and then run quickselect on the counts until the k largest are on one side.")

    def approach(status: str | None) -> tuple[str, str]:
        runs = [RunFact("run", 1_000_000, 1, "submit", status, 9 if status == "pass" else 3, 9)] if status else []
        found = next(f for f in evaluate(facts, replace(record, runs=runs)) if f.criterion_id == "approach")
        return found.level, found.explanation

    level, text = approach(None)
    assert level == "not_observed"
    assert "I can't tell whether it works" in text
    assert approach("fail")[0] == "not_observed"
    assert approach("pass")[0] == "found"
