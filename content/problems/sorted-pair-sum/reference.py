"""Reference solutions for sorted-pair-sum."""
import random


def sorted_pair_sum(nums: list[int], target: int) -> list[int]:
    left, right = 0, len(nums) - 1
    while left < right:
        total = nums[left] + nums[right]
        if total == target:
            return [left, right]
        if total < target:
            left += 1
        else:
            right -= 1
    return []


def sorted_pair_sum_brute(nums: list[int], target: int) -> list[int]:
    for i in range(len(nums)):
        for j in range(i + 1, len(nums)):
            if nums[i] + nums[j] == target:
                return [i, j]
    return []


def random_input(rng: random.Random) -> dict[str, object]:
    return {"nums": sorted(rng.randint(-6, 6) for _ in range(rng.randint(0, 8))), "target": rng.randint(-12, 12)}
