"""Reference solutions for merge-sorted-lists. The given nodes are relinked."""
from __future__ import annotations

import random


class Node:
    def __init__(self, value: int, next: Node | None = None) -> None:
        self.value = value
        self.next = next


def merge_sorted_lists(a: Node | None, b: Node | None) -> Node | None:
    dummy = tail = Node(0)
    while a is not None and b is not None:
        if a.value <= b.value:
            tail.next, a = a, a.next
        else:
            tail.next, b = b, b.next
        tail = tail.next
    tail.next = a if a is not None else b
    return dummy.next


def merge_sorted_lists_collect(a: Node | None, b: Node | None) -> Node | None:
    nodes = []
    for node in (a, b):
        while node is not None:
            nodes.append(node)
            node = node.next
    nodes.sort(key=lambda node: node.value)
    head = None
    for node in reversed(nodes):
        node.next = head
        head = node
    return head


def random_input(rng: random.Random) -> dict[str, list[int]]:
    return {"a": sorted(rng.randint(0, 6) for _ in range(rng.randint(0, 5))),
            "b": sorted(rng.randint(0, 6) for _ in range(rng.randint(0, 5)))}
