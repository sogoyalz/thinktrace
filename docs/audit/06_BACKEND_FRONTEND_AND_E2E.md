# Backend, website and journeys

## API and accounts

| Check | Status |
|---|---|
| 1,424 tests on a real database, with the speech package | PASS |
| One learner asking for another's sessions, recordings, attempts, exports | PASS: 403 or 404 |
| Requests without the CSRF token, or from another site | PASS: refused |
| Sign-up, sign-in, sign-out, reset by e-mail, change of address, deletion | PASS |
| Limits on guessing: 3 sign-ups an hour, 5 sign-ins a minute for one address | PASS; met during the audit |
| Sign-in with Google | PARTIALLY VERIFIED: with a stand-in, not with Google |
| Time zone at sign-up | FIXED AND VERIFIED (BUG-001) |

## Website when things go wrong

| Situation | Behaviour | Status |
|---|---|---|
| API not reachable | A message and "Try again", which works, on five pages | PASS |
| API answers after 4 s | Heading and placeholders at once, then the page | PASS |
| Sign-in ends while a page is open | Was a dead "Try again"; now the sign-in page, and back | FIXED AND VERIFIED (BUG-009) |
| Sign-in ends inside a session | "Not saved. Sign in to use this."; after signing in the words are on the server | PASS. There is no link to sign in there |
| Browser storage turned off | The practice room crashed; now it opens and says no copy is kept | FIXED AND VERIFIED (BUG-010) |
| Offline and reload in the middle of an interview | Nothing lost | PASS |

## Browser journeys

| Browser | Passed | Failed | Skipped |
|---|---:|---:|---:|
| Chrome, after all repairs | 80 | 0 | 0 |
| WebKit, Safari's engine, after all repairs | 76 | 0 | 4 (only Chrome can play a file as the microphone or lose its connection on demand) |
| Firefox in a Linux container, before the last two repairs | 58 | 7 | |

The seven in Firefox were all traced to the set-up: too little memory in the container (2), no sound device (1, passes with a virtual one), the path of a download over a remote connection (1), and three keyboard journeys that press the Mac's keys (they pass with Linux's). Not run in Firefox: questions, recording, interviews, transcript, demos.

One journey in WebKit once missed a click in about 1,500 page visits. It did not happen again in three more runs; the cause is not known.

## Tried as

| Person | Result |
|---|---|
| First visit | Sign-up, onboarding, every page: no script errors |
| Returning learner | Sent back to the page asked for; the dashboard offers the open session and it goes on where it was |
| Coder, 30 problems | Own solutions to all 30 accepted, all starters refused |
| Speaker | Four spoken journeys with a computer voice and the real speech model |
| Mock interview | Three interviews with 60 careless taps each, offline and reloaded: rules kept, nothing lost |
| Phone, 390 px, emulated | The same interviews |
