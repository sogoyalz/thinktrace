"""Words that should not count, and good answers that should not be doubted (TT-02).

The old rules gave a shuffled answer nearly the score of the real one. These tests hold the new
ones to the kinds of input that fooled them, over all 30 problems and with sentences of their
own. The shares are measured, not hoped for: `python -m thinktrace_api.feedback.check_rules`.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest

from thinktrace_api.feedback.check_rules import load_facts, measure, problem_ids, record_of, script_words
from thinktrace_api.feedback.code_facts import structures_in
from thinktrace_api.feedback.evidence import CodeVersion, Record, RunFact
from thinktrace_api.feedback.sense import Library, reads_as_sentences
from thinktrace_api.feedback.session_rules import (
    CONFLICT,
    FOUND,
    NOT_OBSERVED,
    PARTLY,
    REVISION,
    UNCHECKED,
    Finding,
    evaluate,
)

FACTS = {p: load_facts(p) for p in problem_ids()}
KEEPS_A_MAP = "def f(a, t):\n    seen = {}\n    for i, x in enumerate(a):\n        seen[x] = i\n    return seen"
LIBRARY = Library({p: f.title for p, f in FACTS.items()}, {p: f.words() for p, f in FACTS.items()})


@pytest.fixture(scope="module")
def measured() -> dict[str, Any]:
    return measure()


def look(problem_id: str, record: Record) -> dict[str, Finding]:
    return {f.criterion_id: f for f in evaluate(FACTS[problem_id], record, LIBRARY)}


def judge(criterion: str, text: str, *, problem: str = "pair-sum", code: str | None = None) -> Finding:
    record = replace(record_of(text), code=[CodeVersion(1, 0)], final_code=code)
    return look(problem, record)[criterion]


@pytest.mark.parametrize(
    ("kind", "at_most"),
    [
        ("strong, words shuffled", 0.03),
        ("strong, shuffled in each sentence", 0.10),
        ("strong, told about another problem", 0.03),
        ("strong, every sentence denied", 0.20),
        ("recover, words shuffled", 0.03),
        ("recover, shuffled in each sentence", 0.15),
        ("recover, told about another problem", 0.05),
        ("recover, every sentence denied", 0.15),
        ("nonsense with reason words", 0.08),
        ("weak", 0.10),
    ],
)
def test_words_without_meaning_are_rarely_taken_for_an_explanation(
    measured: dict[str, Any], kind: str, at_most: float
) -> None:
    # Also when it is only said that the learner spoke about it.
    assert measured["sessions"][kind]["seen_share"] <= at_most


@pytest.mark.parametrize(("kind", "at_least"), [("strong", 0.85), ("recover", 0.70)])
def test_real_explanations_are_still_seen(measured: dict[str, Any], kind: str, at_least: float) -> None:
    """Noticed and quoted. Not all of it is praised: see the next test."""
    assert measured["sessions"][kind]["seen_share"] >= at_least


@pytest.mark.parametrize(("kind", "at_least"), [("strong", 0.80), ("recover", 0.65)])
def test_most_of_a_real_explanation_is_more_than_noticed(measured: dict[str, Any], kind: str, at_least: float) -> None:
    """ "Said, not checked" is no way out: what can be compared with the problem still is. Since
    rules-v4 that includes the reason why it works."""
    assert measured["sessions"][kind]["found_share"] >= at_least
    levels = measured["sessions"][kind]["levels"]["correctness"]
    assert levels["found"] >= 0.8 * sum(levels.values())


def test_knowledge_answers_need_more_than_the_words(measured: dict[str, Any]) -> None:
    share = {kind: row["points_matched"] for kind, row in measured["answers"].items()}
    assert share["its own key points"] >= 0.95
    assert share["key points, words shuffled"] <= 0.30
    assert share["key points, as a bag of words"] <= 0.45
    for kind in ("key points, each denied", "another question's key points", "the question said back", "does not know"):
        assert share[kind] <= 0.05, kind


# --- sentences the rules were not written for -------------------------------------------------


def test_shuffled_words_say_so_and_quote_nothing() -> None:
    found = look(
        "pair-sum", record_of("the map each because value of. earlier is a the in linear, the and find of so to.")
    )
    assert {f.level for f in found.values()} == {NOT_OBSERVED}
    assert all(not f.evidence and "can't read as sentences" in f.explanation for f in found.values())


@pytest.mark.parametrize(
    "text",
    [
        "use map. O(n) time. edge: empty, one item",
        "map: value -> index; check complement first",
        "The, the map, um, it, it keeps every value I have seen so far.",
        "i goes from 0 to n and j from i to n, so every pair is checked.",
        "Me use dictionary for remember number before, because search is fast.",
    ],
)
def test_short_notes_pauses_and_learners_of_english_are_read(text: str) -> None:
    """The check is about order that means nothing, never about grammar or fluency."""
    assert reads_as_sentences([text])


def test_an_answer_about_another_problem_is_named_as_that() -> None:
    text = script_words("anagram-groups", "strong")
    assert text is not None
    found = look("pair-sum", record_of(text))
    assert {f.level for f in found.values()} == {NOT_OBSERVED}
    assert all("fit another problem" in f.explanation for f in found.values())


def test_reason_words_alone_are_not_a_reason() -> None:
    text = "Because every banana always must sing, nothing is ever lost, so any spoon is enough."
    found = look("pair-sum", record_of(text))
    assert {f.level for f in found.values()} == {NOT_OBSERVED}


@pytest.mark.parametrize(
    "text",
    [
        "It is not true that every earlier value is already in the map, so the pair is always found.",
        "I don't think that any valid pair is found at its later index, because the map never holds it.",
    ],
)
def test_a_denied_argument_is_not_the_argument(text: str) -> None:
    assert judge("correctness", text).level != FOUND


@pytest.mark.parametrize(
    "text",
    [
        "I sort the values and move two pointers from both ends, because a sum that is too small needs a larger value.",
        "I could check every pair, but a map of the earlier values finds the partner of each number in one step.",
    ],
)
def test_another_correct_approach_is_not_doubted(text: str) -> None:
    code = "def f(a, t):\n    b = sorted(a)\n    i, j = 0, len(b) - 1\n    while i < j:\n        i += 1\n    return i"
    if "map" in text:
        code = KEEPS_A_MAP
    assert judge("approach", text, code=code).level == FOUND


def test_an_approach_the_rules_do_not_know_is_never_called_wrong() -> None:
    found = judge("approach", "I pick random splits and merge the halves with a segment tree.")
    assert found.level == NOT_OBSERVED
    assert "one I don't know" in found.explanation


def test_an_unfinished_explanation_is_partly_there() -> None:
    found = look("pair-sum", record_of("I'll use a hash map. It is linear time."))
    assert (found["approach"].level, found["complexity"].level) == (PARTLY, PARTLY)
    assert found["correctness"].level == found["testing"].level == NOT_OBSERVED


def test_only_the_plan_after_a_change_is_set_beside_the_code() -> None:
    text = (
        "I use a heap to keep the values. Actually, I'll switch to a map of earlier values, because lookups are fast."
    )
    code = KEEPS_A_MAP
    found = judge("approach", text, code=code)
    assert (found.kind, found.level) == (REVISION, FOUND)


def test_a_structure_that_is_not_in_the_code_is_pointed_out() -> None:
    text = "I use a hash map of the earlier values, because each lookup takes constant time."
    pairs = "def f(a, t):\n    for i in range(len(a)):\n        for j in range(i):\n            if a[i] + a[j] == t:\n"
    pairs += "                return [j, i]\n    return []"
    found = judge("approach", text, code=pairs)
    assert found.level == CONFLICT
    assert "didn't find one in your final code" in found.explanation
    assert found.evidence
    assert judge("approach", text, code=KEEPS_A_MAP).level == FOUND
    # Code that cannot be read, or has hardly begun, proves nothing.
    for unfinished in ("def f(a, t:", "def f(a, t):\n    pass", ""):
        assert judge("approach", text, code=unfinished).level == FOUND


def test_constant_space_beside_a_growing_map_is_questioned() -> None:
    text = "Each value is visited once, so it takes linear time and constant space."
    code = KEEPS_A_MAP
    assert judge("complexity", text, code=code).level == CONFLICT
    assert judge("complexity", text, code=code.replace("{}", "0").replace("seen[x] = i", "seen += x")).level == FOUND


def test_a_reason_and_a_failed_submit_do_not_go_together() -> None:
    record = record_of("Every earlier value is already in the map, so any valid pair is found at its later index.")
    failed = RunFact("r", 90_000, 1, "submit", "fail", 2, 9)
    found = look("pair-sum", replace(record, code=[CodeVersion(1, 0)], runs=[failed]))["correctness"]
    assert found.level == CONFLICT
    assert {e.kind for e in found.evidence} == {"transcript", "run"}


def test_no_finding_says_that_an_answer_is_right() -> None:
    praise = ("well done", "correct!", "great", "that is right", "you argued", "it is clear", "perfect", "strong")
    for problem_id in problem_ids():
        for kind in ("strong", "recover", "weak"):
            text = script_words(problem_id, kind)
            for finding in look(problem_id, record_of(text)).values() if text else ():
                assert not any(word in finding.explanation.lower() for word in praise), finding.explanation


def test_a_quote_names_what_it_was_matched_with() -> None:
    found = judge("approach", "I'll use a hash map of the values seen so far, because each lookup is constant time.")
    assert found.evidence and found.evidence[0].concept


def test_structures_are_found_in_any_of_their_forms() -> None:
    body = "\n    x = 1\n    y = 2\n    return x"
    for source, what in (
        ("import heapq\ndef f(a):\n    heapq.heappush(a, 1)" + body, "a heap"),
        ("from collections import deque\ndef f(a):\n    q = deque()" + body, "a queue"),
        ("def f(a):\n    s = []\n    s.append(1)\n    s.pop()" + body, "a stack"),
        ("def f(a):\n    count = [0] * 26" + body, "a map"),
        ("def f(a):\n    a.sort()" + body, "sorting"),
    ):
        found = structures_in(source)
        assert found is not None and what in found
    assert structures_in("def f(a):" + body) == frozenset()


def test_a_strong_interview_is_never_warned() -> None:
    """Right statements that share their words with a known mistake."""
    for problem_id in FACTS:
        text = script_words(problem_id, "strong")
        if text is not None:
            warned = {
                part: f.explanation for part, f in look(problem_id, record_of(text)).items() if f.level == CONFLICT
            }
            assert warned == {}, problem_id
    zero = "There's exactly one way to climb zero steps: take no moves, so the base case is always one."
    assert judge("correctness", zero, problem="stair-ways").level != CONFLICT


@pytest.mark.parametrize(
    ("part", "problem", "text"),
    [
        ("complexity", "sorted-search", "Binary search looks at half of the list, so it is O(n) time, and O(1) space."),
        ("complexity", "cycle-check", "The two pointers need O(n) space, because they store every node they pass."),
        ("complexity", "tree-depth", "The recursive version runs in O(n) time and uses O(1) space."),
        ("correctness", "merge-intervals", "After sorting, I always take the end of the interval that starts later."),
    ],
)
def test_a_cost_or_a_step_that_does_not_go_with_how_it_works(part: str, problem: str, text: str) -> None:
    assert judge(part, text, problem=problem).level == CONFLICT


@pytest.mark.parametrize(
    ("problem", "text"),
    [
        ("sorted-search", "Binary search halves the range, so it is O(log n) time, and it needs O(1) space."),
        ("sorted-pair-sum", "The two pointers need O(n) time and only O(1) space, since each step drops one value."),
        ("cycle-check", "A set of seen nodes needs O(n) space, and the two pointers need O(1) space in O(n) time."),
        ("tree-depth", "The recursive version runs in O(n) time and uses O(h) space for the call stack."),
        ("all-subsets", "The recursive version uses O(1) space besides the call stack and the output, O(n 2^n) time."),
    ],
)
def test_a_cost_that_goes_with_how_it_works_is_not_doubted(problem: str, text: str) -> None:
    assert judge("complexity", text, problem=problem).level != CONFLICT


@pytest.mark.parametrize(
    ("problem", "text"),
    [
        ("island-count", "Each cell is visited a constant number of times, so rows times columns."),
        ("top-k-frequent", "Every number is touched a constant number of times while I count."),
        ("merge-sorted-lists", "I do a constant amount of work for each node of the two lists."),
        ("pair-sum", "Each lookup in the map takes constant time."),
        ("sorted-search", "Every comparison is constant time, and the range halves after it."),
    ],
)
def test_the_cost_of_one_step_is_not_taken_for_the_whole(problem: str, text: str) -> None:
    assert judge("complexity", text, problem=problem).level != CONFLICT


@pytest.mark.parametrize(
    ("problem", "text"),
    [
        ("island-count", "The whole thing runs in constant time."),
        ("merge-intervals", "I sort them, and the total time is constant."),
        ("merge-intervals", "Merging the items takes constant time."),
        ("tree-depth", "Visiting all the nodes is constant time."),
        ("duplicate-check", "I go over the numbers in constant time."),
        ("duplicate-check", "Checking every number is constant time."),
        ("duplicate-check", "The set checks the values in O(1)."),
        ("duplicate-check", "The set makes it O(1) time, since every lookup is constant, and O(n) space."),
    ],
)
def test_a_constant_time_for_the_whole_is_still_asked_about(problem: str, text: str) -> None:
    assert judge("complexity", text, problem=problem).level == CONFLICT


@pytest.mark.parametrize(
    ("problem", "text"),
    [
        (
            "stair-ways",
            "To stand on step n I must have come from the step just below or from two below. So the number of ways is "
            "those two added together, and I only need to remember the last two numbers. It can't count anything twice "
            "because the last jump is different. n steps of work, constant memory.",
        ),
        (
            "cycle-check",
            "I reverse the links while I walk the list. If I end up back at the head there was a cycle, and if I reach "
            "the tail there was none.",
        ),
    ],
)
def test_a_few_words_shared_with_another_problem_do_not_set_an_answer_aside(problem: str, text: str) -> None:
    assert not any("fit another problem" in f.explanation for f in look(problem, record_of(text)).values())


@pytest.mark.parametrize(
    ("problem", "text"),
    [
        (
            "stair-ways",
            "I use plain recursion, ways of n minus 1 plus ways of n minus 2, without storing anything. That's O(n) "
            "because each step is only computed once.",
        ),
        ("stair-ways", "A naive recursive function for the two smaller stairs, so linear time."),
        ("stair-ways", "Just recursion, nothing cached. Every stair is visited once, O(n)."),
        ("fewest-coins", "I call it recursively for every coin and don't cache any amount. The time is O(n * amount)."),
    ],
)
def test_plain_recursion_is_not_as_fast_as_with_stored_results(problem: str, text: str) -> None:
    assert judge("complexity", text, problem=problem).level == CONFLICT


@pytest.mark.parametrize(
    ("problem", "text"),
    [
        ("stair-ways", "I use recursion and store every answer, so no step is computed twice. That's O(n) time."),
        ("stair-ways", "Plain recursion is exponential, so I cache each step, and then it is linear time."),
        ("stair-ways", "Plain recursion would be exponential. I keep the last two values, so linear time."),
        ("stair-ways", "The naive recursion is too slow. A loop with two variables is O(n) time and constant space."),
        ("stair-ways", "I will not store the whole table. Recursion is not needed either, one loop, linear time."),
        ("fewest-coins", "Without storing results the recursion explodes. The table makes it O(n * amount)."),
        ("fewest-coins", "Naive recursion tries the same amounts again. So I fill a list, O(amount * coins) time."),
        ("tree-depth", "Simple recursion, nothing stored, each node once, so O(n) time."),
        ("all-subsets", "Plain recursion that stores nothing but the path, so O(n * 2^n) time."),
    ],
)
def test_recursion_that_stores_its_results_is_not_doubted(problem: str, text: str) -> None:
    assert judge("complexity", text, problem=problem).level != CONFLICT


@pytest.mark.parametrize(
    ("problem", "text"),
    [
        ("pair-sum", "This works because sorting doesn't change which numbers add up to the target."),
        ("top-k-frequent", "This is correct because after sorting the most frequent numbers end up at the end."),
        ("rotated-search", "That works because the list is still mostly sorted."),
    ],
)
def test_a_reason_that_is_not_the_one_of_this_problem_is_noticed_and_not_praised(problem: str, text: str) -> None:
    assert judge("correctness", text, problem=problem).level in (UNCHECKED, CONFLICT)


@pytest.mark.parametrize(
    "text",
    [
        "This is correct because it works on the examples.",
        "It works because all the tests pass.",
        "I use a hash map because it is fast.",
        "It works because it works.",
        "That does not work because the map would find the same value twice.",
        "Sorting is not correct because the index of each value is lost.",
        "This doesn't work because a value could pair with itself in the map.",
        "When the sum is too large I move the left pointer to the right, because that makes the sum smaller.",
    ],
)
def test_no_reason_is_not_taken_for_one(text: str) -> None:
    assert judge("correctness", text).level == NOT_OBSERVED


@pytest.mark.parametrize(
    "text",
    [
        "I go through the list once, so the time grows with the length of the list, and so does the memory.",
        "It takes twice as long for a list twice as long, and the dictionary can hold every number.",
        "One pass over the list, and the map has at most one entry per number.",
        "I walk over the numbers just once.",
    ],
)
def test_a_cost_in_everyday_words_is_noticed(text: str) -> None:
    found = judge("complexity", text)
    assert found.level == UNCHECKED
    assert "with a name" in found.explanation
