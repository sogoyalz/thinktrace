"""Reference solution for sorted-first-match: lower bound on a half-open range."""
import random


def sorted_first_match(nums: list[int], target: int) -> int:
    lo, hi = 0, len(nums)
    # Invariant: nums[:lo] < target and nums[hi:] >= target.
    while lo < hi:
        mid = (lo + hi) // 2
        if nums[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo if lo < len(nums) and nums[lo] == target else -1

def sorted_first_match_scan(nums: list[int], target: int) -> int:
    for i, v in enumerate(nums):
        if v == target:
            return i
        if v > target:
            break
    return -1


def random_input(rng: random.Random) -> dict[str, object]:
    return {"nums": sorted(rng.randint(-5, 5) for _ in range(rng.randint(0, 10))), "target": rng.randint(-6, 6)}
