"""Problem packs: load a pack's reference module and check an answer against an authored test case.

Shared by the tests and by tools that record real test results (tools/replay.py)."""

from __future__ import annotations

import importlib.util
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

PROBLEMS = Path(__file__).resolve().parents[1] / "content" / "problems"


def load_ref(pid: str) -> Any:
    spec = importlib.util.spec_from_file_location(f"ref_{pid.replace('-', '_')}", PROBLEMS / pid / "reference.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def valid_pair(nums: list[int], target: int, got: list[int]) -> bool:
    if got == []:
        return not any(nums[i] + nums[j] == target for i in range(len(nums)) for j in range(i + 1, len(nums)))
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


def answer(fn: Callable[..., Any], case_input: dict[str, Any], check: str) -> Any:
    """What `fn` returns for a fresh copy of the input. A linked list comes back as its values,
    or as None when it is not made of the given nodes."""
    given, nodes = arguments(json.loads(json.dumps(case_input)), check)
    got = fn(**given)
    if check != "linked-list":
        return got
    values, problem = read_list(got, nodes)
    return None if problem else values


def passes(pid: str, fn: Callable[..., Any], case: dict[str, Any], check: str) -> bool:
    got = answer(fn, case["input"], check)
    if check == "valid-pair":
        return valid_pair(case["input"]["nums"], case["input"]["target"], got)
    if check == "valid-topo":
        return valid_topo(case["input"]["n"], case["input"]["prereqs"], got, case["expected"])
    return bool(normalize(got, check) == normalize(case["expected"], check))
