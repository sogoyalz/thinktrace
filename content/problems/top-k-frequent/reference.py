"""Reference solutions for top-k-frequent."""
import heapq
import random
from collections import Counter


def top_k_frequent(nums: list[int], k: int) -> list[int]:
    heap: list[tuple[int, int]] = []  # (count, value); root is the weakest of the current top k
    for value, count in Counter(nums).items():
        if len(heap) < k:
            heapq.heappush(heap, (count, value))
        elif count > heap[0][0]:
            heapq.heapreplace(heap, (count, value))
    return [value for _, value in heap]


def top_k_frequent_sort(nums: list[int], k: int) -> list[int]:
    counts = Counter(nums)
    return sorted(counts, key=lambda v: counts[v], reverse=True)[:k]


def top_k_frequent_buckets(nums: list[int], k: int) -> list[int]:
    buckets: list[list[int]] = [[] for _ in range(len(nums) + 1)]
    for value, count in Counter(nums).items():
        buckets[count].append(value)
    out: list[int] = []
    for count in range(len(nums), 0, -1):
        out.extend(buckets[count])
        if len(out) >= k:
            break
    return out[:k]


def random_input(rng: random.Random) -> dict[str, object]:
    values = rng.sample(range(-9, 10), rng.randint(1, 6))
    counts = rng.sample(range(1, 8), len(values))  # distinct counts, so the answer is unique
    nums = [v for v, c in zip(values, counts, strict=False) for _ in range(c)]
    rng.shuffle(nums)
    return {"nums": nums, "k": rng.randint(1, len(values))}
