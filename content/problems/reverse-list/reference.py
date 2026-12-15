"""Reference solutions for reverse-list. Nodes are relinked; values are never copied between nodes."""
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


def reverse_nodes(head: Node | None) -> Node | None:
    prev, current = None, head
    while current is not None:
        following = current.next  # save the rest before relinking
        current.next = prev
        prev, current = current, following
    return prev


def reverse_nodes_recursive(head: Node | None) -> Node | None:
    if head is None or head.next is None:
        return head
    new_head = reverse_nodes_recursive(head.next)
    head.next.next = head
    head.next = None
    return new_head


def reverse_list(values: list[int]) -> list[int]:
    return to_list(reverse_nodes(build(values)))


def reverse_list_recursive(values: list[int]) -> list[int]:
    return to_list(reverse_nodes_recursive(build(values)))


def random_input(rng: random.Random) -> dict[str, list[int]]:
    return {"values": [rng.randint(0, 9) for _ in range(rng.randint(0, 8))]}
