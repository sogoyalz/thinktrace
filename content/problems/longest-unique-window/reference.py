"""Reference solutions for longest-unique-window."""
import random


def longest_unique_window(s: str) -> int:
    last: dict[str, int] = {}
    left = best = 0
    for right, ch in enumerate(s):
        if last.get(ch, -1) >= left:
            left = last[ch] + 1
        last[ch] = right
        best = max(best, right - left + 1)
    return best


def longest_unique_window_brute(s: str) -> int:
    best = 0
    for start in range(len(s)):
        seen: set[str] = set()
        for ch in s[start:]:
            if ch in seen:
                break
            seen.add(ch)
        best = max(best, len(seen))
    return best


def random_input(rng: random.Random) -> dict[str, str]:
    return {"s": "".join(rng.choice("abc ") for _ in range(rng.randint(0, 10)))}
