"""Reference solution for balanced-delimiters: stack of unmatched openers."""

PAIRS = {")": "(", "]": "[", "}": "{"}


def balanced_delimiters(s: str) -> bool:
    stack: list[str] = []
    for ch in s:
        if ch in "([{":
            stack.append(ch)
        elif not stack or stack.pop() != PAIRS[ch]:
            return False
    return not stack
