"""Reference solutions for stair-ways."""
import random
from functools import lru_cache


def stair_ways(n: int) -> int:
    a, b = 1, 1  # ways to reach step 0 and step 1
    for _ in range(n - 1):
        a, b = b, a + b
    return b if n >= 1 else 1


def stair_ways_memo(n: int) -> int:
    @lru_cache(maxsize=None)
    def ways(k: int) -> int:
        return 1 if k <= 1 else ways(k - 1) + ways(k - 2)

    return ways(n)


def stair_ways_recursive(n: int) -> int:
    return 1 if n <= 1 else stair_ways_recursive(n - 1) + stair_ways_recursive(n - 2)


def random_input(rng: random.Random) -> dict[str, int]:
    return {"n": rng.randint(0, 18)}
