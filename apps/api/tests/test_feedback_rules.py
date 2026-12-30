"""The rules for sessions and answers, without a database.

The fixtures are the replay demos and the weak variants of the same interviews: both are content,
written before the rules. More should be found in the strong one.
"""

from __future__ import annotations

import json
from dataclasses import replace
from typing import Any

import pytest

from thinktrace_api.config import REPO_ROOT
from thinktrace_api.feedback import digest
from thinktrace_api.feedback.answer_rules import check_answer, findings
from thinktrace_api.feedback.check_rules import load_facts
from thinktrace_api.feedback.evidence import (
    CODE,
    NOTE,
    TRANSCRIPT,
    CodeVersion,
    Evidence,
    HintFact,
    Record,
    RunFact,
    Statement,
)
from thinktrace_api.feedback.matching import sentences
from thinktrace_api.feedback.service import COST_EXERCISES
from thinktrace_api.feedback.session_rules import (
    CONFLICT,
    FOUND,
    GAP,
    KEY_IDEA,
    NOT_OBSERVED,
    PARTLY,
    REVISION,
    STRENGTH,
    UNCHECKED,
    UNOBSERVED,
    Finding,
    FindingLevel,
    ProblemFacts,
    _checked,
    evaluate,
)

CRITERIA = ("assumptions", "approach", "correctness", "complexity", "testing", "communication")


def content(path: str) -> Any:
    return json.loads((REPO_ROOT / "content" / path).read_text())


def facts(problem_id: str) -> ProblemFacts:
    return load_facts(problem_id)


def demo_record(demo: dict[str, Any], *, words_only: bool = False) -> Record:
    said: list[Statement] = []
    code: list[CodeVersion] = []
    runs: list[RunFact] = []
    for event in demo["events"]:
        if event["type"] == "speech" and event["speaker"].startswith("candidate"):
            said += [Statement(s, event["t_ms"], TRANSCRIPT, event["turn"]) for s in sentences(event["transcript"])]
        elif event["type"] == "code_snapshot":
            code.append(CodeVersion(len(code) + 1, event["t_ms"]))
        elif event["type"] == "test_run":
            passed, total = event["passed"], event["total"]
            status = "pass" if passed == total else "fail"
            runs.append(RunFact(f"run-{len(runs)}", event["t_ms"], len(code), "run", status, passed, total))
    return Record(said, [], []) if words_only else Record(said, code, runs)


def weak_record(problem_id: str) -> Record:
    turns = content(f"audio/scripts/{problem_id}-weak.json")["turns"]
    return Record(
        [
            Statement(sentence, at * 8000, TRANSCRIPT, turn["id"])
            for at, turn in enumerate(turns)
            if turn["speaker"].startswith("candidate")
            for sentence in sentences(turn["text"])
        ],
        [],
        [],
    )


DEMOS = content("replay/demos.json")["demos"]
STRONG = [d for d in DEMOS if d["category"] != "contrast-interview"]


def levels(findings: list[Finding]) -> dict[str, FindingLevel]:
    return {f.criterion_id: f.level for f in findings}


def shown(level: FindingLevel) -> int:
    return {NOT_OBSERVED: 0, UNCHECKED: 1, PARTLY: 1, CONFLICT: 1, FOUND: 2}[level]


def relevant(demo: dict[str, Any]) -> list[str]:
    """The criteria the demo was written to show."""
    return [f["criterion"] for f in demo["feedback"] if f["observed"] == "evidence in replay"]


@pytest.mark.parametrize("demo", STRONG, ids=lambda d: d["problem_id"])
def test_the_strong_interview_shows_more_than_the_weak_one(demo: dict[str, Any]) -> None:
    """On words alone, so that the demo's test run cannot decide it. "Not observed" counts as
    lower here only because the weak script is complete: it never said it."""
    problem = facts(demo["problem_id"])
    strong = levels(evaluate(problem, demo_record(demo, words_only=True)))
    weak = levels(evaluate(problem, weak_record(demo["problem_id"])))
    order = {c: (shown(strong[c]), shown(weak[c])) for c in strong}
    criteria = relevant(demo)
    assert len(criteria) >= 5
    assert all(order[c][0] >= order[c][1] for c in criteria), order
    # Three levels tell fewer sessions apart than the four scores before them did.
    assert sum(order[c][0] > order[c][1] for c in criteria) >= len(criteria) - 2, order


def test_every_problem_has_a_strong_and_a_weak_interview() -> None:
    assert len({d["problem_id"] for d in STRONG}) == len(STRONG) == 30


@pytest.mark.parametrize("demo", DEMOS, ids=lambda d: d["id"])
def test_every_demo_finding_points_at_the_demo(demo: dict[str, Any]) -> None:
    record = demo_record(demo)
    found = evaluate(facts(demo["problem_id"]), record)
    assert [f.criterion_id for f in found] == list(CRITERIA)
    for finding in found:
        assert (finding.level == NOT_OBSERVED) == (finding.kind == UNOBSERVED) == (not finding.evidence), finding
        assert all(record.holds(e) for e in finding.evidence), finding


def test_the_same_session_always_gets_the_same_feedback() -> None:
    record = demo_record(DEMOS[0])
    assert evaluate(facts(DEMOS[0]["problem_id"]), record) == evaluate(facts(DEMOS[0]["problem_id"]), record)


# --- one rule at a time ---------------------------------------------------------------------


def record_of(*texts: str, runs: list[RunFact] | None = None) -> Record:
    said = [Statement(s, 1000 * at, NOTE, f"e{at}") for at, s in enumerate(s for t in texts for s in sentences(t))]
    return Record(said, [CodeVersion(1, 0)], runs or [])


def run(kind: str, passed: int, total: int = 4, t_ms: int = 90_000) -> RunFact:
    return RunFact(f"{kind}-{t_ms}", t_ms, 1, kind, "pass" if passed == total else "fail", passed, total)


def judge(criterion: str, record: Record) -> Finding:
    return next(f for f in evaluate(facts("pair-sum"), record) if f.criterion_id == criterion)


def test_an_empty_session_is_not_observed() -> None:
    found = evaluate(facts("pair-sum"), Record([], [], []))
    assert len(found) == 6
    assert all((f.level, f.kind, f.evidence) == (NOT_OBSERVED, UNOBSERVED, ()) for f in found)


def test_running_the_tests_says_nothing_about_what_was_explained() -> None:
    found = levels(evaluate(facts("pair-sum"), record_of(runs=[run("run", 2, 2)])))
    assert found["testing"] == PARTLY
    assert {found[c] for c in CRITERIA if c != "testing"} == {NOT_OBSERVED}


def test_failed_tests_and_a_reason_do_not_go_together() -> None:
    assert judge("correctness", record_of(runs=[run("submit", 1)])).level == CONFLICT
    assert judge("correctness", record_of(runs=[run("submit", 3)])).level == CONFLICT
    assert judge("correctness", record_of(runs=[run("submit", 4)])).level == PARTLY
    reason = "Every earlier value is already in the map, so any valid pair is found at its later index."
    failing = judge("correctness", record_of(reason, runs=[run("submit", 1)]))
    assert (failing.level, failing.kind) == (CONFLICT, GAP)
    assert "do not agree" in failing.explanation
    passing = judge("correctness", record_of(reason, runs=[run("submit", 1), run("submit", 4, t_ms=95_000)]))
    # An earlier draft that failed is not held against the final one. The reason is this problem's
    # own (concept_data.py), and passing tests are named as something that goes with it, no more.
    assert (passing.level, passing.kind) == (FOUND, STRENGTH)
    assert "goes with it" in passing.explanation
    other = "It works because the values move closer together, so the right one is reached in the end."
    unknown = judge("correctness", record_of(other, runs=[run("submit", 4, t_ms=95_000)]))
    # Passing tests do not make a reason right.
    assert unknown.level != FOUND


def test_a_changed_plan_with_a_reason_is_not_a_contradiction() -> None:
    text = "I check every pair of values. Actually, I'll switch to a map, because checking pairs repeats work."
    finding = judge("approach", record_of(text))
    assert finding.kind == REVISION
    assert finding.level == FOUND


def test_an_unexpected_cost_is_questioned_not_called_wrong() -> None:
    finding = judge("complexity", record_of("This is exponential time."))
    assert (finding.level, finding.kind) == (CONFLICT, GAP)
    assert "may be right" in finding.explanation
    half = judge("complexity", record_of("Each value is visited once, so linear time."))
    assert half.level == PARTLY
    full = judge("complexity", record_of("Each value is visited once, so linear time and linear space."))
    assert full.level == FOUND


@pytest.mark.parametrize(
    ("cost", "said"),
    [("O(n^3)", "a cubic time"), ("O(n!)", "a factorial time"), ("O(3^n)", "an exponential time")],
)
def test_a_wrong_cost_is_not_praised(cost: str, said: str) -> None:
    text = f"The total cost is {cost} time and O(1) space because there are three nested loops."
    finding = judge("complexity", record_of(text))
    assert (finding.level, finding.kind) == (CONFLICT, GAP)
    assert said in finding.explanation


def test_a_sentence_is_never_read_as_a_point_with_another_cost() -> None:
    said = "O(n) time and O(n) space, because the map can hold every value."
    evidence = judge("approach", record_of(said)).evidence
    assert [(item.quote, item.concept) for item in evidence] == [(said, None)]


def test_a_denied_cost_is_not_praised() -> None:
    assert judge("complexity", record_of("It is not O(n) time.")).level == NOT_OBSERVED


def test_a_cost_that_cannot_be_read_is_neither_praised_nor_called_wrong() -> None:
    finding = judge("complexity", record_of("It runs in O(n / k) time, because each block is read once."))
    assert (finding.level, finding.kind) == (PARTLY, GAP)
    assert "couldn't read" in finding.explanation
    # The usual cost, next to one that cannot be read, still counts.
    both = judge("complexity", record_of("Each value is visited once, so linear time, and O(n / k) space."))
    assert both.level == FOUND


def test_questions_about_the_input_come_before_the_first_run() -> None:
    question = "Can the list contain negative numbers?"
    assert judge("assumptions", record_of(question)).level != NOT_OBSERVED
    late = Record([Statement(question, 95_000, NOTE, "e")], [], [run("run", 2, 2)])
    assert judge("assumptions", late).level == NOT_OBSERVED


@pytest.mark.parametrize(
    "question",
    ["Can the list be empty?", "Are duplicates allowed?", "Can values be negative?", "Is the list sorted?"],
)
def test_a_short_question_about_the_input_counts(question: str) -> None:
    found = judge("assumptions", record_of(question, "I keep each value in a map, because lookups are fast."))
    assert found.level != NOT_OBSERVED
    assert [e.quote for e in found.evidence] == [question]


def test_the_next_question_is_not_the_one_just_asked() -> None:
    assert "empty input" not in judge("assumptions", record_of("Can the list be empty?")).explanation
    assert "empty input" in judge("assumptions", record_of("Is the list sorted?")).explanation


@pytest.mark.parametrize("words", ["Is that okay?", "Can the banana be empty?", "The list is empty.", "Empty?"])
def test_a_short_question_about_something_else_does_not(words: str) -> None:
    assert judge("assumptions", record_of(words)).level == NOT_OBSERVED


def test_evidence_that_is_not_stored_is_dropped() -> None:
    record = record_of("I use a map, because lookups are fast.")
    real = record.quote(record.statements[0])
    for fake in (
        replace(real, quote="I use a map"),
        replace(real, source_id="another"),
        replace(real, revision=9),
        Evidence("run", 0, revision=1, run_id="none"),
        Evidence(CODE, 5, revision=1),
    ):
        assert record.holds(real) and not record.holds(fake)
        finding = Finding("approach", GAP, PARTLY, (real, fake), "text")
        assert _checked(finding, record).evidence == (real,)
        alone = _checked(replace(finding, evidence=(fake,)), record)
        assert (alone.level, alone.kind, alone.evidence) == (NOT_OBSERVED, UNOBSERVED, ())
    assert record.holds(Evidence(CODE, 0, revision=1))


# --- answers --------------------------------------------------------------------------------

QUESTION = {
    "key_points": ["a process has its own memory", "threads in one process share memory"],
    "common_mistakes": ["saying threads have separate heaps in memory", "forgetting the stack"],
}


def test_an_answer_is_compared_with_its_points() -> None:
    check = check_answer("question", QUESTION, "A process has its own memory. I forget the rest.", None)
    assert check is not None
    assert check.to_json() == {
        "points": {"key_points": [{"point": 0, "quote": "A process has its own memory."}]},
        "mistakes": [],
        "readable": True,
        "only_names": False,
    }
    (finding,) = findings(check)
    assert (finding.list_id, finding.level) == ("key_points", FOUND)


def test_an_answer_that_matches_nothing_is_not_observed() -> None:
    check = check_answer("question", QUESTION, "No idea, sorry.", None)
    assert check is not None
    (finding,) = findings(check)
    assert (finding.level, finding.kind, finding.evidence) == (NOT_OBSERVED, UNOBSERVED, [])


def test_a_possible_mistake_is_quoted() -> None:
    check = check_answer("question", QUESTION, "Threads have separate heaps in memory.", None)
    assert check is not None and [m.mistake for m in check.mistakes] == [QUESTION["common_mistakes"][0]]


@pytest.mark.parametrize(
    ("kind", "body", "answer"),
    [
        ("question", QUESTION, None),
        ("prompt", {"include": ["your own part in it"]}, "I led it."),
        ("gym_exercise", {"focus": ["structure"]}, "First, the map."),
        ("question", {}, "Something."),
        ("review", {"findings": [{"kind": "bug", "line": 1, "comment": "c"}]}, "Looks fine."),
    ],
)
def test_some_answers_are_not_checked(kind: str, body: dict[str, Any], answer: str | None) -> None:
    assert check_answer(kind, body, answer, None) is None


def test_review_findings_match_by_place_or_by_words() -> None:
    body = {
        "findings": [
            {"kind": "complexity", "line": 3, "comment": "Every pair is compared, so this is quadratic."},
            {"kind": "readability", "line": 8, "comment": "The name tmp says nothing about the value."},
        ]
    }
    given = [
        {"kind": "complexity", "line": 4, "comment": "Slow."},
        {"kind": "bug", "comment": "The name tmp says nothing."},
        {"kind": "readability", "line": 1, "comment": "Odd spacing."},
    ]
    check = check_answer("review", body, None, {"findings": given})
    assert check is not None
    assert [(m.point, m.quote) for m in check.points["findings"]] == [(0, "Slow."), (1, "The name tmp says nothing.")]


def test_the_digest_depends_on_the_input_alone() -> None:
    assert digest({"a": 1, "b": 2}) == digest({"b": 2, "a": 1}) != digest({"a": 1, "b": 3})


# --- hints and the order of work ------------------------------------------------------------

PLAN = "I'll use a hash map of earlier values, because each lookup is constant time."


def test_hints_are_mentioned_and_never_change_the_level() -> None:
    plain = record_of(PLAN)
    before = judge("approach", plain)
    one = judge("approach", replace(plain, hints=[HintFact("hint-pair-sum-1", 500)]))
    assert "You used 1 hint." in one.explanation
    many = replace(plain, hints=[HintFact(f"h{n}", n) for n in range(4)] + [HintFact(KEY_IDEA, 9)])
    all_of_them = judge("approach", many)
    assert "You used 5 hints" in all_of_them.explanation and "key idea" in all_of_them.explanation
    assert "hint" not in before.explanation
    assert before.level == one.level == all_of_them.level
    others = [f.explanation for f in evaluate(facts("pair-sum"), many) if f.criterion_id != "approach"]
    assert others and not any("hint" in text for text in others)


def test_code_before_an_approach_is_mentioned_once_it_is_true() -> None:
    silent = judge("approach", replace(record_of(), rushed_t_ms=65_000))
    assert silent.kind == UNOBSERVED
    assert "write code at 1:05, before I saw an approach" in silent.explanation
    later = replace(record_of("Can it be empty?", PLAN), rushed_t_ms=500)
    assert "before I saw an approach" in judge("approach", later).explanation
    # The plan was in the notes already, though the interviewer had not been told.
    assert "before I saw" not in judge("approach", replace(record_of(PLAN), rushed_t_ms=500)).explanation


def test_a_submit_that_ran_out_of_time_is_called_slow_not_wrong() -> None:
    slow = replace(run("submit", 9, 10), status="timeout")
    found = judge("correctness", record_of(runs=[slow]))
    assert (found.kind, found.level) == (GAP, CONFLICT)
    assert "ran out of time after 9 of 10 tests" in found.explanation
    assert "failing test" not in found.explanation
    # Nothing passed: more likely a loop that never ends.
    stuck = replace(run("submit", 0, 10), status="timeout")
    assert "failing test" in judge("correctness", record_of(runs=[stuck])).explanation


def test_a_row_of_names_is_no_answer_and_a_mistake_makes_no_point() -> None:
    body = {
        "question": "Why is a hash map lookup fast?",
        "key_points": [
            "The hash of the key gives the bucket, so no other entries are read.",
            "Many collisions make a lookup linear in the worst case.",
        ],
        "common_mistakes": ["Saying that a lookup is constant in the worst case."],
    }
    named = check_answer("question", body, "hash, bucket, key, entries, collisions, linear, worst case", None)
    assert named is not None and named.only_names and named.points == {"key_points": []}
    assert "said nothing about them yet" in findings(named)[0].explanation
    told = check_answer("question", body, "The hash of the key gives the bucket, so other entries are not read.", None)
    assert told is not None and not told.only_names and len(told.points["key_points"]) == 1
    wrong = check_answer("question", body, "A lookup is constant in the worst case.", None)
    assert wrong is not None and wrong.mistakes and wrong.points == {"key_points": []}


def test_every_problem_has_an_exercise_on_its_own_kind_of_cost() -> None:
    sets = json.loads((REPO_ROOT / "content" / "exercises" / "bank.json").read_text())["sets"].values()
    bank = [exercise for exercises in sets for exercise in exercises]
    gym = json.loads((REPO_ROOT / "content" / "gym" / "exercises.json").read_text())["exercises"]
    costs = [e for e in (*bank, *gym) if e["kind"] == "complexity"]
    own = {e["problem_id"] for e in costs if e.get("problem_id")}
    assert set(COST_EXERCISES) == {p.name for p in (REPO_ROOT / "content" / "problems").iterdir() if p.is_dir()} - own
    assert set(COST_EXERCISES.values()) <= {e["id"] for e in costs}
