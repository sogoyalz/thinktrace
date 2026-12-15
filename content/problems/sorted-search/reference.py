"""Reference solutions for sorted-search."""
import random


def sorted_search(nums: list[int], target: int) -> int:
    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if nums[mid] == target:
            return mid
        if nums[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1


def sorted_search_linear(nums: list[int], target: int) -> int:
    for i, value in enumerate(nums):
        if value == target:
            return i
    return -1


def random_input(rng: random.Random) -> dict[str, object]:
    nums = sorted(rng.sample(range(-10, 11), rng.randint(0, 8)))
    return {"nums": nums, "target": rng.randint(-11, 11)}
