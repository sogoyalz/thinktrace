"""How much work a sentence describes, whatever cost it names.

"I compare every number with every other number, which is linear" names one cost and describes
another. The description is what counts: this reads it, so that a cost is only ever called fitting
when the reason given for it leads there. A sentence that describes no amount of work gives nothing.
"""

from __future__ import annotations

from collections.abc import Sequence

from thinktrace_api.feedback.reading import plain, says

ORDER = ("constant", "logarithmic", "linear", "n log n", "quadratic", "exponential")

_GO = (
    r"(go|goes|going|loop\w*|walk\w*|scan\w*|run\w*|look\w*|check\w*|compar\w*|iterat\w*|search\w*|visit\w*|step\w*|"
    r"mov\w*|read\w*|touch\w*|pass\w*|count\w*|multipl\w*|try|tries|trying)"
)
_ALL = r"(every|each|all|entire|whole|rest|complete)"
_CUES: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "exponential",
        (
            r"{all} .. (combinations|subsets|possibilities|ways)",
            r"(naive|plain|simple|pure) recurs\w*",
            r"recurs\w* .. (without|no|not) .. (memo\w*|cach\w*|stor\w*|remember\w*)",
            r"calls itself twice",
        ),
    ),
    (
        "quadratic",
        (
            r"{all} .. {go} .. {all} (single)? (other|others|of the others|remaining|earlier|later|second|value|number|element|node|one|list)",
            r"{all} .. (with|against|to) .. (every|each|all) .. (other|others|rest|remaining|earlier|later|node|element|number|value)",
            r"for (every|each) .. {go} .. (over|through|at) .. (the)? (all|entire|whole|rest|every|other|second|array|list)",
            r"(every|each|all) (possible)? pairs?",
            r"nested loops?",
        ),
    ),
    ("n log n", (r"(sort|sorts|sorting|sorted) .. (it|both|them|first|the|a|copy|by|words?|strings?|list|numbers|values)?",)),
    (
        "linear",
        (
            r"{go} .. (over|through|along|down) .. (the|entire|whole|all|every|each)? .. (list|stack|string|array|tree|entries|elements|values|nodes|grid|once)",
            r"{go} .. (all|entire|whole|every|each) .. (stack|list|entries|elements|values|nodes|numbers|items|string|array|tree)",
            r"(one by one|one at a time|one after another)",
            r"(once|one pass|single pass|one scan|one step per|at most once|only once|two passes|both passes)",
            r"{go} .. (until|till) .. (find|end|break|first|reach)",
            r"(every|each) (node|element|number|value|character|letter|item|entry|step|stair|request|bracket) .. (is|gets|once|visited|handled|computed)",
        ),
    ),
    (
        "logarithmic",
        (
            r"(half|halves|halve|halved|halving|cut in two|cuts .. in two|divided? by two|split\w* .. (?:half|two)) .. (each|every|time|step|range|list|away|gone)?",
            r"(each|every) .. (cuts?|throws?|drops?|removes?|halves|discards?) .. (half|two)?",
        ),
    ),
)
_FILLED = tuple(
    (cost, tuple(line.replace("{all}", _ALL).replace("{go}", _GO) for line in lines)) for cost, lines in _CUES
)
# The work is described to say that it is not done, or that it is another way's.
_NOT_THIS = (
    r"(instead of|rather than|without|avoid\w*|not have to|no need to|not need to|already sorted|is sorted|are sorted|"
    r"sorted (?:list|lists|input|array|order|half|part)|would|brute force|would be|not (?:sort|check|compare|try|go|look|visit|scan)\w*)"
)
# Loops that stand side by side do not multiply.
_SIDE_BY_SIDE = (
    r"(two|both|three|separate) .. (loops?|passes|scans|walks) .. (one after the other|after each other|after another|in a row|separate\w*)",
    r"separate (loops?|passes)",
    r"one after the other",
)


def described(text: str) -> str | None:
    """The largest amount of work that the sentence describes, or None."""
    words = plain(text)
    if says(_NOT_THIS, words):
        return None
    if any(says(line, words) for line in _SIDE_BY_SIDE):
        return "linear"
    return next((cost for cost, lines in _FILLED if any(says(line, words) for line in lines)), None)


def less_than_described(text: str, costs: Sequence[str]) -> str | None:
    """The work described, when the largest cost named is smaller than it."""
    work = described(text)
    named = [ORDER.index(cost) for cost in costs if cost in ORDER]
    if work is None or not named or len(named) < len(costs):
        return None
    return work if max(named) < ORDER.index(work) else None


def side_by_side_multiplied(text: str, costs: Sequence[str]) -> bool:
    """Loops one after the other, with the cost of loops inside each other."""
    words = plain(text)
    return "quadratic" in costs and any(says(line, words) for line in _SIDE_BY_SIDE) and not says(_NOT_THIS, words)
