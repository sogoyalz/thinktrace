# The adaptive interviewer (REL-005)

Status: FIXED AND VERIFIED with synthetic candidates. HUMAN REVIEW REQUIRED for the question whether people find the questions helpful.

## What was wrong

The interviewer went by buttons. Whoever pressed "I described an efficient approach" heard the same line, whatever stood in the notes. The site said so honestly, and it was still the weakest part of a mock interview.

## What it does now

After a button, or a test run, the website sends the notes and the code to the API. The API also has the text of recordings, for learners who agreed to it. `simulator/listen.py` picks at most one question from the learner's own words. It uses the concept layer of the feedback, so the interviewer and the review page do not contradict each other.

| It reacts to | With | Example |
|---|---|---|
| A slip that is known for the problem | An input that shows it | "The new end is the end of the next interval." leads to "Merge 1 to 10 with 2 to 3 that way. What end do you get?" |
| Something the problem does not promise | A question where it says so | "Where does the problem promise that?" |
| Words and code that differ | A question about the difference | "I don't see that in your code. Did your plan change, or does the code do it another way?" |
| A cost that does not fit, or is half there | What is missing: the count, the name, the memory, the source | "And the memory: what do you keep, and how does that grow with the input?" |
| Doubt ("I think", "maybe") | The question behind the doubt | "What can you always say about at least one of the two halves?" |
| A name without a way, a way without a reason | How, then why | "Suppose a valid pair exists. At which moment does your code find it?" |
| No case to test | A request for one | "Which input would worry you most here?" |
| A question about the input | The problem's own facts, or nothing | "May I modify the list?" leads to "Take this as given: the input list must not be modified." |
| The same tests failing a third time | Another way in | "Take the smallest failing case and say what each variable holds after every line." |
| A question that is answered already | It is left out | Whoever explained why they look before they store is not asked why |

What stayed: the stages, hints one step at a time, reactions to code, results, the clock and quiet spells. A mended slip is not brought up again.

## How it stays predictable

- **A fixed order, no chance, no language model.** The same words give the same interview.
- **It always ends.** A stage has at most 1, 2 or 3 of these questions (the learner chooses), and no line comes twice. A test walks all 30 problems with deliberately bad words in all three depths to the end.
- **After "I answered the question" the stage waits** when the answer leads to another question. That makes it a conversation instead of a list.
- **It works without a connection.** No answer within 1.5 seconds, an error, or an old content release: the fixed rules go on alone.
- **It can be checked.** Each step records the question, why it was asked and the sentence in the notes. When the session ends the API runs the rules again and compares. The replay shows the reason ("compares your words with your code, after your …").
- **Reload:** the stage, the questions and their number are read back from the steps. Tests compare every point of the shared interviews with one that was not interrupted.
- **Privacy:** the endpoint stores and logs nothing. A sentence from a recording is shown once and never saved with the step, because a learner can delete a recording and its text on their own.

## Evidence

Scripted interviews from the content (30 problems), each driven through all stages with the same 19 signals:

| Candidate | Interviews | Questions about their own words, on average | Range |
|---|---|---|---|
| Strong | 25 | 0.56 | 0 to 2 |
| Recovers from a slip | 30 | 0.97 | 0 to 3 |
| Weak | 30 | 3.47 | 3 to 5 |

All 14 questions to strong candidates were about a missing cost or test, none about their plan. For all 25 problems with both scripts, the strong and the weak interview differ. These scripts were written by the same author as the rules and had been seen before, so this shows that the interviewer adapts, not how well it does so for real people. How often the reading itself is right on unseen sentences is in [03_FEEDBACK_EVALUATION.md](03_FEEDBACK_EVALUATION.md).

Speed of the reading: half of the calls within 6 ms, 95% within 13 ms, 115 ms for 20,000 characters.

| Check | Result |
|---|---|
| `tests/test_listen.py`: choice of question, order, limits, words | 27 passed |
| `tests/test_simulator_engine.py`, `test_simulator_api.py`: rules, recording, old releases, access, limits | passed |
| Website: engine with 69 shared interviews, waiting, time-out, order, privacy | passed |
| `e2e/interviewer.spec.ts` in Chrome: four candidates and four interviews; reload, code against words, replay; no connection | 3 passed |
| The earlier interview journeys (typed, spoken, offline, phone, second attempt) | passed |

## Limits

- It compares words with patterns. It misses about three of ten known slips, and more when the wording is unusual. So it only asks, and never says that something is right or wrong.
- It hears a recording only when its text is there, after the recording was stopped. It does not listen live.
- Its own questions have no recorded voice. They are shown as text; making the voice costs money and needs the owner's approval.
- It does not follow a chain of thought across topics as a person does.

## Later on 29 December: the question was cut off

On a laptop's screen (1280 by 800) the pane moved down to the next buttons, and the beginning of the question, with the learner's own sentence, was above its edge (BUG-020). Now the pane stays with the question, a long one is shown from its beginning, and the box for the conversation is a little taller. `interviewer.spec.ts` checks that the whole question is in view.
