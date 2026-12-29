# 03 Feedback evaluation

**Status: PARTIALLY VERIFIED.** Measured on synthetic statements with automated labels. **No person has rated anything.**

## Sets

| File in `apps/api/tests/data/` | Statements | Problems | Used as |
|---|---:|---:|---|
| `feedback_dev.json` | 105 | 11 | development |
| `feedback_unseen.json`, `feedback_holdout.json`, `feedback_final.json` | 132, 106, 113 | 10, 9, 27 | older sets, seen before this work |
| `feedback_release.json` | 180 | 30 | held out, run once |
| `feedback_blind.json` | 91 | 30 | held out, run once, unusual words |
| `feedback_third.json` | 98 | 30 | held out, run once |
| `feedback_fourth.json` | 95 | 30 | held out, run once |

The last four were labelled and committed before anything was run on them. Their first results, on the old and on the new rules, are in the `…_results.json` files and never change. After its run each set was used to mend the rules, so today it is development material like the others.

One hand wrote the statements, the labels and the rules. That is the largest weakness of all these figures. The common misconceptions come back in every set in other words, so the sets are not independent of each other either.

## First runs, raw counts

| | First, 180 | Second, 91 | Third, 98 | Fourth, 95 |
|---|---:|---:|---:|---:|
| As labelled, old → new | 65 → 150 | 11 → 38 | 15 → 61 | 21 → 70 |
| Praise that was deserved (precision), old | 50 of 71, 70% | 4 of 18, 22% | 3 of 22, 14% | 5 of 21, 24% |
| Praise that was deserved, new | 89 of 93, 96% | 13 of 21, 62% | 20 of 28, 71% | 23 of 24, 96% |
| Good statements praised (recall), old → new | 50 → 89 of 97 | 4 → 13 of 36 | 3 → 20 of 35 | 5 → 23 of 32 |
| Good statements warned about, old → new | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 1 of 32 |
| Wrong statements asked about, old → new | 25 → 62 of 70 | 9 → 24 of 53 | 13 → 38 of 60 | 19 → 47 of 60 |
| Wrong statements praised, old → new | 15 → 4 of 70 | 13 → 8 of 53 | 17 → 8 of 60 | 14 → 1 of 60 |
| "Not checked", new | 4 of 180 | 14 of 91 | 15 of 98 | 4 of 95 |

By part and by kind of statement: `by part` and `by kind` in the result files.

## Against the aims of the brief

| Aim | Result |
|---|---|
| No wrong praise in a critical suite | 1 of 364 wrong statements in the eight sets, all seen by now, gets praise: "some signs" for `vocabulary-17`, named in the test. A guard against going back, no forecast. PASS as a regression suite |
| At least 95% of explicit praise deserved on held-out statements | Reached on the first and the fourth set, **missed on the second and third**. All four together: 145 of 166, 87%, over states of the rules that got better in between. NOT shown in general |
| Better at finding misconceptions | 66 of 243 → 171 of 243 on the four first runs. PASS |
| No material loss on right answers | 1 of 200 good statements was warned about (mended since); recall rose in every set. PASS |

## Repeat it

```sh
cd apps/api
uv run python -m tests.unseen_feedback --set fourth          # any set, on today's rules
uv run python -m thinktrace_api.feedback.check_rules         # the spoiled interviews
uv run pytest tests/test_concepts.py tests/test_feedback_cases.py tests/test_feedback_sets.py
```

## For two independent people

[STATEMENTS.md](../evaluation/STATEMENTS.md) and `tools/review_cases.py`: 89 statements over all 30 problems with the problem, a right answer for comparison, the statement, one question to judge by, five choices and a reason. Then agreement between the two, the labels and the rules against what both chose, and what to do when they differ. **HUMAN REVIEW REQUIRED.** What to trust least is listed first in the comparison: `labels_to_mend`.
