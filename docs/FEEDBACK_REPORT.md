# Feedback that misleads less: what was done

Four rounds. The newest comes first.

## Fourth round: what it says about words it does not know (revision 11)

24 December 2026. The last small repair, after a second check of the whole project. **The rules understand no more than before.**

That check wrote 30 right explanations in plain words, one for each problem, and 20 wrong statements, before it ran the rules (revision 10) on them. One person's labels, with computer help. Its first run gave the rules a file with two solutions in it by mistake and was repeated with one.

| | Result on revision 10 |
|---|---:|
| Right explanations whose approach was seen, fully or partly | 27 of 30 |
| Right arguments confirmed | 0 of 30 (15 "Not checked", 15 "I didn't find why it works") |
| Right costs called wrong | 0 of 30 |
| Costs that were given, and "I didn't find a cost" | 5 of 30 |
| Wrong costs asked about | 8 of 8 |
| Wrong arguments asked about | 1 of 12, and none praised |

What changed:

- **"I didn't find" is now "I didn't recognise"** where the learner may well have said it in other words. That is true every time.
- **A cost of two sizes** ("V plus E", "amount times the number of coins", "k log k") is quoted as "Not checked". It is not compared with anything.
- **Test cases are not quoted as the approach.** "Edge cases I would try: an empty list gives False" was shown as "you told how you would solve it".

In the four frozen sets, 456 cases, **no level moved**. Of the interviews that recover, one cost is now quoted as "Not checked". The new examples are tests in `tests/test_feedback_doubts.py`; they were seen while mending, so they are no forecast.

Known and left: a second, unused solution in the editor is read too, and can lead to a question about the cost.

## Third round: right answers that were turned down (revision 10)

24 December 2026. A check of the whole project tried 72 new statements, written with computer help like the others, and found right answers that got a wrong reply. This round mends those replies and adds nothing else. **The rules understand no more than before.**

| What a learner said | Revision 9 | Revision 10 |
|---|---|---|
| "Each cell is visited a constant number of times, so rows times columns" | "Check this": taken for a constant time | The cost of one step is not taken for the cost of the whole |
| "Each lookup in the map takes constant time" | "Check this" | "Some signs", and no accusation |
| A right explanation of Stair Ways, Min Stack, Merge Sorted Lists or Cycle Check | "Your words fit another problem much better" | Read as usual. A few shared everyday words are no longer enough to say so |
| "Plain recursion for the two smaller stairs, so linear time" | "The time is one of the usual ones" | "Check this": without stored results it is exponential |
| "This works because …", in words the rules do not know | "I didn't find a reason" | "Not checked", with the quote |
| "The time grows with the length of the list, and so does the memory" | "I didn't find a cost" | "Not checked", with the quote |

**What moved in the four frozen sets, 456 cases.** Three levels, all of right statements, from "Not observed" to "Not checked". No statement gained or lost praise, and none is newly accused.

| Set | The label exactly, before and after | Right statements noticed | Wrong statements praised |
|---|---:|---:|---:|
| Development, 105 | 54.3%, 54.3% | the same | 0 of 28, the same |
| Holdout, 106 | 49.1%, 49.1% | 53 to 54 of 70 | the same |
| Unseen, 132 | 54.5%, 54.5% | 63 to 65 of 84 | the same |
| Sealed, 113 | 41.6%, 41.6% | 56 of 67, the same | 4 of 37, the same |

- **No measured gain in telling right from wrong.** It still recognises 9 of 37 wrong statements in the sealed set. In that set nothing moved at all.
- **A small step back.** Of the strong interviews with every sentence denied, signs are found in 11.3% of the parts (10.7% before). Nonsense with reason words is quoted as "Not checked" a little more often.
- The mended examples are now tests in `tests/test_feedback_validity.py`, with right answers beside them that look alike and must not be accused. They were written while mending, so passing them is no forecast. All four sets have been seen: a new claim needs a new set.
- Learners who say what a slow recursion would cost, only to leave it, are the usual case. So the question about plain recursion is asked only when nothing else in their words points to another way, and it will miss some.


## Second round: what cannot be checked is not praised (revision 9)

**In short:** a wrong statement used to get praise in 26 of 37 sealed cases, and now does in 4. That comes mostly from saying "Not checked" where the rules cannot know, not from understanding more. **The rules still find only 9 of 37 wrong statements. They cannot judge whether an argument is right.**

### Why there was so much praise

Every way that led to "Signs found" for correctness was counted on the three seen sets, 95 cases. None of them told right from wrong (ways with fewer than five cases are left out):

| What the rules had seen | Right statements | Wrong statements |
|---|---:|---:|
| Words of reasoning only | 8 | 11 |
| Reasoning, with words of the problem's own argument | 11 | 10 |
| The same, and a point of the rubric | 8 | 4 |

A wrong reason uses the same words as a right one. More words could not have mended that.

### The measurement that counts

113 cases, labelled and sealed (`cc6b07a`) before anything was changed, run once on the old and once on the new rules (`tests/data/feedback_final_results.json`). Ten are written the way speech comes out as text.

| 113 sealed cases | Revision 8 | Revision 9 |
|---|---:|---:|
| Wrong statements that got praise | 26 of 37 | **4 of 37** |
| Praise that was deserved | 52 of 78 (67%) | **36 of 40 (90%)** |
| Wrong statements asked about ("Check this") | 5 of 37 | 9 of 37 |
| Right statements asked about | 0 of 67 | **0 of 67** |
| Right statements praised | 52 of 67 | 36 of 67 |
| Right statements noticed and quoted, praised or not | 52 of 67 | 56 of 67 |
| "Not checked" | – | 38 of 113 (34%) |
| The label exactly | 59 (52.2%) | 47 (41.6%) |
| Always answering "found" | 53.1% | 53.1% |

- **Exact agreement fell, and is below the constant answer.** "Not checked" is never what a label asks for, so each one counts against it. The constant answer praises all 37 wrong statements.
- **The price is real:** 16 right statements lost their praise. Nearly all are still quoted.
- By part, for wrong statements: praise for correctness fell from 18 to 1 of 25, for assumptions from 4 to 0 of 4, for costs from 4 to 3 of 8. Asked about: correctness 1 to 4, costs 4 to 5, assumptions 0 to 0.
- Right explanations in plain words are still the weakest kind: 1 of 14 fully seen, 6 noticed, 7 missed.
- Found later, with the note of the pilot script: a cost with a "so" in it ("I check every value against a map, so it is O(n)") is also listed as a reason why the solution works, as "Not checked". The rules were not changed after the measurement. The review page asks about the cost instead.

The cases are synthetic, written with computer help by the hand that works on the rules, and nobody else checked the labels. Their problems were in earlier sets; only the words are new. **This says nothing about accuracy with learners.** The set is seen now.

### What was changed

- A level **"Not checked"**: something was said on this, and here it is, and nothing here can tell whether it is right. A reason for correctness never gets more than that, also with passed tests. An approach that the rules do not know gets it in place of "Not observed", as does a cost in words without a name.
- **Costs are compared with how the solution works.** A time that belongs to another technique, space that grows for a way that keeps a fixed number of things, and constant space for recursion are asked about.
- **An input to test the reason on.** For each of the 30 problems, one of its own tests on which a well-known wrong idea fails, with what it should give and one way to argue it (`telling_cases.py`). `tests/test_telling_cases.py` runs all 30 wrong ideas. It is closed at first.
- On the dashboard "Not checked" counts neither for nor against a part.
- **Earlier feedback is not shown as today's.** These rules are called `rules-v3`. A session with feedback of `rules-v2` offers to make it again, and the dashboard leaves the old one out. It was measured under the old name; no rule changed with the new one.

### What was tried or weighed

| Approach | What came out | Used |
|---|---|---|
| Evidence without a verdict (abstention) | Removes most wrong praise. Works everywhere, 0 cost | Yes |
| Cost by technique, from the problem's own list of approaches | 5 more wrong costs found on the seen sets, no right one accused | Yes |
| Inputs that break wrong ideas | Checked by running them. Whether learners gain from it is not known | Yes |
| The wrong idea as one more listed mistake | 2 more found on the seen sets. It accused a right statement at first ("one way to climb zero steps"), so ideas that hang on "no" or "not" are left out | Yes |
| Likeness of sentences (the embedding that comes with macOS) | Right against wrong reasons: 0.53 to 0.61, where 0.5 is a coin | No |
| The language model that comes with macOS, with the reference solution before it | See below | No |
| A larger model on the server | Not tried: it needs a download of several GB and a machine that a free service does not have | – |
| More words and synonyms | Praises more wrong statements too (first round) | No |

**The model on this Mac** (`docs/evaluation/prototypes/on_device_model.swift`, nothing leaves the computer):

| | Development, 28 wrong and 58 right | Sealed set, 37 wrong and 58 right |
|---|---:|---:|
| Wrong statements called right | 0 | 2 |
| Wrong statements called wrong | 28 | 35 |
| Right statements called wrong | 27 | **34** |

It says "wrong" to almost everything. As a judge it would accuse more than half of the right statements. As a second opinion on what is "Not checked" it would have confirmed 11 of 20 right ones and 2 of 18 wrong ones. Without the reference solution, or when asked for a counterexample first, it was worse (39 and 47 of 58 right ones rejected). An answer took 1 to 4 seconds and at times minutes when two runs shared the chip. It exists on recent Macs only, so a hosted ThinkTrace could not use it. If people's labels ever show that such a confirmation helps, this is where to start.

## First round

23 December 2026, rules-v2, revision 4 to 8. Follows [FEEDBACK_IMPROVEMENT_PLAN.md](FEEDBACK_IMPROVEMENT_PLAN.md).

**In short:** wrong statements get praise less often, and nobody in the cases was warned without a reason. It is a modest gain: two of three fluent wrong statements still get praise. **The feedback is not reliable enough to be trusted on whether an argument is right,** and the page goes on saying so.

### The measurement that counts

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

### What was changed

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

### The people's side

The page for reviewers already saved in the browser, gave everyone an own order and hid what a sample was meant to be. New: it goes on from a saved file, jumps to the next open choice, and says so when the browser keeps nothing. Files for other samples, unknown questions or broken files are refused. Tried in Chrome; axe finds nothing.

Not done again, because it was there: material for watching users ([pilot](pilot/README.md)), the configuration and rehearsal of a deployment ([DEPLOYMENT.md](DEPLOYMENT.md)) and the developers' guide ([DEVELOPMENT.md](DEVELOPMENT.md)). Empty states and error messages of the website were not looked at in this work.

### What is still weak

- **Wrong reasoning.** 16 of 24 pass. Most turn nothing round that the problem file says, such as "one variable for the minimum is enough". A fixed rule finds only what somebody wrote down.
- **Plain words.** 16 of 18 right explanations are not fully seen. More synonyms would also praise more wrong statements, so none were added.
- **Negation (F02).** Only costs were improved.
- **Tests (F07).** Two named cases still count without a result.
- **Next step (F09).** Each new text asks for one thing to try. Whether anyone can use it is not known.
- **Two right answers lost credit:** a cost of a slower way, given without a reason, is now "some signs".

**What would help most now is people:** for each problem, a reviewed list of what learners really say when they are wrong. It should come from the sessions of [evaluation/README.md](evaluation/README.md), not from the hand that writes the rules.

### Should it be merged?

**Yes, as one chain,** after pull request 1, in the order of the table. `tt/f03-known-mistakes` has one failing test when taken alone; the next branch mends it, so do not stop there. A trial merge with pull request 1 shows no conflict in code.

After the merge, stored feedback of earlier revisions is out of date and is made again when a learner asks.
