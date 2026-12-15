"""Reference solutions for cycle-check. Detection follows next pointers only."""
from __future__ import annotations

import random


class Node:
    def __init__(self, value: int) -> None:
        self.value = value
        self.next: Node | None = None


def build(values: list[int], pos: int) -> Node | None:
    nodes = [Node(v) for v in values]
    for a, b in zip(nodes, nodes[1:], strict=False):
        a.next = b
    if nodes and pos >= 0:
        nodes[-1].next = nodes[pos]
    return nodes[0] if nodes else None


def detect_floyd(head: Node | None) -> bool:
    slow = fast = head
    while fast is not None and fast.next is not None:
        slow = slow.next  # type: ignore[union-attr]
        fast = fast.next.next
        if slow is fast:
            return True
    return False


def detect_visited(head: Node | None) -> bool:
    seen: set[int] = set()
    while head is not None:
        if id(head) in seen:
            return True
        seen.add(id(head))
        head = head.next
    return False


def has_cycle(values: list[int], pos: int) -> bool:
    return detect_floyd(build(values, pos))


def has_cycle_visited(values: list[int], pos: int) -> bool:
    return detect_visited(build(values, pos))


def random_input(rng: random.Random) -> dict[str, object]:
    values = [rng.randint(0, 2) for _ in range(rng.randint(0, 7))]
    pos = rng.randint(-1, len(values) - 1) if values else -1
    return {"values": values, "pos": pos}
