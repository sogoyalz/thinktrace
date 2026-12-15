"""Reference solutions for anagram-check."""
import random


def is_anagram(a: str, b: str) -> bool:
    if len(a) != len(b):
        return False
    counts = [0] * 26
    for x, y in zip(a, b, strict=False):
        counts[ord(x) - 97] += 1
        counts[ord(y) - 97] -= 1
    return all(c == 0 for c in counts)


def is_anagram_sorted(a: str, b: str) -> bool:
    return sorted(a) == sorted(b)


def random_input(rng: random.Random) -> dict[str, str]:
    a = "".join(rng.choice("abc") for _ in range(rng.randint(0, 6)))
    if rng.random() < 0.5:
        letters = list(a)
        rng.shuffle(letters)
        return {"a": a, "b": "".join(letters)}
    return {"a": a, "b": "".join(rng.choice("abc") for _ in range(rng.randint(0, 6)))}
