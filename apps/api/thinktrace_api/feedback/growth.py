"""How fast a cost formula grows: "n log n", "(m+n) log(m+n)", "n^2 k", "2^n".

The letters do not matter: O(k), O(V + E) and O(rows * cols) are all linear in the size of the
input they name, while O(n * n) is quadratic. A formula that cannot be read is "unknown", never
a guess, because feedback must not praise or doubt a cost it did not understand.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

UNKNOWN = "unknown"

_NAMES = {
    (0.0, 0): "constant",
    (0.0, 1): "logarithmic",
    (0.5, 0): "square root",
    (1.0, 0): "linear",
    (1.0, 1): "n log n",
    (2.0, 0): "quadratic",
    (2.0, 1): "n squared log n",
    (3.0, 0): "cubic",
}
_TOKEN = re.compile(r"\d+(?:\.\d+)?|[a-z]+|[-+*/^!(),]")
_POWER = re.compile(r"\d{1,2}(?:\.\d{1,3})?")  # a larger power is a typing mistake, or a trick
# Words that say what a letter stands for and change nothing: "number of nodes", "len(nums)".
_FILLERS = frozenset({"the", "of", "number", "length", "len", "size", "total", "count", "each", "per"})
_REWRITES = (
    ("**", "^"),
    ("²", "^2"),
    ("³", "^3"),
    ("ⁿ", "^n"),
    ("·", "*"),
    ("×", "*"),
    ("√", " sqrt "),
    ("_", " "),
    ("|", " "),
)
_PHRASES = (
    (r"\b(?:alpha|\u03b1)\s*\(\s*\w+\s*\)|\u03b1", "1"),  # inverse Ackermann: never above five
    (r"\bsquare root\b", "sqrt"),
    (r"\bto the (?:power (?:of )?)?", "^"),
    (r"\bsquared\b", "^2"),
    (r"\bcubed\b", "^3"),
    (r"\bfactorial\b", "!"),
    (r"\btimes\b", "*"),
    (r"\b(?:plus|and)\b", "+"),
    (r"\bconstant\b", "1"),
    (r"(?<=[a-z0-9])log(?![a-z]{2})", " log"),  # nlogn
    (r"\b(log|lg|ln)(?:_?2|10)?(?=[a-z]?\b)", "log "),  # logn, lg n, log2(n)
)


class _Unreadable(ValueError):
    pass


@dataclass(frozen=True)
class _Growth:
    factorial: bool = False
    exponential: bool = False
    powers: dict[str, float] = field(default_factory=dict)
    logs: int = 0

    @property
    def degree(self) -> float:
        return max(self.powers.values(), default=0.0)

    @property
    def rank(self) -> tuple[bool, bool, float, int]:
        return (self.factorial, self.exponential, self.degree, self.logs)

    @property
    def plain(self) -> bool:
        return not self.factorial and not self.exponential

    def times(self, other: _Growth) -> _Growth:
        powers = dict(self.powers)
        for name, power in other.powers.items():
            powers[name] = powers.get(name, 0.0) + power
        return _Growth(
            self.factorial or other.factorial,
            self.exponential or other.exponential,
            powers,
            self.logs + other.logs,
        )

    def to_the(self, power: float) -> _Growth:
        logs = self.logs * power
        if logs != int(logs):
            raise _Unreadable
        powers = {name: own * power for name, own in self.powers.items()}
        return _Growth(self.factorial, self.exponential, powers, int(logs))


_ONE = _Growth()


class _Reader:
    """expression = term (+ term)*; term = factor (* factor)*, where the * may be left out."""

    def __init__(self, tokens: list[str]) -> None:
        self.tokens = tokens
        self.at = 0

    @property
    def next(self) -> str:
        return self.tokens[self.at] if self.at < len(self.tokens) else ""

    def take(self) -> str:
        token = self.next
        self.at += 1
        return token

    def expression(self) -> _Growth:
        largest = self.term()
        while self.next in ("+", "-", ",") and self.next:
            self.take()
            largest = max(largest, self.term(), key=lambda g: g.rank)
        return largest

    def term(self) -> _Growth:
        product = self.factor()
        while self.next and self.next not in "+-,)":
            if self.next == "*":
                self.take()
            elif self.next == "/":
                self.take()
                if self.factor().rank != _ONE.rank:  # n / 2 is linear; n / k is not for us to say
                    raise _Unreadable
                continue
            product = product.times(self.factor())
        return product

    def factor(self) -> _Growth:
        part = self.take()
        if part == "log":
            power = self.number_after_caret()
            inner = self.factor()
            if inner.exponential or inner.factorial or (inner.logs and not inner.degree):
                raise _Unreadable
            return _Growth(logs=power) if inner.degree else _ONE
        if part == "sqrt":
            return self.factor().to_the(0.5)
        if part in ("min", "max"):
            return self.factor()
        if part == "(":
            base, number = self.expression(), None
            if self.take() != ")":
                raise _Unreadable
        elif re.fullmatch(r"\d+(?:\.\d+)?", part):
            base, number = _ONE, float(part)
        elif part.isalpha():
            # "nn" is n times n; any other run of letters, like "nk" or "rows", is one size.
            base = _Growth(powers={part[0]: 2.0} if re.fullmatch(r"(\w)\1", part) else {part: 1.0})
            number = None
        else:
            raise _Unreadable
        if self.next == "!":
            self.take()
            return _Growth(factorial=True) if base.degree else base
        if self.next == "^":
            self.take()
            return self.raised(base, number)
        return base

    def number_after_caret(self) -> int:
        if self.next != "^":
            return 1
        self.take()
        token = self.take()
        if not _POWER.fullmatch(token) or not token.isdigit():
            raise _Unreadable
        return int(token)

    def raised(self, base: _Growth, number: float | None) -> _Growth:
        start = self.at
        exponent = self.factor()
        if exponent.rank == _ONE.rank:
            said = "".join(self.tokens[start : self.at]).strip("()")
            if not _POWER.fullmatch(said):
                raise _Unreadable
            return base.to_the(float(said))
        if number is not None and number <= 1:
            return _ONE
        if not exponent.plain or not exponent.degree:  # 2^(log n) is linear, not exponential
            raise _Unreadable
        return _Growth(exponential=True)


def growth_of(formula: str) -> str:
    """The kind of growth, such as "linear", "n log n" or "cubic", or "unknown"."""
    text = formula.lower()
    for old, new in _REWRITES:
        text = text.replace(old, new)
    for pattern, new in _PHRASES:
        text = re.sub(pattern, new, text)
    if re.sub(r"\s+", "", text) != "".join(_TOKEN.findall(text)):
        return UNKNOWN  # a sign this reader does not know
    if "choose" in text:
        return UNKNOWN
    tokens = [token for token in _TOKEN.findall(text) if token not in _FILLERS]
    reader = _Reader(tokens)
    try:
        growth = reader.expression()
    except (ValueError, OverflowError, RecursionError):
        return UNKNOWN
    if reader.next:
        return UNKNOWN
    if growth.factorial:
        return "factorial"
    if growth.exponential:
        return "exponential"
    return _NAMES.get((growth.degree, growth.logs), UNKNOWN)
