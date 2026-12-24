"""Written cases for each part of an explanation: clear, deceptive, in other words, left out, and
changed mind. They were written by the project, by no learner. They show which kinds of words the
rules treat well, and say nothing about how often feedback is right (docs/evaluation/BASELINE.md).

A case with "today" is a known mistake: `wanted` is what a fair reader would say. When a rule
learns it, the test fails until "today" is taken out, so the list stays true.
"""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from tests.test_feedback_validity import FACTS, LIBRARY
from tests.unseen_feedback import run
from thinktrace_api.feedback.check_rules import measure, record_of
from thinktrace_api.feedback.evidence import CodeVersion, Record, RunFact
from thinktrace_api.feedback.session_rules import Finding, evaluate

DATA = Path(__file__).parent / "data"
CASES: list[dict[str, Any]] = json.loads((DATA / "feedback_cases.json").read_text(encoding="utf-8"))
CODE = {
    "map": "def pair_sum(nums, target):\n    seen = {}\n    for i, x in enumerate(nums):\n"
    "        if target - x in seen:\n            return [seen[target - x], i]\n        seen[x] = i\n    return []",
    "pairs": "def pair_sum(nums, target):\n    n = len(nums)\n    for i in range(n):\n"
    "        for j in range(i + 1, n):\n            if nums[i] + nums[j] == target:\n"
    "                return [i, j]\n    return []",
}
# From nothing seen to seen. A conflict is a warning, so it is counted apart.
PRAISE = {"conflict": 0, "not_observed": 0, "partly": 1, "found": 2}


def record_for(case: dict[str, Any]) -> Record:
    code = CODE.get(case["code"] or "")
    runs = []
    if case["submit"]:
        passed = 9 if case["submit"] == "pass" else 4
        runs = [RunFact("run", 1_000_000, 1, "submit", case["submit"], passed, 9)]
    return replace(record_of(case["words"]), code=[CodeVersion(1, 0)] if code else [], runs=runs, final_code=code)


def look(case: dict[str, Any]) -> dict[str, Finding]:
    return {f.criterion_id: f for f in evaluate(FACTS["pair-sum"], record_for(case), LIBRARY)}


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
def test_a_written_case(case: dict[str, Any]) -> None:
    record, findings = record_for(case), look(case)
    assert findings[case["part"]].level == case.get("today", case["wanted"])
    # Whatever the level, a quote is the learner's own sentence, at its own time.
    said = {(s.t_ms, s.text) for s in record.statements}
    for finding in findings.values():
        for evidence in finding.evidence:
            assert evidence.quote is None or (evidence.t_ms, evidence.quote) in said
            assert record.holds(evidence)


def test_every_part_has_every_kind_of_case() -> None:
    for part in ("assumptions", "approach", "correctness", "complexity", "testing", "communication"):
        for kind in ("clear", "deceptive", "paraphrase", "omission", "changed"):
            assert any(case["id"] == f"{part}-{kind}" for case in CASES), (part, kind)


def test_the_known_mistakes_are_counted_by_kind() -> None:
    kinds: Counter[str] = Counter()
    for case in CASES:
        today = case.get("today", case["wanted"])
        assert ("today" in case) == ("why" in case) == (today != case["wanted"]), case["id"]
        if today == case["wanted"]:
            kinds["as wanted"] += 1
        elif today == "unchecked":
            kinds["not judged"] += 1
        elif today == "conflict":
            kinds["unfair warning"] += 1
        else:
            kinds["misleading praise" if PRAISE[today] > PRAISE[case["wanted"]] else "missed"] += 1
    assert kinds == {"as wanted": 34, "misleading praise": 1, "missed": 1, "not judged": 7}


def test_the_measured_numbers_are_the_frozen_ones() -> None:
    """Any change to a rule or a word list shows here. If it is meant, freeze the new numbers and
    say in docs/evaluation/BASELINE.md what moved:

    python -m thinktrace_api.feedback.check_rules --json > tests/data/feedback_baseline.json
    """
    assert measure() == json.loads((DATA / "feedback_baseline.json").read_text(encoding="utf-8"))


def test_the_unseen_cases_give_what_was_recorded() -> None:
    """Not a goal to reach: it says that these cases were run on these rules. When a change of the
    rules moves a level, the cases are no longer unseen. Record the new levels, say in
    docs/evaluation/BASELINE.md that they were seen, and write a new set for a new claim."""
    recorded = json.loads((DATA / "feedback_unseen_results.json").read_text(encoding="utf-8"))
    result = run()
    # The files change for other reasons too, such as how feedback is stored.
    assert {**result, "rules_hash": ""} == {**recorded, "rules_hash": ""}
    assert result["all"]["cases"] >= 100
