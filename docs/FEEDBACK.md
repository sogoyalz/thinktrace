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

Where words were found, a line above the findings says, once, that nobody checked whether they are right. A reason why a solution is right never gets more than "Not checked", because wrong reasons use the same words as right ones ([FEEDBACK_REPORT.md](https://github.com/sogoyalz/thinktrace/blob/13cdd7c/docs/FEEDBACK_REPORT.md)).

Above the findings stands one card, **Do this next**. If there is a recording that the feedback has not read, it says so first. Then it asks one question, about the learner's own words where there are any (`apps/web/src/features/review/oneQuestion.ts`), and offers one exercise. Each exercise is offered once, however many parts it is for. The question starts with a failed test, then with what does not go together, then with a reason that nobody checked, because a wrong reason does the most harm. With a reason comes an input on which a well-known wrong idea fails, and one way to argue it, closed at first (`telling_cases.py`). It asks for a check and never says whether the words were right. On Pair Sum, when a run failed and the learner spoke of using an index twice, it shows both and asks about the map; it does not say that one caused the other. What a learner called wrong is left out of it. Whether the question helps anyone has not been tried with learners.

## How it works

The code is in `apps/api/thinktrace_api/feedback/`.

1. `evidence.py` collects what was said (transcript), written (notes), coded and run.
2. `sense.py` asks first whether the words can be read at all. Words in an order that sentences do not have are not compared. Words that fit another problem much better are named as that. Short notes, pauses, repeated words and learners' English are read as usual: this is about order that means nothing, never about grammar, accent or fluency.
3. `matching.py` compares sentences with the problem's own points. A denied sentence ("it is not true that…") does not count as the point.
4. `code_facts.py` reads the final code without running it, to see whether a structure that was named is there.
5. `doubts.py` asks for a second look when a statement turns round a fact of the problem, is one of its listed mistakes, or takes something for granted that the problem does not promise. It needs something definite on both sides. A learner who names a mistake to reject it, or takes it back, is not asked.
6. `session_rules.py` puts this together for each part. When an approach is not one that the rules know, they say so and do not call it wrong. After a change of approach only the new plan is set beside the code.

The same session always gives the same feedback. `ENGINE` names the rules; results of earlier rules are not shown or counted, and a learner can ask again.

## What was measured

`cd apps/api && uv run python -m thinktrace_api.feedback.check_rules` spoils interviews that were written for teaching and counts how often something is still found. On 24 December 2026, revision 11:

| Words given to the rules | Signs found | Found, or quoted as not checked |
|---|---|---|
| Strong interviews (25) | 74.7% | 91.3% |
| Interviews that recover (30) | 61.1% | 77.8% |
| Weak interviews (30) | 5.0% | 5.0% |
| Strong, all words shuffled | 0.0% | 0.0% |
| Strong, shuffled inside each sentence | 2.0% | 2.7% |
| Strong, set beside another problem | 0.0% | 0.0% |
| Strong, every sentence denied | 11.3% | 14.7% |
| Nonsense with reason words | 0.6% | 6.7% |

For knowledge answers the check is weaker. Of the key points of 287 questions it matches 24% when their words are shuffled and 38% as a bag of words, so an answer that only lists terms can still match. The page therefore says "words from 3 of 5 points turned up", and the learner's own ticks are what is kept.

**These numbers do not show that the feedback is right or useful.** The interviews were written by the project, partly with the help of AI, and the rules were developed on the same material. Only people judging real answers can show that; [evaluation/README.md](evaluation/README.md) says how, and it has not been done.

On 113 synthetic cases that were sealed before the rules were changed, 4 of 37 wrong statements got praise (26 before), 9 were asked about, and no right one was. A later check with new statements did find right answers that were turned down; they are mended in revision 10, and there can be more. A third of all answers was "Not checked", and right explanations in plain words were fully seen in 1 of 14 ([FEEDBACK_REPORT.md](https://github.com/sogoyalz/thinktrace/blob/13cdd7c/docs/FEEDBACK_REPORT.md)).

## Known limits

- Three of four wrong statements are not recognised as wrong. Most are "Not checked"; a few still get "some signs" or "signs found".
- A right argument in words that the rules do not know is "Not observed" or "Not checked".
- Speech recognition makes mistakes, and the rules see only its text.
- English and Python only.
