"""The browser runner's judge (apps/web/src/lib/runner/harness.py), run under ordinary Python.

Its checks are a port of tools/problems.py, so these tests compare the two on every problem's
cases, with the right answers and many wrong ones. The browser test (apps/web/e2e/runner.spec.ts)
runs the same file in Pyodide.
"""

from __future__ import annotations

import copy
import importlib.util
import itertools
import json
import sys
from collections.abc import Callable, Iterator
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from tools.problems import PROBLEMS, Node, build, cases_for, is_large, load_ref, passes

HARNESS_FILE = Path(__file__).resolve().parents[1] / "apps" / "web" / "src" / "lib" / "runner" / "harness.py"
PIDS = sorted(p.name for p in PROBLEMS.iterdir() if (p / "tests.json").is_file())


def _load_harness() -> ModuleType:
    spec = importlib.util.spec_from_file_location("runner_harness", HARNESS_FILE)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


harness = _load_harness()


def _pack(pid: str) -> tuple[dict[str, Any], dict[str, Any]]:
    problem = json.loads((PROBLEMS / pid / "problem.json").read_text())
    tests = json.loads((PROBLEMS / pid / "tests.json").read_text())
    return problem, tests


def _cases(tests: dict[str, Any]) -> list[dict[str, Any]]:
    return [{"case_id": c["id"], "input": c["input"], "expected": c["expected"]} for c in tests["cases"]]


def _run(
    code: str, function_name: str = "solve", check: str = "exact", cases: list[dict[str, Any]] | None = None, **limits: int
) -> dict[str, Any]:
    request = {
        "code": code,
        "function_name": function_name,
        "check_mode": check,
        "cases": cases if cases is not None else [{"case_id": "one", "input": {"x": 1}, "expected": 2}],
        "limits": limits,
    }
    result: dict[str, Any] = json.loads(harness.run(json.dumps(request)))
    return result


# --- The checks agree with tools/problems.py ---------------------------------------------------


def _variants(value: Any) -> Iterator[Any]:
    """Wrong (and some right) answers made from an expected answer."""
    yield copy.deepcopy(value)
    yield None
    yield 0
    yield True
    yield "x"
    yield []
    yield [[]]
    if isinstance(value, bool):
        yield not value
    elif isinstance(value, int):
        yield value + 1
        yield value - 1
        yield -value
    if isinstance(value, list):
        yield list(reversed(value))
        yield value[:-1]
        yield value[1:]
        if value:
            yield value + [value[0]]
            yield [value[0]] * len(value)
        yield tuple(value)
        if value and all(isinstance(item, list) for item in value):
            yield [list(reversed(item)) for item in value]
            yield [item[:-1] for item in value]
            yield [tuple(item) for item in value]
            yield [sorted(item) for item in reversed(value)]
            yield [x for item in value for x in item]


def _check_variants(pid: str, case: dict[str, Any], check: str) -> Iterator[Any]:
    yield from _variants(case["expected"])
    if check == "valid-pair":
        n = len(case["input"]["nums"])
        yield from ([i, j] for i in range(n) for j in range(n))
    if check == "valid-topo" and case["input"]["n"] <= 6:
        yield from (list(order) for order in itertools.permutations(range(case["input"]["n"])))
    ref = load_ref(pid)
    problem, _ = _pack(pid)
    for approach in problem.get("approaches", []):
        fn = getattr(ref, approach["function"], None)
        if callable(fn):
            yield fn(**copy.deepcopy(case["input"]))


def _outcome(check: Callable[[], bool]) -> bool | str:
    try:
        return check()
    except Exception as error:  # both judges must fail the same answers in the same way
        return f"raises {type(error).__name__}"


NODE_PIDS = [pid for pid in PIDS if _pack(pid)[1]["check"] in harness.NODE_MODES]


@pytest.mark.parametrize("pid", [pid for pid in PIDS if pid not in NODE_PIDS])
def test_the_checks_agree_with_the_problem_tools(pid: str) -> None:
    _, tests = _pack(pid)
    check = tests["check"]
    compared = 0
    for case in tests["cases"]:
        if is_large(case):
            continue  # test_large_cases_agree_with_the_problem_tools
        for got in _check_variants(pid, case, check):
            expected = _outcome(lambda got=got, case=case: passes(pid, lambda **_: copy.deepcopy(got), case, check))
            actual = _outcome(lambda got=got, case=case: harness.passes(copy.deepcopy(case["input"]), case["expected"], got, check))
            # tools/problems.py turns the answer into a bool; the harness does the same.
            assert (actual is True) == (expected is True), (case["id"], got, expected, actual)
            compared += 1
    assert compared > len(tests["cases"]) * 5


# Ways to answer Reverse a Linked List, and the note each wrong one gets.
REVERSALS: dict[str, tuple[str, str | None]] = {
    "relinks": (
        "def reverse_list(head):\n    prev = None\n    while head:\n"
        "        head.next, prev, head = prev, head, head.next\n    return prev\n",
        None,
    ),
    "returns values": (
        "def reverse_list(head):\n    out = []\n    while head:\n        out.insert(0, head.value)\n"
        "        head = head.next\n    return out\n",
        "Return the first node of the list, or None when it is empty.",
    ),
    "makes new nodes": (
        "def reverse_list(head):\n    new = None\n    while head:\n        new = Node(head.value, new)\n"
        "        head = head.next\n    return new\n",
        "The list has a node that was not in the input. Relink the nodes you were given.",
    ),
    "own node class": (
        "class Node:\n    def __init__(self, value, next):\n        self.value, self.next = value, next\n\n"
        "def reverse_list(head):\n    new = None\n    while head:\n        new = Node(head.value, new)\n"
        "        head = head.next\n    return new\n",
        "The list has a node that was not in the input. Relink the nodes you were given.",
    ),
    "moves the values": (
        "def reverse_list(head):\n    values, node = [], head\n    while node:\n        values.append(node.value)\n"
        "        node = node.next\n    node = head\n    while node:\n        node.value = values.pop()\n"
        "        node = node.next\n    return head\n",
        "A node's value was changed. Change the next pointers and leave the values alone.",
    ),
    "leaves a circle": (
        "def reverse_list(head):\n    if head is None or head.next is None:\n        return head\n"
        "    new = reverse_list(head.next)\n    head.next.next = head\n    return new\n",
        "The next pointers go round in a circle, so the list never ends.",
    ),
    "points at a number": (
        "def reverse_list(head):\n    if head:\n        head.next = 7\n    return head\n",
        "A next pointer must lead to a node or to None.",
    ),
    "returns the old head": (
        "def reverse_list(head):\n    prev, node = None, head\n    while node:\n"
        "        node.next, prev, node = prev, node, node.next\n    return head\n",
        "",
    ),
    "returns nothing": ("def reverse_list(head):\n    pass\n", harness.NO_RETURN_NOTE),
}


@pytest.mark.parametrize("name", REVERSALS)
def test_a_linked_list_is_judged_by_its_nodes(name: str) -> None:
    code, note = REVERSALS[name]
    _, tests = _pack("reverse-list")
    result = _run(code, "reverse_list", tests["check"], _cases(tests))
    assert result["error"] is None
    assert (result["status"] == "pass") is (note is None), result["cases"]
    example = result["cases"][0]
    assert example["note"] == (note or None)
    namespace: dict[str, Any] = {"Node": Node}
    exec(code, namespace)  # tools/problems.py must come to the same answer on every case
    agreed = [passes("reverse-list", namespace["reverse_list"], case, tests["check"]) for case in tests["cases"]]
    assert agreed == [case["status"] == "pass" for case in result["cases"]]


def test_a_linked_list_is_shown_as_its_values() -> None:
    cases = [{"case_id": "one", "input": {"head": [1, 2]}, "expected": [2, 1]}]
    same = _run("def solve(head):\n    print(head)\n    return head\n", check="linked-list", cases=cases)["cases"][0]
    assert (same["status"], same["got"], same["expected"], same["stdout"]) == ("fail", "[1, 2]", "[2, 1]", "Node(1)\n")
    none = _run("def solve(head):\n    return None\n", check="linked-list", cases=cases)["cases"][0]
    assert none["got"] == "None"


def test_a_cycle_is_built_at_the_given_place() -> None:
    code = "def solve(head):\n    return head.next.next.next is head.next\n"
    cases = [{"case_id": "c", "input": {"values": [1, 2, 3], "pos": 1}, "expected": True}]
    assert _run(code, check="linked-cycle", cases=cases)["status"] == "pass"
    open_end = [{"case_id": "c", "input": {"values": [1, 2, 3], "pos": -1}, "expected": False}]
    assert _run(code, check="linked-cycle", cases=open_end)["status"] == "pass"


def test_node_is_only_there_for_linked_list_problems() -> None:
    result = _run("def solve(x):\n    return Node(x).value + 1\n")
    assert result["cases"][0]["error"]["type"] == "NameError"


@pytest.mark.parametrize("pid", NODE_PIDS)
def test_the_starter_code_of_a_linked_list_problem_loads(pid: str) -> None:
    problem, tests = _pack(pid)
    result = _run(problem["starter_code"], problem["function"], tests["check"], _cases(tests))
    assert result["error"] is None
    assert result["status"] == "fail"


LARGE = [(pid, c) for pid in PIDS for c in _pack(pid)[1]["cases"] if is_large(c)]


@pytest.mark.parametrize(("pid", "case"), LARGE, ids=[f"{pid}-{c['id']}" for pid, c in LARGE])
def test_large_cases_agree_with_the_problem_tools(pid: str, case: dict[str, Any]) -> None:
    """Both judges make the same values from a recipe."""
    for part in (case["input"], case["expected"]):
        ours, theirs = build(part), harness.build(part)
        while isinstance(ours, dict) and "left" in ours:  # too deep to compare in one go
            assert ours["value"] == theirs["value"]
            ours, theirs = ours["left"] or ours["right"], theirs["left"] or theirs["right"]
        if isinstance(ours, dict) and "root" in ours:
            ours, theirs = ours["root"], theirs["root"]
            while ours is not None:
                assert (ours["value"], ours["left"] is None) == (theirs["value"], theirs["left"] is None)
                ours, theirs = ours["left"] or ours["right"], theirs["left"] or theirs["right"]
        assert ours == theirs


@pytest.mark.parametrize("pid", ["sorted-search", "rotated-search"])
def test_a_search_that_reads_the_whole_list_fails(pid: str) -> None:
    problem, tests = _pack(pid)
    loops = {
        "for loop": "for i, x in enumerate(nums):\n        if x == target:\n            return i\n    return -1",
        "index": "return nums.index(target) if target in nums else -1",
        "copy": "nums = nums[:]\n    return nums.index(target) if target in nums else -1",
    }
    for name, body in loops.items():
        result = _run(f"{problem['signature']}\n    {body}\n", problem["function"], tests["check"], _cases(tests))
        failed = {c["case_id"]: c["note"] for c in result["cases"] if c["status"] != "pass"}
        assert failed == dict.fromkeys(["large-found", "large-missing"], harness.READ_TOO_MUCH_NOTE), name
    ref = load_ref(pid)
    slow = next(a for a in problem["approaches"] if a.get("too_slow"))
    assert not any(passes(pid, getattr(ref, slow["function"]), c, tests["check"]) for c in tests["cases"] if is_large(c))
    assert len(cases_for(slow, tests)) == len(tests["cases"]) - 2


def test_every_check_mode_is_covered_by_a_problem() -> None:
    modes = {_pack(pid)[1]["check"] for pid in PIDS}
    assert modes == set(harness.CHECK_MODES)


@pytest.mark.parametrize("pid", PIDS)
def test_every_reference_solution_passes_in_the_harness(pid: str) -> None:
    problem, tests = _pack(pid)
    result = _run((PROBLEMS / pid / "reference.py").read_text(), problem["function"], tests["check"], _cases(tests))
    assert result["error"] is None
    assert result["status"] == "pass", [c for c in result["cases"] if c["status"] != "pass"]
    assert result["passed"] == result["total"] == len(tests["cases"])


# --- Running a solution --------------------------------------------------------------------------


def test_a_passing_and_a_failing_case() -> None:
    cases = [
        {"case_id": "right", "input": {"x": 1}, "expected": 2},
        {"case_id": "wrong", "input": {"x": 2}, "expected": 5},
    ]
    result = _run("def solve(x):\n    return x + 1\n", cases=cases)
    assert result["status"] == "fail"
    assert (result["passed"], result["total"]) == (1, 2)
    right, wrong = result["cases"]
    assert (right["status"], right["got"], right["expected"]) == ("pass", "2", "2")
    assert (wrong["status"], wrong["got"], wrong["expected"]) == ("fail", "3", "5")
    assert result["harness_version"] == harness.VERSION


def test_values_are_shown_as_python_writes_them() -> None:
    result = _run(
        "def solve(x):\n    return [None, True, 'a']\n", cases=[{"case_id": "c", "input": {"x": 1}, "expected": [None, False, "a"]}]
    )
    case = result["cases"][0]
    assert (case["got"], case["expected"]) == ("[None, True, 'a']", "[None, False, 'a']")


def test_an_exception_gives_its_line_and_a_traceback_of_the_solution_only() -> None:
    code = "def helper(x):\n    return 10 // x\n\ndef solve(x):\n    return helper(x - 1)\n"
    result = _run(code)
    assert result["status"] == "error"
    error = result["cases"][0]["error"]
    assert (error["type"], error["message"], error["line"]) == ("ZeroDivisionError", "integer division or modulo by zero", 2)
    assert 'File "solution.py", line 5, in solve' in error["traceback"]
    assert "return 10 // x" in error["traceback"]
    assert "harness" not in error["traceback"]


def test_a_syntax_error_stops_the_run_before_any_case() -> None:
    result = _run("def solve(x):\n    return (x +\n")
    assert result["status"] == "error"
    assert result["cases"] == []
    assert result["error"]["type"] == "SyntaxError"
    assert result["error"]["line"] == 2


def test_an_error_while_loading_is_reported() -> None:
    result = _run("x = [][0]\n\ndef solve(x):\n    return x\n")
    assert (result["status"], result["error"]["type"], result["error"]["line"]) == ("error", "IndexError", 1)


def test_a_missing_function_is_named() -> None:
    result = _run("def solv(x):\n    return x\n")
    assert result["status"] == "error"
    assert result["error"]["message"] == "Define a function named solve."


def test_a_wrong_shaped_answer_fails_with_a_note() -> None:
    result = _run(
        "def solve(nums, target):\n    return 5\n",
        check="valid-pair",
        cases=[{"case_id": "c", "input": {"nums": [1, 2], "target": 3}, "expected": [0, 1]}],
    )
    case = result["cases"][0]
    assert (result["status"], case["status"]) == ("fail", "fail")
    assert case["note"].startswith("The answer could not be checked (TypeError")


@pytest.mark.parametrize("check", ["exact", "valid-pair", "valid-topo"])
def test_returning_none_says_so(check: str) -> None:
    result = _run(
        "def solve(**kwargs):\n    pass\n",
        check=check,
        cases=[{"case_id": "c", "input": {"nums": [1, 2], "target": 3, "n": 2, "prereqs": []}, "expected": [0, 1]}],
    )
    case = result["cases"][0]
    assert (case["status"], case["got"]) == ("fail", "None")
    assert case["note"] == harness.NO_RETURN_NOTE


def test_an_expected_none_is_not_a_missing_return() -> None:
    result = _run(
        "def solve(x):\n    return None if x else 1\n",
        cases=[
            {"case_id": "none", "input": {"x": 1}, "expected": None},
            {"case_id": "wrong", "input": {"x": 0}, "expected": None},
        ],
    )
    assert [(c["status"], c["note"]) for c in result["cases"]] == [("pass", None), ("fail", None)]


def test_changing_the_input_does_not_change_the_check() -> None:
    code = "def solve(nums, target):\n    nums.clear()\n    return [0, 1]\n"
    result = _run(code, check="valid-pair", cases=[{"case_id": "c", "input": {"nums": [1, 2], "target": 3}, "expected": [0, 1]}])
    assert result["status"] == "pass"


def test_printed_output_is_kept_per_case_and_capped_for_the_run() -> None:
    code = "print('loading')\n\ndef solve(x):\n    print('case', x)\n    return x + 1\n"
    cases = [{"case_id": "a", "input": {"x": 1}, "expected": 2}, {"case_id": "b", "input": {"x": 2}, "expected": 3}]
    result = _run(code, cases=cases)
    assert result["stdout"] == "loading\n"
    assert [c["stdout"] for c in result["cases"]] == ["case 1\n", "case 2\n"]
    assert result["output_truncated"] is False

    flood = _run("def solve(x):\n    for _ in range(10_000):\n        print('x' * 100)\n    return x + 1\n", output_chars=500)
    assert flood["status"] == "pass"
    assert len(flood["cases"][0]["stdout"]) == 500
    assert flood["output_truncated"] is True


def test_the_default_output_cap_is_ten_kilobytes() -> None:
    result = _run("def solve(x):\n    print('y' * 50_000, end='')\n    return x + 1\n")
    assert len(result["cases"][0]["stdout"]) == harness.DEFAULT_OUTPUT_CHARS == 10_240
    assert result["output_truncated"] is True


def test_errors_printed_to_stderr_are_captured_too() -> None:
    result = _run("import sys\n\ndef solve(x):\n    print('oops', file=sys.stderr)\n    return x + 1\n")
    assert result["cases"][0]["stdout"] == "oops\n"


@pytest.mark.parametrize(
    ("code", "module"),
    [
        ("import js\n", "js"),
        ("from pyodide.http import pyfetch\n", "pyodide"),
        ("import pyodide.code\n", "pyodide"),
        ("import micropip\n", "micropip"),
        ("x = __import__('js')\n", "js"),
    ],
)
def test_modules_that_reach_the_network_are_refused(code: str, module: str) -> None:
    result = _run(code + "\ndef solve(x):\n    return x + 1\n")
    assert result["status"] == "error"
    assert result["error"]["type"] == "ImportError"
    assert result["error"]["message"] == f"The {module} module is not available: your code runs without access to the network or the page."
    assert result["error"]["line"] == 1


def test_imports_inside_the_function_are_guarded_too() -> None:
    result = _run("def solve(x):\n    import js\n    return x\n")
    assert result["cases"][0]["error"]["type"] == "ImportError"


def test_ordinary_imports_still_work() -> None:
    code = (
        "import collections, heapq, itertools, math\nfrom functools import lru_cache\n\ndef solve(x):\n    return math.isqrt(x * 4) + 0\n"
    )
    assert _run(code)["status"] == "pass"


def test_input_is_turned_off() -> None:
    result = _run("def solve(x):\n    return int(input()) + 1\n")
    error = result["cases"][0]["error"]
    assert (error["type"], error["line"]) == ("EOFError", 2)
    assert "the tests call your function" in error["message"]


def test_a_solution_that_runs_out_of_memory_is_told_what_to_look_for() -> None:
    error = _run("def solve(x):\n    raise MemoryError\n")["cases"][0]["error"]
    assert error["type"] == "MemoryError"
    assert "keeps growing" in error["message"]
    assert _run("def solve(x):\n    raise MemoryError('mine')\n")["cases"][0]["error"]["message"] == "mine"


def test_exit_is_an_error_not_the_end_of_the_judge() -> None:
    result = _run("def solve(x):\n    exit()\n")
    assert result["cases"][0]["error"]["type"] == "SystemExit"
    assert result["cases"][0]["error"]["message"] == "Your code called exit()."


@pytest.mark.parametrize(
    ("raises", "name"),
    [
        ("raise KeyboardInterrupt", "KeyboardInterrupt"),
        ("raise GeneratorExit", "GeneratorExit"),
        ("raise type('Stop', (BaseException,), {})('enough')", "Stop"),
    ],
)
def test_an_unusual_exception_is_shown_by_its_own_name(raises: str, name: str) -> None:
    in_a_case = _run(f"def solve(x):\n    {raises}\n")
    assert (in_a_case["status"], in_a_case["cases"][0]["error"]["type"]) == ("error", name)
    assert in_a_case["cases"][0]["error"]["line"] == 2
    while_loading = _run(f"{raises}\ndef solve(x):\n    return x\n")
    assert (while_loading["status"], while_loading["error"]["type"]) == ("error", name)


def test_deep_recursion_stops_at_the_limit_with_a_short_traceback() -> None:
    result = _run("def solve(x):\n    return solve(x)\n", recursion_limit=200)
    error = result["cases"][0]["error"]
    assert (error["type"], error["line"]) == ("RecursionError", 2)
    assert "Previous line repeated" in error["traceback"]
    assert len(error["traceback"]) < 1000


def test_recursion_within_the_limit_works() -> None:
    code = "def solve(x):\n    return 0 if x == 0 else 1 + solve(x - 1)\n"
    assert _run(code, cases=[{"case_id": "deep", "input": {"x": 800}, "expected": 800}])["status"] == "pass"


def test_the_main_block_does_not_run() -> None:
    code = "def solve(x):\n    return x + 1\n\nif __name__ == '__main__':\n    print(solve(int(input())))\n"
    result = _run(code)
    assert (result["status"], result["stdout"]) == ("pass", "")


def test_events_are_reported_as_they_happen() -> None:
    events: list[dict[str, Any]] = []
    request = {
        "code": "print('hi')\ndef solve(x):\n    return x + 1\n",
        "function_name": "solve",
        "check_mode": "exact",
        "cases": [{"case_id": "a", "input": {"x": 1}, "expected": 2}, {"case_id": "b", "input": {"x": 1}, "expected": 3}],
    }
    harness.run(json.dumps(request), lambda text: events.append(json.loads(text)))
    assert [e["event"] for e in events] == ["loaded", "case", "case"]
    assert events[0]["stdout"] == "hi\n"
    assert [e["case"]["status"] for e in events[1:]] == ["pass", "fail"]


def test_no_events_after_a_load_error() -> None:
    events: list[str] = []
    request = {"code": "def solve(:\n", "function_name": "solve", "check_mode": "exact", "cases": []}
    harness.run(json.dumps(request), events.append)
    assert events == []


def test_the_judge_restores_the_interpreter_afterwards() -> None:
    before = (sys.stdout, sys.stderr, sys.getrecursionlimit())
    _run("import sys\n\ndef solve(x):\n    print(x)\n    return x + 1\n", recursion_limit=300)
    assert (sys.stdout, sys.stderr, sys.getrecursionlimit()) == before


def test_each_run_starts_with_fresh_names() -> None:
    _run("counter = 41\n\ndef solve(x):\n    return x + 1\n")
    result = _run("def solve(x):\n    return counter + 1\n")
    assert result["cases"][0]["error"]["type"] == "NameError"


def test_an_unknown_check_mode_is_a_bug_in_the_caller() -> None:
    with pytest.raises(ValueError, match="unknown check mode"):
        _run("def solve(x):\n    return x\n", check="close-enough")


def test_code_can_use_dataclasses_and_leaves_no_module_behind() -> None:
    code = (
        "from __future__ import annotations\n"
        "from dataclasses import dataclass, replace\n\n"
        "@dataclass(frozen=True)\nclass Step:\n    size: int\n\n"
        "def solve(x):\n    return replace(Step(x), size=x + 1).size\n"
    )
    before = sys.modules.get("solution")
    assert _run(code)["status"] == "pass"
    assert sys.modules.get("solution") is before


def test_names_from_one_solution_do_not_reach_the_next() -> None:
    _run("secret = 1\n\ndef solve(x):\n    return x + 1\n")
    result = _run("def solve(x):\n    return secret + 1\n")
    assert result["cases"][0]["error"]["type"] == "NameError"


def test_renamed_parameters_are_explained() -> None:
    case = _run("def solve(y):\n    return y + 1\n")["cases"][0]
    assert (case["status"], case["error"]["type"]) == ("error", "TypeError")
    assert "parameter names: x." in case["note"]
    # A TypeError of the solution's own is not about its parameters.
    own = _run("def solve(x):\n    return x + 'a'\n")["cases"][0]
    assert (own["error"]["type"], own["note"]) == ("TypeError", None)


TWO = [{"case_id": "a", "input": {"x": 1}, "expected": 2}, {"case_id": "b", "input": {"x": 2}, "expected": 3}]


@pytest.mark.parametrize(
    ("text", "shown"),
    [("return None", "E"), ("return 1 / 0", "E"), ("raise SystemExit", "E"), ("return 'my words'", "my words")],
)
def test_an_exception_that_cannot_be_put_into_words_stops_only_its_case(text: str, shown: str) -> None:
    """A learner's own exception may have a __str__ that forgets to return, or fails itself."""
    code = (
        f"class E(Exception):\n    def __str__(self):\n        {text}\n\n"
        "def solve(x):\n    if x == 1:\n        raise E()\n    return x + 1\n"
    )
    result = _run(code, cases=TWO)
    assert [case["status"] for case in result["cases"]] == ["error", "pass"]
    error = result["cases"][0]["error"]
    assert (error["type"], error["line"]) == ("E", 7)
    assert shown in error["traceback"] and (error["message"] == shown or "no message" in error["message"])


@pytest.mark.parametrize("method", ["__eq__(self, other)", "__repr__(self)"])
def test_a_value_that_stops_the_program_when_looked_at_fails_only_its_case(method: str) -> None:
    code = f"class V:\n    def {method}:\n        raise SystemExit\n\ndef solve(x):\n    return V() if x == 1 else x + 1\n"
    result = _run(code, cases=TWO)
    assert [case["status"] for case in result["cases"]] == ["fail", "pass"]
