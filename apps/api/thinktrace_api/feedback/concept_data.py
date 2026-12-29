"""What there is to explain about each problem, and what people often get wrong.

`how`: a way to solve it that works. `why`: a reason that it works, or `part`, half of one. Each has
patterns (reading.py) that ask for the relation, never for the words alone, and a question for when it
is missing. `wrong`: a misconception, with an input or a question that lets the learner see it for
themselves. No question may give the solution away.

Data of the rules, so RULES_REVISION goes up when it changes. tests/test_concepts.py holds every
concept to at least one sentence that has it and to sentences that only sound like it.

A pattern that starts with "! " rules the concept out for a sentence that fits it.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal

Kind = Literal["how", "why", "part"]


@dataclass(frozen=True)
class Concept:
    id: str
    kind: Kind
    # Follows "You explained".
    label: str
    patterns: tuple[str, ...]
    ask: str


@dataclass(frozen=True)
class Misconception:
    id: str
    # The rubric's criterion it belongs to.
    part: str
    patterns: tuple[str, ...]
    ask: str
    # With one of these in the sentence it is not meant that way.
    unless: tuple[str, ...] = ()


@dataclass(frozen=True)
class ProblemConcepts:
    concepts: tuple[Concept, ...]
    wrong: tuple[Misconception, ...] = ()


def how(name: str, label: str, *patterns: str, ask: str) -> Concept:
    return Concept(name, "how", label, patterns, ask)


def why(name: str, label: str, *patterns: str, ask: str) -> Concept:
    return Concept(name, "why", label, patterns, ask)


def part(name: str, label: str, *patterns: str, ask: str) -> Concept:
    return Concept(name, "part", label, patterns, ask)


def wrong(name: str, of: str, *patterns: str, ask: str, unless: tuple[str, ...] = ()) -> Misconception:
    return Misconception(name, of, patterns, ask, unless)


C, A, S = "correctness", "approach", "assumptions"

CONCEPTS: Mapping[str, ProblemConcepts] = {
    "pair-sum": ProblemConcepts(
        (
            how(
                "one-pass",
                "how one pass finds the partner of each number",
                r"(which|what|that) .. ({partner}|number) .. (needs?|missing|completes?) ... (check|look|ask|already|seen|notes|came by|see if)",
                r"{every} .. ... ({partner}|need\w*) ... ({already}|came by|walked past|met|visited|seen)",
                r"{check} .. ({partner}|target) .. (in|against) .. {seen}",
                r"{seen} ... {check} .. ({partner}|target)",
                r"({partner}|target) .. (is|was|has|have|been|are) .. ({already}|{seen})",
                r"({already} seen|walked past|went past|passed) ... {check} .. {partner}",
                r"{store} .. {seen} ... ({partner}|target)",
                ask="Take one number in the middle of the list. What do you do with it, step by step?",
            ),
            how(
                "all-pairs",
                "how every pair gets tried",
                r"({every}|all) .. (pairs?|combinations?)",
                r"(two|nested|double) .. loops?",
                r"{every} .. with {every} .. (after|other|later|behind)",
                ask="Which pairs does your plan try, and in what order?",
            ),
            why(
                "second-finds-first",
                "why no pair can be missed",
                r"(everything|every\w*|all|anything|whatever) .. (left|before|earlier|behind|passed) .. (is|are|was|has|been) .. (on|in|been) .. (list|{seen}|{store}|here)",
                r"(second|later|other half|whichever|comes? (?:second|last|later)) ... (first|earlier|other|partner|complement) ... "
                r"({already}|in the {seen}|stored|there|find|finds|found|be found)",
                r"(when|once|whenever|by the time) .. (second|later|last) .. (first|earlier|partner|complement|other) .. "
                r"({already}|in|stored|there)",
                r"({every} earlier|everything (?:before|earlier)|all .. before) .. (in|stored|inserted|added) ... "
                r"({partner}|pair|miss|missed|found|find)",
                r"(no|never|cannot) .. (pair|one) .. (miss|missed|slip|skipped|lost)",
                r"({every}|all) .. pairs? .. (tried|checked|looked at|compared) .. (so|cannot|no|never|if) .. (miss|missed|one|pair|exists?)",
                r"(try|tries|check|checks|compare) .. ({every}|all) .. pairs? .. (so|cannot|no|never|nothing) .. (miss|missed|one|pair|exists?)",
                ask="Suppose a valid pair exists. At which moment does your code find it, and why can it not miss it?",
            ),
            why(
                "check-first",
                "why you look before you store",
                r"(otherwise|or else|if i (?:did not|stored|inserted|added)) .. ... ({itself}|own partner)",
                r"({itself}) .. ... (that is why|so) .. ... ({check}) .. (first|before)",
                r"({check}) .. (before|first) .. ... ({itself}|earlier (?:position|index|one|value|number))",
                r"! (first .. {store}|{store} .. (and )?then .. {check}|{check} .. after .. {store}|{store} .. (first|before)) .. ({check}|{itself}|look)",
                r"{check} .. (first|before) .. ({store}|that) ... ({not}|avoids?|prevents?|stops?) .. ({itself}|reuse|used twice|match itself)",
                r"{check} .. ({partner}|first|before|map|dictionary|up) .. (then|before|only then|after that) .. {store} ... "
                r"({not}|avoids?|prevents?|stops?) .. ({itself}|reused?|used twice)",
                r"{store} .. (only |just )?after .. {check} ... ({not}|avoids?|prevents?|stops?) .. ({itself}|reused?|used twice)",
                r"({not}|avoids?|prevents?|stops?) .. ({itself}|reused?) ... {check} .. before .. {store}",
                ask="In which order do you look and store, and what could go wrong the other way round?",
            ),
        ),
        (
            wrong(
                "store-first",
                C,
                r"({store}|puts?) .. (first|before) .. (then |and then |and )?.. ({check}|{partner})",
                r"(first|before (?:i |we |the |looking|checking)) .. {store} .. (then|and then|before) .. ({check}|{partner})",
                r"{store} .. (it|them|number|value|element) .. (and |, )?(then|and then|afterwards|before) .. {check}",
                r"{store} .. before .. {check}",
                r"{check} .. after .. {store}",
                ask="Take the list 3, 1 and the target 6. Go through your steps in the order you gave: what comes back?",
                unless=(
                    r"{check} .. before .. {store}",
                    r"{check} .. (first|then) .. {store}",
                    r"(only then|after that|afterwards) .. {store}",
                    r"earlier|by then",
                ),
            ),
            wrong(
                "returns-values",
                C,
                r"returns? .. (two |the )(numbers|values)( themselves)?",
                ask="Read the last sentence of the problem again. What exactly has to be returned?",
                unless=(r"(index|indices|positions?|indexes|not)",),
            ),
            wrong(
                "sort-keeps-places",
                C,
                r"sort\w* .. (first)? .. ... (return|give|report|answer|use) .. (positions?|index\w*|indices|places?) .. (from|of|in) .. {sorted}",
                r"sort .. (two pointers|both ends) .. (return|index|indices|positions)",
                ask="After sorting, how do you get back to the positions in the list you were given?",
                unless=(r"(original|remember|keep|store|with (?:its|their)|pairs of)",),
            ),
        ),
    ),
    "duplicate-check": ProblemConcepts(
        (
            how(
                "seen-set",
                "how you notice a value for the second time",
                r"({store}|jot\w*|turn\w*|make) .. ... (one|value|number|it|size\w*|smaller) .. ... ({already}|notes|fewer|smaller|compare|twice)",
                r"count .. {every} .. ... (above|more than|over|greater than|at least) .. (one|1|two|2|once)",
                r"{check} .. (in|against) .. {seen} .. (before|then|first|,)",
                r"{seen} .. (of|with|for) .. {value} .. (seen|already|so far|visited|met|passed)",
                r"({already}|if .. is|whether) .. (in|inside) .. {seen} ... (return|true|repeat|duplicate|stop)",
                r"{store} .. {seen} ... {check}",
                r"{check} .. {seen} ... {store}",
                r"(length|size) of .. {set} .. (length|size|list|smaller|same|different)",
                ask="Take one number in the middle of the list. What do you do with it?",
            ),
            how(
                "sort-neighbours",
                "how sorting puts equal values side by side",
                r"sort .. ... (next to|neighbours?|adjacent|beside|side by side|consecutive|previous one|one before)",
                ask="After sorting, what do you compare with what?",
            ),
            how(
                "all-pairs",
                "how every pair gets compared",
                r"({every}|all) .. pairs?",
                r"(two|nested) loops?",
                ask="Which pairs do you compare?",
            ),
            why(
                "second-copy",
                "why a repeat is always noticed",
                r"(second|twice|again|repeated?|next copy|another copy|later copy) ... ({already}|first .. (?:in|there)|in (?:my|the) {seen})",
                r"(first|earlier) (copy|one|time|occurrence) .. ({already}|in|stored|there)",
                r"(reach|get to|end) .. (end|list) .. ... (nothing|no|never|none|every|all) .. (repeated?|twice|new|distinct|duplicates?|different)",
                r"(equal|same) values? .. (next to|neighbours?|adjacent|beside|side by side) .. (so|therefore|which)",
                r"{every} .. (value|number|one|element) .. (was|is) new",
                ask="Say a value is in the list twice. What is in your memory when the second copy arrives?",
            ),
        ),
        (
            wrong(
                "sums",
                C,
                r"sum of .. ... sum of .. ... (duplicate|distinct|equal)",
                ask="Try your rule on 1, 1, 2 and on 1, 2, 2, 5. What does it say?",
                unless=(r"(not|would)",),
            ),
            wrong(
                "store-first",
                C,
                r"{store} .. (it |them |number |value |element )?(to|in|into) .. {seen} .. (and then|then|first|before|afterwards|and) .. {check}",
                r"(first|before (?:i|we|checking|looking)) .. {store} .. (then|and then|before) .. {check}",
                r"{check} .. after .. {store}",
                ask="Take a list with only the number 5. Follow your steps in that order: what do you return?",
                unless=(r"{check} .. (before|then|first) .. {store}", r"by the time|already"),
            ),
            wrong(
                "sort-in-place",
                C,
                r"sort .. (in place|list itself|input itself|given list)",
                ask="May you change the list you were given? What does the problem say about it?",
                unless=(r"(copy|not|may|allowed|ask)",),
            ),
            wrong(
                "only-neighbours",
                C,
                r"only {check} .. (each|every) .. (with|to|and) .. (right after|next|one after|following)",
                r"{check} .. (each|every) .. (with|to|and) .. (next|right after|one after|following|neighbou?r) .. ... (as given|original|without sort\w*|not sort\w*)",
                r"only {check} .. (next|right after|neighbou?r\w*|following)",
                r"(enough|suffic\w*) .. compar\w* .. (neighbours?|next)",
                r"(equal|same) values? .. always .. (next to|neighbours?|adjacent|together)",
                r"compar(e|es|ing) .. (neighbours?|next (?:one|to it|number|value|element)|adjacent|one after)",
                ask="Take 1, 2, 1. Which numbers does your comparison look at?",
                unless=(r"sort(ed|ing|s)?",),
            ),
        ),
    ),
    "anagram-check": ProblemConcepts(
        (
            how(
                "count",
                "how the counts of the letters are compared",
                r"(tally|tallies|counts?|counter) .. ... (cross\w*|take|minus|subtract|second|both|other) .. ... (zero|same|match|equal|agree)?",
                r"(prime|product) .. ... (letters?|same|equal|multipl\w*)",
                r"count .. ({every}|letters?|characters?|occurrences) ... (compare|same|equal|zero|match|both|down|subtract|decrement|other)",
                r"(plus|up|increment|add) .. (one|first|s) ... (minus|down|decrement|subtract|remove|take) .. (one|second|other|t)",
                ask="What do you compare about the two strings, letter by letter?",
            ),
            how(
                "sort",
                "how sorting makes anagrams look the same",
                r"sort .. (both|two|them|strings|words|letters) ... (compare|same|equal|identical|match)",
                ask="After sorting both, what do you check?",
            ),
            why(
                "equal-counts",
                "what makes two strings anagrams",
                r"(mov\w*|shuffl\w*|rearrang\w*|reorder\w*|swap\w*) .. letters? .. (never|not) .. (add\w*|remov\w*|chang\w*)",
                r"(tall(?:y|ies)|counts?) .. (same|equal|identical|match\w*) .. ... (rearrang\w*|reorder\w*|move|turn|shuffle|permut\w*)",
                r"counts? .. (of )?.. ({every}|letters?|characters?) .. ... (agree|equal|same|match)",
                r"(equal|same) .. (products?|counts?) .. mean\w* .. (equal|same)",
                r"(exactly when|precisely when|if and only if|only when|only if|means|because|if) .. ({every}|all|each) .. (letter|character|count).. "
                r"(same|equal|equally|often|number of times|zero|counts?|as many)",
                r"(same|equal) (counts?|number|letters? .. (?:number|count|times)) .. (of|for) .. ({every}|letters?|characters?)",
                r"(anagrams?|rearrang(?:ed|ement|ements|ing)) .. (same|equal|identical) .. (counts?|sorted|number of|letters .. (?:number|times|often))",
                r"{every} (letter|character) .. (as often|equally often|same number of times|as many times|the same count)",
                r"(rearranging|shuffling|reordering|order) .. ({not}) .. chang\w* .. (counts?|sorted|letters|how many|how often)",
                ask="What has to be true of the letters for one string to be a rearrangement of the other?",
            ),
        ),
        (
            wrong(
                "same-letters",
                C,
                r"anagrams? .. (if|when|because) .. ... (same set of letters|same letters) .. ... (not need|no matter|regardless|not matter)",
                r"(contain|have|has|use) .. (same )(set of )?(letters|characters) .. (so|then|therefore|and) .. ... (not|no) .. (need|matter|count|how often)?",
                r"(anagrams?) .. (if|when) .. (same|contain) .. (set of )?letters",
                r"(same|equal|compare) .. (set of letters|sets?|distinct letters|different letters|letters appear) .. (anagrams?|equal|enough|true|work|compare|then)",
                r"(compare|equal) .. (two |both |the )*sets?( of letters| of characters)?",
                r"{every} (letter|character) .. (of|in) .. (first|one|s) .. (is|appears|occurs|also) .. (in|also) .. (second|other|t)",
                ask="Try aab and abb with that check. What does it say, and what is the right answer?",
                unless=(r"(counts?|times|often|not|how many|multiset|sorted)",),
            ),
            wrong(
                "length-enough",
                C,
                r"same length .. (so|means|then|therefore) .. anagrams?",
                ask="Are ab and cd anagrams? They have the same length.",
            ),
        ),
    ),
    "anagram-groups": ProblemConcepts(
        (
            how(
                "key",
                "how each word finds its group",
                r"letters .. (alphabetical|sorted) .. (order)? ... (same|pile|box|label|group|key|together)",
                r"sort .. (letters|word|characters|each|it) ... (key|dictionary|map|group|bucket|same)",
                r"(key|signature) .. (sorted|counts?|tuple|letters .. (?:sorted|order))",
                r"count .. (letters|characters) ... (key|tuple|signature)",
                ask="Which key does a word get, and what do you keep under that key?",
            ),
            how(
                "pairwise",
                "how a word is compared with the groups",
                r"compare .. {every} .. (word|group)",
                r"{every} .. (existing |other )?groups? .. (check|test|compare|anagram)",
                ask="What do you compare a new word with?",
            ),
            why(
                "same-key",
                "why the words of one group share a key",
                r"(same|equal|identical) (tally|count\w*|key|letters?|signature) .. ... (exactly when|only if|if and only if|only when|precisely) .. ... (reorder\w*|rearrang\w*|anagrams?|same letters)",
                r"sorted letters .. (keep|hold|preserve|contain) .. (every|all|repeat\w*|counts?)",
                r"(words? .. (?:same|equal) (?:label|key|letters)) .. (same|go|belong) .. (box|group|pile|together)",
                r"(anagrams?|rearrang\w+|shuffl\w+|belong together|same group) ... (same|equal|identical|one) .. (key|sorted|letters|signature|counts?|form|string)",
                r"(same|equal|identical) .. (key|sorted (?:letters|string|form)|signature|counts?) .. (exactly when|only|if|when|so|means|for) .. (anagrams?|rearrang\w+|group|together)",
                r"(shuffl|rearrang|reorder)\w+ .. {not} .. chang\w+ .. (sorted|counts?|key|letters)",
                ask="Why do two rearrangements of the same letters always end up together, and nothing else with them?",
            ),
        ),
        (
            wrong(
                "weak-key",
                C,
                r"key .. (is|will be|use) .. (first letter|last letter|length|sum|number of letters)",
                r"(first letter|length|sum of) .. as .. key",
                ask="Do tan and ten get the same key? Are they anagrams?",
                unless=(r"(not|too weak|and .. counts|sorted)",),
            ),
            wrong(
                "set-key",
                C,
                r"(set of (?:its |the |distinct |different )?(?:letters|characters)|distinct letters|unique letters|which letters) .. (as|is|for|works?|be) .. (key|same|group)",
                r"key .. (is|be|as) .. (set|distinct|unique|frozenset) .. (letters|characters)?",
                r"(use|using|take) .. set of .. (letters|characters) .. (key|because)",
                ask="Which key do aab and abb get that way? Do they belong together?",
                unless=(r"(not|wrong|counts?|would|merge)",),
            ),
            wrong(
                "drop-repeats",
                C,
                r"({drop}|skip|ignore|only once|keep one) .. (duplicates?|repeated words?|same word|repeats)",
                ask="What does the problem say about a word that is in the list twice?",
                unless=(r"(not|never|must|should|cannot|if)",),
            ),
        ),
    ),
    "balanced-delimiters": ProblemConcepts(
        (
            how(
                "stack",
                "how the open brackets are matched",
                r"{stack} .. ... (match\w*|top|closing|closer)",
                r"(push|put|store|add|keep) .. (open\w*|{bracket}) ... (pop|top|compare|match|check|take)",
                r"{stack} .. (open\w*) ... (clos\w+|pop|top|match)",
                r"clos\w+ .. ... (top of|pop|last opened|most recent|top)",
                ask="What happens when you meet an opening bracket, and what when you meet a closing one?",
            ),
            how(
                "reduce",
                "how pairs are taken away until nothing is left",
                r"(pairs?|matching) .. ... (side by side|next to each other|neighbouring|adjacent) .. ... (until|again|empty)",
                r"({drop}|delete|replace) .. (pairs?|matching|neighbouring|adjacent) ... (until|again|nothing|empty|repeat\w*)",
                ask="Which pairs do you take away, and when do you stop?",
            ),
            why(
                "last-opened",
                "why only the bracket opened last matters",
                r"(opened|open) .. (most recent\w*|last|latest) .. ... (only one|must|has to|allowed) .. ... (clos\w*|finish\w*|match\w*)",
                r"(most recent\w*|last|latest) .. (opened|open\w*) .. ... (first|only one|must|has to) .. ... (clos\w*|finish\w*|match\w*|end)",
                r"(must|has to|should|needs to) close next .. (on )?.. top",
                r"(top|last|newest) .. ... (must|has to) .. (close|match|be closed) .. (next|first)",
                r"(open\w*) (last|most recently|latest) .. (closed? first|first to (?:be )?close|be closed|must close|has to close|must be the first)",
                r"(last|most recent|latest|newest) .. (open\w*) .. ... (clos\w+|first|match|top)",
                r"clos\w+ .. ... (must|has to|only|should|can only|needs to) .. (match|fit|pair|belong) .. (top|last|most recent|latest)",
                r"(last|most recent\w*) .. (opened|open) .. (first|top)",
                ask="Which of the open brackets may the next closing one belong to, and why that one?",
            ),
            part(
                "lifo",
                "that a stack gives back the newest first",
                r"{stack} .. (last in first out|lifo|newest first|last in , first out)",
                ask="What does that order have to do with brackets?",
            ),
            part(
                "empty-end",
                "what must be true at the end",
                r"{stack} .. (empty|nothing left) .. (end|finish|balanced)?",
                r"(nothing|no) .. (left|remain\w*|over) .. (end|stack)",
                r"(end|finish\w*) .. {stack} .. (empty|nothing)",
                ask="When the string has been read, what do you still have to check?",
            ),
        ),
        (
            wrong(
                "leftover-fine",
                C,
                r"(return|say|answer) true .. ... (no need|not need|without) .. (look\w*|check\w*) .. {stack}",
                r"(at the end|loop|over|done) .. ... (return|answer) true .. (straight away|always|directly|immediately)",
                ask="What does your plan return for a single opening bracket?",
                unless=(r"(if|only when|empty)",),
            ),
            wrong(
                "empty-false",
                S,
                r"empty string .. ... (not balanced|false|unbalanced|invalid)",
                ask="What does the problem say about the empty string?",
                unless=(r"(\?|would)",),
            ),
            wrong(
                "counting",
                C,
                r"(only|just|need|use|enough) .. (counters?|counts?|tall(?:y|ies))",
                r"(number|count|amount|many) .. (open\w*) .. (equal|same|match|matches|as) .. (number|count|clos\w+) .. ({every}|then|so|is|always|balanced|means)?",
                r"(equal|same) .. (number|count|amount|counts) .. ... (balanced|enough|valid|true)",
                r"count .. (open\w*|{bracket}) .. (clos\w+) .. (compare|same|equal|enough|balanced)",
                ask="What does your rule say about a closing bracket followed by an opening one? The counts are equal.",
                unless=(r"(not|order|enough\?|wrong|but|also|however|stack|only counting)",),
            ),
            wrong(
                "queue",
                A,
                r"(use|using|with|need|take) .. {queue}",
                r"first .. (open\w*) .. (first|one) .. (clos\w+)",
                r"(opened first|first opened) .. (closed first|matched first)",
                ask="In a string such as an opening round, an opening square, then a closing square bracket: which open one has to match?",
                unless=(r"({not}|instead of a queue|stack|last)",),
            ),
        ),
    ),
    "course-order": ProblemConcepts(
        (
            how(
                "in-degree",
                "how the next course is chosen",
                r"(keep|count|note|store|track|know) .. (how many|number) .. ... (first|before|need\w*|prerequisites?|requirements?) ... (zero|none|no) .. ... ({queue}|take|start|next)",
                r"(needs? nothing|wait\w* for nothing|none|no prerequisites|nothing left) .. ... ({queue}|first|join\w*|next|lower|tick\w*)",
                r"(no|zero|0|without) .. (prerequisites?|in-degree|indegree|requirements?|incoming|open) ... (queue|take|start|remove|add|next|first|lower|reduce|decrease|process)",
                r"(in-degree|indegree|open prerequisites|number of prerequisites) .. ... (zero|0|queue|nothing)",
                ask="How do you decide which course can be taken next, and what changes after you take it?",
            ),
            how(
                "dfs",
                "how a depth-first search gives the order",
                r"(dfs|depth[ -]first) ... (reverse\w*|post-?order|after|finished|cycle|grey|gray|in progress)",
                ask="When do you add a course to the order, and how do you notice a cycle?",
            ),
            why(
                "safe-next",
                "why it is safe to take that course now",
                r"(only|never) .. (hand|give|take|put|write|pick|choose|place|add|output)\w* .. (course|one) .. (whose|when|with|if|until) .. (requirements?|prerequisites?|needs?|everything) .. ... (behind|done|taken|finished|placed|met|zero|before)",
                r"(no|zero|0|without|all|every|everything|nothing) .. (prerequisites?|in-degree|indegree|needs?|requirements?|required|left) ... "
                r"({already}|been|safe|taken|placed|done|cannot break|in the order|allowed)",
                r"(safe|allowed|fine|ok) .. (because|since|as) .. (all|every|everything) .. (prerequisites?|needs?|before) .. (taken|placed|done|there|order)",
                r"(prerequisites?|everything (?:it|a course) needs) .. (already|before) .. (taken|placed|done|in the order|it|finished)",
                ask="Why can taking that course now never break the order later?",
            ),
            why(
                "cycle-left",
                "how a cycle shows",
                r"(cycle|circle|circular|loop) ... (never|not|cannot) .. (reach\w*|get\w*|drop\w*|become\w*|zero|0|ready|free|down)",
                r"(fewer|less|not all) .. (than|courses|n) ... (cycle|empty|no valid|impossible|no order|stuck)",
                r"(cycle|circular) .. (fewer|less|not all|left over|remain\w*)",
                r"(wait\w*|depend\w*|need\w*) .. (each other|one another) .. (never|cannot|forever)",
                ask="What happens in your method to courses that wait for each other?",
            ),
        ),
        (
            wrong(
                "ready-in-cycle",
                C,
                r"(no|zero|without) .. prerequisites? .. (may|can|could|might) .. (still )?.. cycle",
                ask="What would have to be true of a course in a cycle for all its prerequisites to be done?",
                unless=(r"(not|cannot)",),
            ),
            wrong(
                "by-number",
                C,
                r"(prerequisite|required course) .. always .. (lower|smaller) (number|index)",
                r"order of .. (their |the )?numbers .. (always |just )?.. (works?|enough|correct|fine|respects)",
                r"(number|numeric|index|ascending|increasing) order .. (because|since|as|so) .. (course|smaller|lower|number)",
                r"(smaller|lower) (number|index) .. (never|cannot|not) .. (depend\w*|need\w*|require\w*)",
                r"sort .. (courses?|them) by .. (number|index)",
                ask="Could course 0 need course 1? What would your order be then?",
            ),
            wrong(
                "direction",
                C,
                r"\(?a , b\)? .. (a|first) .. (before|first|prerequisite (?:of|for)) .. (b|second)",
                ask="Read the pair in the problem again: which of the two has to be taken first?",
                unless=(r"b .. (before|first) .. a",),
            ),
            wrong(
                "partial",
                C,
                r"cycle .. ... (return|give|answer) .. (courses?|those|ones|what|part) .. (managed|placed|could|so far|have|got|already)",
                r"(managed|partial|so far|placed) .. ... (still|also) .. (valid|fine|ok|correct)",
                r"(cycle|circular) .. return .. (what|courses|order|those|the ones) .. (have|so far|got|placed|possible)",
                ask="What does the problem want back when not every course can be taken?",
            ),
        ),
    ),
    "cycle-check": ProblemConcepts(
        (
            how(
                "two-speeds",
                "how two speeds show a cycle",
                r"(one|slow\w*|two (?:runners|walkers|pointers)) .. ... (one step|single steps?|step at a time) .. ... (two|double|twice) .. (steps?|as fast)? ... (same|meet\w*|loop|cycle|lands?|end|catch\w*)",
                r"(revers\w*|turn\w*) .. (links?|pointers?|arrows?) .. ... (cycle|loop) .. ... (head|start|back)",
                r"(slow|one pointer|tortoise|first pointer) .. (one|1) .. (fast|other|hare|second|two) .. (two|2|steps?|twice)",
                r"(fast|quick\w*|hare) .. (two|2|twice) ... (meet\w*|same node|end|catch\w*|equal|none|null)",
                r"(two|both) pointers .. (different speeds?|meet|one .. two)",
                r"(one|pointer) .. (twice as fast|double speed) ... (meet\w*|same|end|catch\w*)",
                ask="How do your pointers move, and what tells you that there is a cycle or none?",
            ),
            how(
                "visited",
                "how a node is recognised the second time",
                r"{store} .. (nodes?|visited|address\w*|references?) .. ... (again|already|twice|second time|seen|{check})",
                r"{seen} .. (visited |seen )?nodes",
                ask="What exactly do you remember about each node?",
            ),
            why(
                "gap-shrinks",
                "why the two must meet",
                r"(ring|circle|loop|cycle|track|lap) .. ... (extra|more|faster) .. (per|each|every) .. ... (catch\w*|meet\w*|reach\w*|overtak\w*)",
                r"(ring|circle|loop|cycle|track) .. ... (one|a) (extra )?(step|node|place|cell) .. ... (per|each|every) .. ... (catch\w*|meet\w*|reach\w*|overtak\w*)",
                r"(gains?|closer|approach\w*|nearer) .. (one|a) .. ... (each|every|per) .. ... (catch\w*|meet\w*|zero|reach\w*)",
                r"(gap|distance|difference|lead) .. (shrink\w*|decreas\w*|get\w* smaller|one|zero|closes?|less|reduc\w*)",
                r"(gain\w*|catch\w* up|closer|closes in|comes? nearer) .. (one|1|every|each|a) .. (step\w*|node|time|move|turn)?",
                r"(fast|quick\w*) .. (one|1) .. (closer|nearer|more|node) .. (each|every|per)",
                ask="Inside the cycle, how does the distance between the two change with each step?",
            ),
            why(
                "same-node",
                "why a node seen twice means a cycle",
                r"(compare|check|remember|store|track) .. nodes? .. (themselves|itself|and not|not) .. ... values?",
                r"(different|two) nodes .. (may|can|could|might) .. (same|equal) (value|number)",
                r"(node|address|reference) .. (twice|again|second time|already) .. (means|so|only|then|must|there is) .. (cycle|loop|circle)",
                ask="Why can the walk only come back to a node if there is a cycle?",
            ),
        ),
        (
            wrong(
                "values",
                C,
                r"(same|equal|repeated?|duplicate) (value|number|val)s? .. (twice|again|means|so|then|must|is|there|cycle|before)",
                r"{store} .. (values?|numbers?) .. (nodes?|visited|seen|set) .. ... (again|already|twice|cycle)",
                r"values? .. (identif\w*|tells?|unique)",
                ask="Take the list 1, 1 with no cycle. What does your check say?",
                unless=(
                    r"(not|cannot|may|can|two different|different nodes|reference|identity|address|without a cycle)",
                ),
            ),
            wrong(
                "may-jump",
                C,
                r"(leap|hop|skip|jump)\w* .. (over|past) .. ... (cannot|not|never|no) .. (rely|sure|guarantee\w*|certain|meet\w*|trust)",
                r"(fast|hare|quick\w*) .. (can|could|may|might|will) .. (leap|hop|skip|jump|pass|step)\w* .. (over|past|around)",
                r"(fast|they|pointers?) .. (jump|skip|hop)\w* .. (past|over) .. (forever|slow|each other|never meet)",
                ask="When the fast one is directly behind the slow one, where are both after the next step?",
                unless=(r"(not|cannot|never jump|no)",),
            ),
        ),
    ),
    "fewest-coins": ProblemConcepts(
        (
            how(
                "table",
                "how the answer for an amount comes from smaller ones",
                r"(one|1|smaller|every amount|each amount) .. ... (up to|and so on|table|{every} (?:remaining |smaller )?amount) .. ... (each|every|coin|minus|look|once)",
                r"(cach\w*|memo\w*|stor\w*|remember\w*) .. ... (remaining|smaller|every|each) amount",
                r"(breadth first|bfs) .. ... (amounts?|coin)",
                r"(best|fewest|minimum|answer|table|dp|entry) ... (amount|a|i|x|it) (minus|-) .. coin",
                r"{every} (amount|value|entry) ... {every} coin ... (one more|plus one|1 more|1 \+|\+ 1|minimum|smallest|best|fewest|minus)",
                r"(try|for) .. {every} coin .. ... (smaller|remaining|rest|amount minus|minus|left over)",
                r"(table|dp|array|list|from) .. (amount|zero|0|1|one) .. (up|to) .. amount ... coins?",
                ask="Say you know the answers for all smaller amounts. How do you get the next one?",
            ),
            why(
                "last-coin",
                "why looking at the last coin is enough",
                r"(cheapest|best|fewest|least|optimal|smallest) .. (pay\w*|make|making|way|amount|coins?) .. (uses?|ends?|contains?|has|with) .. ... (other|rest|remaining|remainder|what is left) .. ... (cheapest|best|fewest|optimal|least|too|as well)",
                r"(try\w*|trying|consider\w*) .. {every} coin .. (as )?.. last",
                r"{every} coin as (the )?last",
                r"(last|final) coin ... (rest|remain\w*|left|smaller|without|remov\w*|take|minus|best|optimal|{every})",
                r"(remov\w*|tak\w*|without) .. (one|a|that|any|last) coin .. ... (best|optimal|fewest|smaller|rest|must)",
                r"(rest|remainder|remaining amount|what is left) .. (must|has to|is|be) .. (best|optimal|fewest|minimum)",
                r"(optimal|best) .. (uses|ends|contains) .. (some|a|one) .. coin .. ... (rest|remain\w*|minus|smaller|{every})",
                ask="Take the best way to make some amount. What can you say about it after one coin is taken away?",
            ),
        ),
        (
            wrong(
                "greedy",
                C,
                r"(highest|biggest|largest|big|large) (denominations?|coins?|values?) .. (as often|as many|as much|first|always|until)",
                r"({every}|always|keep\w*|start\w*|first|just|simply|greed\w*|take|taking|use|pick) .. (largest|biggest|highest|greatest) .. (coin|one|denomination|possible|that)",
                r"greed\w*",
                r"(large\w*|big\w*) coins? .. (cover more|fewer coins|fewest|first|need fewer)",
                ask="Take the coins 1, 3 and 4 and the amount 6. How many coins does that rule use, and is there a better way?",
                unless=(
                    r"(not|fails?|wrong|would|does not|may|counter\w*|but|instead|except|only for|baseline|two coins|three coins)",
                ),
            ),
            wrong(
                "zero-start",
                C,
                r"(unreachable|impossible|cannot be made|unknown|all) .. (amounts?|entries|values?) .. (zero|0) .. (at first|start|initial\w*|begin)?",
                ask="If an amount that cannot be made has the entry 0, what does the next amount take from it?",
                unless=(r"(not|infinity|except|amount (?:zero|0))",),
            ),
        ),
    ),
    "island-count": ProblemConcepts(
        (
            how(
                "flood",
                "how one search takes in one island",
                r"(new|unvisited|not been on|not seen|step on) .. ... (land|cell) .. ... (neighbours?|reach|everywhere|four|mark\w*) .. ... (mark\w*|seen|visited|go on)?",
                r"land .. ... (not been|not seen|new) .. ... (everywhere|reach\w*|mark\w*)",
                r"(1|land|unvisited|not (?:yet )?(?:seen|visited)|new) ... (count\w*|one to|plus one|increase|increment|islands?) ... (search|fill|spread|flood|dfs|bfs|explore|visit|mark|neighbours?|connected)",
                r"(search|fill|flood|dfs|bfs|explore|spread|sink) .. ... (mark|visited|seen|sink|water|whole island|all .. (?:land|connected)) ... (count\w*|plus|number|one more|islands?)",
                r"(count|number of) .. (starts?|times|searches|fills|floods)",
                r"(flood fill|dfs|bfs|depth[ -]first|breadth[ -]first) .. (from|on|for|at) .. (every|each|all|any|land|unvisited|cell|1)",
                ask="What do you do when you come to a land cell, and when does the count go up?",
            ),
            how(
                "union",
                "how neighbouring land is joined",
                r"(union|join|merge|connect) .. ... (roots?|sets?|components?|groups?)",
                ask="What do you join, and what do you count at the end?",
            ),
            why(
                "whole-island",
                "why each island is counted once",
                r"(search|flood|walk|visit|fill|spread) .. (over|done|finished|ends?|complete) .. ... (everything|every\w*|all|whole) .. (joined|connected|attached|belong\w*|reachable|linked) .. ... (mark\w*|visited|sunk|seen)",
                r"next (unmarked|unvisited|unseen|new) .. (land|cell|one) .. (has to|must|is|belongs?|starts?|can only) .. (different|another|new|other)",
                r"(one|a|each|every|single) .. (fill|search|traversal|flood|dfs|bfs|start) .. (whole|entire|exactly|complete|all|one|every) .. (island|land|connected|reachable)",
                r"(mark\w*|visited|seen) .. ... (not|never|cannot|no|only once) .. (counted?|start\w*|again|twice|second|visited)",
                r"(same|no) island .. (not|never|cannot|counted?|start\w*) .. (twice|again|second|once)?",
                ask="Why does each island add exactly one to your count, never two and never none?",
            ),
        ),
        (
            wrong(
                "cells",
                C,
                r"(count|counting|number of|how many) .. (ones|land cells|1) .. ... (number of islands|islands)",
                r"(count|counting|number of|how many) .. (ones|1s|land cells) .. ... (number of islands|answer|result|islands)",
                r"(number|count) of .. (land cells|ones|1s|cells)",
                r"{every} (land cell|cell|1|one) is .. (own )?island",
                ask="How many islands are there in a grid with one row 1, 1?",
                unless=(r"(not|visited|unvisited|at most|space|time|depth|recursion|worst|o\(.*)",),
            ),
            wrong(
                "diagonal",
                S,
                r"(corner|corners|diagonal\w*) .. (are|is|count|counts|belong\w*|make|form) .. (part of )?.. (one|same|single|connected|island)",
                r"(touch\w*|meet\w*) .. (at |in |only )*.. corners? .. ... (same|belong|count\w*|connected)",
                r"(diagonal\w*) .. (are|is|also|count\w*|as well|too|belong|connect\w*|include\w*|neighbours?)",
                r"(eight|8) (directions|neighbours)",
                ask="Look at the problem again: which neighbours belong to the same island?",
                unless=(r"(not|no|only|four|4|\?|except|do|are diagonal\w*)",),
            ),
            wrong(
                "mark-late",
                C,
                r"mark .. (when|after|once) .. (pop\w*|take\w* (?:it )?(?:out|from)|leaves?|dequeu\w*|remov\w*) .. (correct|right|so|enough|because)",
                ask="Two neighbours of the same cell are both in the queue. How often is that cell added?",
            ),
        ),
    ),
    "level-order": ProblemConcepts(
        (
            how(
                "level-size",
                "how one level is kept apart from the next",
                r"! {stack} .. (instead|gives?|not)",
                r"(line|{queue}|row) .. ... (right now|at that moment|exactly (?:those|that)|one row|one level) .. ... (children|kids|join|end|those|serve|take)?",
                r"(size|length|number of nodes|how many|count) .. (of |in )?.. ({queue}|level|it) .. (start|beginning|first|before|at|now) .. ... (that many|pop|take|process|remove|exactly|{drop}|level)?",
                r"(bfs|{queue}|breadth[ -]first) ... (that many|level size|size|length|one level at a time|level by level|whole level|per level|for each level)",
                ask="How do you know that a level is finished and the next one begins?",
            ),
            how(
                "dfs-depth",
                "how the depth tells where a value goes",
                r"(dfs|depth[ -]first|recurs\w*) ... (depth|level) .. ... (list|append|index|add)",
                ask="How does the recursion know which list a value belongs to?",
            ),
            why(
                "queue-is-level",
                "why levels do not get mixed",
                r"(count|note|know|take|read|measure|remember|fix) .. (how many|size|length|number) .. (are |is )?.. (wait\w*|{queue}|in it|there) .. ... (exactly|those|these|only) .. (this|one|current|whole|same)? .. (row|level|layer)",
                r"(children|kids) .. (join|come|go|enter|are added) .. ... (after|behind|end) .. ... (row|level|parents?|everyone)",
                r"(when|at the start|once|as|before) .. (level|round) .. (starts?|begins?|start) .. ... ({queue}|it) .. (contains?|holds?|has|is) .. (exactly|only|just|that|whole|all|nothing)",
                r"(exactly|just|only) .. (number|as many) .. nodes .. (present|there|in .. {queue}|waiting) .. ... (level|starts?)",
                r"{queue} .. (contains?|holds?|has|is) .. (exactly|only|just|nothing but|one level|that level|the whole) .. (level|nodes?)?",
                r"(children|next level|deeper) .. (behind|after|later|end|wait\w*) .. ... (level|current|queue|so|first|not)",
                r"(first in first out|fifo) .. (shallow\w*|level|order|earlier|before)",
                ask="What is in the queue at the moment a level starts, and why can no deeper node get in between?",
            ),
        ),
        (
            wrong(
                "stack",
                A,
                r"{stack} .. (also )?(gives?|works?|returns?|visits?) .. ... (level by level|level)",
                r"{stack} .. ... (level by level|level order)",
                r"(use|using|with|need|take) .. {stack} ... (level|bfs|breadth|order)",
                r"{stack} .. (instead of|not) .. {queue}",
                r"{stack} .. (gives?|returns?|visits?|pops?) .. (level|breadth)",
                ask="Put the root, then its two children on a stack. Which node comes off next, and which one after that?",
                unless=(r"(not|cannot|call stack|dfs|depth|recurs\w*|would)",),
            ),
            wrong(
                "size-changes",
                C,
                r"(until|while) .. {queue} .. (empty|has) .. (is|one|a|whole|the) .. level",
                ask="You add children while you take nodes out. When is that loop over?",
            ),
        ),
    ),
    "longest-unique-window": ProblemConcepts(
        (
            how(
                "window",
                "how the window moves",
                r"(letter|character) .. ... (again|twice|repeat\w*|second time) .. ... (left|start|edge) .. ... (past|after|behind|beyond|spot|place|copy)",
                r"(slid\w*|stretch\w*|grow\w*) .. ... (window|range) .. ... (repeat\w*|again|twice|{already}) .. ... (left|start|shrink\w*)",
                r"(window|left|start) .. ... (last|previous|earlier|old|first) .. (position|copy|index|place|occurrence|seen|one) ... (after|past|plus one|next|jump\w*|move\w*|behind)?",
                r"(repeat\w*|duplicate|already|twice|again|seen) .. ... ({move}|shrink\w*|{drop}) .. ... (left|start|window|front)",
                r"({left}) .. ({move}) .. (after|past|behind|next to|just|beyond) .. (last|previous|earlier|old|its|that|repeat\w*|first|copy|position)",
                r"(shrink|{drop}) .. from .. (left|front|start) .. (until|while)",
                ask="What do you do at the moment a character comes up a second time inside your window?",
            ),
            why(
                "no-repeat-inside",
                "why the window is always valid and nothing is missed",
                r"(still|that|which) (includes?|contains?|has|holds?|keeps?) .. (older|old|first|earlier|previous) (copy|one|occurrence) .. ... (twice|repeat\w*|duplicate|two|double)",
                r"no .. (stretch|window|substring) .. (contain\w*|with) .. (both|two|repeat\w*)",
                r"nothing .. (is )?lost .. ... (moving|move|start|left|jump\w*)",
                r"(window|inside|between) .. ({not}|no|unique|distinct|different) .. ... (repeat\w*|twice|duplicate\w*|letter|character|same)",
                r"(any|every|all) .. (window|substring|start)\w* .. (contain\w*|has|have|include\w*|before) .. (repeat\w*|duplicate|old copy|copy|both|twice|bad|same)",
                r"window .. (is|stays|always|keeps) .. (valid|unique|distinct|free|without)",
                ask="What is always true of the characters between your two edges?",
            ),
            part(
                "never-back",
                "that the left edge never goes back",
                r"({left}|start) .. (never|not|only|cannot) .. (back\w*|forward\w*|right|decreas\w*)",
                r"(max|larger|maximum) .. ({left}|start)",
                ask="Can the left edge ever move to the left? What happens with abba?",
            ),
        ),
        (
            wrong(
                "back",
                C,
                r"({left}|start|edge) .. (can|may|must|has to) .. (jump|move|go) back",
                r"(always|every time|whenever|simply|just) .. ({move}) .. ({left}|start) .. (last|previous|position|index|after) .. ... (even if|before|outside|always|no matter|regardless)?",
                r"even (if|when) .. (before|outside|left of) .. window",
                ask="Go through abba with that rule. Where is the left edge after the last a?",
                unless=(r"(inside|in the window|in my window|within|only if|unless|max|not|never|forward\w*)",),
            ),
            wrong(
                "subsequence",
                S,
                r"(not|need not|do not) .. (next to each other|contiguous|adjacent|consecutive|neighbours?|together)",
                r"(any|a) subsequence .. (count\w*|allowed|fine|ok|works?|is)",
                r"(skip|leave out) .. characters",
                ask="What does the word contiguous in the problem ask for?",
                unless=(r"(not a subsequence|not (?:a )?subsequence\w*|must|cannot|not be skipped|may not|has to)",),
            ),
            wrong(
                "restart",
                C,
                r"(throw|drop|discard|empty|clear|forget|reset|delete) .. (whole|entire|complete|all|everything) .. ... (begin|start|again|over|new|restart|current)",
                r"(clear|empty|reset|start over|restart|throw away) .. (window|set|map|everything|whole) .. (repeat\w*|duplicate|again|when|from)",
                ask="Go through dvdf with that rule. Which substring do you find, and which is the longest?",
                unless=(r"(not|would)",),
            ),
        ),
    ),
    "lru-cache": ProblemConcepts(
        (
            how(
                "map-and-list",
                "how a key is found and moved at once",
                r"(timestamp|time|counter) .. (in )?.. ({map}|key) .. ... (oldest|smallest|lowest|remove)",
                r"({every}|whoever|key) .. ... (used|get|put) .. ... (front|back|end|start) .. ... (full|last|oldest|other end|throw|go)",
                r"{map} .. ... (doubly|double|linked) .. (linked )?(list)? ... (move\w*|unlink\w*|front|end|back|recent\w*|order|remove\w*|node)",
                r"(linked list|doubly) ... {map}",
                r"(ordered ?dict\w*|ordered {map}) .. ... (move\w*|end|pop\w*|oldest|first)",
                ask="How do you find a key, and how do you find the one to throw out, without searching?",
            ),
            why(
                "oldest-at-end",
                "why the right key is thrown out",
                r"(us\w*|touch\w*|get\w*|access\w*|read\w*) .. key .. (puts?|moves?|brings?|sends?) .. (young|new|front|recent|head|fresh|other|same) .. ... (old|back|tail|last|other end|end) .. ... ({drop}|evict\w*|victim|goes?|leav\w*|oldest)",
                r"get .. (has to|must|also|needs to) .. (move|update|count\w*|change) .. ... (key|front|order|too|use|otherwise|if)",
                r"(front|back|other end|last one|end) .. (is|has|holds) .. ... (longest|least recent\w*|oldest)",
                r"({every}|every|each|both|whatever|any) .. (get|put|use\w*|access\w*|touch\w*) .. ... ({move}|front|back|end|recent) .. ... (so|other end|front|first|always|oldest|least|longest)",
                r"(front|back|head|tail|first|last|end|other end) .. (is|holds|always|has) .. (always |the )*(least recently|oldest|longest|not (?:been )?used|one nobody|used the longest)",
                r"list .. (order\w*|sorted) .. (by|from) .. (use|recent\w*|least|most|last) ... (so|front|first|evict\w*|end|remove\w*)",
                ask="What do you know about the key at the far end of your order, and which operations keep that true?",
            ),
            part(
                "needs-previous",
                "why both directions are needed",
                r"(doubly|previous|both (?:directions|neighbours)|prev) .. ... (unlink|remove|constant|without (?:walking|searching)|take out|neighbours?)",
                ask="What do you need to take a node out of the middle of a list?",
            ),
        ),
        (
            wrong(
                "evicts-newest",
                C,
                r"({drop}|evict\w*) .. (most recent\w*|newest|latest) .. (used|key|one|entry)?",
                ask="Capacity 1: put a, put b. Which one should still be there, and which one does your rule keep?",
                unless=(r"(not|end|to the|node|least|move\w*|front)",),
            ),
            wrong(
                "get-no-use",
                C,
                r"gets? .. (not|never) .. (change|count|affect|update|move|matter)\w* .. (order|as|use|anything|position)?",
                r"only .. (writing|putting|puts?|setting) .. (count|change|use|update|move)\w*",
                r"gets? .. (not|never) .. (change|count|affect|update|move|matter) .. (order|as|use\w*|recen\w*|anything|it|position)?",
                r"only .. puts? .. (count\w*|change\w*|use\w*|update\w*|move\w*)",
                ask="Capacity 2: put 1, put 2, get 1, put 3. Which key does your cache throw out?",
                unless=(r"(missing|not (?:in|there|found)|does not exist|-1|absent)",),
            ),
            wrong(
                "singly",
                A,
                r"(python|plain|normal|ordinary|simple|array) list .. (order|recency) .. (fine|ok|enough|good|works?|does)",
                r"(singly|single|simple) .. (linked )?list .. (enough|fine|works?|sufficient|ok|can)",
                r"(remove|unlink|delete) .. (without|no) .. (previous|prev|predecessor)",
                ask="You hold a node in the middle of a list. Whose pointer has to change when it leaves, and how do you get there?",
                unless=(r"(not|cannot|would)",),
            ),
            wrong(
                "evict-on-update",
                C,
                r"(every|each|any|always) put .. (evict\w*|{drop}|throw\w*|push\w* out)",
                r"(evict\w*|{drop}) .. ... (also|even) .. (when|if) .. (already|inside|exists?|there|present)",
                r"(put|update|existing) .. ... (always|also) .. (evict\w*|remove\w*|throw\w*) .. (oldest|least|one|when full)",
                ask="The cache is full and you put a key that is already in it. How many keys are there afterwards?",
                unless=(r"(not|new key|never)",),
            ),
        ),
    ),
    "merge-intervals": ProblemConcepts(
        (
            how(
                "sweep",
                "how sorted intervals are merged in one sweep",
                r"(line .. up|order|sort\w*|arrange) .. ... (begin\w*|start\w*) .. ... (join\w*|merge\w*|extend\w*|once|walk\w*)",
                r"(start\w*) .. (plus|\+) ?(one|1) .. ... (end\w*) .. (minus|-) ?(one|1)",
                r"sort .. (start\w*|first|beginning|left) ... (extend\w*|merg\w*|stretch\w*|compare\w*|overlap\w*|new|last|previous|sweep\w*|walk\w*)",
                r"sort .. ... (overlap\w*|start\w* .. (?:before|less|at most)) .. ... (max\w*|larger|extend\w*|merge\w*|new)",
                ask="After sorting, what do you compare each interval with, and what are the two things that can happen?",
            ),
            why(
                "closed-block",
                "why a finished block stays finished",
                r"(begins?|starts?) .. (after|behind|beyond|later than) .. (block|interval|current|one|range|end) .. ... (every\w*|all|rest|others?|later|next|following) .. ... (start|begin|touch|overlap|reach|later|join)\w*",
                r"(sort\w*|in order|order of) .. ... (later|following|next|after|all) .. ... (start\w*|begin\w*) .. ... (not|cannot|no|never|too|after|at least|later) .. ... (overlap\w*|reach\w*|block|touch\w*|close\w*|final|done|merge\w*|back)?",
                r"(no|nothing|never|cannot) .. (later|following|after|next) .. (reach\w*|overlap\w*|touch\w*|start\w*)",
                r"(overlap\w*) .. (next to|adjacent|neighbours?|right after|directly after|consecutive|come together|side by side) .. ... (sort\w*|so|enough|only)?",
                r"(only|enough) .. (compare|check|look) .. (last|previous|current)",
                ask="When a new interval starts after your current block ends, why can no later one still belong to that block?",
            ),
            part(
                "max-end",
                "which end the merged interval gets",
                r"! (just|simply|always) .. (take|has|have|larger|later) .. (its |the )?(larger )?end",
                r"(max\w*|larger|later|bigger|greater) .. (of )?.. (both |two |the )*ends?",
                r"end .. (max\w*|larger|bigger|greater)",
                ask="What is the end of the merged interval when one lies inside the other?",
            ),
        ),
        (
            wrong(
                "takes-last-end",
                C,
                r"(ends?|end) .. (where|when|is|with) .. (last|latest|new|newest|second|current) .. (added |merged )?.. (interval|one) .. (ends?)?",
                r"(next|later|second|new) (interval|one) .. always .. (larger|later|bigger) end",
                r"(just|simply) take .. (its|their) end",
                r"end .. (is|be|to|becomes?|equals?|take\w*) .. (always )?.. (end of the (?:second|new|later|next|current)|new interval end|new end|second|later (?:one|interval)|new one)",
                r"(later|second|new) interval .. (always|must) .. (ends?|end) (later|last|after)",
                r"(take|use|set) .. (end|it) .. (of |to )?.. (new|second|next|later) .. (interval|one|end)",
                ask="Merge 1 to 10 with 2 to 3 that way. What end do you get?",
                unless=(r"(max\w*|larger|bigger|greater|not|inside|contained)",),
            ),
            wrong(
                "no-sort",
                C,
                r"(sort\w*) .. (not|never|no|unnecessary) .. (needed|necessary|required|need|matter)?",
                r"(not|no|without) .. (need .. )?(to )?sort\w*",
                r"(overlap\w*) .. (always )?.. (next to each other|adjacent|neighbours?) .. (input|already|given|list)",
                ask="Take 1 to 4, 8 to 9, 3 to 5 in that order. Which ones does your sweep compare?",
                unless=(r"(slow\w*|would|cannot|pairs?|repeat\w*|again|idea|why)",),
            ),
            wrong(
                "touching",
                S,
                r"(touch\w*|share an endpoint|same end\w*|end .. where) .. ... (separate|not (?:merge\w*|overlap\w*)|stay apart|different|two)",
                ask="What does the problem say about 1 to 4 and 4 to 5?",
                unless=(r"(\?)",),
            ),
        ),
    ),
    "merge-sorted-lists": ProblemConcepts(
        (
            how(
                "splice",
                "how the two lists are joined node by node",
                r"(front|head|first) .. (of )?.. (both|two|each) .. ... (lower|smaller|less) .. ... (hook|attach|end|result|link|append|move)",
                r"(compare\w*|take|pick|attach\w*|choose|append|link|smaller) .. (front\w*|heads?|first|two|smaller|nodes?|values?) .. ... (smaller|attach\w*|append\w*|link\w*|move\w*|advance\w*|tail|next|result|end)",
                r"(dummy|placeholder) .. ... (smaller|compare|attach|smallest)",
                ask="Which node goes next into the merged list, and what moves after that?",
            ),
            how(
                "collect",
                "how the values are collected and sorted",
                r"(collect|copy|gather|put|take) .. (all|every\w*|both|values|nodes) .. ... sort\w*",
                ask="What do you do with the collected values?",
            ),
            why(
                "smaller-front",
                "why the smaller front is always the right next node",
                r"! {larger} .. (value|head|node|one|of the two) .. (must|always|has to|comes?) .. next",
                r"(smaller|smallest|lower) .. (front\w*|heads?|two|one|it|of) .. ... (smallest|nothing|no|all|every\w*|least|rest|left|remain\w*|safe|next)",
                r"(both|two|lists?|each) .. ... (sorted|upwards|ascending) .. ... (smallest|front|head|smaller|first)",
                r"(front\w*|heads?) .. (is|are|holds?) .. (smallest|minimum|least) .. (list|its|own|remaining|left)?",
                ask="How do you know that nothing smaller is still waiting further back in one of the lists?",
            ),
            why(
                "rest-fits",
                "why the rest can be attached whole",
                r"(rest|remain\w*|leftover|other (?:list|one)) .. ... (already )?.. (sorted|in order) .. ... (larger|not smaller|at least|bigger|attach\w*|hang\w*|append\w*|whole|link\w*|just|one go|as it is|directly|tail)",
                r"(one list|either|list) .. (empty|runs? out|ends?|finished|done) .. ... (rest|remain\w*|other) .. ... (sorted|larger|bigger|at least|in order)",
                ask="When one list runs out, what do you know about the rest of the other?",
            ),
        ),
        (
            wrong(
                "same-length",
                S,
                r"assum\w* .. ... (same|equal) (length|size)",
                ask="What happens in your plan with the lists 1 and 2, 3, 4?",
                unless=(r"(not|cannot)",),
            ),
            wrong(
                "larger-first",
                C,
                r"(attach|take|append|pick|link|choose) .. {larger} .. (head|front|of the two|node|value|one)",
                ask="Merge 1 and 2 with that rule. What do you get?",
                unless=(r"(not|smaller|then|end)",),
            ),
            wrong(
                "drop-rest",
                C,
                r"(one|either|first|a) list .. (empty|over|finished|done|runs out|ends) .. ... (result|answer|merge|work|we|i|loop) .. (is |are |am )?.. (complete|done|finished|ready|over)",
                r"(runs? out|empty|ends?|finished|done) .. ... (stop|return|finish\w*|done|loop ends) .. ... (not|no|nothing) .. (need\w*|matter|left|more|rest)?",
                r"(remain\w*|rest|leftover) .. (nodes?|values?|list)? .. (not|no) .. (needed|matter\w*|necessary|used)",
                r"(ignore|skip|drop|forget) .. (rest|remain\w*|leftover)",
                ask="Merge the list 1 with the list 2, 3, 4. What is left when the first one is used up, and where does it go?",
                unless=(r"(attach\w*|append\w*|link\w*|comparisons?|must|cannot)",),
            ),
            wrong(
                "copies",
                A,
                r"(create|make|build) .. (new|fresh) nodes",
                ask="What does the problem say about the nodes of the merged list?",
                unless=(r"(not|no|without|dummy|instead)",),
            ),
        ),
    ),
    "min-stack": ProblemConcepts(
        (
            how(
                "pairs",
                "how each entry carries its minimum",
                r"(push|store|keep|{store}|pairs?|tuples?|next to|with|along) .. ... ({min}) .. (so far|up to|below|of|at|there|from|with|it|then|value|each|and|current)?",
                r"(second|two|another|extra|auxiliary) .. {stack}s? .. ... ({min})",
                r"{every} (entry|element|value|item|level) .. ({min})",
                ask="What do you store on each push, and what does it tell you later?",
            ),
            why(
                "min-below",
                "why the minimum is still right after a pop",
                r"(below|under|beneath) .. ... (cannot|not|never) .. change .. ... ({min}|stays?|right|so)",
                r"({min}) .. (written|stored|saved|kept) .. (beside|with|next to|at) .. ... (stays?|right|{already}|still|always|until)",
                r"(stor\w*|keep\w*|sav\w*) .. (it|{min}) .. (with|for|next to|beside|at) .. {every} .. ... (right|always|after|pop\w*|still)",
                r"(after|when|once) .. (pop\w*|remov\w*|taken? off) .. ... (new top|entry below|one below|top|previous|next) .. ... ({already}|still|knows?|stores?|has|holds?|own|its|gives?|{min})",
                r"(popp\w*|pop) .. ... (previous|old|earlier|new top|next|below) .. ({min})",
                r"{every} (entry|element|one|level|value) .. ({min}) .. (itself|below|under|beneath|everything|bottom|so far) .. ... (pop\w*|top|so|remov\w*|rest|remains?)?",
                r"(both|minimum|value) .. (leave|leaves|go|pop\w*|removed) .. together",
                ask="The smallest value is popped. How does your structure know the new minimum?",
            ),
        ),
        (
            wrong(
                "next-is-min",
                C,
                r"(new |next )?minimum .. (is|becomes?) .. (always )?.. (element |one |value )?.. (now )?(on top|top of|on the top)",
                ask="Push 1, push 9, push 0, pop. What is on top, and what is the smallest?",
                unless=(r"(not|stored|pair\w*|with|own|its)",),
            ),
            wrong(
                "one-variable",
                C,
                r"(smallest|{min}) .. (value )?.. (in|as) .. (one|single|a) .. (field|variable|attribute|number|place)",
                r"pop .. (not|never|no) .. (matter|change|affect|touch|influence|need\w*)\w* .. ({min}|smallest|it)?",
                r"(when|after) .. {min} .. (popp\w*|removed) .. ... new {min} .. (is )?.. (always )?.. (top|next element|element .. top)",
                r"(one|single|a|only|global) .. (variable|minimum|field|number) .. (enough|suffic\w*|works?|is all|for the minimum|fine|not change|never changes?)",
                r"({min}) .. (not|never) .. (change\w*|affected|matter)",
                r"(keep|store|track) .. (one|single|a) .. (variable|global) .. ({min})",
                ask="Push 5, push 2, pop. What does get_min give with your variable?",
                unless=(r"(not enough|per|each|stale|wrong|every|stack|does not (?:work|suffice)|unless|fails?)",),
            ),
            wrong(
                "strictly",
                C,
                r"(only|push) .. (second|min) .. ... (strictly (?:smaller|less)|smaller than|less than) .. (current|top|minimum|last)",
                ask="Push 2, push 2, pop. What does get_min give?",
                unless=(r"(equal|or the same|at most|not)",),
            ),
            wrong(
                "sorted-stack",
                C,
                r"sort .. (the )?.. {stack} .. (push|minimum|top|so)",
                ask="What does top have to return, and can your stack still tell after sorting?",
            ),
        ),
    ),
    "non-adjacent-sum": ProblemConcepts(
        (
            how(
                "two-totals",
                "how each locker is decided",
                r"max ?\( ?\w+ , \w+ (\+|plus) \w+",
                r"(new|best|cur\w*|next|total) ?=? ?.. max .. (best|cur\w*|prev\w*|last|one) .. (prev\w*|before|best|two|skip) .. (\+|plus|and|add) .. ...",
                r"max ?\( ?.. , .. (\+|plus)",
                r"two (vars|variables|numbers|values|totals) .. ... max",
                r"(best|total) .. (with|without) .. (and|or) .. (with|without)",
                r"(cach\w*|memo\w*|remember\w*) .. ... (position|locker|result\w*)",
                r"(open\w*) .. ... (two ahead|two further|jump\w*|skip\w*)",
                r"(max\w*|larger|better|best|bigger) .. ... (skip\w*|leav\w*|not (?:open\w*|tak\w*)|previous|without) .. ... (open\w*|tak\w*|plus|with|add\w*|two back|before that)",
                r"(skip\w*|leav\w*|not (?:open\w*|tak\w*)) .. ... (open\w*|tak\w*|plus|add\w*) .. ... (max\w*|larger|better|best|bigger|wins?)",
                r"(open|take|rob)\w* .. ... (plus|add\w*|and) .. (total|best|sum) .. (two|before|one before|i minus 2|older)",
                r"best .. (one|two|last two|previous two) .. (lockers?|before|back|totals?)",
                ask="You stand at one locker and know the best totals before it. What are your choices, and what does each give?",
            ),
            why(
                "two-cases",
                "why the two choices cover everything",
                r"(taking|take|open\w*) (and|or) (skip\w*|not|leav\w*) .. ... (every|all) .. (choice|option|case|possib\w*)",
                r"(all|only) .. (the )?(options|choices|cases)",
                r"(either|two (?:cases|choices|options)|open\w* or|take or|skip or) .. ... (forbid\w*|off limits|cannot|not allowed|neighbour|before|previous|lose|blocks?|best of) .. ... (larger|better|max\w*|best|wins?|optimal|two)?",
                r"(last|this|each|every|current) locker .. ... (open\w*|tak\w*) .. ... (previous|neighbour|one before|before it|next to) .. ... (not|cannot|closed|skip\w*|off limits|forbid\w*|stay\w*|lose|blocks?)",
                ask="Why are there only two cases for a locker, and what does opening it rule out?",
            ),
        ),
        (
            wrong(
                "every-other",
                C,
                r"(larger|better|max\w*|bigger|greater) of .. (even|odd) .. ... (odd|even)",
                r"(larger|better|max\w*|bigger) .. (even|odd) .. (positions?|ones)? .. (and|or) .. (odd|even)",
                r"every (other|second) .. (locker|one|number|is|always|gives?|works?|best|value)",
                r"(even|odd) .. (odd|even) .. (positions?|ones|lockers?|indices|sums?|and|,)?",
                r"altern\w* .. (always|best|works?|lockers?)",
                ask="Take 5, 1, 1, 5. What does that rule collect, and can you do better?",
                unless=(r"(not|fails?|wrong|would|cannot|skip two|counter\w*|does not|but the)",),
            ),
            wrong(
                "greedy",
                C,
                r"(richest|biggest|largest|highest|best|fullest) .. (first|one|house|locker) .. ... (then|next|after) .. ... (richest|biggest|largest|highest|best|next|still|allowed|remaining)",
                r"(always|first|start\w*|greed\w*|take|keep) .. (largest|biggest|highest|greatest) .. (locker|amount|one|first|value|number|that|and)",
                r"greed\w*",
                ask="Take 4, 5, 4. What does that rule collect, and can you do better?",
                unless=(
                    r"(not|fails?|wrong|would|does not|total|sum|of the two|of both|two (?:choices|options|totals))",
                ),
            ),
        ),
    ),
    "product-of-others": ProblemConcepts(
        (
            how(
                "two-passes",
                "how the two passes work together",
                r"(front|start|beginning) .. ... (before|left) .. ... (back|end) .. ... (after|right)",
                r"(left|before|prefix\w*) .. ... (right|after|suffix\w*) .. ... (multipl\w*|product\w*|times|pass\w*|loop|combine)",
                r"(product\w*|pass\w*|multipl\w*|loop) .. ... (left|before|prefix\w*) .. ... (right|after|suffix\w*)",
                r"running product .. ... (both|two|left|right|other|back)",
                ask="What does your first pass write down, and what does the second one add to it?",
            ),
            why(
                "left-times-right",
                "why only the number itself is left out",
                r"(every\w*|all|each|others?|numbers?) .. (except|but|besides|other than) .. (me|it|itself|this|own|one|the) .. ... left .. ... right .. ... (multipl\w*|product|times)",
                r"(either |is )(before|left) .. or .. (after|right) .. ... (multipl\w*|both|nothing|so)",
                r"(left and right|before and after) .. (each|every|of) .. ... (never|not|no|except|without) .. (divid\w*|itself|zero)?",
                r"(left|before|first pass|prefix) .. ... (right|after|way back|second pass|suffix) .. ... (only|except|every\w*|all|exactly|but|not) .. ... (itself|own|missing|i|others?|left out|number|nums|else)",
                r"(every\w*|all|product of) .. (before|left) .. ... (every\w*|all|product of) .. (after|right) .. ... (itself|missing|so|together|except|exactly|which)",
                r"after .. (first|left) .. (pass|loop) .. ... (holds?|contains?|has|is|everything) .. (product|every\w*|all) .. (left|before)",
                ask="After the first pass, what exactly is in each slot, and what is still missing from it?",
            ),
        ),
        (
            wrong(
                "no-zeros",
                S,
                r"(assum\w*|suppose|given) .. ... (no|not|never|without) .. zero\w*",
                ask="Look at the examples and the rules of the problem again: may a zero be in the list?",
                unless=(r"(cannot|not assume)",),
            ),
            wrong(
                "divide",
                C,
                r"(divid\w*|division|/) .. (by|total|each|current|out|it|works?|the)",
                r"(total|whole|full|product) .. (divid\w*|/|over) .. (by|each|current|element|number)?",
                ask="What does the problem say about division? And what would it do with 0 in the list?",
                unless=(
                    r"(not|without|no division|cannot|never|would|breaks?|fails?|if .. allowed|zero (?:breaks|makes)|undefined|by zero)",
                ),
            ),
            wrong(
                "includes-self",
                C,
                r"(left|prefix) .. ... {already} .. (contains?|has|holds?) .. ... (every\w*|all)",
                r"one pass .. (is |from .. )?.. (enough|suffic\w*)",
                r"(left|prefix) .. (including|includes|with) .. (itself|current|nums|i|own)",
                ask="Take 2, 3. What is in the first slot after your first pass, and should the 2 be in it?",
                unless=(r"(not|without)",),
            ),
        ),
    ),
    "recent-requests": ProblemConcepts(
        (
            how(
                "queue",
                "how the old requests leave",
                r"(old|expired) .. (times?|requests?|ones) .. (leave|go out|are removed|get removed) .. ... (front|left|answer|remain\w*)",
                r"binary search .. ... (first|earliest) .. ... (window|at least|time)",
                r"({queue}|list|window) .. ... (append\w*|add\w*|push\w*|new|put) .. ... ({drop}|front|old\w*|while|expired)",
                r"({drop}) .. ... (front|oldest|old|too old|start|left) .. ... (while|until|older|less|smaller|before|window|as long)",
                r"(while|until) .. (front|oldest|first) .. ... (old|less|smaller|before|outside|window) .. ... ({drop}|out)",
                ask="A new request arrives. What do you do with it, and with the ones you already have?",
            ),
            how(
                "scan",
                "how the earlier requests are counted",
                r"{every} request .. ... (count|look|go|scan)\w* .. ... (earlier|before|back|previous|all)",
                ask="Which earlier requests do you look at?",
            ),
            why(
                "gone-for-good",
                "why an old request can be forgotten",
                r"(time\w*|request\w*) .. (only|never|always|not) .. (goes? up|decreas\w*|increas\w*|forward|grow\w*|go(?:es)? (?:back|down)|larger) .. ... (so|never|again|once|too old|forget|remov\w*|cannot|out)?",
                r"(too old|expired|dropped out|out of .. window|outside|old) .. ... (never|not|no|cannot|also|stay\w*|later|every) .. ... (again|back|count\w*|later|matter|return|needed|future|old|request)",
                ask="You throw a request away. How can you be sure that no later request needs it?",
            ),
        ),
        (
            wrong(
                "exclusive",
                C,
                r"({drop}|delete\w*|expire\w*) .. (as soon as|when|once|if) .. (age|difference|distance) .. (is|equals?|reaches) .. (equal to |exactly )?(the )?window",
                r"({drop}|expire\w*|too old|out|leav\w*|gone) .. ... (age|difference|distance|time)? .. (is |are |equals? |exactly |equal to |reach\w* ).. (the )?window",
                r"exactly .. window .. ... (outside|already out|not count)",
                r"exactly .. (window|old|t minus|units) .. ... (outside|not count\w*|removed?|too old|excluded|gone|drop\w*|{drop})",
                r"({drop}) .. ... (equals? to|equals|or equal|<=|exactly (?:one )?window|exactly t minus) .. ... (t minus|window|bound|old)?",
                ask="With a window of 10, a request came at time 5 and one comes at 15. How many are counted at 15?",
                unless=(r"(not removed?|still|keep|stays?|inclusive|not (?:be )?drop\w*|not too old)",),
            ),
            wrong(
                "stack",
                A,
                r"(use|using|with|need|take) .. {stack}",
                r"{drop} .. (newest|latest|most recent|last) .. (request|one|when|if)",
                ask="Which of the requests you hold gets too old first, and can you reach it?",
                unless=(r"(not|cannot|instead of)",),
            ),
        ),
    ),
    "reverse-list": ProblemConcepts(
        (
            how(
                "relink",
                "how the pointers are turned one by one",
                r"(turn|flip|make|point) .. ... (arrow|pointer|it|one|node|each) .. ... (one before|came from|previous|behind|backwards?) .. ... (keep\w*|hold\w*|sav\w*|next|ahead)",
                r"(keep\w*|sav\w*|hold\w*) .. (next|one ahead) .. ... (turn|point|flip|chang\w*)",
                r"(push|put) .. nodes .. {stack} .. ... (pop|link)",
                r"(save|store|keep|remember|hold) .. next .. ... (point\w*|set|turn\w*|prev\w*|back|reverse\w*|change\w*)",
                r"(point\w*|set|turn\w*|make|change\w*) .. (next|pointer|node|it|current|back) .. ... (prev\w*|back\w*|before|one behind|predecessor) .. ... (move\w*|advance\w*|next|step|then|end|until|one|each)?",
                r"(three|two) pointers .. ... (prev\w*|current|next)",
                ask="You stand at one node. Which pointers change, and in which order?",
            ),
            how(
                "recursive",
                "how recursion turns the rest first",
                r"recurs\w* .. ... (rest|tail|next) .. ... (point\w*|back|set|then)",
                ask="What does the recursive call give you back, and what is left to do?",
            ),
            why(
                "two-parts",
                "what stays true at every step",
                r"(prev\w*|behind|left|one part|before) .. ... (reversed|turned (?:around|round)|already) .. ... (current|front|rest|ahead|untouched|remaining|not yet|other|original|head)",
                r"(prev\w*) .. (is|points? to|holds?) .. (new |the )*(head|front|start) .. (of )?.. (reversed|turned)",
                r"{every} step .. (moves?|takes?|adds?) .. (one )?node .. ... (reversed|front|other|over|untouched)",
                ask="In the middle of the work, what do you know about the nodes behind you and the ones ahead?",
            ),
            why(
                "save-next",
                "why the next node has to be kept first",
                r"(turn|flip|change|redirect|relink|move|overwrit\w*|point|reverse)\w* .. (arrow|pointer|link|next|it) .. (without|before) .. ({store}|hold\w*|sav\w*|not\w*|remember\w*) .. ... (no way|lost|lose|cannot|never|gone|unreachable)",
                r"(no node|nothing) .. lost .. ... (sav\w*|keep\w*|stor\w*) .. next",
                r"(keep\w*|hold\w*|sav\w*) .. (hold of )?.. (next|one ahead|rest) .. ... (not lose|lost|so)",
                r"(save|store|keep|remember|hold)\w* .. next .. ... (otherwise|or|because|so|else|not) .. ... (lost|lose|unreachable|gone|reach|rest|find)",
                r"(otherwise|or|else|because) .. ... (rest|remaining|list) .. (is |gets? |would be )?(lost|lose|unreachable|gone|not reachable)",
                ask="What would you lose if you changed the pointer straight away?",
            ),
        ),
        (
            wrong(
                "recursion-free",
                "complexity",
                r"recurs\w* .. ... (no|not|without|zero|nothing) .. (additional|extra|more|further) .. (memory|space)",
                ask="What does each call keep while it waits for the next one? How many wait for a list of 1,000 nodes?",
                unless=(r"(would|unlike|not true|loop needs|iterat\w*)",),
            ),
            wrong(
                "returns-head",
                C,
                r"(return|give back|hand back|give|answer) .. (original|old|same|first|former) .. (head|node|start)",
                r"returns? .. (old |original |same )?head .. (because|since|as|which|still|at|of|,|now)?",
                r"head .. (still|now|then) .. (points?|is) .. (first|new|front|start)",
                ask="Reverse 1, 2. Which node does head name at the end, and what follows it?",
                unless=(r"(new head|prev\w*|not|if .. (?:empty|none|null)|empty|instead|single|one node)",),
            ),
            wrong(
                "relink-first",
                A,
                r"(point|set|turn) .. (node|it|pointer) .. (back\w*|prev\w*) .. first .. ... (follow|use|go) .. next",
                r"still reachable from it",
                r"(set|change|point|turn)\w* .. (next|pointer) .. (first|to prev\w*|back) .. ... (afterwards|then|and then|and) .. (use|follow|go|move)\w* .. (current )?.. next",
                ask="Right after that change, where does the next pointer of this node lead?",
                unless=(r"(save|saved|stored?|kept|keep|remember\w*|temp\w*|before)",),
            ),
            wrong(
                "copies-values",
                A,
                r"(copy|swap|read|collect|put) .. values? .. (into|back|list|array|nodes?|and)",
                ask="What does the problem say about how the list has to be reversed?",
                unless=(r"(not|without|instead)",),
            ),
        ),
    ),
    "rotated-search": ProblemConcepts(
        (
            how(
                "sorted-half",
                "how each step chooses a half",
                r"(side|half) .. ... (normal order|sorted|in order) .. ... (between|fits?|inside|lies|ends)",
                r"(which|one|left|right|find|whether|that) .. (half|side|part)?.. (is )?.. sorted .. ... (target|inside|between|lies|within|range|check|there)",
                r"(sorted|normal) .. (half|side|part) .. ... (target|inside|between|lies|within|range|contain\w*|there)",
                ask="At the middle element, how do you decide which half to throw away?",
            ),
            why(
                "one-half-sorted",
                "why the choice of the half is safe",
                r"(at least |always )?(one|either) .. (half|half|side\w*|part|two|halves) .. (is |are |must be |always )*(always )?.. (sorted|in normal order|in order|ordered)",
                r"(between|inside|within|fits?) .. (ends?|endpoints?|first and last|range|bounds) .. ... (has to|must|only|there|otherwise|else|can only|other)",
                r"(rotation point|pivot|break|drop|jump) .. (only )?.. (one|at most one|other) .. (half|side|part)",
                ask="What can you always say about at least one of the two halves, and why does that settle it?",
            ),
        ),
        (
            wrong(
                "plain-order",
                S,
                r"assum\w* .. ... (plain|normal|fully|completely|whole|ascending) .. (sorted|ascending|order)",
                ask="What does the problem say was done to the sorted list?",
                unless=(r"(not|cannot|half|one side|before)",),
            ),
            wrong(
                "plain-binary",
                C,
                r"target .. {smaller} .. (than )?.. (middle|mid) .. ... (left|always)",
                r"target .. {larger} .. (than )?.. (middle|mid) .. ... (right|always)",
                r"(normal|usual|ordinary|plain|regular|standard) binary search .. (works?|enough|still|just|because|as)",
                ask="Take 4, 5, 6, 7, 0, 1, 2 and look for 0. The middle is 7. Where does your rule go?",
                unless=(
                    r"(sorted (?:half|side|part)|which half|not|but|unless|first|also|between|and at least|and larger|and smaller)",
                ),
            ),
            wrong(
                "sort-first",
                C,
                r"sort .. (it|list|array|numbers|first) .. (again|first|then|and) .. (binary|search)",
                ask="Which index do you find in the sorted list, and which one is asked for?",
                unless=(r"(not|would)",),
            ),
        ),
    ),
    "shortest-grid-route": ProblemConcepts(
        (
            how(
                "rings",
                "how the search spreads out",
                r"(start|spread\w*|search\w*) .. ... (one move|one step|ring|same time) .. ... (two|next|until|end|meet)",
                r"(bfs|breadth[ -]first|{queue}) .. ... (start|distance|steps?|neighbours?|level|mark\w*|ring|visited)",
                r"(level by level|ring by ring|wave|one step away) .. ... (steps?|distance|end|reach\w*|two|cells?)",
                ask="In which order does your search reach the cells, and what do you store with each?",
            ),
            why(
                "first-is-shortest",
                "why the first arrival is a shortest route",
                r"distance .. (before|earlier) .. (any|every|those|all|one) .. distance .. ... (shorter|nothing|first|shortest)",
                r"(all|every\w*|each) .. (squares?|cells?|places?|positions?|nodes?) .. (distance|steps?|away|ring|level) .. ... (before|earlier|first) .. ... (shorter|shortest|nothing|no|first|closer|smaller)",
                r"(first time|first arrival) .. ... (cannot|no) .. shorter",
                r"(first arrival|first time .. (?:reach|arrive|touch)) .. ... (shortest|fewest)",
                r"(one distance|same distance|closer) .. ... before .. ... (further|farther|next|any)",
                r"(first time|as soon as|when i (?:first )?reach|when it (?:first )?reaches|first (?:reached|arrival)) .. ... (few\w*|shortest|smallest|minimum|minimal|least)",
                r"(increasing|by|in order of|non-decreasing|order of) .. (distance|steps) .. ... (first|shortest|so|fewest|closer|before)",
                r"(closer|nearer|one step|distance (?:one|d|k)|all cells .. away) .. ... (before|then|two steps?|farther|further|next) .. ... (first|shortest|so|fewest|away|reach\w*)?",
                r"(wave|rings?|levels?) .. ... (first|shortest|fewest|few\w*)",
                ask="How do you know that no shorter route to the end turns up later?",
            ),
            part(
                "mark-early",
                "when a cell is marked",
                r"mark\w* .. (when|as|on|before|while|the moment) .. (put|add\w*|push\w*|enqueu\w*|queue\w*|enter\w*)",
                ask="When do you mark a cell as visited, and what would happen if you did it later?",
            ),
        ),
        (
            wrong(
                "no-marking",
                C,
                r"(not|no|never) .. (matter|need\w*|necessary|important) .. ... (mark\w*|visited)",
                r"(circles?|cycles?) .. (never|not) .. (longer|matter|problem|hurt)",
                ask="In an open grid of 2 by 2 without marks: which cells are in the queue after three rounds?",
                unless=(r"(must|so i mark|because i mark\w*)",),
            ),
            wrong(
                "through-walls",
                S,
                r"(walk|go|step|move) .. through .. (blocked|walls?)",
                ask="What does the problem say about cells with a 1?",
                unless=(r"(not|cannot|never)",),
            ),
            wrong(
                "greedy-step",
                C,
                r"(step|go|move) .. (to )?.. neighbou?r .. (closest|nearest) .. (to )?.. (end|target|goal)",
                r"greed\w*",
                ask="What does that rule do when a wall stands right in front of the end?",
                unless=(r"(not|fails?|would|wrong|dead)",),
            ),
            wrong(
                "dfs",
                C,
                r"(as deep as possible|go deep\w*|depth first|dfs) .. ... (first path|first time|first one|shortest|minimum|fewest|arrives?)",
                r"(dfs|depth[ -]first) .. ... (shortest|fewest|minimum|first route|first path)",
                r"(first (?:route|path)) .. (found|it finds|i find) .. ... (shortest|fewest|best)",
                ask="Take an open grid of 2 by 2. Which route from corner to neighbour may a depth-first search find first?",
                unless=(r"(not|bfs|breadth|all (?:routes|paths)|every (?:route|path)|cannot|may|instead|than)",),
            ),
            wrong(
                "manhattan",
                C,
                r"(distance|answer|route|steps) .. (is|equals?|always) .. (rows? .. (?:plus|\+) .. col\w*|manhattan|difference)",
                ask="What is the answer when a wall stands between start and end?",
                unless=(r"(at least|lower|not|if)",),
            ),
            wrong(
                "diagonal",
                S,
                r"diagonal .. (moves?|steps?|too|also|allowed|as well)",
                ask="Which moves does the problem allow?",
                unless=(r"(not|no|\?|only|four|are diagonal)",),
            ),
        ),
    ),
    "sorted-first-match": ProblemConcepts(
        (
            how(
                "keep-left",
                "how the search goes on after a match",
                r"(too small|smaller) .. ... (left half|drop|lo\w*) .. ... (otherwise|else) .. ... (keep|middle|hi\w*|right)",
                r"(bisect\w*|lower bound)",
                r"(binary search|mid\w*) .. ... (at least|equal|match\w*|hit|found|not smaller|greater or equal) .. ... (left|hi|high|right end|keep\w*|continu\w*|go on|earlier|not stop)",
                r"(not stop|keep (?:going|searching|looking)|continue\w*|go on) .. ... (left|first|hit|match|found|earlier)",
                r"(smaller|less) .. ... (mid\w* plus|lo|low|left end) .. ... (hi|high|otherwise|else|right)",
                r"(lower bound|leftmost)",
                ask="The middle element equals the target. What do you do then?",
            ),
            how(
                "scan",
                "how a walk finds the first match",
                r"(walk|scan|go|loop) .. (from )?.. (left|start|beginning|through) .. ... (first|return|stop)",
                ask="Where does your walk stop?",
            ),
            why(
                "bounds",
                "what your two bounds guarantee",
                r"(hit|match|copy|found|equal) .. (not|never|may|might|could) .. (settle|enough|end|done|first|last|decide|finish)\w* .. ... (left|earlier|before|further) .. ... (keep|go on|continue|search|look|until|narrow\w*|shrink\w*)",
                r"(left of|before|below) .. (lo|low|left|it) .. ... (smaller|less|too small) .. ... (hi|high|right|from|at least|big enough|not smaller|after)",
                r"(lo|low|left) .. (and|meets?|equals?) .. (hi|high|right)?.. ... (first|only|position|spot|place) .. ... (target|could|smaller|candidate|match|can|not)",
                r"(any|every|all) .. (earlier|copy|copies|occurrence) .. ... (left|still|inside|range|before|kept|in)",
                r"(match|hit|found|target) .. ... (earlier|another|more) .. ... (left|before) .. ... (so|keep|cannot|range|may|might)?",
                ask="What do you know for certain about everything left of your lower bound?",
            ),
        ),
        (
            wrong(
                "sorts-again",
                S,
                r"(list|input|array) .. not sorted",
                ask="What does the problem promise about the order of the list?",
                unless=(r"(if|would|\?)",),
            ),
            wrong(
                "stops-at-hit",
                C,
                r"any (match|copy|occurrence) .. (is |will )?(fine|enough|do|ok)",
                r"(as soon as|when|once|if|first time) .. (mid\w*|equals?|find|found|target|match\w*) .. ... (return|stop|done) .. ... (first|because|it|that|index|mid)?",
                r"(return|stop) .. (as soon as|when|once|at|the) .. (first )?.. (match|hit|equal\w*|found|mid)",
                ask="Take 2, 2, 2 and look for 2. Which index does your search return?",
                unless=(
                    r"(not|keep|continue\w*|left|walk|scan|from the (?:left|start)|remember|save|but|end|lo|low|high|meet)",
                ),
            ),
        ),
    ),
    "sorted-pair-sum": ProblemConcepts(
        (
            how(
                "two-ends",
                "how the two pointers move",
                r"(smallest|first|lowest|{min}) .. (and|with) .. (largest|last|highest|{max}) .. ... (total|sum|below|above|too|less|more|smaller|larger) .. ... (raise|lower|move|increase|decrease|step|shift|up|down|next|swap)",
                r"(one|finger|pointer) .. (at )?.. (start|beginning) .. ... (end|back) .. ... (too much|too little|too small|too large|{larger}|{smaller})",
                r"(both ends|start and end|first and last|two pointers|left and right|each end) .. ... ({smaller}|{larger}|move|sum)",
                r"(sum )?.. {smaller} .. ... ({left}|first|lower) .. ... ({larger}) .. ... ({right}|last|upper|down)",
                r"(sum )?.. {larger} .. ... ({right}|last|upper) .. ... ({smaller}) .. ... ({left}|first|lower|up)",
                ask="Where do your pointers start, and what makes each of them move?",
            ),
            why(
                "safe-to-drop",
                "why the dropped number is not needed any more",
                r"(biggest|largest|{max}|best) .. (partner|number|value|one) .. (left)? .. ... (still|even|yet) .. (not enough|too small|below|short|less|under) .. ... (never|cannot|no|drop|go|out|useless|give up|discard)",
                r"({larger}) .. ... (left|other) .. ... (only|would|even) .. (make\w*|get\w*) .. ({larger}) .. ... (right|nothing|lost|must)",
                r"nothing .. lost",
                r"({smaller}) .. ... ({left}|smaller|first|it) .. ... (largest|biggest|right|greatest|max\w*|any|every|no|all|even) .. ... (not|no|never|cannot|too|any|drop|discard|throw|chance)",
                r"(even|already) .. (with|paired with) .. (largest|biggest|right|smallest|left) .. ... ({not}|too|still|drop|never|cannot|chance|any)",
                r"({not}|no) .. (other|partner|pair|number|element) .. ... (work\w*|fit\w*|reach\w*|enough|make|large|small) .. ... (so|drop|discard|safe|remove|move|left|right)?",
                ask="The sum is too small and you move on from the left number. How can you be sure it was not part of a pair?",
            ),
        ),
        (
            wrong(
                "wrong-way",
                C,
                r"(sum )?.. (too small|smaller|less|too low) .. ... {move} .. (the )?(right|hi|high)\b(?! number)",
                r"(sum )?.. (too large|too big|larger|bigger|greater|too high) .. ... {move} .. (the )?(left|lo|low)\b(?! number)",
                ask="The list is sorted. If you move that pointer, does the sum get larger or smaller?",
                unless=(r"({move}) .. (left|lo|low) .. ... ({move}|if|too|and) .. ... (right|hi|high)",),
            ),
            wrong(
                "both-move",
                A,
                r"(both|two) .. pointers? .. ({move}|inwards?|same time|together|at once)",
                r"{move} .. both .. (pointers?|inwards?|at once|same time|sides|ends)",
                ask="Take 1, 2, 3, 9 with target 11. Which pairs does your loop look at?",
                unless=(r"(never|only one|start|either|until|after .. found|towards each other|not both|not move)",),
            ),
            wrong(
                "same-element",
                C,
                r"(while|until) .. ({left}) .. (<=|less than or equal|at most|or equal) .. ({right})",
                ask="Take the list 3 and the target 6. What does the loop do when both pointers are on the same element?",
            ),
        ),
    ),
    "sorted-search": ProblemConcepts(
        (
            how(
                "halve",
                "how the range gets halved",
                r"(middle|mid) .. ... (drop|throw|discard|ignore|only keep) .. ... (half|part|side)",
                r"(open|look) .. (in the )?.. middle .. ... (before|after|part|half)",
                r"(powers of two|doubl\w*|exponential\w*) .. ... binary search",
                r"(middle|mid) .. ... (left|right|half|lo|hi|low|high|smaller|larger) .. ... (half|move\w*|search|plus|minus|other|continue|side|throw\w*|drop\w*|lo|hi)",
                r"(binary search|halv\w*|half) .. ... (compare\w*|middle|mid|throw\w*|discard\w*|side|half)",
                ask="What do you compare in each step, and what is left of the range afterwards?",
            ),
            how(
                "scan",
                "how a walk checks every element",
                r"(check|walk|scan|go|loop) .. ({every}|through|over|from)",
                ask="In which order do you look at the elements?",
            ),
            why(
                "other-half-out",
                "why the other half cannot hold the target",
                r"(middle|mid|half ?way) .. ... (past|over|above|larger|greater|bigger|beyond|exceeds?|too large|too big) .. ... (all|every\w*|rest|follow\w*|after|behind|right|later) .. ... (too|also|out|gone|ignore|only|front|left|larger|bigger)",
                r"(sorted|in order|ordered) .. ... (every\w*|all|nothing|half|side|before|after|left|right) .. ... ({smaller}|{larger}|not|cannot|never|too)",
                r"(middle|mid) .. ({smaller}|{larger}) .. ... (every\w*|all|nothing|whole) .. (before|after|left|right|that|half|it) .. ... ({smaller}|{larger}|too|also|not|cannot|as well)",
                r"(if|when) .. target .. (in|exists?|there) .. ... (between|inside|within|stays?|range) .. ... (lo|hi|range|bounds|low|high|them|always)?",
                r"target .. (always|stays?|must|can only|still) .. (inside|in|between|within) .. (range|lo|bounds|half|part|low)",
                ask="You throw away one half without looking at it. Why is the target certainly not in there?",
            ),
            part(
                "ends",
                "why the loop ends",
                r"(range|interval) .. (shrink\w*|smaller|gets?|strictly) .. (every|each|smaller|step|always|time|by)",
                r"(mid plus one|mid minus one|mid \+ 1|mid - 1) .. ... (shrink\w*|ends?|progress|forever|smaller|stop\w*)",
                ask="What makes sure that the range gets smaller in every step?",
            ),
        ),
        (
            wrong(
                "wrong-side",
                C,
                r"(middle|mid) .. {smaller} .. ... ({move}|continue|search|look|keep) (searching|looking|on)? (in|on|to|with|into)* (the|its)* (left|lower|first)",
                r"(middle|mid) .. {larger} .. ... ({move}|continue|search|look|keep) (searching|looking|on)? (in|on|to|with|into)* (the|its)* (right|upper|second)",
                ask="The list is sorted upwards. Where in it are the numbers larger than the middle one?",
                unless=(
                    r"(than the middle|than mid|not|otherwise .. (?:left|right)|drop|throw|discard|away|target .. (?:smaller|larger|less|greater|bigger).*)",
                ),
            ),
            wrong(
                "unsorted",
                C,
                r"(any|every|unsorted|all) .. (list|array|input|order) .. ... (sorted or not|not sorted|unsorted|works?|no matter|too)",
                r"(not|never|no) .. (need\w*|have to|has to|matter|require\w*) .. (to )?(be )?sorted",
                r"sorted or not",
                ask="Look for 1 in 3, 1, 2. The middle is 1, fine. Now look for 3 in 2, 1, 3: which way does your search go?",
                unless=(r"(only|must|linear|scan|\?|if)",),
            ),
            wrong(
                "mid-not-moved",
                C,
                r"(set|move|make|update|lo|hi|low|high|left)\w* .. (to|=|is|equals?|becomes?) .. (mid|middle) .. (not|without|instead|and|because|,|still)",
                r"(not|without) .. (mid|middle) (plus|\+) (one|1)",
                ask="The range has two elements and lo is the middle. What is lo after your step?",
                unless=(
                    r"(forever|infinite|middle is|never end\w*|would|loop\w* for|stuck|hi|high|half-open|exclusive)",
                ),
            ),
        ),
    ),
    "stair-ways": ProblemConcepts(
        (
            how(
                "last-two",
                "how each count comes from the two before it",
                r"(choose|count) .. ... (double|two) steps .. ... (binomial\w*|arrangements?|combinations?)",
                r"(last|previous|two) .. (two|counts?|answers?|values?|numbers?|results?|before) .. ... (sum|add\w*|plus|together)",
                r"(sum|add\w*|plus) .. ... (two|previous|n minus 1|n-1|one below|last two|before)",
                r"(ways|f|answer|count|dp)\(?.. (n-1|n minus 1|n minus one|i-1|one step (?:below|before)) .. ... (n-2|n minus 2|n minus two|i-2|two steps? (?:below|before)|two below)",
                r"(memo\w*|cach\w*|stor\w*|remember\w*) .. ... (each|every|result\w*|answer\w*|already|n|twice|again)",
                ask="Say you know the counts for all lower steps. How do you get the next one?",
            ),
            why(
                "last-move",
                "why the two counts add up",
                r"(last|final) .. (move|step|jump) .. ... (one|single|1) .. ... (two|double|2)",
                r"(reach|get to|come to|arrive\w*|ends?|top) .. ... (from )?.. (one|1|n minus 1|n-1) .. (step|below|away|before|or|and)?.. ... (two|2|n minus 2|n-2) .. (below|away|before|steps?|so|and|these|different)?",
                r"(not|never|no|different|separate) .. (overlap\w*|both|same|cases?|counted twice) .. ... (add|sum|so|plus)",
                ask="Think of the last move of any way to the top. What can it have been, and why do you add?",
            ),
        ),
        (
            wrong(
                "wrong-formula",
                C,
                r"(ways|answer|number) .. (is|equals?) .. (always )?.. (n divided|half|two to the|2\^n|2 to the|n squared|exactly one)",
                r"always taking two",
                ask="Count the ways for one, two and three steps by hand. Does your formula give the same numbers?",
                unless=(r"(not|at most|upper|slow\w*|calls?|time|would)",),
            ),
            wrong(
                "zero-base",
                C,
                r"(zero|0|no) ways? .. (to|for|climb\w*|with|of) .. (zero|0|no) .. (steps?|stairs?)?",
                r"(ways|base case|f|answer) .. (zero|0) .. (is|=|equals?|returns?|be) .. (zero|0)",
                ask="With that start, what do you get for two steps? Count the ways by hand and compare.",
                unless=(r"(one way|1|not|is one|would)",),
            ),
            wrong(
                "multiply",
                C,
                r"(multipl\w*|times) .. ... (two|ways|previous|last|counts?)",
                ask="Compute the number of ways for three steps with your rule and by hand.",
                unless=(r"(many times|time|not|recomput\w*|again|exponential\w*|computed|o\()",),
            ),
            wrong(
                "order-free",
                S,
                r"order .. (not|no) .. (matter|important|count)",
                ask="Are one step then two, and two steps then one, the same way in this problem?",
                unless=(r"\?",),
            ),
        ),
    ),
    "top-k-frequent": ProblemConcepts(
        (
            how(
                "count-then-pick",
                "how the most frequent values are picked",
                r"(tally|tallies|count\w*|frequenc\w*|how often) .. ... (order|sort|rank|arrange|line up)\w* .. ... (by|on) .. (their |its |the |that )?(tally|tallies|count\w*|frequenc\w*|how often) .. ... (first|last|top|take|return) .. k",
                r"(count\w*|frequenc\w*|how often|counter) .. ... ({heap}|bucket\w*|sort\w*|largest|highest|top|pick|choose|biggest)",
                ask="Once you know how often each value occurs, how do you pick the k you need?",
            ),
            why(
                "weakest-root",
                "why the right k stay in the heap",
                r"({drop}|throw\w* out|removed?) .. (smallest|lowest|weakest|least) .. ... (k|more than k|never|not|cannot) .. ... (answer|k|above|better)?",
                r"(root|top|smallest|weakest|min\w*|lowest) .. ... ({drop}|beat\w*|compare\w*|replace\w*|leaves?|kick\w*|enter\w*|gets? in|push\w* out|evict\w*|goes) .. ... (k|best|stay\w*|left|most|remain\w*|frequent|larger|so|new|only|out)",
                r"({heap}) .. (holds?|keeps?|contains?|has) .. (always |the |best |top |k )*.. (k|best|top|most) .. ... (so far|seen|weakest|root|smallest)",
                r"(bucket\w*|index) .. ... (from )?.. (highest|largest|back|end|top|most) .. ... (k|first|enough|until|most|frequent)",
                r"(sorted|sort) .. by .. (count|frequency) .. ... (first k|k first|top k|last k)",
                ask="A value was thrown out of your heap. Why can it not belong to the answer?",
            ),
        ),
        (
            wrong(
                "max-heap-k",
                C,
                r"max[ -]?{heap} .. (of )?.. (size k|k) .. ... ({drop}|largest|too big|so|top)",
                r"({drop}) .. (largest|most frequent|biggest|highest) .. ... (size|k|too big|too many|full|grows?|more than)",
                ask="Your heap is one too large. Which value has to go, and which one does your heap give you?",
                unless=(r"(not|min[ -]?heap|everything|all|smallest|weakest)",),
            ),
            wrong(
                "largest-values",
                C,
                r"sort\w* .. (list|numbers|array|input|values|them) .. ... (return|take|give|pick) .. ({max}|top|last|first|k) .. (k )?.. (largest|biggest|numbers|values|ones|elements|highest)?",
                r"(largest|biggest|highest) .. (k )?(values|numbers|elements) .. (in|of|from|are) .. (list|input|array|answer)?",
                ask="Take 1, 1, 9 with k = 1. What should come back?",
                unless=(r"(count\w*|frequen\w*|often)",),
            ),
            wrong(
                "larger-is-frequent",
                C,
                r"(larger|bigger|largest) values? .. ... (more|most) (often|frequent\w*)",
                ask="Take 1, 1, 9 with k = 1. What should come back?",
                unless=(r"(not|counts?)",),
            ),
            wrong(
                "returns-counts",
                C,
                r"returns? .. (counts?|frequenc\w*)",
                ask="Read the problem again: does it want the values, or how often they occur?",
                unless=(r"(not|with|values?)",),
            ),
        ),
    ),
    "tree-depth": ProblemConcepts(
        (
            how(
                "one-plus-max",
                "how the depth comes from the two sides",
                r"({stack}|{queue}|pairs?) .. ... (node|depth) .. ... (largest|max\w*|deepest|biggest) .. ... (depth|see|seen)?",
                r"(1|one|plus one|add one) .. ... ({max}) .. (of |one |side |subtree |depth )*.. (left|two|both|sides?|subtrees?|children|depths?)?",
                r"({max}) .. ... (left|two|both|sides?|subtrees?|children|depths?) .. ... (1|one|plus)",
                r"(level by level|bfs|{queue}|breadth[ -]first) .. ... (count\w*|levels?|depth|number)",
                ask="You know the depth of the left and of the right side. What is the depth of the whole tree?",
            ),
            why(
                "through-root",
                "why one more than the deeper side is right",
                r"(only|just|one) .. (go|walk|continue|pass|take|follow)\w* .. (into|down|through|one|to)? .. (one|either|single) .. (of the two |of the |of )?(sides?|child\w*|subtrees?|branch\w*) .. ... (deeper|{max}|best|longer|taller) .. ... (one|plus|more|1|itself|add\w*)",
                r"(longest|deepest) .. (path|way|route|branch) .. ... (root|through|one|top) .. ... (deeper|longest|one|side|subtree|child|larger|max\w*)",
                r"(root|node|itself) .. (adds?|counts?|is|contributes?) .. (one|1|for one|itself) .. ... (deeper|longer|larger|subtree|side|below|max\w*)",
                r"(empty|none|null|no node|nothing) .. ... (zero|0) .. ... (each|every|so|then|induction|correct|right|assume\w*|trust\w*|call\w*) .. ... (subtree\w*|left|children|call|one|deeper|sides?)",
                r"(call|recursion) .. (returns?|gives?|promises?) .. (correct |right |the )*depth .. (of )?.. (its |the )?(subtree|side|child)",
                ask="Take the longest path from the root down to a leaf. Which parts is it made of?",
            ),
        ),
        (
            wrong(
                "one-side",
                C,
                r"depth .. (is|equals?) .. (always )?.. (number of nodes|nodes|depth) .. (in |of )?.. (left|right) .. (subtree|side|child)",
                ask="What does that give for a tree that goes down only on the other side?",
                unless=(r"(max\w*|deeper|larger|bigger|longer|not|and .. (?:right|left))",),
            ),
            wrong(
                "adds-sides",
                C,
                r"(number of nodes|nodes) .. (in )?.. (left|right) .. ... (plus one|plus 1|depth|balanced)",
                r"left .. ... (plus|add\w*|\+|sum|and) .. ... right .. ... (plus one|plus 1|sum|depth|together|added|\+ 1)",
                r"(add|sum) .. (both|two|left) .. ... (sides?|depths?|right|subtrees?)",
                ask="A root with two leaves: what does your rule give, and how deep is that tree?",
                unless=(r"(max\w*|larger|deeper|bigger|longer|not|number of nodes|count nodes)",),
            ),
            wrong(
                "empty-one",
                C,
                r"(empty|none|null|no node) .. ... (depth|returns?|is|gives?|=) .. (one|1)\b",
                ask="What does your rule then give for a tree with a single node?",
                unless=(r"(not|single|plus|zero|0)",),
            ),
            wrong(
                "balanced",
                S,
                r"(assum\w*|suppose|given|know\w*|because|since|always) .. ... (balanced|complete|full) .. ... (log|so|depth|height)?",
                r"(height|depth|tree) .. (is )?.. always .. (log|balanced)",
                ask="What is the depth of a tree in which every node has only a left child?",
                unless=(r"(not|cannot|\?|if|test\w*|unless|for a|may|when)",),
            ),
            wrong(
                "edges",
                S,
                r"(count\w*|number of|depth is) .. edges",
                ask="How deep is a tree with a single node, according to the problem?",
                unless=(r"(not|\?|nodes? , not|instead)",),
            ),
        ),
    ),
    "tree-inorder": ProblemConcepts(
        (
            how(
                "left-node-right",
                "in which order the parts are handled",
                r"morris",
                r"rightmost .. left .. ... (link|thread|back)",
                r"left .. ... (then|before|,|first|and|next) .. ... (node|itself|record|root|value|current|visit|add|append|write) .. ... (then|and|,|after|finally|next) .. ... right",
                r"(push\w*|go\w*|walk\w*) .. ... (left) .. ... (pop\w*|take) .. ... (right)",
                ask="At one node, what do you do first, second and third?",
            ),
            why(
                "left-done-first",
                "why the values come out in the right order",
                r"(when|once|after|by the time) .. (call|left|recursion|it) .. ... (returns?|done|finished|comes? back|recorded|written|handled) .. ... (left|record\w*|written|order|already|node)",
                r"(left|subtree) .. ... ({already}|done|recorded|finished|written|handled) .. ... (node|then|before|so|itself|right)",
                r"{stack} .. (holds?|keeps?|contains?|remembers?) .. (nodes?|those|the ones) .. ... (left|not yet|waiting|still)",
                r"(induction|each call|every call|recursive call) .. ... (order|records?|subtree|correct)",
                ask="When a call comes back, what is certain about the part of the tree it was given?",
            ),
        ),
        (
            wrong(
                "preorder",
                C,
                r"(first|start) .. (write|visit|record|add|append|output|note|print|put|take|emit)\w* .. (the )?(node|root|itself|value) .. ... left",
                r"(first|start) .. (write|visit|record|add|append|output|note|print|put|take|emit)\w* .. (down )?.. (node|root|itself|value) .. ... (after|then|next|followed) .. ... left .. ... right",
                r"node .. (before|first|and then|then) .. left .. ... (then|and) .. right",
                r"(node|root|value|itself|it) .. first .. ... (left) .. ... (right)",
                r"(record|visit|write|append|add|print) .. (node|root|value|it) .. ... (then|before|and then) .. ... (left) .. ... (right)?",
                ask="A root 2 with a left child 1. Which value does your order write first?",
                unless=(
                    r"(left .. (?:then|before|first) .. (?:node|root|value|record)|not|pop\w*|preorder|after .. left|left subtree , then)",
                ),
            ),
            wrong(
                "search-tree",
                S,
                r"(assum\w*|because|since|it is|given|know\w*) .. (search tree|bst)",
                r"(output|result|values?|inorder) .. (is|are|always|just) .. (always |just |the )*(values? )?sorted",
                ask="What does the last sentence of the problem say about the tree?",
                unless=(r"(not|if|\?|only)",),
            ),
        ),
    ),
    "valid-search-tree": ProblemConcepts(
        (
            how(
                "bounds",
                "how limits travel down the tree",
                r"(lowest|smallest|minimum) .. (and|or) .. (highest|largest|maximum) .. ... (may|allowed|can|left|right|node)",
                r"(ceiling|floor|upper|lower) .. ... (left|right|child\w*)",
                r"(bounds?|limits?|range|lower and upper|min\w* and max\w*|smallest and largest|allowed) .. ... (pass\w*|hand\w*|down|narrow\w*|each|every|update\w*|child\w*|left|carry|node|recurs\w*)",
                r"(pass\w*|hand\w*|carry) .. ... (bounds?|limits?|range|smallest|lower|min\w*)",
                ask="What do you hand down to a child, and what does it check?",
            ),
            how(
                "inorder",
                "how the inorder walk checks the order",
                r"(inorder|in-order|in order) .. ... (larger|increasing|sorted|greater|previous|before|ascending|smaller|strictly)",
                ask="What do you compare during the walk?",
            ),
            why(
                "all-ancestors",
                "why a node has to fit all the nodes above it",
                r"! (enough|only|just|suffic\w*) .. (to )?(check\w*|compar\w*|look\w*) .. ... (parent|child\w*)",
                r"(every\w*|all|whole|any) .. (ancestors?|above|hangs? below|it hangs) .. ... (not only|not just|bounds?|so|limits?|fit\w*|smaller|larger|satisf\w*|respect)?",
                r"(not (?:only|just|enough)|more than) .. ... (parent|children|child|direct|immediate|neighbours?)",
                r"(parent|children|child) .. ... (not enough|is not enough|not sufficient) .. ... (deep\w*|grand\w*|subtree|below|still|root)?",
                r"(grandchild|deeper|deep) .. ... (root|violate\w*|larger|smaller|break\w*|wrong side)",
                r"(search tree|bst) .. ... (inorder|in order) .. ... (strictly|increasing|sorted|ascending)",
                r"(whole|entire|every\w*) .. (left|right) .. (subtree|side|part) .. ... ({smaller}|{larger})",
                ask="Which of the nodes above it does a node have to agree with, and why?",
            ),
        ),
        (
            wrong(
                "children-only",
                C,
                r"(enough|suffic\w*|only|just|simply) .. ... (check\w*|compar\w*|look\w*) .. ... (children|child|parent|left and right|direct)",
                r"({every}|each) (left )?(child|node) .. ({smaller}|compare\w*|with) .. ... (right|parent|child\w*) .. ... ({larger}|only|parent|fine|valid|children|so|child)",
                r"compar\w* .. (node|each|it) .. with .. (its |their )?.. (left child|two children|children|parent)",
                ask="Take the root 5 with the right child 8, whose left child is 3. What does your check say?",
                unless=(
                    r"(not|every ancestor|ancestors?|all .. above|bounds?|limits?|also|grand\w*|(?:whole|entire|left|right) subtree|inorder)",
                ),
            ),
            wrong(
                "equal-fine",
                C,
                r"(equal|same|duplicate\w*) .. (values?|numbers?|ones)?.. (are |is )?.. (fine|allowed|ok|okay|valid|accepted|possible|no problem)",
                r"(less|smaller|greater|larger|bigger) than or equal",
                ask="Is a tree with 2 at the root and 2 as its left child valid? Look for the word strictly.",
                unless=(r"(not|\?|invalid|strict\w*|return false)",),
            ),
            wrong(
                "always-ordered",
                C,
                r"(any|every|all) binary trees? .. ... (left|smaller|order\w*|larger|sorted)",
                ask="Does the problem promise that the tree you get is ordered? What would there be to check?",
                unless=(r"search|not",),
            ),
        ),
    ),
    "all-subsets": ProblemConcepts(
        (
            how(
                "in-or-out",
                "how the subsets are built",
                r"(include|take|in|with|yes) .. (or|and|,) .. (exclude|skip|not|leave|out|without|no) .. ... (each|every|element|number|recurs\w*|it)?",
                r"(each|every) .. (element|number|value|item) .. ... (copy|copies|existing|all subsets|so far|double\w*|add\w*)",
                r"(bit\w*|mask\w*|binary) .. ... (element|number|include\w*|in|subset|each|whether)",
                r"(backtrack\w*|recurs\w*|dfs) .. ... (include|choose|decide|add\w*|decision|skip|path|start)",
                ask="What do you decide for each number, and what does that give in the end?",
            ),
            why(
                "one-way-each",
                "why every subset comes exactly once",
                r"(switch\w*|bits?|on or off|yes or no|in or out|row) .. ... (one time|once|exactly one|only one|different|its own|single) .. ... (subset|one time|once|twice|again)",
                r"! (twice|two times|duplicat\w*) .. ... (once with|correct|answer)",
                r"{every} subset .. ... (one|exactly|unique|single|series|sequence|path|combination|choices|number|mask|corresponds?) .. ... (choice\w*|decision\w*|answers?|once|path|leaf|mask|yes|include\w*|in or out|number|one per)",
                r"(two|yes or no|in or out|2) .. (choices|options|decisions|possibilities|answers) .. (for|per) .. (each|every|element|number) .. ... (so|every|all|2|exactly|once|subset)",
                r"(different|distinct) .. (choices|decisions|paths) .. ... (different|distinct|no) .. (subsets?|duplicates?|two)",
                r"(nothing|none|no subset) .. (missing|missed|twice|left out|repeated)",
                ask="Pick any subset. How many ways through your method lead to it, and why?",
            ),
            part(
                "copy",
                "why the path is copied",
                r"(copy|copied|copies|new list|snapshot) .. ... (because|since|otherwise|chang\w*|same|later|else|mutat\w*)",
                ask="What would the result hold if you stored the path itself?",
            ),
        ),
        (
            wrong(
                "no-empty",
                S,
                r"empty (subset|list|set) .. (not|never) .. (count\w*|belong|part|included?|needed)",
                r"(leave|left) out .. empty",
                ask="What does the problem say about the empty subset?",
                unless=(r"(must not|not forget|may not|wrong)",),
            ),
            wrong(
                "made-twice",
                C,
                r"(every|each) subset .. (twice|two times|several times|more than once)",
                ask="Write down what your method makes for 1, 2. Is any subset there twice, and may it be?",
                unless=(r"(not|never|no|would)",),
            ),
            wrong(
                "no-copy",
                C,
                r"(append|store|save|add|record|put) .. (path|list|current|subset|it) .. ... (without|not|no) .. (copy\w*|copies)",
                r"(not|no) .. (need\w*|have to|necessary) .. (to )?copy",
                ask="After the recursion ends, what is in the path, and what do all the stored results point to?",
                unless=(r"(would|wrong|otherwise|cannot|same list|must|immutable|slices?)",),
            ),
            wrong(
                "linear-many",
                C,
                r"(2n|n squared|n|two n|twice n|2 \* n) (subsets|results|possible subsets)",
                ask="Write down all subsets of 1, 2, 3. How many are there?",
                unless=(r"(2\^n|to the|power)",),
            ),
            wrong(
                "restart-zero",
                C,
                r"(start\w*|loop\w*|begin\w*) .. (from )?.. (index )?(zero|0|beginning|first) .. (again|every|each|in every)",
                ask="With 1 and 2, which subsets does that make, and is one of them there twice?",
                unless=(r"(not|would|empty)",),
            ),
        ),
    ),
}


# --- costs that cannot belong to what they are said of -------------------------------------------


@dataclass(frozen=True)
class CostDoubt:
    id: str
    patterns: tuple[str, ...]
    ask: str
    unless: tuple[str, ...] = ()
    # Only for these problems; for all when empty.
    problems: frozenset[str] = frozenset()


_LOOP = r"(?:loop\w*|go|going|scan\w*|walk\w*|look\w*|compar\w*|check\w*|iterat\w*|multipl\w*)"
_HASH = r"({map}|{set}|lookups?|hash\w*)"
_ALWAYS = r"(guarantee\w*|always|every (?:possible |single )?(?:situation|case|input)|any case|worst[ -]case|no matter what|never more than)"
_TWICE = frozenset(("stair-ways", "non-adjacent-sum", "fewest-coins"))
COSTS = (
    CostDoubt(
        "always-constant",
        (
            rf"{_HASH} .. {_ALWAYS} .. {{constant}}",
            rf"{_HASH} .. {{constant}} .. {_ALWAYS}",
            rf"{_ALWAYS} .. {{constant}} .. {_HASH}",
        ),
        "A hash map or set is constant on average. What happens to one lookup when many keys land in the same place?",
        unless=(
            r"(average|not|amorti[sz]ed|expected|usually|but|space|memory|pointers?|variables?|letters?|alphabet)",
        ),
    ),
    CostDoubt(
        "step-for-all",
        (
            r"{constant} ... (so|therefore|hence|thus|means|which makes) .. (the )?.. (whole|entire|total|complete|overall|algorithm|solution|"
            r"running time|everything|all) .. ... {constant}",
            r"(whole|entire|total|overall|everything|all|this|algorithm|solution|grouping|it) .. {constant} .. (because|since|as) .. ... "
            r"(lookup\w*|access|{map}|{set}|each|one)",
            r"(because|since|as) .. ({map}|{set}|lookups?|access\w*|table) .. {constant} .. ... (all|whole|total|everything|runs?|takes) .. {constant}",
            r"({map}|{set}|lookups?|access\w*|table) .. constant .. (so|therefore|thus|hence) .. ... {constant}",
        ),
        "That is the cost of one step. How many times does the step run for a list of n values?",
        unless=(r"(per|each) (operation|call|get|put|lookup|step)", r"(space|memory|extra)"),
    ),
    CostDoubt(
        "loops-linear",
        (
            r"(nested|two|double) .. loops? .. ... {linear}",
            r"(each|every|all) .. ... {loop} .. (over |through |at |with )*.. (all|every|each|whole|entire|rest|others?|other) .. ... {linear}".replace(
                "{loop}", _LOOP
            ),
            r"(every|all|each) .. pairs? .. ... {linear}",
        ),
        "For one value, how many others does the inner step look at? And for all n values together?",
        unless=(
            r"({map}|{set}|{queue}|{stack}|{square}|at most once|once|separate|after (?:each other|another)|one after|"
            r"space|memory|not|nested loops? (?:is|are|takes?) {square}|instead|avoid\w*|log|better|letters?)",
        ),
    ),
    CostDoubt(
        "sort-linear",
        (
            r"sort\w* .. ... {linear}",
            r"{linear} .. ... (because|since|as) .. ... sort\w*",
        ),
        "What does the sort itself cost? The whole can't be faster than its slowest part.",
        unless=(
            r"(log|already sorted|is sorted|are sorted|not sort\w*|without|instead|no sort\w*|counting sort|bucket\w*|space|memory|avoid\w*|"
            r"sorted (?:order|lists?|input|array|half|halves)|after (?:the )?sort\w*|sweep .. {linear}|extra|slower|dominat\w*)",
        ),
    ),
    CostDoubt(
        "scan-constant",
        (
            r"(whole|entire|all|every|through) .. (list|stack|array|table|elements?|values?|entries|nodes?|items?) .. ... {constant}",
        ),
        "How many elements does that step look at when there are n of them?",
        unless=(r"(space|memory|each|per|not|once|extra|average|instead|without|only|letters?|alphabet)",),
    ),
    CostDoubt(
        "stores-constant",
        (
            r"{store} .. (every|each|all|visited|seen|the) .. ... {seen} .. ... (memory|space) .. {constant}",
            r"{store} .. (every|each|all|visited|seen|the) .. ... {seen} .. ... {constant} .. (memory|space)",
        ),
        "How many things are in it at the end, for a long input?",
        unless=(r"(alphabet|26|twenty|letters?|fixed|besides|not|at most k|only k|instead|two pointers|pointers?)",),
    ),
    CostDoubt(
        "scan-then-halve",
        (
            r"(loop|scan|walk|linear|one by one|go) .. ... binary search .. ... {log}",
            r"(walk|scan|step|go|move|loop) .. (left|back|right|along|outwards?) .. ... {log}",
        ),
        "What does the walk cost on its own, when the list is long? Which part is the slowest?",
        unless=(r"(instead|{linear}|not|without|rather than|better|slower|o\(n)",),
    ),
    CostDoubt(
        "recursion-linear",
        (
            r"(plain|naive|simple|without (?:caching|memo\w*|a cache|storing|remembering)|no (?:cache|caching|memo\w*)) .. ... {linear}",
            r"(calls? itself twice|two (?:recursive )?calls|recurs\w* .. (?:both|twice|two)) .. ... {linear}",
        ),
        "Write down the calls for n = 5. How many are there, and how often is the call for 2 made?",
        unless=(r"(but|{square}|exponential|with (?:caching|memo\w*|a cache)|memo\w* makes|space|not linear|instead)",),
        problems=_TWICE,
    ),
    CostDoubt(
        "inner-loop-square",
        (
            r"(while|loop|inner|nested) .. ... (inside|in|within|nested) .. ... {square}",
            r"two pointers .. ... {square}",
            r"(left|edge|pointer|window|start) .. (many|several|lots|a lot|again|often|n times|more than once) .. ... {square}",
        ),
        "Count over the whole run: how often can one element enter, and how often can it leave?",
        unless=(r"(not|looks?|seems?|brute|but|instead|better|slower|would|pairs?|naive|although|though|even)",),
        problems=frozenset(("recent-requests", "longest-unique-window", "sorted-pair-sum")),
    ),
    CostDoubt(
        "list-removal-constant",
        (
            r"(remov\w*|delet\w*|tak\w* out) .. ... (plain|normal|python|simple|ordinary|middle|array) .. ... {constant}",
            r"(plain|normal|python|simple|ordinary) (list|array) .. ... (remov\w*|delet\w*|tak\w* out|every operation) .. ... {constant}",
        ),
        "What has to happen to the elements behind it when one leaves the middle of a list?",
        unless=(r"(not|linked|doubly|end|last|slower|node|would|instead)",),
    ),
    CostDoubt(
        "every-with-every",
        (
            r"(every|each) (?:node|element|value) of one .. ... (every|each|all) .. (?:node|element|value) .. (of )?.. other",
            r"o\((?:m\*n|mn|mtimesn|n\*m)\)",
        ),
        "After one comparison, how many nodes are done with? So how many comparisons can there be?",
        unless=(r"(not|instead|would|brute)",),
        problems=frozenset(("merge-sorted-lists",)),
    ),
    CostDoubt(
        "one-path",
        (
            r"(one|single) (path|branch|side) .. ... (o\((?:h|height|d|depth|logn|log\(n\))\)|{log}|height)",
            r"(o\((?:h|height|logn|log\(n\))\)|{log}) .. ... (one|single) (path|branch|side)",
        ),
        "Every node has to appear in the answer or be checked. How many nodes does your method leave out?",
        unless=(r"(space|memory|stack|not|at a time|waiting)",),
        problems=frozenset(("tree-inorder", "tree-depth", "valid-search-tree", "level-order")),
    ),
    CostDoubt(
        "passes-multiply",
        (r"(two|both|left|right) .. pass(?:es)? .. ... {square}",),
        "Do the two passes run one after the other, or one inside the other? Count the steps for n values.",
        unless=(r"(not|instead|brute|would|slower|pairs?)",),
        problems=frozenset(("product-of-others",)),
    ),
    CostDoubt(
        "tree-log",
        (r"(tree|height|down|levels?|nodes?) .. ... {log}", r"{log} .. ... (tree|height|levels?|down)"),
        "How many nodes does your code visit? And how deep is a tree where every node has one child?",
        unless=(r"(balanced|space|stack|not|if|best case|{linear}|memory|height)",),
        problems=frozenset(("level-order", "tree-depth", "tree-inorder", "valid-search-tree")),
    ),
    CostDoubt(
        "forgets-edges",
        (r"o\(v\)", r"edges .. (not|no) .. (matter|count|cost)"),
        "What does your method do with each prerequisite pair, and how many of those can there be?",
        unless=(r"(space|memory|not o\(v\)|queue holds|at most)",),
        problems=frozenset(("course-order",)),
    ),
    CostDoubt(
        "border-only",
        (r"o\((?:rows|m|r)\+(?:cols|n|c|columns)\)", r"(time|is|takes) .. rows? plus col\w*"),
        "How many cells can the search visit in an open grid of 100 by 100?",
        unless=(r"(not|space|path|steps?)$",),
        problems=frozenset(("island-count", "shortest-grid-route")),
    ),
)
