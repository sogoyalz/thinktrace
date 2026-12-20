"""Reference solutions for reverse-list. Nodes are relinked; values are never copied between nodes."""
from __future__ import annotations

import random


class Node:
    def __init__(self, value: int, next: Node | None = None) -> None:
        self.value = value
        self.next = next


def reverse_list(head: Node | None) -> Node | None:
    prev, current = None, head
    while current is not None:
        following = current.next  # save the rest before relinking
        current.next = prev
        prev, current = current, following
    return prev


def reverse_list_recursive(head: Node | None) -> Node | None:
    if head is None or head.next is None:
        return head
    new_head = reverse_list_recursive(head.next)
    head.next.next = head
    head.next = None
    return new_head


def random_input(rng: random.Random) -> dict[str, list[int]]:
    return {"head": [rng.randint(0, 9) for _ in range(rng.randint(0, 8))]}
