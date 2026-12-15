"""Reference solutions for level-order."""
import random
from collections import deque
from typing import Any

Tree = dict[str, Any] | None


def level_order(root: Tree) -> list[list[int]]:
    if root is None:
        return []
    out: list[list[int]] = []
    queue = deque([root])
    while queue:
        level = []
        for _ in range(len(queue)):
            node = queue.popleft()
            level.append(node["value"])
            for child in (node["left"], node["right"]):
                if child is not None:
                    queue.append(child)
        out.append(level)
    return out


def level_order_dfs(root: Tree) -> list[list[int]]:
    out: list[list[int]] = []

    def visit(node: Tree, depth: int) -> None:
        if node is None:
            return
        if depth == len(out):
            out.append([])
        out[depth].append(node["value"])
        visit(node["left"], depth + 1)
        visit(node["right"], depth + 1)

    visit(root, 0)
    return out


def random_tree(rng: random.Random, n: int) -> Tree:
    if n == 0:
        return None
    k = rng.randrange(n)
    return {"value": rng.randint(0, 9), "left": random_tree(rng, k), "right": random_tree(rng, n - k - 1)}


def random_input(rng: random.Random) -> dict[str, Tree]:
    return {"root": random_tree(rng, rng.randint(0, 10))}
