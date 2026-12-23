"""The kit for comparing feedback with people. No test here holds a person's judgement."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools.evaluation import (
    PARTS,
    SampleError,
    agreement,
    check_sample,
    kappa,
    load_answers,
    main,
    page,
    rule_levels,
    samples_hash,
    written_samples,
)

LEARNER = {"id": "s1", "source": "learner", "person": "p-01", "problem_id": "pair-sum", "statements": ["I use a map."]}
CONSENT = {"version": "1", "date": "2027-01-15"}


def test_a_learners_session_is_refused_without_consent() -> None:
    with pytest.raises(SampleError, match="consent"):
        check_sample(LEARNER)
    check_sample({**LEARNER, "consent": CONSENT})
    with pytest.raises(SampleError, match="no person"):
        check_sample({**LEARNER, "person": "", "consent": CONSENT})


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
        agreement({"r1": one}, rules, [LEARNER])
    other = {**one, "s1|testing": "not_there", "s1|approach": "cannot_tell"}
    report = agreement({"r1": one, "r2": other}, rules, [LEARNER])
    assert "too few" in report["standing"]
    testing = report["parts"]["testing"]
    assert testing["reviewers"] == {"pairs": 1, "agree": 0.0, "kappa": 0.0}
    assert testing["rules"] == {"pairs": 0, "agree": None, "kappa": None}
    assert testing["left_out"] == {"too_few_choices": 0, "reviewers_differ": 1}
    assert testing["choices"] == {"shown": 1, "partly": 0, "wrong": 0, "not_there": 1, "cannot_tell": 0}
    assert report["parts"]["approach"]["left_out"] == {"too_few_choices": 1, "reviewers_differ": 0}
    assert report["parts"]["approach"]["reviewers"]["pairs"] == 0
    assert report["parts"]["complexity"]["rules"]["agree"] == 1.0
    assert "procedure only" in agreement({"r1": one, "r2": one}, rules, [{**LEARNER, "source": "written"}])["standing"]


def test_each_kind_of_mistake_is_counted_apart() -> None:
    # What both reviewers chose, what the rules said, in the same part of six sessions.
    cases = [
        ("wrong", "found"),
        ("not_there", "partly"),
        ("shown", "found"),
        ("shown", "not_observed"),
        ("shown", "conflict"),
        ("wrong", "conflict"),
    ]
    samples = [{**LEARNER, "id": f"s{n}"} for n in range(len(cases))]
    said = {f"s{n}|approach": person for n, (person, _) in enumerate(cases)}
    rules = {f"s{n}": {"approach": rule} for n, (_, rule) in enumerate(cases)}
    report = agreement({"r1": said, "r2": said}, rules, samples)
    assert report["mistakes"] == {
        "misleading_praise": {"count": 2, "of": 3},
        "missed": {"count": 1, "of": 3},
        "unfounded_warnings": {"count": 1, "of": 2},
    }
    approach = report["parts"]["approach"]
    assert approach["mistakes"] == report["mistakes"]
    # "Check this" is not the same as "wrong", so it is neither right nor wrong here.
    assert approach["check_this"] == 2
    assert approach["rules"]["pairs"] == 4
    assert report["parts"]["testing"]["mistakes"]["missed"] == {"count": 0, "of": 0}


def test_thirty_sessions_of_few_people_are_not_enough() -> None:
    def standing(people: int, problems: int) -> str:
        samples = [
            {**LEARNER, "id": f"s{n}", "person": f"p{n % people}", "problem_id": f"q{n % problems}"} for n in range(30)
        ]
        said = {f"s{n}|approach": "shown" for n in range(30)}
        return str(agreement({"r1": said, "r2": said}, {}, samples)["standing"])

    assert "too narrow (3 of 10 people" in standing(3, 8)
    assert "too narrow (10 of 10 people, 2 of 8" in standing(10, 2)
    assert "enough sessions" in standing(10, 8)


def test_the_report_says_what_it_was_made_from(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    said = {f"{s['id']}|{part}": "shown" for s in written_samples() for part in PARTS}
    (tmp_path / "answers").mkdir()
    samples = samples_hash(written_samples())
    for reviewer in ("r1", "r2"):
        body = json.dumps({"reviewer": reviewer, "samples": samples, "answers": said})
        (tmp_path / "answers" / f"{reviewer}.json").write_text(body)
    assert main(["agree", "--written", "--folder", str(tmp_path)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["rules"].startswith("rules-v")
    assert "procedure only" in report["standing"]
    assert set(report["answers_sha256"]) == {"r1.json", "r2.json"}


@pytest.mark.parametrize(
    ("change", "why"),
    [
        ({"samples": "0" * 64}, "other samples"),
        ({"answers": {"s9|approach": "shown"}}, "not in the samples"),
        ({"answers": {"s1|approach": "brilliant"}}, "unknown choices"),
        ({"reviewer": ""}, "not a file of answers"),
        ({"answers": []}, "not a file of answers"),
    ],
)
def test_a_file_that_does_not_belong_here_is_refused(tmp_path: Path, change: dict[str, object], why: str) -> None:
    good = {"reviewer": "r1", "samples": samples_hash([LEARNER]), "answers": {"s1|approach": "shown", "s1|comment": "x"}}
    (tmp_path / "a.json").write_text(json.dumps(good))
    assert load_answers(tmp_path, [LEARNER]) == {"r1": {"s1|approach": "shown"}}
    (tmp_path / "a.json").write_text(json.dumps({**good, **change}))
    with pytest.raises(SampleError, match=why):
        load_answers(tmp_path, [LEARNER])


def test_without_answers_there_is_no_result(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["agree", "--written", "--folder", str(tmp_path)]) == 1
    assert "at least two reviewers" in capsys.readouterr().err
    assert main(["page", "--folder", str(tmp_path)]) == 1


def test_the_rules_read_a_sample_as_the_app_does() -> None:
    text = "I use a hash map of the values seen so far, because each lookup takes constant time."
    _, levels = rule_levels([{**LEARNER, "statements": [text]}])
    assert set(levels["s1"]) == set(PARTS)
    assert levels["s1"]["approach"] == "found"
    json.dumps(levels)
