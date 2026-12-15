"""Reference solutions for merge-sorted-lists."""
from __future__ import annotations

import random


class Node:
    def __init__(self, value: int, next: Node | None = None) -> None:
        self.value = value
        self.next = next


def build(values: list[int]) -> Node | None:
    head = None
    for v in reversed(values):
        head = Node(v, head)
    return head


def to_list(head: Node | None) -> list[int]:
    out = []
    while head is not None:
        out.append(head.value)
        head = head.next
    return out


def splice(a: Node | None, b: Node | None) -> Node | None:
    dummy = tail = Node(0)
    while a is not None and b is not None:
        if a.value <= b.value:
            tail.next, a = a, a.next
        else:
            tail.next, b = b, b.next
        tail = tail.next
    tail.next = a if a is not None else b
    return dummy.next


def merge_sorted_lists(a: list[int], b: list[int]) -> list[int]:
    return to_list(splice(build(a), build(b)))


def merge_sorted_lists_collect(a: list[int], b: list[int]) -> list[int]:
    return sorted(a + b)


def random_input(rng: random.Random) -> dict[str, list[int]]:
    return {"a": sorted(rng.randint(0, 6) for _ in range(rng.randint(0, 5))),
            "b": sorted(rng.randint(0, 6) for _ in range(rng.randint(0, 5)))}
