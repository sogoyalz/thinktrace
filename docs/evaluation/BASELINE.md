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

**Known mistakes that are left**
- A linear time is not questioned when the code has nested loops.
- Two test cases count without what they should give. The text asks for it.
- An idea told without its usual words ("I remember where I met each number") is not recognised. The text says that the learner may have had an approach.
- "The same number twice" is not recognised as duplicates.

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
