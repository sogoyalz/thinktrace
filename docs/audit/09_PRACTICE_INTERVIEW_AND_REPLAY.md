# Python, interviewer, recording and replay

## Python in the browser

| Check | Chrome | WebKit | Firefox |
|---|---|---|---|
| My own solutions to 30 problems, 283 cases | PASS | PASS | PASS |
| Starters refused | PASS | PASS | PASS |
| 22 hostile programs: endless loops, recursion, memory, network, page access, floods of output | PASS | PASS | PASS up to the one that takes all the memory, which ended the tab in a 4 GB container |
| Time for a run | about 0.8 s | about 0.8 s | about 1.2 s |

The same solutions pass outside the browser. Hidden tests are in the browser and can be read; the project says so, and nothing depends on them.

## Interviewer

It is a set of fixed rules, not a language model, and the site says so.

| Check | Status |
|---|---|
| Six stages in order, under random pressing, double taps, offline and reload | PASS |
| Nine requests for a hint | PASS: six hints, then it says there are no more |
| Judging what the candidate says | NOT APPLICABLE: it does not claim to |

It does not follow up on the content of an answer. That is the biggest difference from a real interviewer.

## Recording

| Check | Status |
|---|---|
| Record, reload, finish, play, delete | PASS in Chrome with a generated sound |
| Speech to text, corrected and deleted | PASS in Chrome with a computer voice |
| A real microphone, a real voice, a phone that locks or gets a call | NOT TESTED: needs a person |

## Replay

A session with a known timeline was replayed: 17 of 17 moments showed the right code, notes and results. Four seconds took 4.007 s. The slider moves in whole seconds. "Back to where you were" did nothing in Safari: FIXED AND VERIFIED (BUG-007).
