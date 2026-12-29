"""How much work a sentence describes, whatever cost it names.

"I compare every number with every other number, which is linear" names one cost and describes
another. The description is what counts: this reads it, so that a cost is only ever called fitting
when the reason given for it leads there. A sentence that describes no amount of work gives nothing.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

from thinktrace_api.feedback.reading import plain, says

ORDER = ("constant", "logarithmic", "linear", "n log n", "quadratic", "exponential")

_GO = (
    r"(go|goes|going|loop\w*|walk\w*|scan\w*|run\w*|look\w*|check\w*|compar\w*|iterat\w*|search\w*|visit\w*|stepp\w*|"
    r"mov\w*|read\w*|touch\w*|pass\w*|count\w*|multipl\w*|try|tries|trying)"
)
_THING = r"(node|element|number|value|character|letter|item|entry|stair|request|bracket|cell|course|word|interval|amount|digit)"
_ALL = r"(every|each|all|entire|whole|rest|complete)"
_CUES: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "exponential",
        (
            r"{all} (possible)? (combinations?|subsets?|possibilities)",
            r"(naive|plain|simple|pure) recurs\w*",
            r"recurs\w* .. (without|no|not) .. (memo\w*|cach\w*|stor\w*|remember\w*)",
            r"(re-?comput\w*|re-?calculat\w*|repeat\w*) .. (same|small\w*) .. (cases|calls|amounts|answers|results|stairs|subproblems)",
            r"calls? itself (twice|two times|2 times)",
            r"(2\^n|two to the n|2 to the n|2\*\*n) .. (subsets|combinations|calls|leaves|ways)",
            r"(in or out|included? or not|take it or leave it|doubles|times two) .. (each|every|n|per|for)?",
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
            r"(for|at|from) (every|each) .. {go} .. (all|entire|whole|rest|again|others?|earlier|later|end of)",
            r"{go} .. (all|entire|whole|rest|end of|second|other|list|array) .. (again )?.. for (every|each)",
            r"(each|every) .. {go} .. (all|entire|whole|rest) .. (list|others?|again|grid|array|string)",
            r"(start|begin)\w* .. (at|from) (every|each) .. {go}? .. (until|stop|till|end)",
            r"(each|every) (round|pass|step) .. (copies|rebuilds|scans|copy)",
        ),
    ),
    (
        "n log n",
        (
            r"(sort|sorts|sorting|sorted) .. (it|both|them|first|the|a|copy|each|every|by|words?|strings?|list|numbers|values)?",
        ),
    ),
    (
        "linear",
        (
            r"{go} .. (over|through|along|down) .. (the|entire|whole|all|every|each)? .. (list|stack|string|array|tree|entries|elements|values|nodes|grid|once)",
            r"{go} .. (all|entire|whole|every|each) .. (stack|list|entries|elements|values|nodes|numbers|items|string|array|tree)",
            r"(one by one|one at a time|one after another)",
            r"{go} .. (left|back|right|along|forward|down) .. (to|until|over|through|one)",
            r"(every|each|per) {thing} .. (one|a|single|constant|at most|only) .. (step|lookup|insert|push|pop|check|move|comparison|operation|time)",
            r"(every|each) (step|move|comparison|round) .. (attach\w*|takes?|throws? away|drops?|removes?|writes?|closes?|moves?) .. (one|a|single)",
            r"(at most|only|exactly|about|in all|just) n",
            r"(n|m) (steps?|times|nodes|numbers|moves)",
            r"(not|never) .. (twice|again|more than once|two times)",
            r"{all} .. (coins?|prerequisites?|edges?|neighbou?rs?)",
            r"(counting|count) .. (is|are|the|every|each|all|numbers|values|letters)",
            r"(only|both|ever) .. (go|goes|move|moves) .. forward",
            r"(within|in) one (trip|lap|round|turn)",
            r"(once|one pass|single pass|one scan|one step per|at most once|only once|two passes|both passes)",
            r"{go} .. (until|till) .. (find|end|break|first|reach)",
            r"(every|each) {thing} .. (is|gets|once|visited|handled|computed)",
        ),
    ),
    (
        "logarithmic",
        (
            r"(half|halving|halves|halve|cut|cuts) .. (range|list|left|remains|rest|search) .. (in two|half|away|gone|each|every)?",
            r"(half|halves|halve|halved|halving|cut in two|cuts .. in two|divided? by two|split\w* .. (?:half|two)) .. (each|every|time|step|range|list|away|gone)?",
            r"(each|every) .. (cuts?|throws?|drops?|removes?|halves|discards?) .. (half|two)?",
        ),
    ),
    (
        "constant",
        (
            r"(only|just) .. (touch\w*|chang\w*|look\w*|mov\w*|read\w*|relink\w*|updat\w*) .. (top|few|two|its|pointers?|neighbou?rs?|links?|one|last)",
            r"(directly|straight away|right away|no search\w*|not search\w*|without (searching|scanning|looking))",
            r"(few|fixed number of|two|constant number of|handful of) .. (pointers?|links?|steps?|operations?|changes)",
        ),
    ),
)
_FILLED = tuple(
    (cost, tuple(line.replace("{all}", _ALL).replace("{go}", _GO).replace("{thing}", _THING) for line in lines))
    for cost, lines in _CUES
)
# The work is described to say that it is not done, or that it is another way's.
_NOT_THIS = (
    r"(instead of|rather than|without|avoid\w*|not have to|no need to|not need to|already sorted|is sorted|are sorted|"
    r"sorted (?:list|lists|input|array|order|half|part)|would|brute force|would be|not (?:sort|check|compare|try|go|look|visit|scan)\w*(?!.* twice))"
)
# Loops that stand side by side do not multiply.
_SIDE_BY_SIDE = (
    r"(two|both|three|separate) .. (loops?|passes|scans|walks) .. (one after the other|after each other|after another|in a row|separate\w*)",
    r"separate (loops?|passes)",
    r"one after the other",
)


def described(text: str, *, also_ruled_out: bool = False) -> str | None:
    """The largest amount of work that the sentence describes, or None. Work that the sentence only
    names to turn it down counts when `also_ruled_out` is set: its cost is explained all the same."""
    words = re.sub(r"\blog n\b", "logn", plain(text))
    if not also_ruled_out and says(_NOT_THIS, words):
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


def more_than_halving(text: str, costs: Sequence[str]) -> bool:
    """Only halving is described, and a larger cost is named."""
    return described(text) == "logarithmic" and bool(costs) and all(c in ORDER[2:] for c in costs)


def side_by_side_multiplied(text: str, costs: Sequence[str]) -> bool:
    """Loops one after the other, with the cost of loops inside each other."""
    words = plain(text)
    return "quadratic" in costs and any(says(line, words) for line in _SIDE_BY_SIDE) and not says(_NOT_THIS, words)
