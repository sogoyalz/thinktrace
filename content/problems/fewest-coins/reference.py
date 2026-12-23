"""Reference solutions for fewest-coins."""
import random


def fewest_coins(coins: list[int], amount: int) -> int:
    unreachable = amount + 1
    best = [0] + [unreachable] * amount
    for a in range(1, amount + 1):
        for c in coins:
            if c <= a and best[a - c] + 1 < best[a]:
                best[a] = best[a - c] + 1
    return best[amount] if best[amount] != unreachable else -1


def fewest_coins_brute(coins: list[int], amount: int) -> int:
    # Nothing is kept, so the same amounts are worked out again and again: exponential, as it says.
    def go(rest: int) -> float:
        if rest == 0:
            return 0
        options = [go(rest - c) + 1 for c in coins if c <= rest]
        return min(options, default=float("inf"))

    result = go(amount)
    return -1 if result == float("inf") else int(result)


def random_input(rng: random.Random) -> dict[str, object]:
    return {"coins": rng.sample(range(1, 9), rng.randint(1, 3)), "amount": rng.randint(0, 25)}
