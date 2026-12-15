"""Reference solutions for duplicate-check."""
import random


def has_duplicate(nums: list[int]) -> bool:
    seen: set[int] = set()
    for value in nums:
        if value in seen:
            return True
        seen.add(value)
    return False


def has_duplicate_sorted(nums: list[int]) -> bool:
    ordered = sorted(nums)
    return any(ordered[i] == ordered[i + 1] for i in range(len(ordered) - 1))


def has_duplicate_brute(nums: list[int]) -> bool:
    return any(nums[i] == nums[j] for i in range(len(nums)) for j in range(i + 1, len(nums)))


def random_input(rng: random.Random) -> dict[str, list[int]]:
    return {"nums": [rng.randint(-5, 5) for _ in range(rng.randint(0, 9))]}
