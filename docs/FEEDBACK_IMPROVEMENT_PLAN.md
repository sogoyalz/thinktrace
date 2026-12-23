# Making the feedback mislead less

A plan, written on 23 December 2026 at rules-v2, revision 4. **Most of it was done the same day, up to revision 8: [FEEDBACK_REPORT.md](FEEDBACK_REPORT.md) says what, and what was left.** The text below is as it was before. How the rules work today: [FEEDBACK.md](FEEDBACK.md). The numbers: [evaluation/BASELINE.md](evaluation/BASELINE.md).

**The goal, in this order:** praise fewer wrong statements; warn nobody without a reason; see more of the right explanations that use other words. When the rules cannot tell, they say so.

## What is wrong, and where

75 of 132 unseen synthetic cases came out as wanted. 18 got too much praise, 39 too little, and nobody was warned unfairly. File names are in `apps/api/thinktrace_api/feedback/`.

| Weakness | Seen in the 132 | Cause | Where |
|---|---|---|---|
| Wrong reasoning is praised | 13 of 20 wrong statements; 6 of them in correctness, 4 in complexity, 3 in assumptions | A reason word, a general word, five ideas and the problem's vocabulary are enough for "found" | `session_rules.py`: `_argues`, and `argued` in `_correctness` |
| Known mistakes are not looked for | The same cases | Every `problem.json` has `common_mistakes`. `ProblemFacts` has no such field, so the session rules never see them. Only knowledge answers use `matching.find_mistake` | `ProblemFacts`; `load_facts` in `check_rules.py`; `service.py` |
| A wrong assumption is praised | 3 wrong, 1 incomplete | `_assumptions` looks for the form of an assumption and never compares it with the problem. It cannot answer "check this" at all | `_assumptions` |
| Costs that do not fit | 4 wrong, 2 with big words | Only the time is compared, with any approach of the problem and not the one that was named. One usual time among several hides the others. Space is questioned only when it is "constant" and the code keeps a map or a set. Six ideas count as a reason | `unexpected_times`, `_usual_time`, `_complexity` |
| Negation | 1 too much praise, 4 missed | A denial covers what follows it up to the end of a clause. What a denial is about is only known for compared things | `matching.py`: `_read`, `read_claims`, `says_otherwise` |
| Other approaches that work | 7 of 20 missed, all in approach | An unknown approach is seen only through a data structure in the words and the code | `_structures`, `_approach`, `code_facts.py` |
| Right, in other words | 15 of 20 missed, 8 of them in approach | Matching needs shared word stems or an entry in a short list | `matching.share`, `synonyms.py` |
| Code and words disagree | Not a kind of its own in the 132 | Only structures are compared, and whether something grows. Not loops, recursion, sorting order or early return | `code_facts.py`, `_not_in_the_code` |
| Testing | 1 too much praise, 3 missed | Two named cases are "found", whether or not a result is given | `_testing`, `_cases_in` |
| Missing reasoning, uncertainty | 5 of 20 incomplete cases differ | There are four levels, and none says "there is a reason, and I cannot judge it". That case ends as "found" with a sentence of doubt | `_Judged` and the texts |

## Tried, and not kept

**Giving "partly" for a reason that matches nothing the rules know** (`argued` without `backed`), 23 December 2026:

| | Before | After |
|---|---:|---:|
| As wanted, of 132 | 75 | 70 |
| Too much praise | 18 | 18 |
| Too little | 39 | 44 |
| Wrong statements called "found" | 7 | 4 |
| Correctness "found" in recover interviews, of 30 | 29 | 27 |

It moved three wrong statements from "found" to "partly", and took credit from five right ones. **Lesson:** lowering a level everywhere does not separate right from wrong. Something has to be known about the problem. The change was undone and is on no branch.

## What to build

| | Work | Branch | Needs |
|---|---|---|---|
| F01 | Development cases, a runner for any set, and a table of before and after | `tt/f01-cases` | – |
| F10 | A new holdout, written and sealed before any rule changes | `tt/f10-holdout` | F01 |
| F03 | Known mistakes of each problem. A match gives "check this", quotes the words, and asks for a small input that would show it. It never says "wrong" | `tt/f03-known-mistakes` | F01 |
| F05 | Compare time **and** space with the approach that was named. When it is not clear which one was meant, do not judge | `tt/f05-costs` | F01 |
| F08 | Assumptions that contradict the problem; one way to say "I cannot judge this" | `tt/f08-abstain` | F03 |
| F02 | What a denial covers: "not only", "unless", "no need to", double denial | `tt/f02-negation` | F01 |
| F04 | More facts from the code, read and never run: nested loops, recursion, sorting, early return. Compare only what is certain | `tt/f04-code` | F05 |
| F07 | A case with a result is worth more than a case alone | `tt/f07-testing` | F01 |
| F06 | Other words: more synonyms per idea, and more ways to describe an approach in the problem files | `tt/f06-words` | F02, F03 |
| F09 | One next step for each finding, about the learner's own words | `tt/f09-next-step` | all |

**Order:** F01, F10, F03, F05, F08, F02, F04, F07, F06, F09. F06 comes late on purpose: seeing more words before the wrong ones are caught would praise more wrong statements.

**One at a time where files are shared.** F02, F03, F05, F07 and F08 all change `session_rules.py` or `matching.py`, and every one moves the frozen numbers. Working on them side by side gives conflicts and numbers that nobody can explain. F01 and F10 can run beside the work on the reviewers' page.

**First step, F03:** add `common_mistakes` to `ProblemFacts` and fill it where the facts are loaded. The mistakes in the files are written as descriptions ("Forgetting to…"), and `find_mistake` skips those about leaving something out. Count first how many of them can be found in words at all. If few can, write what a learner would *say* as a new field, and have a person review it as content.

## The cases

| Set | Used for | Rule |
|---|---|---|
| `feedback_cases.json`, 43 | Regression | The rules were mended on it. It proves nothing about new words |
| `feedback_unseen.json`, 132 | Showing what moved | **Never edited.** Its results are known by now, so it can support no new claim |
| Development set, new, about 120 | Finding and mending | Other problems than the ten in the 132 (20 are left). For each kind: positive, negative, unclear, and a pair that differs in one word |
| Holdout, new, about 120 | One measurement at the end | Problems used in neither set. Cases, labels and hash are committed before F03 begins. Run once |

- Split by **problem**, not by sentence, so that the wording of one problem is in one set only.
- Nobody looks at the holdout while rules are changed. If it is run and a rule changes afterwards, it counts as seen.
- One hand writes both the rules and the cases. That cannot be mended without another person, and each report has to say it.

## How each change is tested

1. Write the failing development cases and count, before touching a rule.
2. Change one thing. Raise `RULES_REVISION`.
3. Run `tests/test_feedback_*.py` (about 10 seconds), `python -m tests.unseen_feedback` and `python -m thinktrace_api.feedback.check_rules`.
4. Write down too much praise, too little and unfair warnings **apart**, for each kind. One percentage hides the trade.
5. Freeze the new numbers and say in BASELINE.md what moved. The levels recorded for the 132 may change; its cases and labels may not.

**A change is kept when** too much praise goes down on the development set, unfair warnings stay at 0 there and on the 132, strong interviews keep at least 90% of parts, and shuffled, denied and nonsense words find no more than today. A change that costs more right answers than the wrong ones it catches is dropped, as the one above was.

## What to expect

- **Likely better:** mistakes that are common enough to be listed, costs that fit no approach, assumptions that the problem contradicts.
- **Will stay:** a new wrong idea in fluent words. Fixed rules do not understand an argument. The page has to go on saying that nobody checked the words.
- **The risk:** "check this" on a right answer. It hurts more than silence, so each new warning needs right answers that look alike among its cases.
- **No target is promised.** Synthetic cases do not show how the rules do with learners, or whether anyone learns.

## With and without people

| Can be done without | Needs a person |
|---|---|
| All of F01 to F10 on synthetic cases | Whether the labels are right: two reviewers, on their own ([evaluation/README.md](evaluation/README.md)) |
| Checks of the reviewers' page. It already saves in the browser, gives every reviewer an own order and hides whether a sample is strong or weak | Reviewing any new list of mistakes as content |
| Counting agreement on made-up answers | How the rules do on real explanations: at least 30 sessions of 10 people who agreed |
| Texts and next steps | Whether a learner understands "check this" ([pilot](pilot/README.md)) |
