# Reviewing the content

How a person reviews the words and the sound, and what programs have done already. Nobody has approved any of it yet: `python -m tools.content_review status` counts it.

## Three different things

| | Who | What it means |
|---|---|---|
| **Checked by programs** | `tests/`, `tools/content_review.py checks`, `tools/audio/validate.py` | The files are complete, the code runs, the answers match the tests. It says nothing about whether a text is true, clear or kind |
| **Approved words** | A person, on the content review page | Somebody read the whole item and stands behind it. Kept in `content/review/decisions.json` with their name, the date and the exact text |
| **Heard** | A person, on the listening page | Somebody listened to the whole clip. Kept in `content/audio/listening_review.json` |

`"review_status": "approved"` in the audio scripts is none of these. It is the owner's yes to spending credits on that script.

## Where each item stands

`python -m tools.content_review status` ends with one word for each item. It is worked out each time and never typed in by hand:

| State | When | Now |
|---|---|---:|
| Unreviewed | No person has decided, and no program runs it | 953 |
| Automatically checked | The tests run its code and compare the results: solutions, debugging challenges, the interviews that are replayed | 108 |
| Human review pending | It is on the starter list, or was approved and has changed since | 25 |
| Human approved | A person said yes to exactly this text | 0 |
| Revision required | A person asked for a change, or said no | 0 |

"Automatically checked" is about the code. It does not say that the explanation next to it is good.

## Are the problems' tests strong enough?

```bash
uv run python -m tools.broken_solutions
```

It breaks each reference solution in one small place at a time (a `<` becomes `<=`, a line is left out) and runs the problem's tests. If they still pass, it compares the broken solution with the right one on 600 random inputs. A difference means that a test is missing, because a learner's wrong solution could pass in the same way. Run it after changing a problem's tests. It takes about 15 seconds.

## The words

```bash
uv run python -m tools.content_review page --reviewer yourname
```

Open `private/review/content.html`. It works without a network and keeps your decisions in the browser while you go. The parts are in the order in which they matter:

| Part | Items | Look for |
|---|---:|---|
| 1. Problems | 30 | Can it be understood without the examples? Do the limits, the examples and the assumptions agree? |
| 2. Reference solutions | 30 | Is the argument for correctness sound? Are the costs right, with the space of the call stack? |
| 3. Knowledge questions | 287 | Is each point true as it stands, and for every system? Is an important point missing? |
| 4. Strong and weak interviews | 60 | Is the strong one really strong? Is the weak one weak for the reason that is given, and not mocked? |
| 5. Recovery interviews | 30 | Is the recovery one that a nervous person could copy? |
| 6. Communication lessons | 16 | Is the advice right for people who pause, stammer or speak English as another language? |
| 7. AlgoHear lessons | 30 | Can it be followed by ear alone? |
| 8. Debugging and comparing | 81 | Is the bug the one described? Is the comparison fair? |
| 9. Everything else | 522 | The same |

**Begin small.** `page --reviewer yourname --starter` shows only five problems, each with its solution and its three interviews: 25 items. They are Pair Sum, Longest Unique Window, Balanced Delimiters, Course Order and Fewest Coins, one for each of five ways of thinking (`content/review/starter.json`). Solve each problem yourself before you open part 2. The notes on what to look at first came from preparing the page and approve nothing.

**How the 90 interviews are counted.** Each of the 30 problems has a strong, a weak and a recovery interview. Five strong ones are named `-good` (category `worked-interview`) and 25 `-strong` (`full-interview`). Five recoveries have the category `contrast-interview` and 25 `recovery-interview`. The feedback benchmark uses the 25 named `-strong`, all 30 recoveries and all 30 weak ones.

**Stopping halfway.** The page keeps the decisions in the browser. "Save decisions to a file" also gives a file, and "Go on from a saved file" loads it again, on another computer too. Decisions about a text that changed since have to be made again.

Then save the decisions to a file and record them:

```bash
uv run python -m tools.content_review apply ~/Downloads/thinktrace-content-review.json
```

A decision counts for the exact text. When the text changes, the item goes back to "changed since". A change must be made in `content/`, checked with the tests, and brought in with a new content import.

The yellow notices on the page are made by a program: absolute words such as "never", names of companies, years, a cost that no listed solution has, long passages. Most of them are fine.

## The sound

```bash
uv run python -m tools.audio.review build
```

Open `private/review/index.html`, which lists every recording with what a speech recogniser heard. Start with the clips it marks to be heard first. Listen for the right voice, every word, technical terms such as "log n", a natural pace, and no cut at the end. Record the decisions with `python -m tools.audio.review apply`. A clip that is wrong needs its script changed and a new recording, which costs credits: that needs the owner's yes each time.

All recordings stay private until the question of rights is settled (`content/audio/rights.json`).

## What was read on 22 December 2026

While the audit's findings were fixed, the 30 problems, their solutions and all 287 knowledge answers were read once for technical mistakes, with computer help. This is **not** an approval by a person, and no item is marked because of it.

No false statement was found. Four were not exact, and were corrected: how long priority inversion lasts, what happens at a memory limit of a control group, which columns `GROUP BY` allows, and when a frozen dataclass can be a key.

On 23 December 2026 the solutions of the five starter problems were compared with other solutions, written from the statements alone: 27,000 runs with random inputs, and no wrong answer. The tests' expected answers agree as well, apart from three large ones that were not compared.

One thing was mended there. The first solution of Fewest Coins is described as plain recursion that takes exponential time, and its reference code kept its results, which is another algorithm. It is plain recursion now, as in Stair Ways, and marked as too slow for the two large tests. It, the table and a third algorithm agree on 1,500 small inputs. With coins 1, 2 and 5 it makes 309 calls for the amount 10 and 924,876 for 25, where the table takes three steps for each amount. What learners read did not change.

Not read that time: the 90 interviews, the lessons and the drills. Their scripts went through a technical check on 15 December 2026 ([report](https://github.com/sogoyalz/thinktrace/blob/13cdd7c/docs/archive/2026-12-15-audit/TECHNICAL_CONTENT_AUDIT.md)), and were read on 24 December.

## What was read on 24 December 2026

The rest, once, for technical mistakes, with computer help: the 90 interviews, the lessons, the drills, the comparisons, the system design topics, the behavioural and resume questions, and the answers of the spoken exercises. **This is not an approval either.** No item is marked because of it, and whether a text is clear, kind or useful still needs a person.

Mended, all in written text, so no recording changed:

- **All Subsets, counting through binary masks:** it said "from zero to two to the n", which is one number too many.
- **Checking a search tree, inorder or with bounds:** it sounded as if only the check with bounds could stop at the first bad node. Both can.
- **Speech and code that agree:** six explanations praised correct code and then said how to repair it ("should move up instead"). They now say what the code does.

Found, and left as it is:

- **The recording `onb-04`** says "Your recordings stay on this device unless you choose to export them." On a hosted site that would be false: recordings go to the server. No page plays the welcome recordings, so nobody hears it. Do not use it without a new recording.
- **The review list lacked the 120 spoken exercises' written answers.** They are on it now, so it grew from 966 to 1,086 items.

## What was read on 29 December 2026

A second time, for technical mistakes, with computer help: the 30 problems with their hints and approaches, the 287 knowledge answers and the 30 debugging challenges. **No item is marked because of it.** The results are in [the content report](release/05_CONTENT_REVIEW.md).
