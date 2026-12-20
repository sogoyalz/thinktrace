"""Debugging challenges: the fixed code passes every case, the buggy code fails its reveal case
and passes at least one other, and the metadata matches the files and the problem bank."""

from __future__ import annotations

import copy
import inspect
import json
import re
import signal
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest

from tools.problems import Node, answer, passes

ROOT = Path(__file__).resolve().parent.parent
DEBUG_DIR = ROOT / "content" / "debugging"
DOC = json.loads((DEBUG_DIR / "challenges.json").read_text(encoding="utf-8"))
CHALLENGES: list[dict[str, Any]] = DOC["challenges"]
IDS = [c["id"] for c in CHALLENGES]
BY_ID = {c["id"]: c for c in CHALLENGES}
TIME_LIMIT_S = 2.0


class TimeLimit(Exception):
    pass


@contextmanager
def time_limit(seconds: float) -> Iterator[None]:
    """A buggy loop that never ends counts as a failure instead of hanging the suite."""
    def raise_timeout(signum: int, frame: Any) -> None:
        raise TimeLimit()
    previous = signal.signal(signal.SIGALRM, raise_timeout)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def to_tree(v: Any) -> dict[str, Any] | None:
    if v is None:
        return None
    val, left, right = v
    return {"value": val, "left": to_tree(left), "right": to_tree(right)}


def load(cid: str, which: str, func: str) -> Any:
    ns: dict[str, Any] = {"__name__": f"dbg_{cid}_{which}", "Node": Node}
    path = DEBUG_DIR / cid / f"{which}.py"
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), ns)
    return ns[func]


def call(fn: Any, c: dict[str, Any], case: dict[str, Any]) -> Any:
    args = copy.deepcopy(case["args"])
    if c["input_format"] == "tree":
        args[0] = to_tree(args[0])
    if c["input_format"] == "linked-cycle":
        return answer(fn, {"values": args[0], "pos": args[1]}, "linked-cycle")
    if c["input_format"] == "linked-list":
        names = inspect.signature(fn).parameters
        return answer(fn, dict(zip(names, args, strict=True)), "linked-list")
    return fn(*args)


def run_case(fn: Any, c: dict[str, Any], case: dict[str, Any]) -> bool:
    try:
        with time_limit(TIME_LIMIT_S):
            got = call(fn, c, case)
    except Exception:  # noqa: BLE001 - a crash or a timeout is a failed case
        return False
    # JSON has no tuples: compare in JSON form.
    return bool(json.loads(json.dumps(got)) == case["expected"])


def test_inventory_shape() -> None:
    assert len(CHALLENGES) == 30
    assert len(set(IDS)) == 30
    sets: dict[str, int] = {}
    for c in CHALLENGES:
        sets[c["set"]] = sets.get(c["set"], 0) + 1
    assert sets == {"dbg-1": 10, "dbg-2": 10, "dbg-3": 10}
    on_disk = {p.name for p in DEBUG_DIR.iterdir() if p.is_dir()}
    assert on_disk == set(IDS)


@pytest.mark.parametrize("cid", IDS)
def test_metadata(cid: str) -> None:
    c = next(x for x in CHALLENGES if x["id"] == cid)
    assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", cid)
    assert c["input_format"] in {"plain", "tree", "linked-list", "linked-cycle"}
    assert len(c["cases"]) >= 2
    assert 0 <= c["reveal_case"] < len(c["cases"])
    for key in ("title", "bug_kind", "question", "hint", "explanation"):
        assert c[key].strip(), key
    if c["problem_id"] is not None:
        assert (ROOT / "content" / "problems" / c["problem_id"] / "problem.json").is_file()
    for which in ("buggy", "fixed"):
        src = (DEBUG_DIR / cid / f"{which}.py").read_text(encoding="utf-8")
        assert re.search(rf"^def {c['function']}\(", src, re.M), f"{which}.py defines {c['function']}"
    assert (DEBUG_DIR / cid / "buggy.py").read_text() != (DEBUG_DIR / cid / "fixed.py").read_text()


@pytest.mark.parametrize("cid", IDS)
def test_fixed_passes_every_case(cid: str) -> None:
    c = next(x for x in CHALLENGES if x["id"] == cid)
    fn = load(cid, "fixed", c["function"])
    failed = [i for i, case in enumerate(c["cases"]) if not run_case(fn, c, case)]
    assert failed == []


@pytest.mark.parametrize("cid", IDS)
def test_buggy_fails_reveal_and_passes_another(cid: str) -> None:
    c = next(x for x in CHALLENGES if x["id"] == cid)
    fn = load(cid, "buggy", c["function"])
    results = [run_case(fn, c, case) for case in c["cases"]]
    assert results[c["reveal_case"]] is False, "the reveal case must expose the bug"
    assert any(ok for i, ok in enumerate(results) if i != c["reveal_case"]), "the bug must not break every case"


@pytest.mark.parametrize("set_id", ["dbg-1", "dbg-2", "dbg-3"])
def test_scripts_speak_the_challenge_text(set_id: str) -> None:
    script = json.loads((ROOT / "content" / "audio" / "scripts" / f"{set_id}.json").read_text(encoding="utf-8"))
    items = [c for c in CHALLENGES if c["set"] == set_id]
    expected = []
    for i, c in enumerate(items, 1):
        for part in ("question", "hint", "explanation"):
            expected.append((f"{set_id}-{i:02d}-{part}", c[part], c["id"]))
    got = [(t["id"], t["text"], t["note"].split(":")[0]) for t in script["turns"]]
    assert got == expected
    assert script["category"] == "debugging"


RUBRIC = json.loads((DEBUG_DIR / "rubric.json").read_text(encoding="utf-8"))


def test_rubric_shape() -> None:
    assert RUBRIC["id"] == "debugging-v1"
    ids = [c["id"] for c in RUBRIC["criteria"]]
    assert ids == ["reproduce", "trace", "locate", "root-cause", "fix", "verify"]
    for crit in RUBRIC["criteria"]:
        assert all(crit[level].strip() for level in RUBRIC["levels"])
    assert {"accent", "speaking speed", "thoughtful pauses"} <= set(RUBRIC["never"])


@pytest.mark.parametrize("cid", IDS)
def test_contract_fields(cid: str) -> None:
    """Root cause, fix, failing test and the recorded wrong output all match the code."""
    c = BY_ID[cid]
    assert c["rubric"] == RUBRIC["id"]
    assert c["root_cause"].strip() and c["fix"].strip() and c["root_cause"] != c["fix"]
    case = c["cases"][c["reveal_case"]]
    assert c["expected_behaviour"] == case["expected"]
    assert c["failing_test"].startswith(f"assert {c['function']}(")
    assert c["failing_test"].endswith(f"== {json.dumps(case['expected'])}")
    fn = load(cid, "buggy", c["function"])
    actual = c["actual_behaviour"]
    if actual["kind"] == "returns":
        with time_limit(TIME_LIMIT_S):
            got = json.loads(json.dumps(call(fn, c, case)))
        assert got == actual["value"] != case["expected"]
    elif actual["kind"] == "raises":
        with pytest.raises(Exception) as err, time_limit(TIME_LIMIT_S):  # noqa: PT011 - the recorded type is checked below
            call(fn, c, case)
        assert type(err.value).__name__ == actual["detail"]
    else:
        assert actual["kind"] == "timeout"


@pytest.mark.parametrize("cid", [c["id"] for c in CHALLENGES if c["problem_id"] is not None])
def test_challenges_fit_their_problem(cid: str) -> None:
    """The practice room's debug mode starts with the buggy code and runs the problem's tests."""
    c = BY_ID[cid]
    folder = ROOT / "content" / "problems" / c["problem_id"]
    problem = json.loads((folder / "problem.json").read_text())
    tests = json.loads((folder / "tests.json").read_text())
    assert c["function"] == problem["function"]
    linked = {"linked-list", "linked-cycle"}
    assert {c["input_format"], tests["check"]} & linked in (set(), {c["input_format"]})
    passed = {which: [debug_mode_passes(c, which, case, tests["check"]) for case in tests["cases"]]
              for which in ("buggy", "fixed")}
    assert all(passed["fixed"]), "the fix must pass every test of the problem"
    assert not all(passed["buggy"]), "the bug must fail at least one test of the problem"
    assert any(passed["buggy"]), "the bug must not break every test"


def debug_mode_passes(c: dict[str, Any], which: str, case: dict[str, Any], check: str) -> bool:
    try:
        with time_limit(TIME_LIMIT_S):
            return passes(c["problem_id"], load(c["id"], which, c["function"]), case, check)
    except Exception:  # noqa: BLE001 - a crash or a timeout is a failed test
        return False
