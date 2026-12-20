"""Reference solutions for cycle-check. Detection follows next pointers only."""
from __future__ import annotations

import random


class Node:
    def __init__(self, value: int) -> None:
        self.value = value
        self.next: Node | None = None


def has_cycle(head: Node | None) -> bool:
    slow = fast = head
    while fast is not None and fast.next is not None:
        slow = slow.next  # type: ignore[union-attr]
        fast = fast.next.next
        if slow is fast:
            return True
    return False


def has_cycle_visited(head: Node | None) -> bool:
    seen: set[int] = set()
    while head is not None:
        if id(head) in seen:
            return True
        seen.add(id(head))
        head = head.next
    return False


def random_input(rng: random.Random) -> dict[str, object]:
    values = [rng.randint(0, 2) for _ in range(rng.randint(0, 7))]
    pos = rng.randint(-1, len(values) - 1) if values else -1
    return {"values": values, "pos": pos}
