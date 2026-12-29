"""The check of the problems' tests: it finds a missing test, and the tests of the problems have none missing here.
All problems take about 15 seconds: python -m tools.broken_solutions"""

from __future__ import annotations

import pytest

from tools.broken_solutions import try_problem


@pytest.mark.parametrize("problem", ["duplicate-check", "sorted-search", "stair-ways", "pair-sum"])
def test_a_solution_broken_in_one_place_does_not_pass(problem: str) -> None:
    result = try_problem(problem)
    assert result.tried > 5
    assert result.missed == []


def test_a_missing_test_is_noticed() -> None:
    """Without this case, a solution that forgets the largest number seen so far passed."""
    result = try_problem("duplicate-check", without=frozenset({"repeat-of-the-largest"}))
    assert result.missed
