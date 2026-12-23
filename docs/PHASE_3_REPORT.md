# Phase 3: what was changed and measured

Six cards of the engineering plan, worked on 23 December 2026. All start at `4bc1a11`, the end of phase 2. It was pushed to the private repository as `898b4d4` the same day. Nothing has been deployed or published, and it cost no credits.

**In one line:** the way from an attempt to its feedback, to the moment in the replay and to a second attempt works and is tested together on one Mac. The feedback rules are as weak as before; the page is now honest about it.

**No person has tried any of this with learners, a screen reader, a phone or a real microphone, and nobody has signed in with a real Google account.**

## In short

The branches stand on each other, in this order. `tt/phase-3-integration` holds all of them.

| Card | Branch | Commit | What was wrong or missing | Decision |
|---|---|---|---|---|
| B09 Replay | `tt/09-replay-evidence` | `ffd411f` | A test result could stand beside code that was written after it, without a word. There was no way back to the finding | Ready |
| B10 Interviewer | `tt/10-interviewer` | `574f7d5` | After a step with only a button, nothing asked for the reasoning. The rules could only be read in the code | Ready |
| B11 Feedback | `tt/11-feedback-wording` | `e84a36b`, `c63dd4e` | "Signs found" sounded like "right". Many findings, and nothing to do next | Ready |
| B12 Trying again | `tt/12-retry` | `505e15f`, `5df13ea` | The link was there, but not after the feedback, and nothing proved that the first attempt stays as it was | Ready |
| B16 Accounts | `tt/16-auth-readiness` | `d4a16c0` | No browser test of a forgotten password, of Google being away, or of the history after connecting Google | Local accounts ready. **Google: stand-in only** |
| B15 Devices | `tt/15-device-access` | `679f396` | A busy button lost the keyboard focus | Keyboard part ready. **Mobile and voice: no decision** |

## B09: from a finding to the replay

- **Changed.** Each run knows the code it ran on. When the code on the screen is another, the replay says "These results are from earlier code. It has changed since.", or that the code was not saved. "Back to where you were" returns to the finding, with the focus. A deleted recording is named as such.
- **Tests.** The example session of the plan, before, at and after every edge; two events in one millisecond; and 3,000 random jumps in sessions of 600 events, compared with a slow reconstruction: no difference.
- **Speed.** Working out a moment in a made-up session of 5,000 events of each kind took 0.003 ms or less in 95 of 100 jumps, and at most 1 ms. Drawing the page and loading sound are not in that.

## B10: the interviewer

- **Changed.** When a stage has only a button press behind it, one short question appears for the notes, once, and it can be skipped. It holds nothing back and is not recorded. [INTERVIEWER.md](INTERVIEWER.md) shows every rule as a table; it is written by a program, and a test fails when it is out of date.
- **Left as it was.** The rules, the recorded lines and interviews already begun.

## B11: feedback

- **Changed.** Where a finding quotes the learner, it says "Nobody has checked whether this is right. Wrong ideas can have the same words." One card asks one question. On Pair Sum, a failed run and what was said about indices are shown side by side.
- **Not changed.** The rules. The numbers of [evaluation/BASELINE.md](evaluation/BASELINE.md) still hold: right in 57% of 132 unseen cases, and praise for 13 of 20 wrong statements.

## B12: trying again

- **Changed.** After the feedback, the review offers a new attempt and one question to compare with: "What changed in my explanation?" No new table, and nothing is carried over.
- **Tests.** One journey through ordinary practice: a retry that is called off makes no session; the second has another id and starts empty; it works with the microphone refused; a reload keeps it; and the first is the same on the server, event for event, also after the second is deleted. A second journey does the same for the simulator: called off, reloaded, then a new interview with its own id, while the first stays the same.

## B16: accounts

- **Tests.** The reset link works once, ends other sign-ins, and the old password stops working. Connecting Google keeps the account's id and sessions. With Google out of reach, the password opens the same account. Somebody new, coming back, cancelling, and an address Google has not checked were covered before.
- **Written down.** Who can take access away, and that Google has been tried with the stand-in only ([SECURITY.md](SECURITY.md)).

## B15: the keyboard

- **Found and mended.** "Run examples", and every other button that shows it is busy, was really disabled for that time and dropped the focus. It now keeps it, says that it is busy, and does nothing when pressed.
- **Tests changed because of it.** Two files expected the old way. They now check that the button is marked as unavailable. New tests check that a press does nothing, the focus stays, and a form is not sent twice.
- **Tests.** Pair Sum from the setup page to the review with the keyboard alone, with reduced motion: in the light theme, and at 200% zoom in both themes. Screenshots at 200% were looked at.

## Tested together

On `679f396`. After that only documents changed, and one browser test was added; it passed with the other one in its file, and is counted here.

| Check, on one Mac (Apple M5, 16 GB) | Result |
|---|---|
| API tests, with a real database | 1,209 passed, 1 skipped (it needs the speech model) |
| Website unit tests | 857 passed |
| Content and tool tests | 1,415 passed |
| Browser journeys in Chrome, in five parts at once | 73 passed, 1 skipped (it needs the speech model) |
| Types, lint, format, generated files, notices, build | Clean |
| API with 20 learners at once | 95 of 100 answers within 20 ms, no errors in 2,220 requests |
| Largest part of a page visible, simulated slow phone, middle of three runs | 2.4 to 3.2 seconds on five pages. 2.5 is called good, the limit here is 4 |

The front page, 3.5 seconds in phase 2, took 3.1 this time.

- **GitHub:** phase 3 ran there on `898b4d4` (run 51275423744, 23 December 2026) and **did not pass**. Five of the six jobs passed: website, API, content and tools, server image, and speed limits. The browser journeys ended with 72 passed, 1 skipped and 1 failed: "work is stored once when an answer is lost, and a second tab is kept out".
- **Why it failed.** The fault was in the test, not in the site. The test answers for the server, and reloaded the page while one of its own answers was halfway, because the page tries again by itself. On this Mac that moment is too short to notice. With a pause put into it, the test failed here twice out of twice with the same message, and passed twice out of twice after the change ([FULL_REVIEW.md](FULL_REVIEW.md)). GitHub has not run the change on the default branch yet.
- **Not run:** Safari's engine, on the owner's decision, and Firefox, which is not installed. Nothing of phases 2 and 3 has run in full in either.

## What it means for data and going back

No change to the database, to the API's contract or to what is stored. Going back is a revert of the branch. Because the branches stand on each other, revert from the last to the first.

## Left

| What | Who | Card |
|---|---|---|
| Try the real Google sign-in, with one's own account ([MANUAL_TESTING.md](MANUAL_TESTING.md), section 6) | The owner | B16 |
| VoiceOver, a real microphone, Safari | A person with a Mac | B15 |
| Phones | A person, after there is a private https address | B15, B18 |
| Review the 25 starter items | Someone who knows the subject | B13 |
| Watch five people practise, with their permission | The owner | B17 |
| Choose hosting | The owner | B18 |
| Compare the feedback with people | Two reviewers | B19 |

**Phase 4 cannot be done by a program.** It begins with B17: five people, watched while they practise.
