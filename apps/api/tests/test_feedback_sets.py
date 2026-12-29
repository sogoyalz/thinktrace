"""The sets of cases stay what they were, and apart from each other. The rules are not run here."""

import json
from typing import Any, get_args

from tests.unseen_feedback import DATA, LEVELS, cases_hash, moved
from thinktrace_api.feedback import ENGINE
from thinktrace_api.feedback.session_rules import FindingLevel

# Sealed on 23 December 2026, before any rule was changed for docs/FEEDBACK_IMPROVEMENT_PLAN.md, and
# run once, on revision 8. It is seen now.
HOLDOUT = "1cd326771e65dc482dca7910903d4c610a132bb0448e913600a0a59784a67f3d"
# Sealed later the same day, before the second round of changes. Its problems are in the others.
FINAL = "b7710bd39b305ee23a4af417469ba249e9fab5eb48e50b8b54b2526f22d4a8e5"
UNSEEN = "b0b5edf24056344346c201e7a86ed0428de39b35b6e15a523e252fdea6135193"
# 28 December 2026, for revision 12: each labelled and committed before it was run once. All seen now.
RELEASE = "e6aa267baca03f6abbb6fd4f35a357b5da61baab732462c8abcb88771ed8c81a"
BLIND = "d0123a8bded9d55478ff09dfa6a1c2dda848bb51ba971479bb95c6b2b643a956"
THIRD = "04ffb56a29528e0b934a08b1d5db064095b24a8bcb4699d33e1aaf6d0c049c97"
FOURTH = "6cc1e93cee70ef0f81f5694101f78dce4f66ee29b7105610882bab97d8a3204c"


def _load(name: str) -> dict[str, Any]:
    data: dict[str, Any] = json.loads((DATA / f"feedback_{name}.json").read_text(encoding="utf-8"))
    return data


def test_the_frozen_sets_are_unchanged() -> None:
    assert cases_hash(_load("holdout")) == HOLDOUT
    assert cases_hash(_load("unseen")) == UNSEEN
    assert cases_hash(_load("final")) == FINAL
    assert cases_hash(_load("release")) == RELEASE
    assert cases_hash(_load("blind")) == BLIND
    assert cases_hash(_load("third")) == THIRD
    assert cases_hash(_load("fourth")) == FOURTH


def test_another_meaning_of_the_levels_needs_another_engine_name() -> None:
    """Feedback of another name is not shown as if it were today's (feedback/__init__.py)."""
    levels = {
        # In v3 a reason why an approach works was never "found". In v4 it is, when it states the
        # relation this problem hangs on (concept_data.py).
        "rules-v4": ("found", "partly", "unchecked", "conflict", "not_observed"),
    }
    assert get_args(FindingLevel) == levels[ENGINE]


def test_no_problem_is_in_two_sets() -> None:
    problems = [{case["problem"] for case in _load(name)["cases"]} for name in ("unseen", "dev", "holdout")]
    assert sum(len(found) for found in problems) == len(set.union(*problems)) == 30


def test_every_case_is_whole() -> None:
    for name in ("unseen", "dev", "holdout", "final"):
        data = _load(name)
        cases = data["cases"]
        assert len({case["id"] for case in cases}) == len(cases)
        assert all(case["wanted"] in LEVELS and case["words"] and case["reason"] for case in cases)
        assert all(case["code"] is None or case["code"] in data["codes"] for case in cases)


def test_what_moved_says_if_it_was_meant_to() -> None:
    cases = [{"id": "a", "part": "approach", "wanted": "conflict", "words": "x"}]
    assert moved(cases, {"a": "found"}, {"a": "found"}) == []
    assert "misleading praise -> as wanted" in moved(cases, {"a": "found"}, {"a": "conflict"})[0]
