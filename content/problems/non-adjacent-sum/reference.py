"""Reference solutions for non-adjacent-sum."""
import random
from itertools import product


def non_adjacent_sum(values: list[int]) -> int:
    before_prev, prev = 0, 0  # best for the first i-2 and first i-1 lockers
    for v in values:
        before_prev, prev = prev, max(prev, before_prev + v)
    return prev


def non_adjacent_sum_brute(values: list[int]) -> int:
    best = 0
    for pick in product((0, 1), repeat=len(values)):
        if all(not (pick[i] and pick[i + 1]) for i in range(len(values) - 1)):
            best = max(best, sum(v for v, p in zip(values, pick, strict=False) if p))
    return best


def random_input(rng: random.Random) -> dict[str, list[int]]:
    return {"values": [rng.randint(0, 9) for _ in range(rng.randint(0, 9))]}
