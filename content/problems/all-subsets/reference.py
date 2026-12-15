"""Reference solutions for all-subsets."""
import random


def all_subsets(nums: list[int]) -> list[list[int]]:
    out: list[list[int]] = []
    path: list[int] = []

    def choose(i: int) -> None:
        if i == len(nums):
            out.append(path.copy())  # copy: path keeps changing while backtracking
            return
        choose(i + 1)  # exclude nums[i]
        path.append(nums[i])
        choose(i + 1)  # include nums[i]
        path.pop()

    choose(0)
    return out


def all_subsets_bitmask(nums: list[int]) -> list[list[int]]:
    return [[v for i, v in enumerate(nums) if mask >> i & 1] for mask in range(1 << len(nums))]


def all_subsets_iterative(nums: list[int]) -> list[list[int]]:
    out: list[list[int]] = [[]]
    for v in nums:
        out += [s + [v] for s in out]
    return out


def random_input(rng: random.Random) -> dict[str, list[int]]:
    return {"nums": rng.sample(range(-5, 6), rng.randint(0, 5))}
