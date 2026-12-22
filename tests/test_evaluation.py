"""The kit for comparing feedback with people. No test here holds a person's judgement."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools.evaluation import PARTS, SampleError, agreement, check_sample, kappa, main, page, rule_levels, written_samples

LEARNER = {"id": "s1", "source": "learner", "problem_id": "pair-sum", "statements": ["I use a map."]}


def test_a_learners_session_is_refused_without_consent() -> None:
    with pytest.raises(SampleError, match="consent"):
        check_sample(LEARNER)
    check_sample({**LEARNER, "consent": {"version": "1", "date": "2027-01-15"}})


def test_kappa_by_hand() -> None:
    # 20 yes/yes, 5 yes/no, 10 no/yes, 15 no/no: 0.7 observed, 0.5 by chance.
    pairs = [("y", "y")] * 20 + [("y", "n")] * 5 + [("n", "y")] * 10 + [("n", "n")] * 15
    assert kappa(pairs) == pytest.approx(0.4)
    assert kappa([("y", "y")] * 3) is None
    assert kappa([]) is None


def test_the_page_is_blind_and_escapes_what_was_said() -> None:
    sample = {**LEARNER, "statements": ["<script>alert(1)</script>"], "code": "a < b"}
    made = page([sample, {**LEARNER, "id": "s2"}], "r1")
    assert "<script>alert" not in made
    assert "&lt;script&gt;" in made and "a &lt; b" in made
    assert made.count("type=\"radio\"") == 2 * len(PARTS) * 5
    for told in ("not_observed", "strong", "weak", "Signs found"):
        assert told not in made


def test_each_reviewer_gets_an_order_of_their_own() -> None:
    samples = written_samples()
    assert len(samples) == 12
    first, second = page(samples, "r1"), page(samples, "r2")
    places = [[made.index(f'name="{s["id"]}|') for s in samples] for made in (first, second)]
    assert sorted(range(12), key=places[0].__getitem__) != sorted(range(12), key=places[1].__getitem__)
    assert page(samples, "r1") == first


def test_agreement_needs_two_people_and_says_what_it_is_worth() -> None:
    one = {f"s1|{part}": "shown" for part in PARTS}
    rules = {"s1": dict.fromkeys(PARTS, "found")}
    with pytest.raises(SampleError, match="two reviewers"):
        agreement({"r1": one}, rules, {"s1": "learner"})
    other = {**one, "s1|testing": "not_there", "s1|approach": "cannot_tell"}
    report = agreement({"r1": one, "r2": other}, rules, {"s1": "learner"})
    assert "too few" in report["standing"]
    assert report["parts"]["testing"] == {
        "reviewers": {"pairs": 1, "agree": 0.0, "kappa": 0.0},
        "rules": {"pairs": 0, "agree": None, "kappa": None},
    }
    assert report["parts"]["approach"]["reviewers"]["pairs"] == 0
    assert report["parts"]["complexity"]["rules"]["agree"] == 1.0
    assert "procedure only" in agreement({"r1": one, "r2": one}, rules, {"s1": "written"})["standing"]


def test_without_answers_there_is_no_result(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["agree", "--written", "--folder", str(tmp_path)]) == 1
    assert "at least two reviewers" in capsys.readouterr().err
    assert main(["page", "--folder", str(tmp_path)]) == 1


def test_the_rules_read_a_sample_as_the_app_does() -> None:
    text = "I use a hash map of the values seen so far, because each lookup takes constant time."
    levels = rule_levels([{**LEARNER, "statements": [text]}])
    assert set(levels["s1"]) == set(PARTS)
    assert levels["s1"]["approach"] == "found"
    json.dumps(levels)
