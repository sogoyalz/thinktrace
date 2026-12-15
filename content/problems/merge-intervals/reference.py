"""Reference solutions for merge-intervals."""
import random


def merge_intervals(intervals: list[list[int]]) -> list[list[int]]:
    merged: list[list[int]] = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged


def merge_intervals_repeat(intervals: list[list[int]]) -> list[list[int]]:
    blocks = [list(iv) for iv in intervals]
    changed = True
    while changed:
        changed = False
        for i in range(len(blocks)):
            for j in range(i + 1, len(blocks)):
                a, b = blocks[i], blocks[j]
                if a[0] <= b[1] and b[0] <= a[1]:
                    blocks[i] = [min(a[0], b[0]), max(a[1], b[1])]
                    del blocks[j]
                    changed = True
                    break
            if changed:
                break
    return sorted(blocks)


def random_input(rng: random.Random) -> dict[str, list[list[int]]]:
    out = []
    for _ in range(rng.randint(0, 6)):
        s = rng.randint(0, 10)
        out.append([s, s + rng.randint(0, 4)])
    return {"intervals": out}
