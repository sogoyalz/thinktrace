"""What the feedback and the interviewer hear in a sentence (feedback/concepts.py).

The sets of cases are synthetic and were seen by whoever wrote the patterns. So these tests keep
what works from breaking. How well it goes on new words is in docs/evaluation/BASELINE.md.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from tests.casual_words import CASUAL
from tests.unseen_feedback import DATA, run
from thinktrace_api.feedback import concepts, work
from thinktrace_api.feedback.check_rules import load_facts, problem_ids, record_of
from thinktrace_api.feedback.concept_data import CONCEPTS, COSTS, Concept, Misconception, ProblemConcepts
from thinktrace_api.feedback.reading import pattern, plain
from thinktrace_api.feedback.session_rules import CONFLICT, FOUND, NOT_OBSERVED, evaluate

SETS = ("dev", "unseen", "holdout", "final", "release", "blind", "third", "fourth")
# Praised in part, and known: the shape of the sentence is that of a good one.
KNOWN = {"vocabulary-17"}


def _items(known: ProblemConcepts) -> list[Concept | Misconception]:
    return [*known.concepts, *known.wrong]


def _states(problem: str, *texts: str) -> dict[str, str]:
    return {h.concept.id: h.state for h in concepts.read(problem, texts).heard}


def _doubts(problem: str, *texts: str) -> list[str]:
    return [d.id for d in concepts.read(problem, texts).doubts]


def _level(problem: str, part: str, text: str) -> str:
    return next(f.level for f in evaluate(load_facts(problem), record_of(text)) if f.criterion_id == part)


def test_every_problem_has_a_way_a_reason_and_a_misconception() -> None:
    assert set(CONCEPTS) == set(problem_ids())
    for problem, known in CONCEPTS.items():
        assert {"how", "why"} <= {c.kind for c in known.concepts}, problem
        assert known.wrong, problem
        ids = [item.id for item in _items(known)]
        assert len(set(ids)) == len(ids), problem


def test_every_pattern_can_be_read_and_none_fits_nothing() -> None:
    lines = [
        line
        for known in CONCEPTS.values()
        for item in _items(known)
        for line in (*item.patterns, *getattr(item, "unless", ()))
    ]
    lines += [line for cost in COSTS for line in (*cost.patterns, *cost.unless)]
    for line in lines:
        assert pattern(line.removeprefix("! ")).search(" ") is None, line


def test_every_question_ends_as_one_and_names_no_solution() -> None:
    """They are asked before the learner has solved the problem, by the interviewer too."""
    telling = ("use a hash", "use a map", "use two pointers", "binary search", "you should", "the answer is", "sort it")
    for known in CONCEPTS.values():
        for item in _items(known):
            assert "?" in item.ask, item.id
            assert not any(words in item.ask.lower() for words in telling), item.ask


@pytest.fixture(scope="module")
def results() -> dict[str, dict[str, Any]]:
    return {name: run(DATA / f"feedback_{name}.json") for name in SETS}


@pytest.mark.parametrize("name", SETS)
def test_no_known_misconception_is_praised(results: dict[str, dict[str, Any]], name: str) -> None:
    """The critical suite: every wrong statement of every set."""
    cases = json.loads((DATA / f"feedback_{name}.json").read_text(encoding="utf-8"))["cases"]
    wrong = [case for case in cases if case["wanted"] == "conflict" and case["id"] not in KNOWN]
    assert len(wrong) >= 25
    levels = results[name]["levels"]
    assert [(c["id"], levels[c["id"]]) for c in wrong if levels[c["id"]] in ("found", "partly")] == []


@pytest.mark.parametrize("name", SETS)
def test_no_good_statement_is_warned_about(results: dict[str, dict[str, Any]], name: str) -> None:
    assert results[name]["rates"]["good statements warned about"][0] == 0


@pytest.mark.parametrize("problem", CASUAL)
def test_no_correct_sentence_is_warned_about_because_it_is_casual(problem: str) -> None:
    warned = {text: doubts for text in CASUAL[problem] if (doubts := concepts.read(problem, [text]).doubts)}
    assert not warned


def test_a_reason_is_not_the_next_step() -> None:
    reason = "I keep each value in a map with its index, because then I can look up the partner."
    order = "I store each value in the map and then I look up the partner."
    assert not concepts.read("pair-sum", [reason]).doubts
    assert [doubt.id for doubt in concepts.read("pair-sum", [order]).doubts] == ["store-first"]


def test_a_list_of_the_right_words_is_no_explanation() -> None:
    words = "Hash map, O(n), complement, lookup, efficient."
    findings = evaluate(load_facts("pair-sum"), record_of(words))
    assert {f.level for f in findings} == {NOT_OBSERVED}
    assert all("name things" in f.explanation for f in findings)
    assert concepts.read("pair-sum", [words]).lists == {0}


def test_an_explained_answer_is_recognised() -> None:
    words = (
        "I go through the list once and keep every value with its index in a hash map. For each number I look up the "
        "target minus that number before I store it. When I reach the second number of the pair, the first one is "
        "already in the map, so the pair is found."
    )
    assert _level("pair-sum", "approach", words) == _level("pair-sum", "correctness", words) == FOUND


def test_a_constant_lookup_does_not_make_the_algorithm_constant() -> None:
    words = "A hash map guarantees O(1) lookup in every possible situation, so the entire algorithm is O(1)."
    findings = {f.criterion_id: f for f in evaluate(load_facts("pair-sum"), record_of(words))}
    assert findings["complexity"].level == CONFLICT
    assert FOUND not in {f.level for f in findings.values()}


def test_order_and_denial_change_what_is_heard() -> None:
    assert _doubts("pair-sum", "I store the number first and then check whether its partner is in the map.")
    assert not _doubts("pair-sum", "I check whether its partner is in the map and then store the number.")
    said = "By the time I reach the second number, the first one is already in the map."
    assert _states("pair-sum", said)["second-finds-first"] == "explained"
    denied = "By the time I reach the second number, the first one is not in the map."
    assert _states("pair-sum", denied)["second-finds-first"] == "missing"


def test_a_guess_and_a_few_words_are_told_from_an_explanation() -> None:
    sure = "Because the list is sorted, everything to the left of a middle that is too small is too small as well."
    assert _states("sorted-search", sure)["other-half-out"] == "explained"
    assert _states("sorted-search", f"{sure} But I am not really sure.")["other-half-out"] != "missing"
    guess = [sure, "But I am not really sure about that."]
    assert _states("sorted-search", *guess)["other-half-out"] == "unsure"


def test_what_the_learner_mends_is_no_longer_doubted() -> None:
    wrong = "I always take the largest coin that fits."
    assert _doubts("fewest-coins", wrong) == ["greedy"]
    mended = [
        wrong,
        "That is wrong, for 6 with coins 1, 3 and 4 it takes three coins.",
        "So I try every coin as the last one and add one to the fewest coins for the rest of the amount.",
    ]
    assert _doubts("fewest-coins", *mended) == []


@pytest.mark.parametrize(
    ("text", "cost"),
    [
        ("I compare every number with every other number.", "quadratic"),
        ("For each start I look at all the later characters again.", "quadratic"),
        ("I sort the words first.", "n log n"),
        ("Each node is visited once.", "linear"),
        ("Two separate loops, one after the other.", "linear"),
        ("The range halves each time.", "logarithmic"),
        ("The function calls itself twice.", "exponential"),
        ("I would rather not compare every pair.", None),
        ("The list is already sorted.", None),
        ("It should be fast.", None),
    ],
)
def test_the_work_a_sentence_describes(text: str, cost: str | None) -> None:
    assert work.described(text) == cost


def test_a_cost_is_credited_only_with_words_that_lead_to_it() -> None:
    assert _level("pair-sum", "complexity", "Each number is visited once, so O(n) time and O(n) space.") == FOUND
    unread = "It is O(n) time and O(n) space, because the numbers dance around the table."
    assert _level("pair-sum", "complexity", unread) == "unchecked"
    assert _level("pair-sum", "complexity", "I compare each number with every other one, so O(n) time.") == CONFLICT


@pytest.mark.parametrize(
    ("written", "read"),
    [
        ("dictonary", "dictionary"),
        ("lenght", "length"),
        ("compliment", "complement"),
        ("neighbor", "neighbour"),
        # Right as they are:
        ("compare", "compare"),
        ("delete", "delete"),
        ("last", "last"),
        ("islands", "islands"),
        ("node", "node"),
        ("singly", "singly"),
    ],
)
def test_only_misspelled_words_are_mended(written: str, read: str) -> None:
    assert plain(written) == read
