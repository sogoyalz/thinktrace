"""Reading a sentence for what it says about its things, not for which words it has.

A pattern is a short line such as "{check} .. before .. {store}". It asks for ideas in an order and
near each other, so "I check before I store" fits it and "I store before I check" does not, and
neither does a list of the same words.

- "{name}" stands for the ways to say one idea (VOCABULARY);
- ".." is a gap of up to eight words inside one sentence;
- "..." is a gap of up to twenty-five words that may reach into the next sentence;
- everything else is a regular expression over plain words with single spaces between them.

Misspelled words are read as the word of the vocabulary they are one slip away from.
"""

from __future__ import annotations

import re
from functools import lru_cache

VOCABULARY: dict[str, str] = {
    "map": r"(?:hash ?(?:maps?|tables?)|dict(?:ionary|ionaries|s)?|maps?|lookup tables?)",
    "set": r"(?:hash ?sets?|sets?)",
    "seen": r"(?:hash ?(?:maps?|tables?|sets?)|dict(?:ionary|s)?|maps?|sets?|lookup tables?|memory)",
    "store": r"(?:stor(?:e|es|ed|ing)|put(?:s|ting)?|add(?:s|ed|ing)?|insert(?:s|ed|ing)?|sav(?:e|es|ed|ing)|"
    r"remember(?:s|ed|ing)?|record(?:s|ed|ing)?|keep(?:s|ing)?|kept|writ(?:e|es|ing) down|writ(?:e|es)|note|insertion)",
    "check": r"(?:check(?:s|ed|ing)?|look(?:s|ed|ing)?(?: it| them| that)? up|look(?:s|ed|ing)? for|look(?:s|ed|ing)?|"
    r"search(?:es|ed|ing)?|ask(?:s|ed|ing)?|find(?:s|ing)?|test(?:s|ed|ing)?|see if|lookups?|compar(?:e|es|ed|ing))",
    "partner": r"(?:complements?|partners?|target minus|other (?:number|half|one|value)|(?:number|value|one|what) (?:that |which |i )?"
    r"(?:would |will )?(?:completes?|need(?:ed|s)?|is missing|missing)|rest of the target|first (?:number|one|value)|earlier (?:one|number|value)|match)",
    "value": r"(?:values?|numbers?|elements?|items?|entr(?:y|ies)|integers?|one|it|that|this|something)",
    "every": r"(?:every|each|all|any)",
    "once": r"(?:once|one time|a single time|at most once|only once|exactly once|one pass|a single pass)",
    "already": r"(?:already|before|earlier|previously|by then|by the time|seen)",
    "because": r"(?:because|since|as|so|therefore|which means|that means|that way|hence|thus)",
    "itself": r"(?:itself|with itself|the same (?:element|index|position|number|value|one)|twice|own (?:partner|complement))",
    "not": r"(?:not|never|no|cannot|nothing|none|without|can not)",
    "smaller": r"(?:smaller|less|lower|below|under|too small|small)",
    "larger": r"(?:larger|bigger|greater|higher|above|over|too large|too big|large|big)",
    "min": r"(?:minimum|min|smallest|least|lowest)",
    "max": r"(?:maximum|max|largest|biggest|greatest|longest|highest|deeper|larger|bigger)",
    "node": r"(?:nodes?|cells?|elements?|items?|vertices|vertex)",
    "left": r"(?:left(?: (?:child|side|subtree|half|part|one|pointer|edge|end))?|lo|low|start)",
    "right": r"(?:right(?: (?:child|side|subtree|half|part|one|pointer|edge|end))?|hi|high)",
    "sorted": r"(?:sorted|in (?:normal |sorted |ascending |increasing |non-decreasing )?order|ordered|ascending|increasing)",
    "stack": r"(?:stacks?)",
    "queue": r"(?:queues?|deques?|line)",
    "heap": r"(?:heaps?|priority queues?)",
    "bracket": r"(?:brackets?|parenthes[ie]s|openers?|closers?|openings?|closings?|one|ones)",
    "move": r"(?:mov(?:e|es|ed|ing)|go(?:es|ing)?|jump(?:s|ed|ing)?|shift(?:s|ed|ing)?|advanc(?:e|es|ing)|set(?:s|ting)?|slid(?:e|es|ing)|"
    r"shr(?:ink|inks|inking))",
    "drop": r"(?:drop(?:s|ped|ping)?|remov(?:e|es|ed|ing)|pop(?:s|ped|ping)?|discard(?:s|ed|ing)?|throw(?:s|ing)?|delet(?:e|es|ed|ing)|"
    r"forget|evict(?:s|ed|ing)?|take (?:it |them )?(?:out|off|away)|kick out|cut)",
    "visit": r"(?:visit(?:s|ed|ing)?|reach(?:es|ed|ing)?|process(?:es|ed|ing)?|touch(?:es|ed|ing)?|see|seen|handl(?:e|es|ed|ing)|"
    r"queued|enqueued|added|pushed|marked?)",
    "constant": r"(?:o\(1\)|constant)",
    "linear": r"(?:o\((?:n|m|v|amount|len\(\w+\))\)|linear)",
    "log": r"(?:o\(log\(?n\)?\)|logarithmic|log n)",
    "square": r"(?:o\(n(?:\^2|2|\*\*2|\*n|\u00b2|squared)\)|quadratic|n squared)",
}

GAPS = {"..": r"(?: [^ .]+){0,8}", "...": r"(?: [^ ]+){0,25}"}

_SHORT = (
    (r"\bcan't\b", "cannot"),
    (r"\bwon't\b", "will not"),
    (r"n't\b", " not"),
    (r"'ll\b", " will"),
    (r"'ve\b", " have"),
    (r"'re\b", " are"),
    (r"\bi'm\b", "i am"),
    (r"\bi'd\b", "i would"),
    (r"\b(it|that|there|what|he|she|who|here)'s\b", r"\1 is"),
    (r"\blet's\b", "let us"),
    (r"'s\b", ""),
    # A reason and not the next step: "I keep it in a map, because then I can look it up".
    (r"\b(because|since) then\b", r"\1"),
    # Fillers of speech and thought: they say nothing, and stand between things that belong together.
    (r"\b(?:um+|uh+|er+|erm|like,|you know,?|basically,?|well,|okay,?|ok,?)(?= |$)", " "),
)
# Words worth mending when they are misspelled.
_KNOWN = sorted(
    # A stem and its endings, as in "compar(?:e|es|ed|ing)", are no words.
    {word for ways in VOCABULARY.values() for word in re.findall(r"[a-z]{5,}", re.sub(r"[a-z]+\([^()]*\)", "", ways))}
    | set(
        "already before because value values number numbers check checked every bracket brackets stack queue empty "
        "sorted search binary level children subtree interval intervals overlap smaller larger pointer pointers middle "
        "target letters letter character characters product prefix suffix visited island neighbour neighbours course "
        "courses prerequisite recursion recursive memory length window position previous current reverse opening closing "
        "compare compared delete remove minimum maximum element elements duplicate duplicates complement dictionary constant linear quadratic".split()
    )
)
# Right as they are, though close to a word above.
_LEAVE = frozenset(
    "store stored story there their these those three where which while whole short start state stage shore score "
    "space spare share shape about above after again along among other others order orders under until using usual "
    "never seven every even ever levels numbered valued sorting sorter search searched value valuable checks "
    "remove removed proved moved loved prove marks marked makes large larger largest smaller smallest small "
    "count counts counter court final finally binary primary covers cover lower lowest upper number remember "
    "member members letter better latter later layer matter course source force height weight right might light "
    "night eight fight table tables stable cable unable stack slack track queue queen heaps helps hashes "
    "opening closing opener closer closes closed close opens empty amount mount points point pointer printer "
    "last mins minute internal internals coarse singly precious math market forged tablets "
    "pairs pair parts part paths path passes passed parent parents tokens reach reached teach beach".split()
)


def _one_slip(word: str) -> str | None:
    """The known word that is one letter more, less or other, or two neighbours swapped, away."""
    if len(word) < 4 or word in _LEAVE:
        return None
    for known in _KNOWN:
        # Another ending is another form of the word, and no slip.
        if word[:-1] in (known, known[:-1]) or word in (known[:-1], f"{known}es"):
            return None
    for known in _KNOWN:
        if abs(len(known) - len(word)) > 1 or known[0] != word[0]:
            continue
        if _near(word, known):
            return known
    return None


def _near(a: str, b: str) -> bool:
    if len(a) == len(b):
        off = [i for i in range(len(a)) if a[i] != b[i]]
        return (len(off) == 1 and len(a) >= 6) or (
            len(off) == 2 and off[1] == off[0] + 1 and a[off[0]] == b[off[1]] and a[off[1]] == b[off[0]]
        )
    if len(a) > len(b):
        a, b = b, a
    return any(b[:i] + b[i + 1 :] == a for i in range(len(b)))


_CACHE = lru_cache(maxsize=20_000)
_mend = _CACHE(_one_slip)


@lru_cache(maxsize=4096)
def plain(text: str) -> str:
    """The sentence as plain words with single spaces, commas and stops as words of their own."""
    text = text.lower().replace("\u2019", "'").replace("`", "")
    for found, instead in _SHORT:
        text = re.sub(found, instead, text)
    text = re.sub(r"\bo ?\( ?([^()]*(?:\([^()]*\))?[^()]*)\)", lambda m: f"o({m[1].replace(' ', '')})", text)
    text = re.sub(r"(?<=\w) - (?=\d)", "-", text)
    text = re.sub(r"(?<=[a-z])[-.](?=[a-z])", " ", text)
    text = re.sub(r"[,;:]| [-\u2013\u2014] ", " , ", text)
    text = re.sub(r"[.!?]+(?=\s|$)", " . ", text)
    text = re.sub(r"[\"\[\]{}]", " ", text)
    words = [_mend(word) or word if word.isalpha() else word for word in text.split()]
    return " ".join(words)


def _parts(line: str) -> list[str]:
    """The pattern's parts: what stands between spaces outside of brackets."""
    parts, depth, escaped = [""], 0, False
    line = re.sub(r"([)}][?*]?)(\.\.\.?)(?= |$)", r"\1 \2", line)
    for at, sign in enumerate(line):
        if escaped or sign == "\\":
            escaped = not escaped
        elif sign in "()":
            depth += 1 if sign == "(" else -1
        # In "max ?{heap}" the space itself may be missing.
        if sign == " " and depth == 0 and line[at + 1 : at + 2] != "?":
            parts.append("")
        else:
            parts[-1] += sign
    return [part for part in parts if part]


def _is_optional(part: str) -> bool:
    """One pair of brackets around all of it, with "?" or "*" behind."""
    if not part.startswith("(") or part[-2:] not in (")?", ")*"):
        return False
    depth = 0
    for at, sign in enumerate(part):
        depth += (sign == "(") - (sign == ")")
        if depth == 0:
            return at == len(part) - 2
    return False


@lru_cache(maxsize=4096)
def pattern(line: str) -> re.Pattern[str]:
    """The pattern as a regular expression over words that each have a space before them."""
    unknown = [name for name in re.findall(r"\{([a-z_]+)\}", line) if name not in VOCABULARY]
    if unknown:
        raise ValueError(f"no such idea: {unknown} in {line!r}")
    # Hyphens between words are spaces in plain text too.
    parts = _parts(re.sub(r"\[ -\]\??|(?<=[a-z])-(?=[a-z])", " ", line.replace("[ -]?", " ?").replace("-?", " ?")))
    # A gap or an optional part at either end asks for nothing.
    while parts and (parts[-1] in GAPS or _is_optional(parts[-1])):
        parts.pop()
    while parts and (parts[0] in GAPS or _is_optional(parts[0])):
        parts.pop(0)
    made = ""
    for at, part in enumerate(parts):
        if part in GAPS:
            if at + 1 < len(parts) and parts[at + 1] in GAPS:
                continue
            made += GAPS[part]
            continue
        optional = _is_optional(part)
        body, sign = (part[:-1], part[-1]) if optional else (part, "")
        body = re.sub(r" (?=[|)])", "", body)
        body = re.sub(r"\{([a-z_]+)\}", lambda m: VOCABULARY[m[1]], body)
        # "equal" is also "equals", "match" also "matches".
        body = re.sub(r"(?<![\\\w])([a-z]{4,})(?![\w?*\\(\[+])", r"\1(?:e?s)?", body)
        made += f"(?: (?:{body})(?= |$)){sign}"
    return re.compile(made)


def says(line: str, words: str) -> bool:
    """Whether plain words fit the pattern."""
    return pattern(line).search(f" {words}") is not None


_TURNED_ROUND = re.compile(
    r" (?:is|are|was|were|has|have|had|does|do|did|be) (?:not|never)\b(?! (?:only|just|chang\w*|differ\w*|matter\w*))"
)
_ASKS_FOR_NOT = re.compile(r"not|never|\bno\b|\bnone\b|nothing|cannot|without")


def turns_round(line: str, words: str) -> bool:
    """The words fit, with a "not" in between that the pattern has no place for."""
    found = pattern(line).search(f" {words}")
    return found is not None and _ASKS_FOR_NOT.search(line) is None and _TURNED_ROUND.search(found[0]) is not None


# --- how something is said ---------------------------------------------------------------------

_DENIED = re.compile(
    r"\bit is (?:not true|false|wrong|not the case|untrue) that\b|\b(?:is|that is) (?:not true|wrong|false)\b|"
    r"\bi (?:do|did|would|will|am|have) not (?:(?!just|only)\w+ )?(?:think|thinking|believe|use|used|using|do|doing|say|know|see|want|plan|check|store|need to)\b|"
    r"\bi (?:never|cannot) (?:use|check|store|say|see|explain)\b|\bi disagree\b"
)
_UNSURE = re.compile(
    r"\b(?:maybe|perhaps|not (?:really |quite |entirely |totally |honestly )?sure|no idea|i guess|i am guessing|just guessing|"
    r"a guess|i have no clue|do not know why|cannot explain|i forgot|do not remember|who knows|might be something|unsure)\b|, i (?:think|believe|suppose) \.?$|\bno idea\b"
)


def denies(words: str) -> bool:
    return _DENIED.search(words) is not None


def is_unsure(words: str) -> bool:
    return _UNSURE.search(words) is not None


_VERBS = re.compile(
    r"\b(?:is|are|was|were|be|has|have|had|do|does|can|cannot|will|would|must|should|means?|keeps?|stores?|holds?|"
    r"gives?|takes?|makes?|goes|go|costs?|needs?|uses?|works?|runs?|returns?|checks?|looks?|finds?|puts?|adds?|"
    r"moves?|compares?|removes?|counts?|visits?|grows?|depends?|stays?|gets?|becomes?|starts?|ends?|pops?|push|pushes|"
    r"sorts?|appends?|reads?|marks?|starts?|walks?|loops?|drops?|sends?|creates?|allows?|lets?|contains?|"
    r"points?|leaves?|lies|lie|repeats?|stops?|say|says|see|try|swap|swaps|merge|split|test|assume|want|think|"
    r"updates?|inserts?|deletes?|computes?|multiply|multiplies|divides?|reverses?|follows?|happens?|exists?|"
    r"scans?|tracks?|halves|doubles|shrinks?|slides?|spreads?|fills?|records?|remembers?|continues?|fails?|breaks?)\b"
)


def is_word_list(text: str) -> bool:
    """Names of things in a row, with nothing said about any of them: "Hash map, O(n), lookup."."""
    words = plain(text)
    parts = [part.split() for part in re.split(r"[,.]", words) if part.strip()]
    tokens = [word for part in parts for word in part]
    if len(tokens) < 3 or (len(parts) == 1 and re.search(r"\b(?:plus|times|log|o\(.*)\b", words)):
        return False
    # In a list, "lookup" and "test" are things. A verb needs something before or after it.
    says_something = any(_VERBS.search(" ".join(part)) for part in parts if len(part) >= 3)
    short = sum(len(part) <= 3 for part in parts)
    if len(parts) >= 3 and not says_something and short * 4 >= len(parts) * 3:
        return True
    return len(parts) == 1 and len(tokens) >= 5 and _VERBS.search(words) is None and not _FUNCTION.search(words)


_FUNCTION = re.compile(r"\b(?:the|a|an|to|of|in|it|then|so|because|if|when|that|and|for|from|with|by|at|on|i|my|we)\b")
