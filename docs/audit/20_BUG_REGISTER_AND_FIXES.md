# Bug register and repairs

Every repair has a commit and, unless noted, a test for it.

| ID | Severity | Where | What happened, and why | Repair | Status |
|---|---|---|---|---|---|
| BUG-001 | P1 | Sign-up, progress | The time zone was only stored by onboarding. Whoever skipped it, or came through a link, stayed on UTC, so days, streaks and reviews turned over at the wrong hour | Sign-up sends the browser's zone; an unknown one is ignored | FIXED AND VERIFIED, also in a browser |
| BUG-002 | P2 | Progress | Practice time was the time between first and last event. A tab left open overnight counted as 600 minutes | A gap between two events counts for five minutes at most | FIXED AND VERIFIED |
| BUG-003 | P3 | Sign-up | "We sent you an e-mail" on sites that send none | The message follows the site's setting | FIXED AND VERIFIED |
| BUG-004 | P3 | Dashboard | A part could be called weaker than the others when it was not | Only said when it is strictly the weakest | FIXED AND VERIFIED |
| BUG-005 | P3 | Journeys | The speech journey failed after four minutes where no speech model is installed | It asks the API first and is skipped | FIXED AND VERIFIED: skipped without the model, passes with it |
| BUG-006 | P2 | API, saving | A database outage was answered with 500, which the page takes for a broken event: after five tries it offered to leave the work out | 503, to be tried again | FIXED AND VERIFIED with a stopped database |
| BUG-007 | P2 | Replay | Safari does not focus a button on a click, so "Back to where you were" had nowhere to go | The pressed button is passed on | FIXED AND VERIFIED in WebKit |
| BUG-008 | P3 | Journeys | Three journeys depended on Chrome's keys and error page | They no longer do | FIXED AND VERIFIED in WebKit |
| BUG-009 | P2 | Accounts, website | When a sign-in ended while a page was open, pages said "Sign in to use this" with only "Try again". A comment promised otherwise, but no code did it | A page that cannot be read asks who is signed in, and leads to sign in and back. Work in progress is never taken away | FIXED AND VERIFIED, also in a browser |
| BUG-010 | P3 | Practice room | With site storage turned off the room crashed: with no storage given, the pane library uses `localStorage` by itself | It is given a storage that keeps nothing | FIXED AND VERIFIED, also in a browser |
| BUG-011 | P3 | `pnpm dev` | Ended by a stop signal and not by Ctrl-C, it left the API running: only the shell around it was stopped. The next start then talked to the old API | The API replaces that shell | FIXED AND VERIFIED by hand; no test |

No P0 was found. No confirmed P1 or P2 is open.

## Seen and left

| What | Why |
|---|---|
| Feedback praises keyword lists | A documented limit of rules; needs people's judgement first |
| "Not saved. Sign in to use this." in a session has no link | The work is kept and goes up after signing in; a link would be better |
| A frozen database takes 10 s to be noticed | Rare, and it recovers |
| Search hints cut off on phones, repeated topics | Looks only |
| One lost click in WebKit in 1,500 page visits | Did not happen again; cause not known |
