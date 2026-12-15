"""Reference solution for sorted-first-match: lower bound on a half-open range."""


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
