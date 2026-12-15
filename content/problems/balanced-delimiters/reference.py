"""Reference solution for balanced-delimiters: stack of unmatched openers."""
import random

PAIRS = {")": "(", "]": "[", "}": "{"}


def balanced_delimiters(s: str) -> bool:
    stack: list[str] = []
    for ch in s:
        if ch in "([{":
            stack.append(ch)
        elif not stack or stack.pop() != PAIRS[ch]:
            return False
    return not stack

def balanced_delimiters_reduce(s: str) -> bool:
    prev = None
    while prev != s:
        prev, s = s, s.replace("()", "").replace("[]", "").replace("{}", "")
    return s == ""


def random_input(rng: random.Random) -> dict[str, str]:
    return {"s": "".join(rng.choice("()[]{}") for _ in range(rng.randint(0, 8)))}
