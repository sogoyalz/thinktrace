"""What docs/FEEDBACK.md promises, held to sentences that once broke it (audit, 30 December 2026)."""

from __future__ import annotations

import pytest

from thinktrace_api.feedback import code_facts
from thinktrace_api.feedback.check_rules import load_facts, record_of
from thinktrace_api.feedback.complexity import SPACE, TIME, Claim, claims
from thinktrace_api.feedback.evidence import CodeVersion, RunFact
from thinktrace_api.feedback.session_rules import evaluate

BRUTE = """def pair_sum(nums, target):
    for i in range(len(nums)):
        for j in range(i + 1, len(nums)):
            if nums[i] + nums[j] == target:
                return [i, j]
    return []
"""
WITH_MAP = """def pair_sum(nums, target):
    seen = {}
    for i, n in enumerate(nums):
        if target - n in seen:
            return [seen[target - n], i]
        seen[n] = i
    return []
"""
HALVES = """def search(nums, target):
    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if nums[mid] == target:
            return mid
        if nums[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1
"""
SCANS = """def search(nums, target):
    for i, value in enumerate(nums):
        if value == target:
            return i
    return -1
"""
COUNTS = "def is_balanced(s):\n    n = 0\n    for c in s:\n        n += 1 if c in '([{' else -1\n    return n == 0\n"
SHORT = "def is_anagram(a, b):\n    return sorted(a) == sorted(b)\n"


def level(problem: str, part: str, words: str, code: str | None = None, *, passed: bool = False) -> str:
    record = record_of(words)
    runs = [RunFact("run", 1_000_000, 1, "submit", "pass", 9, 9)] if passed else []
    changed = {"code": [CodeVersion(1, 0)], "final_code": code} if code else {}
    record = type(record)(**{**record.__dict__, "runs": runs, **changed})
    return next(f.level for f in evaluate(load_facts(problem), record) if f.criterion_id == part)


@pytest.mark.parametrize(
    "words",
    [
        "I store every value in a dictionary and look up the complement.",
        "I put each number in a map with its index, then I look for the partner.",
        "I save the numbers I have seen into a hash map and check it for the rest.",
    ],
)
def test_a_structure_that_is_not_in_the_final_code_is_asked_about(words: str) -> None:
    assert level("pair-sum", "approach", words, BRUTE, passed=True) == "conflict"
    assert level("pair-sum", "approach", words, WITH_MAP, passed=True) != "conflict"


@pytest.mark.parametrize("verb", ["uses", "keeps", "used"])
def test_the_code_may_be_what_does_it(verb: str) -> None:
    assert (
        level("balanced-delimiters", "approach", f"My solution {verb} a stack for the opening brackets.", COUNTS)
        == "conflict"
    )


def test_short_code_that_passed_is_read_too() -> None:
    words = "I count the letters in a dictionary and compare the counts."
    assert level("anagram-check", "approach", words, SHORT, passed=True) == "conflict"
    # Not submitted: it may be only the start.
    assert level("anagram-check", "approach", words, SHORT) != "conflict"


def test_a_stack_of_your_own_is_not_recursion() -> None:
    recursive = (
        "def f(root):\n    out = []\n"
        "    def visit(n):\n        if n:\n            visit(n)\n            out.append(1)\n"
        "    visit(root)\n    return out\n"
    )
    loop = "def f(root):\n    out, todo = [], [root]\n    while todo:\n        out.append(todo.pop())\n    return out\n"
    said = code_facts.said_structures(["I use an explicit stack in a loop and no recursion."])
    assert code_facts.OWN_STACK in said
    assert code_facts.OWN_STACK not in (code_facts.structures_in(recursive) or ())
    assert code_facts.OWN_STACK in (code_facts.structures_in(loop) or ())


def test_a_logarithmic_time_is_not_said_of_code_that_goes_through_all() -> None:
    words = "It halves the range on each step, so O(log n) time and O(1) space."
    assert level("sorted-search", "complexity", words, SCANS, passed=True) == "conflict"
    assert level("sorted-search", "complexity", words, HALVES, passed=True) == "found"


@pytest.mark.parametrize(
    ("problem", "part", "words"),
    [
        (
            "merge-intervals",
            "correctness",
            "The new end is the end of the second interval. Hmm, not if the first one contains it. "
            "So I take the larger of the two ends.",
        ),
        (
            "tree-inorder",
            "complexity",
            "Space is O(1). Actually the call stack counts too, so it is O(h), and the time is O(n) "
            "because each node is visited once.",
        ),
        (
            "fewest-coins",
            "correctness",
            "Greedy is not always right: with 1, 3 and 4 and amount 6 it takes 4, 1, 1, but 3 and 3 is better.",
        ),
    ],
)
def test_who_takes_it_back_or_turns_it_down_is_not_doubted(problem: str, part: str, words: str) -> None:
    assert level(problem, part, words) != "conflict"


def test_a_hmm_alone_takes_nothing_back() -> None:
    words = "If the node is empty, return one. Hmm. Recursion mostly handles it."
    assert level("tree-depth", "correctness", words) == "conflict"


@pytest.mark.parametrize(
    ("problem", "words", "wanted"),
    [
        ("stair-ways", "The memo table has an entry for every n, so the space is O(1).", "conflict"),
        ("duplicate-check", "I use a set with all the numbers in it, so I need no extra memory at all.", "conflict"),
        ("pair-sum", "I check every pair, which is quadratic, so overall this runs in linear time.", "conflict"),
        # Fair: a map of fixed size, and a cost that goes down because something else is done.
        ("anagram-check", "The map has an entry for every letter of the alphabet, so the space is O(1).", "partly"),
        ("pair-sum", "Checking every pair is quadratic, but with a map it is linear overall.", "partly"),
    ],
)
def test_a_cost_that_denies_its_own_sentence(problem: str, words: str, wanted: str) -> None:
    assert (level(problem, "complexity", words) == "conflict") == (wanted == "conflict")


def test_what_the_problem_promises_cannot_be_assumed_away() -> None:
    assert level("sorted-search", "assumptions", "I assume the list may be unsorted.") == "conflict"
    assert level("sorted-search", "assumptions", "I assume the list is sorted and may be empty.") != "conflict"
    assert level("fewest-coins", "assumptions", "I assume each coin can be used only once.") == "conflict"


def test_a_cost_belongs_to_what_stands_just_before_it() -> None:
    assert claims("O(log n) time, with only two bounds in memory, O(1).") == (
        Claim("logarithmic", TIME),
        Claim("constant", SPACE),
    )
    # The clause before has a cost of its own: this one is not about the same thing.
    assert claims("I push each node on the stack once, so it is O(n)")[0].of == TIME
