"""Reference solutions for lru-cache. Operations: ["init", cap], ["get", k], ["put", k, v]."""
from __future__ import annotations

import random
from typing import Any


class Node:
    def __init__(self, key: int = 0, value: int = 0) -> None:
        self.key, self.value = key, value
        self.prev: Node = self
        self.next: Node = self


class LRU:
    def __init__(self, capacity: int) -> None:
        self.capacity = capacity
        self.nodes: dict[int, Node] = {}
        self.head, self.tail = Node(), Node()  # head.next is least recent, tail.prev is most recent
        self.head.next, self.tail.prev = self.tail, self.head

    def _unlink(self, node: Node) -> None:
        node.prev.next, node.next.prev = node.next, node.prev

    def _append(self, node: Node) -> None:
        node.prev, node.next = self.tail.prev, self.tail
        self.tail.prev.next = node
        self.tail.prev = node

    def get(self, key: int) -> int:
        node = self.nodes.get(key)
        if node is None:
            return -1
        self._unlink(node)
        self._append(node)
        return node.value

    def put(self, key: int, value: int) -> None:
        node = self.nodes.get(key)
        if node is not None:
            node.value = value
            self._unlink(node)
            self._append(node)
            return
        if len(self.nodes) == self.capacity:
            oldest = self.head.next
            self._unlink(oldest)
            del self.nodes[oldest.key]
        node = Node(key, value)
        self.nodes[key] = node
        self._append(node)


def lru_cache_ops(ops: list[list[Any]]) -> list[Any]:
    cache = LRU(ops[0][1])
    out: list[Any] = [None]
    for op in ops[1:]:
        out.append(cache.get(op[1]) if op[0] == "get" else cache.put(op[1], op[2]))
    return out


def lru_cache_ops_list(ops: list[list[Any]]) -> list[Any]:
    capacity, order, values = ops[0][1], [], {}
    out: list[Any] = [None]
    for op in ops[1:]:
        key = op[1]
        if op[0] == "get":
            if key in values:
                order.remove(key)
                order.append(key)
                out.append(values[key])
            else:
                out.append(-1)
        else:
            if key in values:
                order.remove(key)
            elif len(values) == capacity:
                del values[order.pop(0)]
            order.append(key)
            values[key] = op[2]
            out.append(None)
    return out


def random_input(rng: random.Random) -> dict[str, list[list[Any]]]:
    ops: list[list[Any]] = [["init", rng.randint(1, 3)]]
    for _ in range(rng.randint(0, 14)):
        if rng.random() < 0.5:
            ops.append(["get", rng.randint(0, 4)])
        else:
            ops.append(["put", rng.randint(0, 4), rng.randint(0, 9)])
    return {"ops": ops}
