"""Reference solutions for anagram-groups."""
import random
from collections import Counter


def group_anagrams(words: list[str]) -> list[list[str]]:
    groups: dict[str, list[str]] = {}
    for word in words:
        groups.setdefault("".join(sorted(word)), []).append(word)
    return list(groups.values())


def group_anagrams_pairwise(words: list[str]) -> list[list[str]]:
    result: list[list[str]] = []
    for word in words:
        for group in result:
            if Counter(group[0]) == Counter(word):
                group.append(word)
                break
        else:
            result.append([word])
    return result


def random_input(rng: random.Random) -> dict[str, list[str]]:
    return {"words": ["".join(rng.choice("ab") for _ in range(rng.randint(0, 3))) for _ in range(rng.randint(0, 7))]}
