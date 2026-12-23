# Feedback that misleads less: what was done

23 December 2026, rules-v2, revision 4 to 8. Follows [FEEDBACK_IMPROVEMENT_PLAN.md](FEEDBACK_IMPROVEMENT_PLAN.md).

**In short:** wrong statements get praise less often, and nobody in the cases was warned without a reason. It is a modest gain: two of three fluent wrong statements still get praise. **The feedback is not reliable enough to be trusted on whether an argument is right,** and the page goes on saying so.

## The measurement that counts

106 cases on nine problems, written, labelled and committed (`cff1f35`) before any rule was changed, and run once, when the rules were finished. Both columns are from the same run.

| Holdout, 106 cases | Revision 4 | Revision 8 |
|---|---:|---:|
| As wanted | 56 (52.8%, 95% interval 43 to 62) | 62 (58.5%, 49 to 67) |
| Too much praise | 24 | **17** |
| Too little seen | 26 | 27 |
| Warned without a reason | 0 | **0** |

| Kind | Cases | As wanted, revision 4 | Revision 8 |
|---|---:|---:|---:|
| Clear | 14 | 14 | 14 |
| Right, in plain words | 18 | 2 | 2 |
| Wrong, said fluently | 24 | 3 | 8 |
| Right, but looks like a mistake | 14 | 13 | 12 |
| Negations | 10 | 7 | 8 |
| Other approaches that work | 10 | 5 | 5 |
| Incomplete | 10 | 7 | 8 |
| Big words, empty or wrong | 6 | 5 | 5 |

By part, too much praise fell from 7 to 2 for costs, from 5 to 4 for assumptions and from 12 to 11 for correctness.

**What this is not.** The cases are synthetic, written with computer help by the same hand that works on the rules, and nobody else checked the labels. The intervals of the two columns overlap. It says nothing about accuracy with learners or about learning. The holdout has now been seen: the next claim needs a new one.

**The sets that were looked at while working** moved more, which is why they are not the evidence:

| | As wanted | Too much praise | Too little | Unfair warnings |
|---|---:|---:|---:|---:|
| Development, 105 cases | 54 to 67 | 27 to 14 | 24 to 24 | 0 to 0 |
| The 132 of before | 75 to 78 | 18 to 15 | 39 to 39 | 0 to 0 |

On the teaching interviews, strong ones went from 92.0% to 91.3% and none is asked for a second look. Of the 30 that recover, two are, both for a mistake that is really said. Reading one session takes 5.5 ms instead of 4.2 (median of 150 runs).

## What was changed

| | Branch | What | Effect on the development set |
|---|---|---|---|
| F01, F10 | `tt/f01-cases` | A development set, a sealed holdout, and a list of what moved. Tests keep the sets unchanged and apart | – |
| F03, part of F08 | `tt/f03-known-mistakes` | `doubts.py`: a reason that turns a fact round, puts two steps in the wrong order, picks greedily where that fails, or is a listed mistake; an assumption that the problem does not promise | Too much praise 27 to 18 |
| F05 | `tt/f05-costs` | A time that is not that of the approach named; constant space for something that grows; a bare cost is no explanation; "I am not sure if it is linear" claims nothing | 18 to 14 |
| F04 | `tt/f02-f04-words-and-code` | A linear time beside a loop over the same list inside itself. One known mistake of the old cases is mended | No case has code |
| F06, F07, F08 | `tt/f06-f07-other-words` | An unknown way of solving is named as that. It counts as found only when the last submit passed. A few more words for a test | One more as wanted |

Every branch contains the one above it.

**Tried and dropped:**

- "Partly" for every reason that the rules do not know: it took credit from right answers and hardly touched wrong ones (in the plan).
- Counting a named technique as an approach. It saw 8 more right answers and praised 3 wrong ones, such as Dijkstra's algorithm where nothing has a weight. The rules now say that they cannot tell.
- Taking "not enough, because …" as an argument: nothing moved.

## The people's side

The page for reviewers already saved in the browser, gave everyone an own order and hid what a sample was meant to be. New: it goes on from a saved file, jumps to the next open choice, and says so when the browser keeps nothing. Files for other samples, unknown questions or broken files are refused. Tried in Chrome; axe finds nothing.

Not done again, because it was there: material for watching users ([pilot](pilot/README.md)), the configuration and rehearsal of a deployment ([DEPLOYMENT.md](DEPLOYMENT.md)) and the developers' guide ([DEVELOPMENT.md](DEVELOPMENT.md)). Empty states and error messages of the website were not looked at in this work.

## What is still weak

- **Wrong reasoning.** 16 of 24 pass. Most turn nothing round that the problem file says, such as "one variable for the minimum is enough". A fixed rule finds only what somebody wrote down.
- **Plain words.** 16 of 18 right explanations are not fully seen. More synonyms would also praise more wrong statements, so none were added.
- **Negation (F02).** Only costs were improved.
- **Tests (F07).** Two named cases still count without a result.
- **Next step (F09).** Each new text asks for one thing to try. Whether anyone can use it is not known.
- **Two right answers lost credit:** a cost of a slower way, given without a reason, is now "some signs".

**What would help most now is people:** for each problem, a reviewed list of what learners really say when they are wrong. It should come from the sessions of [evaluation/README.md](evaluation/README.md), not from the hand that writes the rules.

## Should it be merged?

**Yes, as one chain,** after pull request 1, in the order of the table. `tt/f03-known-mistakes` has one failing test when taken alone; the next branch mends it, so do not stop there. A trial merge with pull request 1 shows no conflict in code.

After the merge, stored feedback of earlier revisions is out of date and is made again when a learner asks.
