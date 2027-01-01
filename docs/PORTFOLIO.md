# Talking about the project

Words for a portfolio, a recruiter and an interview. Every number has its source in [release](release/00_MASTER_CHECKLIST.md). Use only what is true on the day; [STATUS.md](STATUS.md) says what is. To show it, [DEMO.md](DEMO.md) has a four-minute path that a test keeps working.

## In one sentence

*Practise technical interviews: solve in the browser, explain your thinking, then replay what you said, wrote and ran.*

## For a portfolio page

> Coding sites check whether your program is right. Interviews also ask you to explain it. ThinkTrace records a practice session as a list of events (code, notes, speech, test runs) and connects them on one timeline: a mock interviewer asks about your own sentences, the feedback quotes the words it rests on, and you can replay the session from that moment.
>
> React, TypeScript, FastAPI, PostgreSQL, Python in the browser through WebAssembly. Version 0.9.0; a demo is online at https://thinktrace-x34g.onrender.com.

## For a recruiter, 30 seconds

"I built a full web application for practising technical interviews. It has accounts, a code editor that runs Python safely in the browser, a mock interviewer, voice recording and replay. I tested it in three browser engines, audited it, and wrote down what it cannot do. It has no users yet; the next step is a small beta."

## For a technical interview, two minutes

"A session is an append-only list of numbered events. The browser writes each one to IndexedDB, then sends batches. The server takes a number once, so sending again is safe, and it answers with the last number it has. The replay rebuilds the code of any moment from that list. Feedback is a job over the same events, so each finding points at the sentence or run it rests on.

"The interviewer is a state machine with a layer on top that reads the learner's notes: relations between ideas, known mistakes, costs that do not fit the approach. It is rules, not a language model. That was a choice: it is free, it can be tested, and no words leave the server. The price is that it compares words. On 464 cases I had not tuned on, it asked about 171 of 243 wrong statements, and 145 of 166 times its praise was deserved. On 215 newer ones it asked about only 39 of 82 at first sight. That is why there is no score."

## Lines for a résumé

- Built an interview practice platform (React, TypeScript, FastAPI, PostgreSQL) that records code, notes, speech and test runs as an event log and replays a session at any moment.
- Ran learners' Python in the browser with WebAssembly, in a worker under its own security policy with limits on time, output and memory; no server runs user code.
- Measured my own rule-based feedback on 464 cases labelled in advance; rebuilding it raised agreement with the labels from 112 to 319.
- Rehearsed operations end to end: a frozen database, a restore from an encrypted copy, and going back a version, which uncovered a fault that would have hidden users' history.

## Do not say

"AI interviewer", "AI feedback", "in production", numbers of users, "improves interview results", "WCAG compliant", "unhackable". None is true, or none is shown. If asked: AI tools helped to write code and content drafts. Be ready to explain any part.

## Questions to expect

| Question | Short answer |
|---|---|
| Why Python in the browser? | No strangers' code on a server, and no cost for each run. The price: results can be faked, and the browser's memory is the limit |
| What if the network fails? | Events wait in the browser. The server names the last one it has, and sending goes on from there. The interviewer has its rules in the browser too |
| The worst bug? | After going back a version, one new key in a stored setting made the old program refuse a learner's whole history. Nobody would have seen it before a bad day. Now a rehearsal goes back with a real interview each time |
| A bug you caused? | My reader of costs looked at the text again for every cost in it. A note that repeats "n squared" took minutes and slowed everybody. Found by trying hostile texts; one pass now, with the same results on 121,000 texts |
| Why no language model? | It would send learners' words away, cost money for each session and be hard to test. First the simple rules have to be compared with people |
| How do you know the feedback is right? | I know how often it agrees with labels I wrote. Whether people agree is prepared and not measured |
| How would it grow? | More API processes and workers first. Not needed, and not measured, above 20 learners at once |
| What would you do differently? | Get three people to use it before building the tenth feature |
