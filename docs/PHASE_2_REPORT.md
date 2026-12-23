# Phase 2: what was found, changed and measured

Five cards of the engineering plan, worked on 22 and 23 December 2026, each on its own branch. All of them start at `0ee10a4`. Nothing has been deployed or published, and it cost no credits. It was pushed to the private repository on 23 December, on the owner's word.

**In one line:** the five cards are built and tested together. The feedback rules are much weaker than their own cases made them look. All six jobs passed on GitHub on `4bc1a11`, so phases 1 and 2 are closed.

**No person has reviewed the teaching content, listened to the recordings, tried the site with learners or compared the feedback with their own judgement.** Everything below was measured by programs, on one Mac.

## In short

| Card | Branch | Commit | What was wrong, seen before it was mended | Decision |
|---|---|---|---|---|
| Left from phase 1 | `tt/01-journey-scroll` | `2216a0c` | A browser test on GitHub failed because of where the page happened to be scrolled | Pushed |
| B05 Sessions | `tt/05-session-recovery` | `3df246c` | "Saved" was shown although the browser had no room to store the work. Ending a session hung when the browser's storage could not be read. An older note could replace a newer one | Ready to merge |
| B06 Python | `tt/06-python-runner` | `42bf867` | A run could not be stopped. Leaving the page left the code running. Three kinds of odd objects broke the judge for all cases. Old results looked like results of the new code | Ready to merge |
| B07 Data | `tt/07-data-lifecycle` | `40cfd6c` | One error while tidying up stopped every background job. A file stored a moment late survived the deletion. Late feedback brought deleted words back. Signing out of a private page ended on the sign-in page | Ready to merge |
| B08 Feedback | `tt/08-feedback-baseline` | `57cdabf` to `b42d437` | "All tests passed, so it is correct" counted as a reason. "I did not test an empty list" counted as testing it | Ready to merge. On unseen cases the rules are right in 57% |
| B13 Content | `tt/13-content-review` | `ea761eb`, `f919fbc` | The review counted recoveries in two places, and there was no small part to begin with. The slow solution of Fewest Coins was another algorithm than it was said to be | Tools ready; **0 of 966 items approved** |

## B05: sessions

- **Changed.** Work that this browser cannot store is kept in memory, tried again, and called "not stored". Storage that cannot be read no longer stops the end of a session. Work left behind on the device is offered to the learner. Paths: `apps/web/src/features/practice/recorder/`, `apps/web/src/features/practice/room/`.
- **Tests.** Full and unreadable storage, a newer note against an older one, two tabs and repeated requests at once in the API, and two journeys in Chrome.
- **Left.** Work that was never stored is lost when the browser itself crashes. The page says so while it is true.

## B06: running Python

- **Changed.** A Stop button that ends the running worker, also when the page is left. Results say when the code has changed since. Exceptions that cannot be printed and values that end the program when compared fail only their own case. Paths: `apps/web/src/lib/runner/`, `apps/web/src/features/practice/room/ResultsPane.tsx`.
- **Tests.** Four runner tests and the judge's cases failed before and pass now. In Chrome: endless loops, code that eats memory, and stop, edit, run again.
- **Left.** Code that replaces Python's own `json.dumps` or `time.perf_counter` can still break the judge, for that learner's own run only. Learner code never runs on the server.

## B07: recordings, files and jobs

- **Changed.** Errors while tidying up are logged and tried again later. Files are deleted at once and once more two hours later. Feedback is stored only if the words it was made from are still there. Signing out and deleting an account go to the front page. The life of each kind of data is a table in [SECURITY.md](SECURITY.md). Paths: `apps/api/thinktrace_api/jobs/`, `privacy/`, `recordings/`, `speech/`, `feedback/service.py`, `apps/web/src/features/account/`.
- **Tests.** Four new API tests failed before and pass now: tidying, late files, late feedback. Eight requests at once to finish a recording make one job. The sign-out test failed in 4 of 6 runs on a busy computer before, and in none of 6 after.
- **A change to a test helper.** The accessibility check in the browser tests now waits until a colour change of 150 ms has finished. It had measured a button halfway. The rules it checks are the same.
- **Left.** A real bucket has not been tried. A file that arrives more than two hours after a deletion is not covered by the second try.

## B08: feedback

**Two sets of cases, reported apart.**

| | Cases | As a fair reader would say | Misleading praise | Missed | Unfair warnings |
|---|---:|---:|---:|---:|---:|
| Written while mending, before | 43 | 34 (79%) | 6 | 3 | 0 |
| Written while mending, after | 43 | 39 (91%) | 2 | 2 | 0 |
| **Unseen, frozen rules, run once** | **132** | **75 (57%; 95% interval 48 to 65)** | **18** | **39** | **0** |

The unseen cases are about ten other problems. They, their labels and the counting program were committed (`55a8c66`) before the rules were run on them, and no rule was changed after.

| Unseen, by kind | Cases | As wanted | Misleading praise | Missed |
|---|---:|---:|---:|---:|
| Clear, usual words (control) | 12 | 11 | 0 | 1 |
| Negations | 20 | 15 | 1 | 4 |
| Incomplete | 20 | 15 | 2 | 3 |
| Other approaches that work | 20 | 13 | 0 | 7 |
| Impressive words, wrong or empty | 20 | 13 | 2 | 5 |
| Right, in other words | 20 | 5 | 0 | 15 |
| Wrong reasoning, said fluently | 20 | 3 | 13 | 4 |

- **The worst fault is praise for wrong reasoning.** "Taking the largest coin first is always right" got "Signs found". 7 of the 20 wrong statements got the full label, 6 more got "Some signs".
- **The commonest fault is missing good explanations in plain words.**
- **Limits of this set.** It is synthetic, written with computer help by the same hand that worked on the rules, and no second person checked the labels. The kinds are hard on purpose. It is not accuracy with learners, and TT-14 stays open.

**The four mistakes in the first set**, each cause confirmed by changing one thing at a time:

| Case | Wanted, got | Cause |
|---|---|---|
| "O(n) time", with nested loops in the code | Check this, found | A cost is compared with the usual costs of the problem, not with the code. O(n) is one of them |
| Three test cases without results | Partly, found | Two named cases are enough for "found" |
| "I remember where I met each one…" | Found, not observed | An approach is recognised by known words or a phrase like "use a map", and the story has neither |
| "Let me try… Then the same number twice…" | Found, partly | The word "try" is in the sentence before, and each sentence is read alone. The cause noted at first, a missing synonym, was wrong |

They were left as they are. What stays limited in each, all numbers and the labels: [evaluation/BASELINE.md](evaluation/BASELINE.md).

## B13: teaching content

- **Checked by program.** The solutions of Pair Sum, Longest Unique Window, Balanced Delimiters, Course Order and Fewest Coins agree with other solutions written from the statements alone: 27,000 runs, no wrong answer. This is not an approval.
- **Fewest Coins mended.** Its first solution is described as plain recursion, exponential, and the reference code kept its results. It is plain recursion now: 309 calls for the amount 10, 924,876 for 25, with coins 1, 2 and 5. It, the table and a third algorithm agree on 1,500 inputs. One test case moved to the large ones, which slow solutions may miss. What learners read did not change.
- **Changed.** `page --reviewer yourname --starter` makes a page with those five problems, their solutions and their 15 interviews: 25 items, each problem with what to look at first ([CONTENT_REVIEW.md](CONTENT_REVIEW.md)).
- **Settled.** 90 interviews are 30 strong, 30 weak and 30 recoveries. A test now counts them for each problem.
- **Left for a person.** The approval of every item. Questions about hints and rubrics are in the page; no wording was changed.

## Tested together

The branch `tt/phase-2-integration` has all of them. The tests ran on `1d8eed4`; after that only documents changed.

| Check, on one Mac (Apple M5, 16 GB) | Result |
|---|---|
| API tests, with a real database | 1,209 passed, 1 skipped (it needs the speech model) |
| Website unit tests | 817 passed |
| Content and tool tests | 1,414 passed |
| Browser journeys in Chrome | 67 passed, 1 skipped (it needs the speech model) |
| Types, lint, format, generated files, notices | Clean |
| API with 20 learners at once | 95 of 100 answers within 19 ms, no errors in 2,173 requests |
| Largest part of a page visible, simulated slow phone, middle of three runs | 2.4 to 3.5 seconds on five pages. 2.5 is called good, the limit here is 4 |

The front page was the slowest, at 3.5 seconds; the slowest page measured on 22 December took 3.3. The runs differ by up to 0.8 seconds, so this may be chance. It is within the limit and worth another look.

### The website test that failed once

"Lists sign-ins and ends one" failed in one full run, beside the API and content tests. **Too much at once is the cause.**

| Try | Result |
|---|---|
| The test or its file alone, 8 times | All passed |
| All 817 tests with nothing beside them, 8 times, two of them in a random order | All passed, in about 9 seconds |
| 28 copies at once: the test as it is | Failed in 6 of 14, at its first line |
| 28 copies at once: the same with a long wait | Passed in 14 of 14 |
| Until the page is there | 96 ms on a quiet computer, 1,018 ms among 28 copies; 830 ms when the page's code was loaded before |

The test waits one second for the page. On a starved processor the page takes longer, and it always comes. The copies share nothing, and the order makes no difference, so it is neither a fault of the page nor of another test. The test and its limit were **not** changed. Do not run the website's unit tests beside other heavy work; on GitHub they have a machine of their own.

## GitHub

Run 51257360237 on `0ee10a4`: **five of six jobs passed, the browser journeys failed** (62 passed, 1 failed, 1 skipped). This was not a fault of GitHub's machines, so it was not simply run again.

- **What failed.** "Pages that are open to everyone": the button of turn 10 in an interview counted as smaller than 24 pixels on a phone.
- **Why.** Every one of those buttons is 44 by 36 pixels. The check measured the page where the Tab key had left it, and there the button was halfway under the player's sticky bar. The same happens on the Mac at 5 of 63 scroll positions. Other fonts move the page a little, so it depends on the computer.
- **Mended** in `tt/01-journey-scroll`: the check measures from the top of the page. Tried both ways: nothing on the page as it is, and 9 found when the buttons are really made 16 pixels high.
- **Closed.** Run 51267177510 on `4bc1a11`, with all of phase 2: **all six jobs passed** on 23 December 2026 (67 journeys passed, 1 skipped). The run before it stopped at the format of four data files; only their layout was changed.

**Not tested: Safari.** The full run in WebKit, Safari's engine, was left out on the owner's decision. The new parts of B05, B06 and B07 (full storage, Stop, signing out) have never run there. Before a beta that allows Safari, run `E2E_BROWSER=webkit pnpm test:e2e`. Real phones, real microphones and screen readers were not tried either.

## Order for merging

**`tt/01-journey-scroll`, B05, B06, B07, B08, B13.** Each branch can be merged alone; none needs another one to work. The order matters only for these files:

| Branches | File | What happens |
|---|---|---|
| B05 and B06 | `PracticeRoomPage.tsx` and its test | Merges by itself |
| B05 and B07 | `apps/api/tests/test_session_limits.py` | One conflict, in the list of imports: keep both |
| B07 and B08 | `apps/api/thinktrace_api/feedback/` | Different files |

The simplest way is to merge `tt/phase-2-integration`, where this is done and tested. No branch changes the database or the API's contract.

## Remaining defects

| Defect | Weight | Where it goes |
|---|---|---|
| Fluent wrong reasoning gets "Signs found" | High: it can teach something wrong | First in phase 3 |
| Good explanations in plain words are "Not observed" | Medium: discouraging, though the text says that it is no fault | Phase 3, then people (B19) |
| Code that replaces Python's `json.dumps` or `time.perf_counter` breaks the judge | Low: only that learner's own run | Accepted |
| Work that never reached any storage is lost if the browser crashes | Low: the page says that it is not stored | Accepted |
| A file that arrives over two hours after a deletion | Low | Look again with a real bucket (B18) |

## What only people can do

The owner: choose hosting. A person who knows the subject: review the 25 starter items. Anyone with ears: the recordings. Two reviewers: compare the feedback with their own judgement ([evaluation/README.md](evaluation/README.md)). Someone with a phone, a microphone and a screen reader: [MANUAL_TESTING.md](MANUAL_TESTING.md).

## Suggested order for phase 3

Written before phase 3 began; what came of it is in [PHASE_3_REPORT.md](PHASE_3_REPORT.md). The cards are those of the plan; the order follows from what was measured here.

1. **Feedback wording first (from B11).** With praise for 13 of 20 wrong statements, "Signs found" says too much. Say that the words were there and that nobody checked the argument, and ask one question instead. This needs no better rules.
2. **B09, from a finding to the replay.** When the rules cannot judge, showing the learner the exact moment is worth more.
3. **B10, better questions from the interviewer,** beside B09. "What must stay true after each step?" helps where the rules are blind.
4. **B11, one next action,** and then **B12, trying again.**
5. **B16, accounts with the real Google,** at any time; it needs the owner.
6. **B15, a keyboard and a real microphone on the desktop,** after B09.

More rules for single phrases are not recommended: they raise the number on cases that were seen. If the rules are changed, write a new unseen set first, and have a second person label it.
