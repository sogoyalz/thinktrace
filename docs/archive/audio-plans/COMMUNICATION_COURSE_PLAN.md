# Communication course plan

> **Out of date.** From 14 to 18 December 2026, kept as a record and not updated. What is true now is in [STATUS.md](../../STATUS.md).

Snapshot: 2026-12-15 (UTC).

**State.** All 16 chapters are written and approved. **No course audio is generated yet**: it is P1, queued behind the daily generation limit.
- Script files: `content/audio/scripts/course-01..16-*.json`.
- Size: 80 clips, 13,217 characters, about 6,600 credits.

## 1. Chapter shape

Every chapter has the same five clips:

| # | Clip | Voice | Purpose |
|---|---|---|---|
| 1 | Lesson narration | instructor (Alice) | One habit, why interviewers care, how to do it |
| 2 | Weak demo | one candidate voice | The habit missing |
| 3 | Strong demo | **the same candidate voice** | The habit done well |
| 4 | Exercise prompt | instructor | A spoken task the learner records |
| 5 | Summary | instructor | Two or three takeaways |

**Voice fix (2026-12-15).** Until this date, each chapter's weak and strong demos used different candidate voices. The split was 8 chapters one way and 8 the other, but within a chapter it still tied a voice to quality, against the rule that both sides of a contrast share one voice. The strong demo now uses the chapter's weak-demo voice. Chapters 1, 3, 5, 7, 9, 11, 13 and 15 use River; the even chapters use Will. No audio had been generated for these clips, so nothing was wasted, and text and cost are unchanged.

## 2. Chapters

| # | Group | Habit taught | Characters |
|---:|---|---|---:|
| 1 | course-01-technical-interviews | What interviewers assess: reasoning, not only working code | 1,089 |
| 2 | course-02-understanding-the-problem | Restate, list assumptions, ask targeted questions | 1,006 |
| 3 | course-03-initial-approach | A first approach in two sentences, with its cost | 851 |
| 4 | course-04-thinking-aloud | Share decisions and reasons, not keystrokes | 840 |
| 5 | course-05-brute-force | State the brute force and its cost before optimizing | 789 |
| 6 | course-06-optimization | Name the repeated work, then the idea that removes it | 803 |
| 7 | course-07-data-structures | Justify a structure by the question it answers fast | 778 |
| 8 | course-08-recursion | Base case, what one call promises, why it shrinks | 796 |
| 9 | course-09-dynamic-programming | Define the state first; the recurrence follows | 855 |
| 10 | course-10-correctness | "This can't miss an answer, because…" | 743 |
| 11 | course-11-complexity | Time and space with a one-sentence reason | 722 |
| 12 | course-12-testing | Targeted tests, each with the bug it could catch | 759 |
| 13 | course-13-recovering | Failing input, trace, broken assumption, fix | 795 |
| 14 | course-14-uncertainty | Saying what you know, an idea, and how to test it | 792 |
| 15 | course-15-defending | Answering "why not the other approach?" with trade-offs | 794 |
| 16 | course-16-completing | A thirty-second close: a traced test, cost, one limit | 805 |

## 3. Links to other content

- Each chapter links to the comparison on the same habit: for example `cmp-brute-force` to chapter 5, and `cmp-recovery` to chapter 13.
- Each chapter links to the strong interviews that show the habit at full length.
- The exercise in each chapter is scored with the existing rubric criteria. The P2 exercise sets (`ex-*`) give more practice per habit.

## 4. Remaining work

1. Generate the 80 clips (P1, next once the limit resets).
2. Owner listening review of at least one chapter per voice before release.
3. Course player and exercise recorder in the app: see `AUDIO_INTEGRATION_PLAN.md`.
