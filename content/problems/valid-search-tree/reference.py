"""Reference solutions for valid-search-tree."""
import random
from typing import Any

Tree = dict[str, Any] | None


def is_search_tree(root: Tree) -> bool:
    def ok(node: Tree, low: float, high: float) -> bool:
        if node is None:
            return True
        v = node["value"]
        return low < v < high and ok(node["left"], low, v) and ok(node["right"], v, high)

    return ok(root, float("-inf"), float("inf"))


def is_search_tree_inorder(root: Tree) -> bool:
    values: list[int] = []

    def walk(node: Tree) -> None:
        if node is not None:
            walk(node["left"])
            values.append(node["value"])
            walk(node["right"])

    walk(root)
    return all(a < b for a, b in zip(values, values[1:], strict=False))


def random_tree(rng: random.Random, n: int) -> Tree:
    if n == 0:
        return None
    k = rng.randrange(n)
    return {"value": rng.randint(0, 6), "left": random_tree(rng, k), "right": random_tree(rng, n - k - 1)}


def random_input(rng: random.Random) -> dict[str, Tree]:
    return {"root": random_tree(rng, rng.randint(0, 5))}
