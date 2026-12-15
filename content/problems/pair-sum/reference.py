"""Reference solution for pair-sum. Pure function; random is used only by the test input generator."""
import random


def pair_sum(nums: list[int], target: int) -> list[int]:
    seen: dict[int, int] = {}
    for i, value in enumerate(nums):
        complement = target - value
        if complement in seen:
            return [seen[complement], i]
        seen[value] = i
    return []

def pair_sum_brute(nums: list[int], target: int) -> list[int]:
    for i in range(len(nums)):
        for j in range(i + 1, len(nums)):
            if nums[i] + nums[j] == target:
                return [i, j]
    return []


def random_input(rng: random.Random) -> dict[str, object]:
    return {"nums": [rng.randint(-6, 6) for _ in range(rng.randint(0, 8))], "target": rng.randint(-12, 12)}
