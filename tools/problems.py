"""Problem packs: load a pack's reference module and check an answer against an authored test case.

Shared by the tests and by tools that record real test results (tools/replay.py)."""

from __future__ import annotations

import importlib.util
import itertools
import json
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

PROBLEMS = Path(__file__).resolve().parents[1] / "content" / "problems"


def is_large(case: dict[str, Any]) -> bool:
    """A case that only a fast enough solution passes in time, or that goes very deep."""
    return bool(case.get("large"))


def cases_for(approach: dict[str, Any], tests: dict[str, Any]) -> list[dict[str, Any]]:
    """The cases an approach of a problem is expected to pass: all of them, unless it is marked
    as too slow for the large ones."""
    return [c for c in tests["cases"] if not (approach.get("too_slow") and is_large(c))]


def load_ref(pid: str) -> Any:
    spec = importlib.util.spec_from_file_location(f"ref_{pid.replace('-', '_')}", PROBLEMS / pid / "reference.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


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


class ReadTooMuchError(Exception):
    """The solution read more of a list than the problem allows."""


def answer(fn: Callable[..., Any], case_input: dict[str, Any], check: str) -> Any:
    """What `fn` returns for a fresh copy of the input. A linked list comes back as its values,
    or as None when it is not made of the given nodes."""
    given, nodes = arguments(build(json.loads(json.dumps(case_input))), check)
    got = fn(**given)
    if read_too_much(given):
        raise ReadTooMuchError
    if check != "linked-list":
        return got
    values, problem = read_list(got, nodes)
    return None if problem else values


def passes(pid: str, fn: Callable[..., Any], case: dict[str, Any], check: str) -> bool:
    try:
        got = answer(fn, case["input"], check)
    except ReadTooMuchError:
        return False
    given, expected = build(case["input"]), build(case["expected"])
    if check == "valid-pair":
        return valid_pair(given["nums"], given["target"], got)
    if check == "valid-topo":
        return valid_topo(given["n"], given["prereqs"], got, expected)
    return bool(normalize(got, check) == normalize(expected, check))
