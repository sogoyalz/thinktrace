"""Reference solutions for tree-depth. A tree is None or {"value", "left", "right"}."""
import random
from collections import deque
from typing import Any

Tree = dict[str, Any] | None


def tree_depth(root: Tree) -> int:
    if root is None:
        return 0
    return 1 + max(tree_depth(root["left"]), tree_depth(root["right"]))


def tree_depth_bfs(root: Tree) -> int:
    if root is None:
        return 0
    depth, level = 0, deque([root])
    while level:
        depth += 1
        for _ in range(len(level)):
            node = level.popleft()
            for child in (node["left"], node["right"]):
                if child is not None:
                    level.append(child)
    return depth


def random_tree(rng: random.Random, n: int) -> Tree:
    if n == 0:
        return None
    k = rng.randrange(n)
    return {"value": rng.randint(0, 9), "left": random_tree(rng, k), "right": random_tree(rng, n - k - 1)}


def random_input(rng: random.Random) -> dict[str, Tree]:
    return {"root": random_tree(rng, rng.randint(0, 10))}
