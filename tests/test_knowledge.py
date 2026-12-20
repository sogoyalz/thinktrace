"""Content modules 7, 17-22, 25 and 26: structure, spoken text matching the audio scripts, and every
runnable claim actually run: Python examples, SQL examples in SQLite, and code review findings against
the problem packs' own tests."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

import pytest

from tools.audio.scripts import SYMBOL_RE, load_groups
from tools.problems import is_large, passes

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content"
ASSETS = {a.asset_id: a for g in load_groups() for a in g.assets}
KNOWLEDGE = {p.stem: json.loads(p.read_text()) for p in sorted((CONTENT / "knowledge").glob("*.json"))}
QUESTIONS = [(name, q) for name, doc in KNOWLEDGE.items() for q in doc["questions"]]
RESUME = json.loads((CONTENT / "resume" / "prompts.json").read_text())
REVIEWS = json.loads((CONTENT / "code_review" / "reviews.json").read_text())


def voiced(audio_id: str, text: str, role: str) -> None:
    assert audio_id in ASSETS, audio_id
    a = ASSETS[audio_id]
    assert a.display_text == text and a.speaker_role == role, audio_id
    assert not SYMBOL_RE.search(text), audio_id


def run(code: str) -> dict[str, Any]:
    env: dict[str, Any] = {}
    exec(compile(code, "<content>", "exec"), env)  # repository content, reviewed like code
    return env


def test_modules_present() -> None:
    assert set(KNOWLEDGE) == {"os", "concurrency", "databases", "networking", "oop", "testing"}
    for doc in KNOWLEDGE.values():
        assert len(doc["questions"]) >= 8 and "needs owner review" in doc["source"]
    ids = [q["id"] for _, q in QUESTIONS]
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize(("module", "q"), QUESTIONS, ids=[q["id"] for _, q in QUESTIONS])
def test_question(module: str, q: dict[str, Any]) -> None:
    assert q["level"] in {"intro", "core", "deeper"}
    assert len(q["key_points"]) >= 3 and q["follow_ups"] and q["common_mistakes"]
    voiced(q["audio"], q["question"], "interviewer")
    if "example_code" in q:
        env = run(q["example_code"])
        exec(q["example_check"], env)  # the stated result is what the code really does
    if "example_sql" in q:
        db = sqlite3.connect(":memory:")
        db.executescript(q["example_sql"])
        if "example_transaction" in q:
            try:
                db.execute("BEGIN")
                for stmt in q["example_transaction"]:
                    db.execute(stmt)
                db.execute("COMMIT")
                raise AssertionError("the example transaction was expected to fail")
            except sqlite3.IntegrityError:
                db.execute("ROLLBACK")
        rows = [list(r) for r in db.execute(q["example_query"], q.get("example_params", []))]
        if "example_expect_rows" in q:
            assert rows == q["example_expect_rows"], q["id"]
        if "example_expect_contains" in q:
            assert any(q["example_expect_contains"] in str(r) for r in rows), rows


def test_resume_has_no_invented_answers() -> None:
    ps = RESUME["prompts"]
    assert len(ps) >= 8
    for p in ps:
        assert not {"model_answer", "example_answer", "sample_answer"} & set(p), "no invented stories"
        assert p["include"] and p["avoid"]
        voiced(p["audio"], p["prompt"], "interviewer")


def cases(pid: str) -> tuple[list[dict[str, Any]], str]:
    t = json.loads((CONTENT / "problems" / pid / "tests.json").read_text())
    return t["cases"], t["check"]


@pytest.mark.parametrize("r", REVIEWS["reviews"], ids=[r["id"] for r in REVIEWS["reviews"]])
def test_review(r: dict[str, Any]) -> None:
    voiced(r["audio"], r["intro"], "instructor")
    sub = run(r["submission"])[r["function"]]
    imp = run(r["improved"])[r["function"]]
    authored, check = cases(r["problem_id"])
    assert all(passes(r["problem_id"], imp, c, check) for c in authored), "improved must pass every test"
    lines = r["submission"].count("\n")
    kinds = set()
    for f in r["findings"]:
        kinds.add(f["kind"])
        assert f["kind"] in REVIEWS["finding_kinds"] and 1 <= f["line"] <= lines and f["comment"]
        if f["kind"] == "correctness":
            ce = {"input": f["counterexample"]["input"], "expected": f["counterexample"]["expected"]}
            assert not passes(r["problem_id"], sub, ce, check), "the counterexample must break the submission"
            assert passes(r["problem_id"], imp, ce, check)
        if f["kind"] == "side-effect":
            for fn, should_change in ((sub, True), (imp, False)):
                arg = json.loads(json.dumps(f["demo_input"]))
                before = json.loads(json.dumps(arg))
                fn(**arg)
                assert (arg != before) == should_change, f["comment"]
        if f["kind"] == "requirement":
            assert f["check"]["must_not_contain"] in r["submission"]
            assert f["check"]["must_not_contain"] not in r["improved"]
            assert f["check"]["improved_must_contain"] in r["improved"]
    if "correctness" not in kinds:  # a review about cost or style: correct, though it may be slow
        assert all(passes(r["problem_id"], sub, c, check) for c in authored if not is_large(c))
