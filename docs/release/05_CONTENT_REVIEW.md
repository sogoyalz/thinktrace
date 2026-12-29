# Learning content

Status: **IMPLEMENTED — HUMAN REVIEW REQUIRED.** Programs have run every piece of code, and the texts were read for mistakes with computer help. No teacher or engineer has approved an item, and none is marked as approved.

## What was checked, and how

| Content | Items | Code run and compared | Read for mistakes | Approved by a person |
|---|---:|---|---|---:|
| Problems (statement, limits, examples, hints, approaches) | 30 | Yes, 287 tests | Twice (22 and 29 December) | 0 |
| Reference solutions | 30 | Yes, and 971 broken versions of them | Twice | 0 |
| Knowledge answers | 287 | Only their Python and SQL examples | Twice | 0 |
| Debugging challenges | 30 | Yes: the failing case fails as described, the mended code passes | Twice | 0 |
| Interviews: strong, weak, recovery | 90 | The code of those that are replayed | Once (24 December) | 0 |
| Lessons, listening lessons, drills, comparisons, design topics, spoken exercises | the rest of the 1,086 | No | Once (24 December) | 0 |

"Read" means one reading by the author of these changes with computer help. It finds false and inexact statements. It does not tell whether a text teaches well.

## Mended

| Where | Problem | Now |
|---|---|---|
| Duplicate Check | A solution that forgot the largest number so far passed all tests | One more test |
| LRU Cache | Three kinds of wrong solution passed: changing a key did not make it recent, or left a second entry behind | Three more tests |
| Top K Frequent | Nothing said that k is never larger than the number of different values | Said in the limits |
| Tree Inorder | An edge case spoke of chains "beyond the recursion limit", which the limits do not allow | It names the deepest chain that is allowed, 500 levels |
| Two database answers on indexes | "Every update must also update each index." An update of a column outside the index often does not | Only updates that change what the index holds |

## Strength of the problems' tests

`tools/broken_solutions.py` breaks each reference solution in one small place at a time.

| | Before | Now |
|---|---:|---:|
| Broken solutions tried | 971 | 971 |
| Wrong, and passed every test | 5 | 0 |
| Passed, and gave the right answer to 600 random inputs too | 146 | 146 |

The 146 are mostly the same solution written differently, or changes in helper code. This shows that small slips in *these* solutions are found. A learner's quite different wrong solution could still pass.

## Review states

`python -m tools.content_review status` gives every item one of five states, worked out from the tests and the record of decisions: 953 unreviewed, 108 automatically checked, 25 waiting for a person (the starter list), 0 approved, 0 to be revised. A program cannot approve: approval needs a named person's decision about the exact text, and ends when the text changes.

## Known, and left

- **A hint in Fewest Coins** says "Picking the largest coin first can fail. Try the smallest amounts first instead." It means small *amounts*, and can be heard as small *coins*. It is also a recorded clip, so changing it needs a new paid recording.
- **The recording `onb-04`** would be untrue on a hosted site. No page plays it.

## What a person has to do

Start with `uv run python -m tools.content_review page --reviewer yourname --starter`: 25 items, five problems with their solutions and interviews. The steps are in [CONTENT_REVIEW.md](../CONTENT_REVIEW.md).
