"""The review of the content by people. A program must never approve anything here."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

import pytest

from tools import content_review as review
from tools.content_review import Item, apply, items, load_record, notices, page, state

ITEM = Item("knowledge/os/a", 2, "What is a <thread>?", {"question": "What is a <thread>?", "key_points": ["It runs."]})


def exported(**changes: Any) -> dict[str, Any]:
    entry = {"id": ITEM.id, "decision": "approved", "sha256": ITEM.sha, "note": "", "reviewed_at": "2027-01-02"}
    return {"reviewer": "Ann", "decisions": [entry | changes]}


def empty() -> dict[str, Any]:
    return load_record(Path("there is no such file"))


def test_everything_is_listed_once_in_the_order_of_the_review() -> None:
    found = items()
    assert [i.step for i in found] == sorted(i.step for i in found)
    counts = Counter(i.step for i in found)
    assert set(counts) == set(range(len(review.STEPS)))
    assert (counts[0], counts[1], counts[2], counts[3], counts[4], counts[5], counts[6]) == (
        *(30, 30, 287),
        *(60, 30),  # a strong and a weak interview for each problem, and a recovery
        *(16, 30),
    )


def test_the_written_answers_of_the_spoken_exercises_are_listed() -> None:
    """The scripts hold only the questions. A learner reads the answers too."""
    listed = {i.id: i for i in items()}
    sets = json.loads((review.CONTENT / "exercises" / "bank.json").read_text(encoding="utf-8"))["sets"]
    exercises = [e for entries in sets.values() for e in entries]
    assert len(exercises) == 120
    for exercise in exercises:
        assert listed[f"exercises/{exercise['id']}"].body["model_answer"] == exercise["model_answer"]


def test_nothing_counts_until_a_person_decides() -> None:
    record = empty()
    notices(ITEM)
    page([ITEM], record, "Ann", {})
    assert state(ITEM, record) == "not reviewed"
    assert apply([ITEM], exported(), record) == []
    assert state(ITEM, record) == "approved"
    assert record["decisions"][ITEM.id]["reviewer"] == "Ann"


def test_a_decision_ends_when_the_text_changes() -> None:
    record = empty()
    apply([ITEM], exported(), record)
    changed = Item(ITEM.id, ITEM.step, ITEM.title, {**ITEM.body, "key_points": ["It rests."]})
    assert state(changed, record) == "changed since"
    assert "has changed" in apply([changed], exported(), empty())[0]


@pytest.mark.parametrize(
    ("changes", "why"),
    [
        ({"id": "knowledge/os/none"}, "no such item"),
        ({"decision": "fine"}, "not a decision"),
        ({"decision": "rejected"}, "say what is wrong"),
        ({"decision": "needs_change", "note": "  "}, "say what is wrong"),
    ],
)
def test_an_unclear_decision_is_refused(changes: dict[str, Any], why: str) -> None:
    record = empty()
    (refused,) = apply([ITEM], exported(**changes), record)
    assert why in refused
    assert record["decisions"] == {}


def test_a_page_without_a_reviewer_is_refused() -> None:
    record = empty()
    assert apply([ITEM], {**exported(), "reviewer": " "}, record)
    assert record["decisions"] == {}


def test_what_a_program_notices() -> None:
    body = {
        "problem_id": "pair-sum",
        "key_points": ["This is always the the fastest way.", "It costs O(n^2) time."],
        "code": "x = always always",
    }
    found = " ".join(notices(Item("a", 3, "a", body), {"pair-sum": {"O(n)"}}))
    for part in ("“always”", "“fastest”", "“the the”", "O(n^2)"):
        assert part in found
    assert "“always always”" not in found
    assert notices(ITEM) == []


def test_the_page_escapes_the_content() -> None:
    made = page([ITEM], empty(), "</script><b>", {})
    assert "<thread>" not in made
    assert "</script><b>" not in made


def test_the_record_in_the_repository_is_sound() -> None:
    """Every decision in it names a person, a known item and a decision."""
    known = {i.id for i in items()}
    for name, decision in load_record()["decisions"].items():
        assert name in known
        assert decision["decision"] in review.DECISIONS
        assert decision["reviewer"].strip()
        assert len(decision["sha256"]) == 64
    json.dumps(load_record())


def test_every_problem_has_one_interview_of_each_kind() -> None:
    kinds: dict[str, list[str]] = {}
    for item in items():
        if item.step in (3, 4):
            kinds.setdefault(item.body["problem_id"], []).append(item.id.rsplit("-", 1)[1].replace("good", "strong"))
    assert len(kinds) == 30
    assert all(sorted(found) == ["recover", "strong", "weak"] for found in kinds.values())


def test_the_starter_page_has_five_whole_problems_and_approves_nothing() -> None:
    few, look_at = review.starter(items())
    assert Counter(i.step for i in few) == {0: 5, 1: 5, 3: 10, 4: 5}
    assert "problem/pair-sum" in look_at and set(look_at) <= {i.id for i in few}
    record = empty()
    made = page(few, record, "Ann", {}, look_at)
    assert "Hint 2 comes close to naming the map" in made
    assert "knowledge/" not in made
    assert {state(i, record) for i in few} == {"not reviewed"}


def test_where_an_item_stands() -> None:
    """Only a person's yes to this exact text is an approval, whatever the programs found."""
    record = empty()
    assert review.standing(ITEM, record, set(), set()) == "unreviewed"
    assert review.standing(ITEM, record, {ITEM.id}, set()) == "automatically checked"
    assert review.standing(ITEM, record, {ITEM.id}, {ITEM.id}) == "human review pending"
    apply([ITEM], exported(), record)
    assert review.standing(ITEM, record, {ITEM.id}, {ITEM.id}) == "human approved"
    changed = Item(ITEM.id, ITEM.step, ITEM.title, {**ITEM.body, "key_points": ["It rests."]})
    assert review.standing(changed, record, {ITEM.id}, set()) == "human review pending"
    apply([ITEM], exported(decision="needs_change", note="Too short"), record)
    assert review.standing(ITEM, record, {ITEM.id}, set()) == "revision required"


def test_automatically_checked_means_that_code_was_run() -> None:
    listed = {item.id for item in items()}
    run = review.run_by_tests()
    assert run <= listed
    assert {name.split("/")[0] for name in run} == {"problem", "solution", "debugging", "script"}
