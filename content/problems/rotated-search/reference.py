"""Reference solutions for rotated-search."""
import random


def rotated_search(nums: list[int], target: int) -> int:
    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if nums[mid] == target:
            return mid
        if nums[lo] <= nums[mid]:  # left half is sorted
            if nums[lo] <= target < nums[mid]:
                hi = mid - 1
            else:
                lo = mid + 1
        else:  # right half is sorted
            if nums[mid] < target <= nums[hi]:
                lo = mid + 1
            else:
                hi = mid - 1
    return -1


def rotated_search_linear(nums: list[int], target: int) -> int:
    return nums.index(target) if target in nums else -1


def random_input(rng: random.Random) -> dict[str, object]:
    base = sorted(rng.sample(range(-10, 11), rng.randint(0, 8)))
    k = rng.randint(0, max(len(base) - 1, 0))
    return {"nums": base[k:] + base[:k], "target": rng.randint(-11, 11)}
