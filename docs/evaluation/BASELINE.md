# The frozen baseline of the feedback rules

**rules-v2, revision 4, 22 December 2026.** These are numbers about words that the project wrote itself. They are not accuracy, and they do not show that anybody learns from the feedback. Only people can judge that ([README.md](README.md)).

## Written cases

43 short cases about Pair Sum, written for this purpose: for each of the six parts one clear, one deceptive, one in other words, one with the part left out and one where the learner changes their mind, and some more for denials, an answer with no words, and a good explanation beside code that fails. They are in `apps/api/tests/data/feedback_cases.json`, each with the level a fair reader would give.

| Outcome | Revision 3 | Revision 4 |
|---|---:|---:|
| As wanted | 34 of 43 | 39 of 43 |
| Misleading praise: more was seen than is there | 6 of 43 | 2 of 43 |
| Missed: something is there and was not seen | 3 of 43 | 2 of 43 |
| Unfair warning | 0 of 43 | 0 of 43 |
| Quotes that are not the learner's own sentence at its own time | 0 | 0 |

The cases were written while the rules were being mended, so the second column is what was mended and not a forecast. Do not use them in the evaluation with people.

**Mended in revision 4**
- "It works because all the tests passed" was taken for a reason why the code is correct.
- "I did not test an empty list" was taken for testing it.
- "I will not assume anything" was taken for an assumption.
- A structure that the learner said they use, and that is not in the final code, was not mentioned when no known approach was recognised.

### The four that are still wrong

Each cause was found by changing one thing in the case at a time.

| Case | Wanted, got | Cause | What stays limited |
|---|---|---|---|
| "O(n) time and O(1) space, because each value is visited once", with two nested loops in the code | Check this, found | A stated time is compared with the usual times of the problem, and O(n) is one of them. The code is only searched for a map or a set, to question a constant space. Nobody counts its loops | A right cost for another solution passes. Counting loops is not enough: some nested loops are linear, as in a sliding window |
| "I would test duplicates, an empty list and negative values" | Partly, found | Two named cases give "found". Results are not looked for; the text only asks the learner to check that they said them | A list of cases counts as a test plan |
| "I walk through the numbers once and remember where I met each one…" | Found, not observed | An approach is recognised by the words of the known descriptions, or by a phrase like "use a map". "Remember" counts as "store", which is too little. Adding "keep each one in a map" was not enough either | Any approach told as a story, without the usual words, is missed. The unseen cases show how often |
| "Let me try a list with nothing in it. Then the same number twice…" | Found, partly | "Twice" does count as duplicates. But a sentence with one case needs a word for testing, and "try" is in the sentence before. With "Then I try…" it is found | Sentences are read one at a time |

They were not mended here: the first and third need more than another word in a list, and a change of the rules after the unseen cases were run would have made those worthless.

## The teaching interviews, spoiled

`cd apps/api && uv run python -m thinktrace_api.feedback.check_rules`. Revision 4 changed none of these numbers.

| Input | Cases | Parts where something was found |
|---|---:|---:|
| Strong interviews | 25 | 92.0% |
| The same, every sentence denied | 25 | 16.0% |
| Nonsense with reason words | 30 | 4.4% |

| Knowledge answers (another check, 287 questions) | Points matched |
|---|---:|
| Key points with their words shuffled | 23.7% |
| Key points as a bag of words | 38.0% |

The strong interviews here are the 25 scripts named `-strong`. The five older ones are named `-good` and are not part of the numbers.

## After revision 8

The tables on this page are of **revision 4** and stay as they are. The files in `tests/data/` hold the numbers of today. What moved, on 23 December 2026: strong interviews 92.0% to 91.3%, interviews that recover 79.4% to 77.2%, denied ones 16.0% to 14.7%. The first of the four cases above that were wrong, two nested loops with a linear time, is now asked about. All of it: [FEEDBACK_REPORT.md](https://github.com/sogoyalz/thinktrace/blob/13cdd7c/docs/FEEDBACK_REPORT.md).

On 29 December 2026 two answers about database indexes were made exact (an update changes only the indexes that hold a changed column). No rule changed. Two rows of scrambled words moved: every point matched in 22 instead of 20 shuffled answers, and in 89 instead of 92 bags of words, of 287.

## After revision 9

On 24 December 2026 the level "Not checked" came in. Signs found: strong interviews 91.3% to 74.7%, interviews that recover 77.2% to 61.1%; with what is quoted and not checked they are as before. Of the 43 written cases 34 are as wanted and 7 are "not judged". Of the 132 cases below 15 got too much praise and now 9 do. A new sealed set of 113 and what it showed: [FEEDBACK_REPORT.md](https://github.com/sogoyalz/thinktrace/blob/13cdd7c/docs/FEEDBACK_REPORT.md).

## After revision 10

On 24 December 2026, later the same day, replies that turned down right answers were mended. Strong interviews and those that recover are unchanged. The strong ones with every sentence denied: signs found 10.7% to 11.3%, with what is quoted 14.0% to 14.7%. Nonsense with reason words: still 0.6%, with what is quoted 5.6% to 6.7%. The 43 written cases are unchanged. Of the 132 cases below two moved, from "Not observed" to "Not checked". Everything: [FEEDBACK_REPORT.md](https://github.com/sogoyalz/thinktrace/blob/13cdd7c/docs/FEEDBACK_REPORT.md).

## After revision 11

On 24 December 2026 "I didn't find" became "I didn't recognise", costs of two sizes are quoted, and test cases are no longer quoted as the approach. Interviews that recover, found or quoted: 77.2% to 77.8%. Everything else here and all 132 cases below: unchanged. More: [FEEDBACK_REPORT.md](https://github.com/sogoyalz/thinktrace/blob/13cdd7c/docs/FEEDBACK_REPORT.md).

## After revision 12

On 28 December 2026 the rules became `rules-v4`: they read relations between ideas (`concepts.py`), the work that a sentence describes (`work.py`), and lists of names. The meaning of one level changed: a reason that states what a problem hangs on can be "found". That principle, "a reason is never praised", was given up on purpose, because it also hid right answers.

- Strong interviews: signs found 74.7% to 88.0%. With what is quoted: 91.3% to 88.7%, because a cost whose reason does not lead to it is no longer taken as it stands. Interviews that recover: 61.1% to 73.3%.
- Weak interviews: signs found 5.0% to 8.9%. They name how a way works in a few short remarks; that is now heard.
- Of the 43 written cases 39 are as wanted (34 before): five right explanations are no longer "not judged".
- Of the 132 cases below 107 are as wanted (72 before).
- Two mistakes of the old rules came to light. "I reverse the links" was taken for a change of plan, and the repair of misspelled words turned "compare" into "compar" (new in this revision, mended before it was finished).

Four new sets, each run once on both revisions: [FEEDBACK.md](../FEEDBACK.md#what-was-measured). Raw results: `tests/data/feedback_release_results.json`, `…_blind_…`, `…_third_…` and `…_fourth_results.json`.

## Changing a rule

`tests/test_feedback_cases.py` compares every number with `tests/data/feedback_baseline.json`. When a change is meant, raise `RULES_REVISION`, freeze the numbers again and say here what moved.

## Unseen cases: written before they were run

132 cases about ten other problems are in `apps/api/tests/data/feedback_unseen.json`. They, their labels and the program that counts (`tests/unseen_feedback.py`) were committed before the rules were run on them. Rules: revision 4, files `fcb87a91eef106c3`.

How they were labelled, for the part that the case is about:

| Label | When |
|---|---|
| Found | The part is explained with what it needs: how the method works, why the answer is right, time and space that fit the code, two test cases with results, or decisions with reasons |
| Partly | Something true is there and something needed is missing |
| Check this | It does not go with the problem, the code or a plain fact |
| Not observed | Nothing about this part, or only that it was not done |

### Result, 23 December 2026

**75 of 132 as wanted: 56.8%.** The 39 of 43 above are from cases that the rules were mended on, so they looked much better than the rules are. Always answering "found" would give 44.7%.

| Kind | Cases | As wanted | Misleading praise | Missed | Unfair warning | Share (95% interval) |
|---|---:|---:|---:|---:|---:|---:|
| Clear, usual words (control) | 12 | 11 | 0 | 1 | 0 | 91.7% (65 to 98) |
| Right, in other words | 20 | 5 | 0 | 15 | 0 | 25.0% (11 to 47) |
| Wrong reasoning, said fluently | 20 | 3 | 13 | 4 | 0 | 15.0% (5 to 36) |
| Negations | 20 | 15 | 1 | 4 | 0 | 75.0% (53 to 89) |
| Other approaches that work | 20 | 13 | 0 | 7 | 0 | 65.0% (43 to 82) |
| Incomplete | 20 | 15 | 2 | 3 | 0 | 75.0% (53 to 89) |
| Impressive words, wrong or empty | 20 | 13 | 2 | 5 | 0 | 65.0% (43 to 82) |
| **All** | 132 | 75 | 18 | 39 | 0 | 56.8% (48 to 65) |

| Part | Cases | As wanted | Misleading praise | Missed | Unfair warning | Share (95% interval) |
|---|---:|---:|---:|---:|---:|---:|
| assumptions | 13 | 5 | 4 | 4 | 0 | 38.5% (18 to 64) |
| approach | 43 | 21 | 0 | 22 | 0 | 48.8% (35 to 63) |
| correctness | 29 | 19 | 6 | 4 | 0 | 65.5% (47 to 80) |
| complexity | 28 | 18 | 7 | 3 | 0 | 64.3% (46 to 79) |
| testing | 13 | 9 | 1 | 3 | 0 | 69.2% (42 to 87) |
| communication | 6 | 3 | 0 | 3 | 0 | 50.0% (19 to 81) |

| Wanted | Got: found | Partly | Check this | Not observed |
|---|---:|---:|---:|---:|
| Found | 33 | 4 | 0 | 22 |
| Partly | 2 | 18 | 0 | 5 |
| Check this | 7 | 8 | 6 | 8 |
| Not observed | 0 | 1 | 0 | 18 |

What it says:

- **Wrong reasoning is the worst part.** Of 20 fluent wrong statements 3 were questioned and 13 got some praise, 7 of them the full "found". "Taking the largest coin first is always right, because a big coin covers more" is one.
- **Other words are mostly missed.** 15 of 20 right explanations in plain words were not fully seen. The learner then reads that nothing was observed, though the explanation was good.
- **Nobody was warned without a reason** in these cases, and empty big words were never called "found".
- When the rules said "found", it was so in 33 of 42 cases (79%). When it was so, they said it in 33 of 59 (56%).

What it does not say: the cases are synthetic, written with computer help by the same hand that worked on the rules, who knew them. Nobody else checked the labels. The kinds were chosen to be hard and in equal parts, so the share is not what a learner would meet. The interval covers chance in the choice of cases and nothing else. This is not accuracy with learners (TT-14 stays open).

**No rule was changed because of this set.** `data/feedback_unseen_results.json` holds the level of every case. From now on the cases are seen: after a change of the rules they can show what moved, and a new claim needs a new set.

## After revision 13

On 30 December 2026 promises of [FEEDBACK.md](../FEEDBACK.md) that the rules did not keep were mended: "I store every value in a dictionary" beside code without one is asked about, a logarithmic time beside a loop through the whole input too, someone who corrects themselves is not asked about what they took back, and a sentence that denies its own cost is asked about. Every number on this page and all 132 cases below: unchanged. What it changed on cases written for it, and on a sealed set run once: [the audit](../audit/2026-12-30/12_FEEDBACK_ENGINE_EVALUATION.md).

## After revision 14

On 31 December 2026 the most usual reason for Anagram Check, "they are anagrams exactly when their sorted letters are equal", was still answered with "I can't tell whether the reason holds". It is now recognised, in both orders and with "if and only if"; the same sentence with "different", "not equal" or "not anagrams" is not. Every number on this page: unchanged.
