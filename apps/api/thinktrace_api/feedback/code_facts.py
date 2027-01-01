"""What a learner's final code visibly does, to set beside what they said it does.

Only the shape of the code is read; it is never run here. A structure counts as there when
anything in the code could be it, so a mismatch is only reported when nothing could.
"""

from __future__ import annotations

import ast
import re
from collections.abc import Sequence

MAP, SET, HEAP, STACK, QUEUE, SORT = "a map", "a set", "a heap", "a stack", "a queue", "sorting"
# Not the call stack, which recursion uses by itself.
OWN_STACK = "a stack of your own"

_NAMES = {
    MAP: r"hash ?maps?|hash ?tables?|dictionar(?:y|ies)|dicts?|maps?",
    SET: r"(?:hash ?)?sets?",
    HEAP: r"heaps?|priority queues?",
    STACK: r"stacks?",
    QUEUE: r"(?<!priority )queues?|deques?",
}
_USES = (
    r"\b(?:use[sd]?|using|keeps?|kept|builds?|built|creates?|created|makes?|made|"
    # "I store every value in a dictionary", "I count the letters in a map".
    r"(?:store|put|save|add|push|count|collect|record|remember|track)(?:e?s)?\s+(?:[\w'-]+\s+){1,6}?(?:in|into|on|onto|to|with))"
    r"\s+(?:an?|the|my|one)\s+"
)
_SAYS = {
    what: re.compile(rf"{_USES}(?:(?!of\b|for\b|to\b)\w+ ){{0,2}}(?:{names})\b", re.I) for what, names in _NAMES.items()
}
_NAMES[OWN_STACK] = r"explicit stacks?|(?:my )?own stacks?|stacks? of my own"
_SAYS[OWN_STACK] = re.compile(
    rf"\b(?:use[sd]?|using|keeps?|kept|with)\s+(?:(?:an?|the)\s+)?(?:{_NAMES[OWN_STACK]})\b", re.I
)
_SAYS[SORT] = re.compile(r"\b(?:i(?:'ll| will| am going to)?|first,?|then) sort(?:ing)? (?:the|them|it|by|all)\b", re.I)
# "I could use", "instead of using", "a brute force would": talk about another way.
_MAYBE = re.compile(
    r"\b(could|would|might|may|if|instead|rather|avoid|without|not|never|no|don't|won't|another|alternative\w*|"
    r"brute|naive|baseline|first thought|or)\b|\?",
    re.IGNORECASE,
)
# "With a stack and no recursion" names what is not used, not another way.
_LEFT_OUT = re.compile(r"\b(?:no|without(?: any)?|instead of|rather than) recurs\w*", re.IGNORECASE)
# What takes more memory the more is put in, as it is named to the learner.
GROWING = {MAP: "a map", SET: "a set", QUEUE: "a queue", STACK: "a stack"}
# Fewer statements than this is a start, not an answer.
_LEAST = 3


def said_structures(texts: Sequence[str]) -> dict[str, int]:
    """The structures the learner says they use, each with the place of the first sentence."""
    said: dict[str, int] = {}
    for at, text in enumerate(texts):
        text = _LEFT_OUT.sub(" ", text)
        if _MAYBE.search(text) is None:
            for what, pattern in _SAYS.items():
                if pattern.search(text.replace("\u2019", "'")):
                    said.setdefault(what, at)
    return said


def structures_named(text: str) -> frozenset[str]:
    """The structures that a description of an approach mentions."""
    named = {what for what, names in _NAMES.items() if re.search(rf"\b(?:{names})\b", text, re.IGNORECASE)}
    return frozenset(named | ({SORT} if re.search(r"\bsort", text, re.IGNORECASE) else set()))


def structures_in(source: str, *, finished: bool = False) -> frozenset[str] | None:
    """The structures the code could be using, or None when it cannot be read or has hardly begun.
    Code that passed every test is `finished`, however short."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return None
    nodes = list(ast.walk(tree))
    if not finished and sum(isinstance(node, ast.stmt) for node in nodes) < _LEAST + 1:
        return None
    names = {n.id for n in nodes if isinstance(n, ast.Name)} | {n.attr for n in nodes if isinstance(n, ast.Attribute)}
    names |= {a.name.split(".")[-1] for n in nodes if isinstance(n, ast.Import | ast.ImportFrom) for a in n.names}
    functions = {n.name for n in nodes if isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef)}
    classes = " ".join(n.name for n in nodes if isinstance(n, ast.ClassDef)).lower()
    found = set()
    counts = any(
        isinstance(n, ast.BinOp) and isinstance(n.op, ast.Mult) and isinstance(n.left, ast.List) for n in nodes
    )
    if any(isinstance(n, ast.Dict | ast.DictComp) for n in nodes) or counts:
        found.add(MAP)  # [0] * 26 is a map from letters to counts
    if names & {"dict", "defaultdict", "Counter", "OrderedDict", "fromkeys", "lru_cache", "cache"}:
        found.add(MAP)
    if any(isinstance(n, ast.Set | ast.SetComp) for n in nodes) or names & {"set", "frozenset"} or MAP in found:
        found.add(SET)
    if any(name.startswith("heap") for name in names) or "heap" in classes or "PriorityQueue" in names:
        found.add(HEAP)
    calls_itself = bool(functions & names)
    if ({"append", "pop"} <= names) or "deque" in names or calls_itself or "stack" in classes:
        found.add(STACK)
    loops_on = any(isinstance(n, ast.While) for n in nodes) and not calls_itself
    if {"append", "pop"} <= names or "deque" in names or "stack" in classes or loops_on:
        found.add(OWN_STACK)
    if names & {"deque", "popleft", "Queue", "SimpleQueue"} or "pop" in names or "queue" in classes:
        found.add(QUEUE)
    if names & {"sorted", "sort", "insort", "bisect"} or HEAP in found:
        found.add(SORT)
    return frozenset(found)


def _runs_over(loop: ast.For) -> str | None:
    """The name of the list that a loop goes through from end to end, as far as that is certain."""
    over: ast.expr = loop.iter
    while isinstance(over, ast.Call) and isinstance(over.func, ast.Name) and over.args:
        if over.func.id not in {"range", "enumerate", "len"}:
            return None
        if over.func.id == "range" and len(over.args) > 2:
            return None
        over = over.args[-1]
    return over.id if isinstance(over, ast.Name) else None


def loops_over_itself(source: str) -> bool:
    """A for loop over a list inside a for loop over the same list, with no way out of the inner one."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return False
    for outer in ast.walk(tree):
        if not isinstance(outer, ast.For) or (name := _runs_over(outer)) is None:
            continue
        for inner in (n for part in outer.body for n in ast.walk(part)):
            if isinstance(inner, ast.For) and _runs_over(inner) == name:
                if not any(isinstance(n, ast.Break) for n in ast.walk(inner)):
                    return True
    return False


def goes_through_all(source: str) -> bool:
    """A for loop goes through a whole input from end to end, and nothing in the code halves or searches."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return False
    nodes = list(ast.walk(tree))
    names = {n.id for n in nodes if isinstance(n, ast.Name)} | {n.attr for n in nodes if isinstance(n, ast.Attribute)}
    if any(isinstance(n, ast.FloorDiv | ast.RShift | ast.Div) for n in nodes) or any("bisect" in n for n in names):
        return False
    given = {a.arg for n in nodes if isinstance(n, ast.FunctionDef) for a in n.args.args}
    return any(isinstance(n, ast.For) and _runs_over(n) in given for n in nodes)


def grows(source: str) -> bool:
    """The code keeps a map or a set, so its memory may grow with the input."""
    found = structures_in(source)
    if found is None:
        return False
    tree = ast.parse(source)
    return any(
        (isinstance(n, ast.Dict | ast.DictComp | ast.Set | ast.SetComp))
        or (
            isinstance(n, ast.Name)
            and n.id in {"dict", "set", "defaultdict", "Counter"}
            and isinstance(n.ctx, ast.Load)
        )
        for n in ast.walk(tree)
        if not (isinstance(n, ast.Dict) and n.keys)  # {")": "("} is a constant
    )
