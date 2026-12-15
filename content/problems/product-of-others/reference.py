"""Reference solutions for product-of-others."""
import random


def product_of_others(nums: list[int]) -> list[int]:
    n = len(nums)
    out = [1] * n
    left = 1
    for i in range(n):
        out[i] = left
        left *= nums[i]
    right = 1
    for i in range(n - 1, -1, -1):
        out[i] *= right
        right *= nums[i]
    return out


def product_of_others_brute(nums: list[int]) -> list[int]:
    out = []
    for i in range(len(nums)):
        product = 1
        for j, value in enumerate(nums):
            if j != i:
                product *= value
        out.append(product)
    return out


def random_input(rng: random.Random) -> dict[str, list[int]]:
    return {"nums": [rng.randint(-3, 3) for _ in range(rng.randint(2, 7))]}
