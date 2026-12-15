"""Turn display text with technical notation into speech-ready text.

Scripts keep two texts: what the app shows (`text`, may say O(n log n) or -1) and what the
voice reads (`spoken`). A group with "auto_spoken": true gets `spoken` from to_spoken(text)
for every turn that does not set it by hand. Rules are deliberately small and predictable;
anything they cannot say well is still caught by the loader's notation check.
"""

from __future__ import annotations

import re

_BIG_O = re.compile(r"\bO\(([^()]*)\)")
_TERMS: list[tuple[str, str]] = [
    (r"\bn\s*log\s*n\b", "n log n"),
    (r"\blog\s*n\b", "log n"),
    (r"\^2\b|²", " squared"),
    (r"\^3\b|³", " cubed"),
    (r"2\^n\b", "two to the n"),
    (r"\s*\*\s*", " times "),
    (r"\s*\+\s*", " plus "),
]
_OPERATORS: list[tuple[str, str]] = [
    (r"\s*<=\s*", " less than or equal to "),
    (r"\s*>=\s*", " greater than or equal to "),
    (r"\s*==\s*", " equals "),
    (r"\s*!=\s*", " is not equal to "),
]
_SMALL = {"0": "zero", "1": "one", "2": "two", "3": "three", "4": "four", "5": "five", "6": "six",
          "7": "seven", "8": "eight", "9": "nine", "10": "ten"}


def _big_o(match: re.Match[str]) -> str:
    inner = match.group(1).strip()
    if inner in _SMALL:
        inner = _SMALL[inner]
    for pat, rep in _TERMS:
        inner = re.sub(pat, rep, inner)
    inner = re.sub(r"\s+", " ", inner).strip()
    return f"big O of {inner}"


def to_spoken(text: str) -> str:
    out = _BIG_O.sub(_big_o, text)
    out = re.sub(r"(?<![\w])-(\d+)", lambda m: "minus " + _SMALL.get(m.group(1), m.group(1)), out)
    for pat, rep in _OPERATORS:
        out = re.sub(pat, rep, out)
    return re.sub(r"[ \t]+", " ", out).strip()
