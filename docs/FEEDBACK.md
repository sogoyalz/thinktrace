# Feedback: what the rules do, and what they cannot do

After a practice session ThinkTrace shows what fixed rules found in six parts of an explanation. There is no score, no model that judges answers, and nobody reads the session.

## Why there is no score

Until 22 December 2026 the rules gave each part 0 to 3. The audit showed that the numbers followed words, not reasoning: a strong answer with its words shuffled scored nearly as high as the real one, and an answer about another problem scored almost the same (finding TT-02). No set of word rules can tell a sound argument from one that uses the same words, so the numbers were taken away instead of tuned.

## What a learner sees

| Label | Meaning |
|---|---|
| Signs found | The rules found what they look for, and quote it |
| Some signs | They found part of it |
| Not checked | You said something on this, and they quote it. They cannot tell whether it is right |
| Check this | Two things do not go together, such as a stated cost and the usual one, a structure that was named and the final code, or a reason and failed tests |
| Not observed | They found nothing. This is not a fault: it may have been said in other words |

Each finding shows the learner's own words, code or test run, the point it was matched with, and a line on what the rules cannot tell. A learner can say that a finding is wrong.

Where words were found, a line above the findings says, once, that only fixed rules have read them and that recognised does not mean right. Until revision 11 a reason why a solution is right never got more than "Not checked", because wrong reasons use the same words as right ones. Since revision 12 the rules look at how the words are related and not at which words there are, so a reason gets "Signs found" when it states what this problem hangs on. Any other reason is still "Not checked".

Above the findings stands one card, **Do this next**. If there is a recording that the feedback has not read, it says so first. Then it asks one question, about the learner's own words where there are any (`apps/web/src/features/review/oneQuestion.ts`), and offers one exercise. Each exercise is offered once, however many parts it is for. The question starts with a failed test, then with what does not go together, then with a reason that nobody checked, because a wrong reason does the most harm. With a reason comes an input on which a well-known wrong idea fails, and one way to argue it, closed at first (`telling_cases.py`). It asks for a check and never says whether the words were right. On Pair Sum, when a run failed and the learner spoke of using an index twice, it shows both and asks about the map; it does not say that one caused the other. What a learner called wrong is left out of it. Whether the question helps anyone has not been tried with learners.

## How it works

The code is in `apps/api/thinktrace_api/feedback/`.

1. `evidence.py` collects what was said (transcript), written (notes), coded and run.
2. `sense.py` asks first whether the words can be read at all. Words in an order that sentences do not have are not compared. Words that fit another problem much better are named as that. Short notes, pauses, repeated words and learners' English are read as usual: this is about order that means nothing, never about grammar, accent or fluency.
3. `matching.py` compares sentences with the problem's own points. A denied sentence ("it is not true that…") does not count as the point.
4. `code_facts.py` reads the final code without running it, to see whether a structure that was named is there.
5. `doubts.py` asks for a second look when a statement turns round a fact of the problem, is one of its listed mistakes, or takes something for granted that the problem does not promise. It needs something definite on both sides. A learner who names a mistake to reject it, or takes it back, is not asked.
6. `concepts.py` reads what is said about the ideas of this problem (`concept_data.py`): how the usual ways work, why they are right, and what often goes wrong. Each idea is a relation in an order, such as "check, before, store", in many wordings (`reading.py`). The answer is one of explained, brief (named in a few words), unsure (with "I guess" or "not sure") or missing. A sentence that states a known misconception gets a question with a concrete input, which does not give the solution away. A learner who mends it later is not asked. The interviewer uses the same reading, so the two never disagree.
7. `work.py` reads how much work a sentence describes. "I compare every number with every other one, which is linear" describes one cost and names another. A cost gets credit for its reason only when the words lead to it; otherwise it is "Not checked".
8. `session_rules.py` puts this together for each part. When an approach is not one that the rules know, they say so and do not call it wrong. After a change of approach only the new plan is set beside the code. A row of names with nothing said about them ("Hash map, O(n), complement, lookup") counts as nothing, and the page says so.

The same session always gives the same feedback. `ENGINE` names the rules; results of earlier rules are not shown or counted, and a learner can ask again.

## What was measured

**No person has rated any of this.** Every figure compares the rules with labels given by the hand that wrote the statements and worked on the rules, with computer help. [evaluation/STATEMENTS.md](evaluation/STATEMENTS.md) has the kit for two independent people. It takes them about ninety minutes, and it has not been used.

### New statements, labelled before the rules saw them

Four sets were written, labelled and committed before anything was run on them, then run once on the old rules (revision 11) and once on the new ones as they were at that moment. After each run the rules were mended with what it showed, so every set counts only once.

| Set | Statements | Praise that was deserved, old | new | Wrong statements asked about, old | new | Wrong statements praised, old | new | Good statements warned about, new |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| First | 180 | 50 of 71 | 89 of 93 | 25 of 70 | 62 of 70 | 15 of 70 | 4 of 70 | 0 of 97 |
| Second, in deliberately unusual words | 91 | 4 of 18 | 13 of 21 | 9 of 53 | 24 of 53 | 13 of 53 | 8 of 53 | 0 of 36 |
| Third, in a student's words | 98 | 3 of 22 | 20 of 28 | 13 of 60 | 38 of 60 | 17 of 60 | 8 of 60 | 0 of 35 |
| Fourth, in a student's words | 95 | 5 of 21 | 23 of 24 | 19 of 60 | 47 of 60 | 14 of 60 | 1 of 60 | 1 of 32 |

How to read it: in words like a student's, the newest rules gave 24 pieces of praise and 23 were deserved. With so few the true share can lie anywhere between about 80% and 99%. In unusual words an earlier state of the same rules did much worse, 13 of 21. So the aim of 95% was reached on one set of one kind and is **not shown in general**. About a quarter of the good statements were not recognised.

All seven sets together have been seen now. On them no wrong statement is praised except one, and no good one is warned about. `tests/test_concepts.py` keeps it so. That guards against going back; it is no forecast.

### Interviews, spoiled

`cd apps/api && uv run python -m thinktrace_api.feedback.check_rules` spoils interviews that were written for teaching and counts how often something is still found. Revision 12, 28 December 2026:

| Words given to the rules | Signs found | Found, or quoted as not checked |
|---|---|---|
| Strong interviews (25) | 88.0% | 88.7% |
| Interviews that recover (30) | 73.3% | 78.9% |
| Weak interviews (30) | 8.9% | 10.0% |
| Strong, all words shuffled | 0.0% | 0.0% |
| Strong, shuffled inside each sentence | 2.7% | 2.7% |
| Strong, set beside another problem | 0.0% | 0.0% |
| Strong, every sentence denied | 10.7% | 14.7% |
| Nonsense with reason words | 0.6% | 6.7% |

The interviews were written by the project, partly with the help of AI, and the rules were developed on the same material.

### Knowledge answers

Here the check is weaker, because it compares words. Of the key points of 287 questions it matches 24% when their words are shuffled and 38% as a bag of words. An answer that is nothing but a row of names is refused, and a sentence that is nearer to a listed mistake than to a point does not make the point. The page says "words from 3 of 5 points turned up", and the learner's own ticks are what is kept.

## Known limits

- The rules do not understand. They know about 200 ideas and mistakes in several hundred wordings. A wrong idea that is not on the list is "Not checked" at best, and a right one in new words can be missed.
- An argument is not followed step by step. Two true sentences that do not go together pass.
- Speech recognition makes mistakes, and the rules see only its text.
- English and Python only.
- A new problem needs its ideas written down in `concept_data.py`. Without them it falls back to comparing words, and a reason is never more than "Not checked".
