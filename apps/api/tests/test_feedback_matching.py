"""Comparing words with expected points, and reading costs (feedback/matching.py, complexity.py).

The content has model answers beside the points they should cover, so the matching is measured on
those: how many points it finds, and how often it finds one in an answer to something else.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any

import pytest

from thinktrace_api.config import REPO_ROOT
from thinktrace_api.feedback.answer_rules import check_answer
from thinktrace_api.feedback.complexity import SPACE, TIME, Claim, claims
from thinktrace_api.feedback.growth import growth_of
from thinktrace_api.feedback.matching import find_mistake, find_point, ideas, sentences


def content(path: str) -> Any:
    return json.loads((REPO_ROOT / "content" / path).read_text())


def model_answers() -> Iterator[tuple[str, list[str], list[str], list[str]]]:
    """(id, points, mistakes, the model answer's sentences)"""
    for exercises in content("exercises/bank.json")["sets"].values():
        for e in exercises:
            yield e["id"], e["required_concepts"], e["misconceptions"], sentences(e["model_answer"])
    for s in content("pressure/scenarios.json")["scenarios"]:
        yield s["id"], s["expected_reasoning"], [], sentences(s["model_response"])
    for t in content("system_design/topics.json")["topics"]:
        yield t["id"], t["components"] + t["trade_offs"], t["common_mistakes"], sentences(t["walkthrough"])


ANSWERS = list(model_answers())


def test_most_points_are_found_in_the_model_answers() -> None:
    found = total = 0
    for _, points, _, texts in ANSWERS:
        check = check_answer("question", {"key_points": points}, " ".join(texts), None)
        assert check is not None
        found += len(check.points["key_points"])
        total += len(points)
    assert total > 600
    assert found / total > 0.75


def test_points_are_rarely_found_in_answers_to_something_else() -> None:
    found = [
        find_point(point, ANSWERS[(at + step) % len(ANSWERS)][3]) is not None
        for at, (_, points, _, _) in enumerate(ANSWERS)
        for point in points
        for step in range(40, 160, 12)
    ]
    assert len(found) > 6000
    assert sum(found) / len(found) < 0.03


def test_model_answers_are_almost_never_said_to_hold_a_mistake() -> None:
    wrong = [name for name, _, mistakes, texts in ANSWERS for m in mistakes if find_mistake(m, texts)]
    assert len(wrong) <= 2, wrong


@pytest.mark.parametrize(
    ("one", "other"),
    [
        ("I store values in a hash map", "storing a value in the dictionary"),
        ("the smallest items", "a minimum item"),
        ("It doesn't block", "it does not wait"),
        ("three copies", "3 duplicates"),
    ],
)
def test_the_same_idea_in_other_words(one: str, other: str) -> None:
    assert set(ideas(one)) == set(ideas(other))


def test_a_point_may_be_made_in_two_sentences_but_one_is_better() -> None:
    point = "a process has its own memory and threads share it"
    split = ["A process has private memory.", "Its threads share that memory."]
    match = find_point(point, ["Hello.", *split])
    assert match is not None and match.start in (1, 2)
    assert find_point(point, ["I like tea.", "Cats sleep."]) is None
    assert find_point("the a of", ["the a of"]) is None


def test_advice_against_a_mistake_is_not_the_mistake() -> None:
    mistake = "sorting all players on every request"
    assert find_mistake(mistake, ["I sort all players on every request."]) is not None
    assert find_mistake(mistake, ["Never sort all players on every request."]) is None
    assert find_mistake(mistake, ["Sorting all players on every request is too slow."]) is None
    # Leaving something out cannot be seen in words.
    assert find_mistake("forgetting the empty list case", ["I handle the empty list case, not forgetting it."]) is None


def test_sentences_keep_the_words_exactly() -> None:
    assert sentences("First. Is it O(n)? Yes!\n- a list item\n\n") == ["First.", "Is it O(n)?", "Yes!", "- a list item"]
    assert sentences("  ") == []


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("O(n) time and O(1) space", [("linear", TIME), ("constant", SPACE)]),
        ("Linear time, constant extra memory.", [("linear", TIME), ("constant", SPACE)]),
        ("Sorting dominates, at n log n time.", [("n log n", TIME)]),
        ("It runs in O(log n).", [("logarithmic", TIME)]),
        ("O(n^2)", [("quadratic", TIME)]),
        ("O(2^n) calls", [("exponential", TIME)]),
        ("O(n log(n)) time", [("n log n", TIME)]),
        ("O(V + E) time", [("linear", TIME)]),
        ("The stack takes O(h) space", [("linear", SPACE)]),
        ("I will go online", []),
    ],
)
def test_costs_are_read_from_words_and_symbols(text: str, expected: list[tuple[str, str]]) -> None:
    assert claims(text) == [Claim(cost, of) for cost, of in expected]


@pytest.mark.parametrize(
    ("growth", "formulas"),
    [
        ("constant", ["1", "26", "constant", "log 2", "\u03b1(n)"]),
        ("logarithmic", ["log n", "log(n)", "logn", "lg n", "log2(n)", "log(min(m, n))", "log(n^2)"]),
        ("square root", ["sqrt n", "sqrt(n)", "\u221an", "n^0.5", "n^(0.5)"]),
        ("linear", ["n", "2n", "n/2", "n - 1", "k", "V + E", "|V|+|E|", "rows * cols", "rows times cols", "nk"]),
        ("linear", ["number of nodes", "len(nums)", "size of the input", "max(m, n)", "n + log n", "n \u03b1(n)"]),
        ("linear", ["amount times coins", "m*n", "len(a) + len(b)", "number of rows times number of columns"]),
        ("n log n", ["n log n", "nlogn", "n*log(n)", "(m+n) log(m+n)", "n + d log k", "n k log k", "log n * n"]),
        (
            "quadratic",
            ["n^2", "n**2", "n\u00b2", "n*n", "n * n", "nn", "n(n+1)/2", "n^2 k", "cells squared", "n^2 + n"],
        ),
        ("n squared log n", ["n^2 log n", "n * n * log n"]),
        ("cubic", ["n^3", "n\u00b3", "n*n*n", "n^2 * n", "n cubed", "n^3 + n^2"]),
        ("exponential", ["2^n", "2 ^ n", "3^n", "k^n", "2**n", "2\u207f", "n 2^n", "n * 2^n", "2^(n+1)"]),
        ("factorial", ["n!", "n * n!", "(n-1)!", "2^n + n!"]),
        ("unknown", ["n^4", "n^1.5", "n sqrt n", "n/k", "log^2 n", "log log n", "2^(log n)", "n choose 2"]),
        ("unknown", ["", "()", "n^", "n # 2", "((n)", "^2", "\u00bd"]),
    ],
)
def test_a_formula_is_read_by_how_it_grows(growth: str, formulas: list[str]) -> None:
    assert {formula: growth_of(formula) for formula in formulas} == dict.fromkeys(formulas, growth)


@pytest.mark.parametrize(
    "formula", ["n^" + "9" * 400, "log^" + "9" * 5000 + " n", "(" * 3000 + "n" + ")" * 3000, "((n^99)^99)^99", "0^n"]
)
def test_an_odd_formula_never_breaks_the_reader(formula: str) -> None:
    assert growth_of(formula) in ("unknown", "constant")


def test_a_cost_is_never_guessed() -> None:
    """Every wrong cost for a linear problem used to be read as linear."""
    for text in ("O(n^3) time", "O(n!) time", "O(n*n) time", "O(3^n) time", "O(sqrt n) time", "cubic time"):
        assert [c.cost for c in claims(text)] not in ([], ["linear"]), text


@pytest.mark.parametrize(
    "text",
    [
        "It is not O(n) time",
        "This isn't linear time",
        "That is not a linear time solution",
        "I avoid the sort, instead of O(n log n)",
        "It never takes quadratic time",
        "That is better than O(n^2)",
    ],
)
def test_a_denied_cost_is_not_a_claim(text: str) -> None:
    assert claims(text) == []


def test_only_the_denied_cost_is_dropped() -> None:
    assert claims("It is linear, not quadratic") == [Claim("linear", TIME)]
    assert claims("It is not O(n^2) but O(n)") == [Claim("linear", TIME)]
    assert claims("It is no worse than O(n) and not only linear but simple") == [Claim("linear", TIME)] * 2
