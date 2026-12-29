"""The kit for rating single statements. The choices in these tests are made up, by nobody."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import pytest

from tools.evaluation import SampleError, samples_hash
from tools.review_cases import LABELS, as_samples, cases, compare, load, main, page


def test_the_choice_of_statements_is_fixed_and_broad() -> None:
    chosen = cases(90)
    assert [c["id"] for c in chosen] == [c["id"] for c in cases(90)]
    assert len({c["id"] for c in chosen}) == len(chosen) >= 85
    assert len({c["problem"] for c in chosen}) == 30
    labels = Counter(c["wanted"] for c in chosen)
    assert set(labels) == set(LABELS) and labels["conflict"] >= 35


def test_a_page_hides_the_labels_and_asks_one_part() -> None:
    samples = as_samples(cases(20))
    made = page(samples, "r1")
    assert made.count("<fieldset>") == len(samples)
    assert "wanted" not in made and "misconception" not in made and "conflict" not in made
    assert made != page(samples, "r2")
    assert all("wanted" not in s for s in samples)


def test_nothing_is_reported_without_two_people(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "answers").mkdir()
    assert main(["compare", "--folder", str(tmp_path)]) == 1
    assert "at least two people" in capsys.readouterr().err


def test_answers_for_another_selection_are_refused(tmp_path: Path) -> None:
    samples = as_samples(cases(20))
    body = {"reviewer": "r1", "samples": "other", "answers": {}}
    (tmp_path / "statements-r1.json").write_text(json.dumps(body))
    with pytest.raises(SampleError, match="another selection"):
        load(tmp_path, samples)
    key = f"{samples[0]['id']}|{samples[0]['part']}"
    body = {"reviewer": "r1", "samples": samples_hash(samples), "answers": {key: "wrong", "x|comment": "why"}}
    (tmp_path / "statements-r1.json").write_text(json.dumps(body))
    assert load(tmp_path, samples) == {"r1": {samples[0]["id"]: "wrong"}}


def test_labels_and_rules_are_held_against_what_people_share() -> None:
    labels = {"a": "found", "b": "conflict", "c": "conflict", "d": "found"}
    rules = {"a": "found", "b": "found", "c": "conflict", "d": "not_observed"}
    one = {"a": "shown", "b": "wrong", "c": "shown", "d": "shown"}
    two = {"a": "shown", "b": "wrong", "c": "shown", "d": "partly"}
    report = compare({"r1": one, "r2": two}, labels, rules)
    assert report["people_agree_on"] == 3
    assert report["to_talk_about"] == {"d": {"r1": "shown", "r2": "partly"}}
    assert report["labels_to_mend"] == {"c": {"people": "shown", "label": "conflict"}}
    found = report["rules_against_people"]
    assert found["praise_that_people_share"] == [1, 2]
    assert found["wrong_statements_praised"] == [1, 1]
    assert found["good_statements_warned_about"] == [1, 2]
