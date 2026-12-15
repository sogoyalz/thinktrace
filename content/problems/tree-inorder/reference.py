"""Reference solution for tree-inorder.

A tree is None or {"value": int, "left": tree, "right": tree}.
The recursive version matches the worked interview; the iterative version
handles deep trees without Python's recursion limit.
"""

import random
from typing import Any

Tree = dict[str, Any] | None


def tree_inorder(root: Tree) -> list[int]:
    out: list[int] = []

    def visit(node: Tree) -> None:
        if node is None:
            return
        visit(node.get("left"))
        out.append(node["value"])
        visit(node.get("right"))

    visit(root)
    return out


def tree_inorder_iterative(root: Tree) -> list[int]:
    out: list[int] = []
    stack: list[dict[str, Any]] = []
    node = root
    while node is not None or stack:
        while node is not None:
            stack.append(node)
            node = node.get("left")
        node = stack.pop()
        out.append(node["value"])
        node = node.get("right")
    return out



def random_input(rng: random.Random) -> dict[str, Tree]:
    def build(n: int) -> Tree:
        if n == 0:
            return None
        k = rng.randrange(n)
        return {"value": rng.randint(-9, 9), "left": build(k), "right": build(n - k - 1)}

    return {"root": build(rng.randint(0, 12))}
