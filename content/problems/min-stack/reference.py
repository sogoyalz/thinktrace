"""Reference solutions for min-stack. Operations are lists such as ["push", 5], ["pop"], ["top"], ["get_min"]."""
import random
from typing import Any


def min_stack(ops: list[list[Any]]) -> list[Any]:
    stack: list[tuple[int, int]] = []  # (value, minimum of this entry and everything below it)
    out: list[Any] = []
    for op in ops:
        if op[0] == "push":
            low = op[1] if not stack else min(op[1], stack[-1][1])
            stack.append((op[1], low))
            out.append(None)
        elif op[0] == "pop":
            stack.pop()
            out.append(None)
        elif op[0] == "top":
            out.append(stack[-1][0])
        else:
            out.append(stack[-1][1])
    return out


def min_stack_scan(ops: list[list[Any]]) -> list[Any]:
    stack: list[int] = []
    out: list[Any] = []
    for op in ops:
        if op[0] == "push":
            stack.append(op[1])
            out.append(None)
        elif op[0] == "pop":
            stack.pop()
            out.append(None)
        elif op[0] == "top":
            out.append(stack[-1])
        else:
            out.append(min(stack))
    return out


def random_input(rng: random.Random) -> dict[str, list[list[Any]]]:
    ops: list[list[Any]] = []
    size = 0
    for _ in range(rng.randint(1, 12)):
        if size == 0 or rng.random() < 0.45:
            ops.append(["push", rng.randint(-3, 3)])
            size += 1
        else:
            kind = rng.choice(["pop", "top", "get_min"])
            ops.append([kind])
            size -= kind == "pop"
    return {"ops": ops}
