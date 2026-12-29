# 02 Feedback engine

**Status: FIXED AND VERIFIED** for the faults named below, on synthetic statements. **HUMAN REVIEW REQUIRED** before anybody may say that the feedback is right. How it works for a reader is in [FEEDBACK.md](../FEEDBACK.md); this page says what changed and why.

## What was wrong

| Fault | Seen in | Repair |
|---|---|---|
| A bare list of terms was praised | Audit, 1 of 100 parts twice | `is_word_list` in `reading.py`: names in a row are set aside and the page says that nothing was said about them |
| "O(1) lookup in every possible situation, so the entire algorithm is O(1)" passed | Brief | Doubts about costs: a step taken for the whole, "always" for a hash map |
| Right words in the wrong order were praised ("I store it and then check") | Sealed set | Ideas are relations in an order (`concepts.py`, `concept_data.py`) |
| A wrong reason beside a usual cost got "some signs" | Second and third unseen set, 6 of 8 wrong praises | `work.py` reads how much work is described; the cost gets credit only when the words lead there |
| Right reasons were never praised | By design since revision 9 | A reason that states what the problem hangs on is "found" |
| A guess counted like an explanation | – | States explained, brief, unsure, missing |
| "I reverse the links" was read as a change of plan | New test | `_CHANGED` asks for what is reversed |
| Misspelled words were mended into stems ("compare" to "compar") | Second unseen set | Stems and other endings are left alone |

## What the brief asked for

| Asked | Where |
|---|---|
| Mentioning, understanding, incomplete, incorrect, guessing, irrelevant told apart | states of `concepts.py`; doubts; "fits another problem" in `sense.py` |
| Contradicting oneself | later words win; a doubt is dropped when the learner mends it (`_mended`); words against final code and tests in `session_rules.py` |
| Negation | `denies`, `turns_round`, `_NOT_THIS` |
| Partial credit | "brief", "unsure" and one half of a reason give "some signs" with one question |
| Evidence | every finding quotes the learner's sentence with its time |
| Missing ideas | the question for the first idea that nobody heard |
| Correctness apart from communication | own criteria; communication never looks at correctness and the other way round |
| Local, no paid service, nothing sent away | rules only, no network |

## What it still cannot do

It does not understand. It knows 89 ideas, 103 mistakes and 16 false costs in 689 wordings. In words it does not know, a right reason is missed (about one in four in the last unseen set) and a wrong one is not noticed (about one in five). An argument across several sentences is not followed. A new problem needs its ideas written down.

`concept_data.py` is long (about 2,000 lines) and is data, one pattern on one line. Adding to it is easy; adding without a new unseen set proves nothing.

## Later on 29 December: what comes after the findings

Seen while taking pictures of a good session, and repaired:

| What | Before | Now |
|---|---|---|
| The question under "Do this next" | Always about the reason, if one was given. A right and proven one was met with "Is this true for every input? Try to find one where it is not" | What does not fit comes first, then what is not checked or not complete, then what was found. A found reason is still tested, because the rules praise wrong ones too: "Which input would test this hardest?" |
| Which cost it is about | The first one, often that of the plan that was dropped | The last one, which is that of the code |
| The exercise on costs (BUG-021) | For 23 of 30 problems "Explain why your sliding window is linear", also after a hash map or a linked list | One from the bank about the same kind of work, for every problem. A test keeps it so |

The findings themselves did not change.
