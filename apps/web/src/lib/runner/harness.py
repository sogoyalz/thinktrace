"""The judge that runs inside the browser's Python worker (Pyodide).

The worker (worker.ts) calls `run(request_json, report)`. It runs a learner's solution against
test cases and checks each answer exactly as tools/problems.py does;
tests/test_runner_harness.py checks that the two agree on every problem. JSON goes in and out,
so the same file also runs under ordinary Python in those tests.

This file adds three limits: a cap on printed output, a recursion limit, and refusing imports
of the modules that reach outside Python. The time limit, the memory limit and the removal of the
browser's network functions need the browser, so they live in runner.ts and worker.ts.
"""

from __future__ import annotations

import builtins
import inspect
import itertools
import json
import linecache
import sys
import time
import traceback
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from types import ModuleType
from typing import Any

VERSION = "6"
SOLUTION_FILE = "solution.py"
SOLUTION_MODULE = "solution"
CHECK_MODES = ("exact", "valid-pair", "sorted-groups", "unordered", "valid-topo", "linked-list", "linked-cycle")
# Their functions are given the head of a linked list made of `Node`s, which their code can use.
NODE_MODES = ("linked-list", "linked-cycle")
# Modules that reach the page, the network or package downloads.
BLOCKED_MODULES = frozenset({"js", "pyodide", "pyodide_js", "_pyodide", "micropip"})
DEFAULT_OUTPUT_CHARS = 10_240
# Python's usual limit. Much deeper calls, or much deeper trees, can crash Python in a browser, so
# the problems keep their trees and recursive lists to 500 levels.
DEFAULT_RECURSION_LIMIT = 1000
SHOW_CHARS = 1000  # of a value or an error message
NO_RETURN_NOTE = "Your function returned None. Check that every path through it ends with a return statement."
READ_TOO_MUCH_NOTE = (
    "The answer is right, but your code read too much of the list. Use a search that halves what is left at each step."
)
TRACEBACK_CHARS = 4000


# --- The checks: a port of tools/problems.py. Change both together. ----------------------------


class CountedList(list[Any]):
    """A list that counts how many of its values are read, for problems that ask for a search
    in logarithmic time. Reading a slice, or looping over the list, counts every value in it."""

    reads = 0
    limit = 0

    def __getitem__(self, index: Any) -> Any:
        found = super().__getitem__(index)
        self.reads += len(found) if isinstance(index, slice) else 1
        return found

    def __iter__(self) -> Iterator[Any]:
        for value in super().__iter__():
            self.reads += 1
            yield value

    def __reversed__(self) -> Iterator[Any]:
        for value in super().__reversed__():
            self.reads += 1
            yield value

    def __contains__(self, value: object) -> bool:
        self.reads += len(self)
        return super().__contains__(value)

    def index(self, *args: Any) -> int:
        self.reads += len(self)
        return super().index(*args)

    def count(self, value: Any) -> int:
        self.reads += len(self)
        return super().count(value)

    def copy(self) -> list[Any]:
        return list(self)


def build(value: Any) -> Any:
    """A test's input or answer, with the recipes for large values in it made into the values.
    A recipe is an object with one key:
    - {"$range": [start, stop, step]}: these numbers, as Python's range gives them;
    - {"$repeat": [value, times]}: a list or text, repeated;
    - {"$join": [first, second, ...]}: lists, or texts, one after the other;
    - {"$zip": [firsts, seconds, ...]}: [first, second, ...] for each place in the lists;
    - {"$words": [texts, texts, ...]}: every way to join one text of each list;
    - {"$chain": [side, values]}: a tree with one node on each level, from the root down, each
      on the "left" or the "right" of the one above;
    - {"$counted": [list, limit]}: a list of which at most `limit` values may be read."""
    if isinstance(value, list):
        return [build(item) for item in value]
    if not isinstance(value, dict):
        return value
    name = next(iter(value), "")
    if len(value) != 1 or not name.startswith("$"):
        return {key: build(item) for key, item in value.items()}
    parts = value[name]
    if name == "$range":
        return list(range(*parts))
    if name == "$repeat":
        what, times = parts
        if isinstance(what, str):
            return what * times
        return [item for _ in range(times) for item in build(what)]  # built anew: no shared rows
    if name == "$counted":
        counted = CountedList(build(parts[0]))
        counted.limit = parts[1]
        return counted
    made = [build(part) for part in parts]
    if name == "$join":
        return "".join(made) if isinstance(made[0], str) else [item for part in made for item in part]
    if name == "$zip":
        return [list(items) for items in zip(*made, strict=True)]
    if name == "$words":
        return ["".join(texts) for texts in itertools.product(*made)]
    if name == "$chain":
        side, other = made[0], "right" if made[0] == "left" else "left"
        tree = None
        for item in reversed(made[1]):
            tree = {"value": item, side: tree, other: None}
        return tree
    raise ValueError(f"unknown recipe {name}")


def read_too_much(given: dict[str, Any]) -> bool:
    """Whether the solution read more of a counted list than a fast search needs."""
    return any(isinstance(value, CountedList) and value.reads > value.limit for value in given.values())


def valid_pair(nums: list[int], target: int, got: list[int]) -> bool:
    if got == []:
        seen: set[int] = set()
        for value in nums:
            if target - value in seen:
                return False
            seen.add(value)
        return True
    return len(got) == 2 and 0 <= got[0] < got[1] < len(nums) and nums[got[0]] + nums[got[1]] == target


def normalize(got: Any, check: str) -> Any:
    """Compare answers whose order the problem leaves open."""
    if check == "unordered":
        return sorted(got)
    if check == "sorted-groups":
        return sorted(sorted(g) for g in got)
    if check in ("valid-topo", "valid-pair"):  # any valid answer is accepted; compare only feasibility
        return bool(got)
    return got


def valid_topo(n: int, prereqs: list[list[int]], got: list[int], expected: list[int]) -> bool:
    if not expected:
        return got == []
    pos = {c: i for i, c in enumerate(got)}
    return sorted(got) == list(range(n)) and all(pos[b] < pos[a] for a, b in prereqs)


class Node:
    """One node of a singly linked list, as the linked-list problems describe it."""

    def __init__(self, value: Any = 0, next: Any = None) -> None:  # noqa: A002 - the usual name
        self.value = value
        self.next = next

    def __repr__(self) -> str:
        return f"Node({self.value!r})"


def linked(values: list[Any]) -> list[Node]:
    """New nodes with these values, each pointing at the one after it."""
    nodes = [Node(value) for value in values]
    for node, after in zip(nodes, nodes[1:], strict=False):
        node.next = after
    return nodes


def arguments(case_input: dict[str, Any], check: str) -> tuple[dict[str, Any], list[tuple[Node, Any]]]:
    """What the solution is called with, and every node it is given with that node's value.
    "linked-list" turns each list into nodes and passes its head. "linked-cycle" passes one
    head, with the tail pointing at the node at index `pos`, or at nothing when it is -1."""
    if check == "linked-list":
        lists = {name: linked(values) for name, values in case_input.items()}
        heads = {name: nodes[0] if nodes else None for name, nodes in lists.items()}
        return heads, [(node, node.value) for nodes in lists.values() for node in nodes]
    if check == "linked-cycle":
        nodes = linked(case_input["values"])
        if nodes and case_input["pos"] >= 0:
            nodes[-1].next = nodes[case_input["pos"]]
        return {"head": nodes[0] if nodes else None}, [(node, node.value) for node in nodes]
    return case_input, []


def read_list(head: Any, given: list[tuple[Node, Any]]) -> tuple[list[Any], str | None]:
    """The values from `head` on, and what is wrong with the list, if anything: it must be made
    of the given nodes, each with the value it came with."""
    before = {id(node): value for node, value in given}
    values: list[Any] = []
    seen: set[int] = set()
    problem = None
    while head is not None:
        if not (hasattr(head, "value") and hasattr(head, "next")):
            return values, "A next pointer must lead to a node or to None."
        if id(head) in seen:
            return values, "The next pointers go round in a circle, so the list never ends."
        seen.add(id(head))
        values.append(head.value)
        if id(head) not in before:
            problem = problem or "The list has a node that was not in the input. Relink the nodes you were given."
        elif head.value != before[id(head)]:
            problem = problem or "A node's value was changed. Change the next pointers and leave the values alone."
        head = head.next
    return values, problem


def passes(case_input: dict[str, Any], expected: Any, got: Any, check: str) -> bool:
    """Whether `got` answers the case. `case_input` is the case's own input, not the copy the
    solution was given, which the solution may have changed."""
    if check == "valid-pair":
        return valid_pair(case_input["nums"], case_input["target"], got)
    if check == "valid-topo":
        return valid_topo(case_input["n"], case_input["prereqs"], got, expected)
    return bool(normalize(got, check) == normalize(expected, check))


# --- Running the solution ---------------------------------------------------------------------


class Output:
    """Stands in for sys.stdout and sys.stderr while the solution runs. It keeps the first
    `limit` characters of the whole run, so a loop that prints forever cannot fill the memory."""

    encoding = "utf-8"

    def __init__(self, limit: int) -> None:
        self.limit = limit
        self.kept = 0
        self.truncated = False
        self._parts: list[str] = []

    def write(self, text: str) -> int:
        if not isinstance(text, str):
            raise TypeError(f"write() argument must be str, not {type(text).__name__}")
        room = max(self.limit - self.kept, 0)
        kept = text[:room]
        if len(kept) < len(text):
            self.truncated = True
        if kept:
            self._parts.append(kept)
            self.kept += len(kept)
        return len(text)

    def flush(self) -> None:
        return None

    def isatty(self) -> bool:
        return False

    def writable(self) -> bool:
        return True

    def take(self) -> str:
        """The output since the last call."""
        text = "".join(self._parts)
        self._parts.clear()
        return text


def shorten(text: str, limit: int = SHOW_CHARS) -> str:
    return text if len(text) <= limit else text[: limit - 1] + "…"


def show(value: Any) -> str:
    """A value as Python would print it in a list, shortened."""
    try:
        return shorten(repr(value))
    except BaseException:  # a broken __repr__ in the learner's own class
        return "(a value that cannot be shown)"


def _words(error: BaseException) -> str:
    """The error's message. A learner's own exception can have a __str__ that fails."""
    if isinstance(error, SystemExit):
        return "Your code called exit()."
    if isinstance(error, MemoryError) and not error.args:
        return "Your code ran out of memory. Look for a list, set or string that keeps growing."
    try:
        return str(error)
    except BaseException as problem:
        return f"This error has no message: its own __str__ failed ({type(problem).__name__})."


def describe(error: BaseException) -> dict[str, Any]:
    """An error in the solution: its type, message, line and traceback, keeping only the
    solution's own lines (not the judge's)."""
    frames = [frame for frame in traceback.extract_tb(error.__traceback__) if frame.filename == SOLUTION_FILE]
    line = frames[-1].lineno if frames else None
    if isinstance(error, SyntaxError) and error.filename == SOLUTION_FILE:
        line = error.lineno
    try:
        text = "".join(traceback.format_exception_only(type(error), error))
    except BaseException:
        text = f"{type(error).__name__}\n"
    if frames:
        text = "Traceback (most recent call last):\n" + "".join(traceback.StackSummary.from_list(frames).format()) + text
    return {
        "type": type(error).__name__,
        "message": shorten(_words(error)),
        "line": line,
        "traceback": shorten(text, TRACEBACK_CHARS),
    }


def _learner_builtins() -> dict[str, Any]:
    """The built-ins the solution sees: the normal ones, with imports of BLOCKED_MODULES refused
    and input() turned off (the tests call the function directly)."""
    names = dict(vars(builtins))
    real_import = builtins.__import__

    def guarded_import(
        name: str,
        globals: dict[str, Any] | None = None,  # noqa: A002 - the signature of __import__
        locals: dict[str, Any] | None = None,  # noqa: A002
        fromlist: tuple[str, ...] | list[str] = (),
        level: int = 0,
    ) -> Any:
        top = name.partition(".")[0]
        if level == 0 and top in BLOCKED_MODULES:
            raise ImportError(
                f"The {top} module is not available: your code runs without access to the network or the page.",
                name=top,
            )
        return real_import(name, globals, locals, fromlist, level)

    def no_input(prompt: object = "") -> str:
        raise EOFError("input() is not available here: the tests call your function with its arguments.")

    names["__import__"] = guarded_import
    names["input"] = no_input
    return names


@contextmanager
def _captured(output: Output) -> Iterator[None]:
    saved = sys.stdout, sys.stderr
    sys.stdout = sys.stderr = output
    try:
        yield
    finally:
        sys.stdout, sys.stderr = saved


@contextmanager
def _recursion_limit(limit: int) -> Iterator[None]:
    saved = sys.getrecursionlimit()
    sys.setrecursionlimit(limit)
    try:
        yield
    finally:
        sys.setrecursionlimit(saved)


@contextmanager
def _solution_module(names: dict[str, Any]) -> Iterator[dict[str, Any]]:
    """A new module for the learner's code, with `names` ready to use, findable by name while it
    runs: dataclasses and typing look a class's module up in sys.modules."""
    module = ModuleType(SOLUTION_MODULE)
    module.__dict__.update(names)
    module.__dict__["__builtins__"] = _learner_builtins()
    before = sys.modules.get(SOLUTION_MODULE)
    sys.modules[SOLUTION_MODULE] = module
    try:
        yield module.__dict__
    finally:
        if before is None:
            sys.modules.pop(SOLUTION_MODULE, None)
        else:
            sys.modules[SOLUTION_MODULE] = before


def accepts(fn: Callable[..., Any], given: dict[str, Any]) -> bool:
    """Whether the function can be called with these names. True when that cannot be told."""
    try:
        inspect.signature(fn).bind(**given)
    except TypeError:
        return False
    except ValueError:
        return True
    return True


def _run_case(fn: Callable[..., Any], case: dict[str, Any], check: str, output: Output) -> dict[str, Any]:
    raw_input = json.dumps(case["input"])
    expected = build(case["expected"])
    result: dict[str, Any] = {
        "case_id": case["case_id"],
        "status": "pass",
        "got": None,
        "expected": show(expected),
        "stdout": "",
        "error": None,
        "note": None,
        "elapsed_ms": 0,
    }
    given_input, nodes = arguments(build(json.loads(raw_input)), check)  # a fresh copy for each call
    started = time.perf_counter()
    try:
        got = fn(**given_input)
    except BaseException as error:  # also exit(), and what a program raises to pass by "except"
        result["status"] = "error"
        result["error"] = describe(error)
        if isinstance(error, TypeError) and not accepts(fn, given_input):
            names = ", ".join(given_input)
            result["note"] = f"The tests call your function with these parameter names: {names}. Keep those names."
    else:
        missing = got is None and expected is not None
        broken = None  # what is wrong with a returned linked list, whatever its values
        if check == "linked-list":
            missing = got is None and expected != []
            if got is None or (hasattr(got, "value") and hasattr(got, "next")):
                got, broken = read_list(got, nodes)
            else:
                broken = "Return the first node of the list, or None when it is empty."
        result["got"] = "None" if missing else show(got)
        try:
            ok = broken is None and passes(build(json.loads(raw_input)), expected, got, check)
        except BaseException as error:  # the answer has the wrong shape, e.g. None instead of a list
            ok = False
            result["note"] = shorten(f"The answer could not be checked ({type(error).__name__}: {_words(error)}).")
        if not ok and missing:
            result["note"] = NO_RETURN_NOTE
        elif broken is not None:
            result["note"] = broken
        elif ok and read_too_much(given_input):
            ok = False
            result["note"] = READ_TOO_MUCH_NOTE
        result["status"] = "pass" if ok else "fail"
    result["elapsed_ms"] = round((time.perf_counter() - started) * 1000)
    result["stdout"] = output.take()
    return result


def run(request_json: str, report: Callable[[str], object] | None = None) -> str:
    """Run a solution against cases and check each answer.

    `request_json` holds code, function_name, check_mode, cases (case_id, input, expected) and
    optional limits (output_chars, recursion_limit). `report`, if given, is called with JSON
    for each event as it happens: {"event": "loaded", "stdout"} once the code has run and the
    function exists, then {"event": "case", "case"} after each case. Returns the whole result
    as JSON.
    """
    request = json.loads(request_json)
    code: str = request["code"]
    function_name: str = request["function_name"]
    check: str = request["check_mode"]
    cases: list[dict[str, Any]] = request["cases"]
    limits: dict[str, Any] = request.get("limits") or {}
    if check not in CHECK_MODES:
        raise ValueError(f"unknown check mode {check!r}")

    output = Output(int(limits.get("output_chars", DEFAULT_OUTPUT_CHARS)))
    # Lets tracebacks show the solution's own lines.
    linecache.cache[SOLUTION_FILE] = (len(code), None, code.splitlines(True), SOLUTION_FILE)
    error: dict[str, Any] | None = None
    results: list[dict[str, Any]] = []
    started = time.perf_counter()

    recursion_limit = int(limits.get("recursion_limit", DEFAULT_RECURSION_LIMIT))
    ready = {"Node": Node} if check in NODE_MODES else {}
    with _captured(output), _solution_module(ready) as namespace, _recursion_limit(recursion_limit):
        try:
            exec(compile(code, SOLUTION_FILE, "exec"), namespace)
        except BaseException as caught:
            error = describe(caught)
        stdout = output.take()
        fn = namespace.get(function_name)
        if error is None and not callable(fn):
            error = {
                "type": "MissingFunction",
                "message": f"Define a function named {function_name}.",
                "line": None,
                "traceback": "",
            }
        if error is None and fn is not None:
            if report is not None:
                report(json.dumps({"event": "loaded", "stdout": stdout}))
            for case in cases:
                result = _run_case(fn, case, check, output)
                results.append(result)
                if report is not None:
                    report(json.dumps({"event": "case", "case": result}))

    passed = sum(1 for result in results if result["status"] == "pass")
    if error is not None or any(result["status"] == "error" for result in results):
        status = "error"
    else:
        status = "pass" if passed == len(cases) else "fail"
    return json.dumps(
        {
            "status": status,
            "passed": passed,
            "total": len(cases),
            "cases": results,
            "stdout": stdout,
            "error": error,
            "output_truncated": output.truncated,
            "elapsed_ms": round((time.perf_counter() - started) * 1000),
            "harness_version": VERSION,
        }
    )
