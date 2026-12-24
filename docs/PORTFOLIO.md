# Showing the project

Facts and words for a portfolio, a demo and an interview. Use only what is true on the day: [STATUS.md](STATUS.md) has the current numbers.

## In one sentence

For the GitHub description: *Practise technical interviews out loud: solve in the browser, explain, then replay what you said, wrote and ran.*

## A demo in three minutes

[DEMO.md](DEMO.md) has the longer one, with the exact texts and a second attempt.

Prepare: `pnpm dev`, the content imported, one finished session with a wrong first try.

| Time | Show | Say |
|---|---|---|
| 0:00 | Front page, press Play | "Most sites check the code. This connects what you said with what you wrote and ran" |
| 0:25 | Practice room, Pair Sum. Write a version that uses one item twice, run it | "The Python runs in this page. No server ever runs a learner's code" |
| 1:00 | Reload the page | "Every change is a numbered event, kept in the browser until the server has it" |
| 1:15 | Fix it, add a note on the cost, end the session | |
| 1:40 | The review: a finding, press the moment it rests on | "Fixed rules, with the learner's own words as evidence. No score, and here is why" |
| 2:10 | Move the replay back to the mistake | "The code is rebuilt from the events at any moment" |
| 2:35 | A limit: nonsense with the right words | "It compares words. I measured how often it is fooled, and took the scores away because of it" |
| 2:50 | What is next | "People have to check it before I would call it version 1" |

**If something fails:** the front page's example needs no account and no server work. Keep it open in a second tab.

Run it once from start to end the day before. Use an account made for the demo, with an `example.com` address. Do not play the recordings in a public video until the right to publish them is settled.

## Three lines for a resume

Each number can be shown: [RELEASE_READINESS_REPORT.md](RELEASE_READINESS_REPORT.md) says where it comes from.

- Built a full-stack interview practice website (React, TypeScript, FastAPI, PostgreSQL) that records code, notes, speech and test runs as an ordered event log and replays a session at any moment.
- Ran learners' Python in the browser with WebAssembly in a worker under its own security policy, with time and output limits, tested in Chrome and, before the last redesign, in WebKit; no server runs user code (79 browser journeys, over 3,600 automated tests).
- Audited my own rule-based feedback, showed that answers with their words shuffled still scored about 12 of 18 points, against 17 for the real ones, and replaced the scores with quoted evidence; findings on the shuffled answers fell to 0 in a test set of 25 written interviews.

Leave out: numbers of users (there are none), "AI evaluation", "in production", "WCAG compliant", "secure sandbox", "improves interview results".

If asked, say that AI tools helped write the code and the content drafts, and be ready to explain any part.

## Explaining it

A session is a list of events with numbers and times. The browser writes them to its own database first, then sends them in batches. The server accepts a number once, so sending again does no harm. To show minute four, the replay takes the last code before minute four. Feedback runs later as a job, reads the same events, and stores for each finding which quote, code or test run it rests on.

## Questions to expect

| Question | Short answer |
|---|---|
| Why run Python in the browser? | No strangers' code on a server, and no cost for each run. The price: results can be faked, and memory is the browser's |
| What happens when the network fails? | Events wait in IndexedDB. The server says the last number it has; the browser goes on from there |
| What was the worst bug? | A printed null character. PostgreSQL refuses it, the server answered 500, the browser tried for ever and the session never ended. Fixed in three places, with the original failure as a test |
| Why no language model for feedback? | It would send learners' words away, cost money for each session and be hard to test. First the simple rules must be compared with people |
| How do you know the feedback is right? | I do not, and it says so: a reason is quoted and called "Not checked". Of 37 wrong statements it had not seen, it praised 4 and recognised 9. Agreement with people is prepared, not measured |
| Why PostgreSQL for jobs? | One system less, and a job is saved in the same transaction as its subject. A dead worker's job is tried three times, then marked as failed |
| How do you stop two uploads from passing a storage limit together? | The learner's row is locked while the limit is checked, and nothing is locked while bytes are stored |
| How would it grow? | More API processes and workers first; then old events out of the main table. Not needed, and not measured, for more than 20 learners at once |
| What would you do differently? | Have people review content before making 2,282 recordings of it |

[ARCHITECTURE.md](ARCHITECTURE.md) has the choices and what each costs.
