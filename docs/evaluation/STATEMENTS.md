# Rating single statements

**Status: not done.** Nobody has rated anything yet. The labels in `apps/api/tests/data/feedback_*.json` were given by the hand that wrote the cases and worked on the rules, with computer help. They are automated labels. Until two people have rated them, every figure in [BASELINE.md](BASELINE.md) is a comparison of the rules with those labels, and with nothing else.

This is the smaller first step. It needs two people for about ninety minutes, and no learners. Comparing whole sessions of real learners is described in [README.md](README.md).

## Who

Two people who can solve these problems, have not worked on the rules, and do not talk about the statements until both have finished.

## Steps

1. Make one page for each: `uv run python -m tools.review_cases page --reviewer r1`, then `r2`. Each page has the same 90 statements in another order, with the problem, one right answer for comparison, the statement, the question to judge it by, five choices and a field for the reason. It works offline and never shows a label or what the rules found.
2. Each person rates alone and saves the file. The words mean:

   | Choose | When |
   |---|---|
   | Shown | Right, and complete enough for this one part, in whatever words |
   | Partly | Right as far as it goes, with a clear piece missing or too vague |
   | Wrong | It says something about this part that is not true for this problem |
   | Not there | It says nothing about this part, or only names things |
   | Cannot tell | It can be read in two ways that would get different choices |

3. Put both files into `private/evaluation/answers/` and run `uv run python -m tools.review_cases compare`.

## When the two differ

`to_talk_about` lists the statements. Only now talk about them, one at a time: each says which words made the difference. If one is persuaded, note it, and keep the first choice as well: the agreement that is reported is always the one from **before** the talk. If both stay with their choice, the statement is unclear. Leave it out, and say how many were left out. A third person may decide, if that was agreed before anybody started.

`labels_to_mend` lists statements where both people agree with each other and not with the label. There the label is wrong and not the people. Mend it in the case file, give the set its new hash in `tests/test_feedback_sets.py`, and run the rules again.

## The report

Copy this and fill it in. Leave nothing out because it looks bad.

| | Result |
|---|---|
| Date, version of the rules (`rules`) | |
| Reviewers, and what they do for a living | |
| Statements rated by both, left out | |
| The two people agree before talking: share, kappa (`people`) | |
| The labels agree with the people (`labels_against_people`) | |
| Praise by the rules that both people share (`praise_that_people_share`) | … of … |
| Wrong statements that the rules praised | … of … |
| Wrong statements that the rules asked about | … of … |
| Good statements that the rules warned about | … of … |
| Good statements that the rules did not see | … of … |
| What the two talked about, and what came of it | |
| What will be changed in the rules, and on which new statements that will be measured | |

If the two people agree with a kappa below 0.6, stop: the question or the guide is unclear, and there is nothing to hold the rules against.
