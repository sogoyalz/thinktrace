# 25 Portfolio review

Read as a senior engineer would who sorts internship applications.

## In short

Technically this is far above a usual student project. The danger is not the code. It is this question: **"401 commits in 17 days, so how much of it is yours, and can you explain it?"** README says that the content was drafted with AI help. Say plainly how the code was made too, and be able to explain every part you show.

## The 15 answers

1. **Strong enough as the flagship?** Yes, if you can explain the recorder, the uploader and the job queue at a whiteboard. If not, it works against you.
2. **Three best technical things:** a session kept as events that survives reloads, lost answers and a killed server (17 random storms, 0 lost); learners' Python in a throwaway worker in the browser; a rehearsal that destroys the database, brings it back and goes back a version.
3. **Real engineering ability:** sending twice without harm, jobs that survive a dead worker, the replay from events, measuring one's own feedback and publishing bad numbers.
4. **Needless complexity:** the admin area, eight kinds of drills, the interviewer's rules in three places, Google sign-in before there are users.
5. **Overengineered?** For zero users, yes in breadth. The core is not.
6. **A pile of generated features?** At first sight, yes: very many features, very fast, no users. The tests, the measured limits and the honest documents speak against it. Your own explanation decides.
7. **Decisions to defend:** events and not a final state; PostgreSQL as the queue; rules and not a language model; Python in the browser; no score.
8. **What makes a senior sceptical:** no users, no reviewer, the speed of the history, feedback that misses half of new wrong statements, more documents than one person reads.
9. **What would make it stand out:** ten real students, and one thing changed because of what they did.
10. **Before a recruiter sees it:** a two-minute video, a short README top, one address that works, the default branch called `main`.
11. **Two minutes:** the wrong Pair Sum that sounds right; the review that quotes it; jump into the replay; pull the network cable, type, put it back.
12. **What they will ask:** below.
13. **Numbers fit for a resume:** those in the three lines below. Say "in tests". Never the feedback rates without "labelled by myself".
14. **What could hurt:** not knowing one's own code; calling the feedback accurate; calling it production-ready.
15. **More features or reliability and users?** Users. Build nothing new until five people have used it.

## Three lines for the resume

- Built a mock-interview platform (React, TypeScript, FastAPI, PostgreSQL) that records code, notes and test runs as an event log and replays any moment; 17 randomized fault tests with 107 reloads and 16 server kills lost no events.
- Ran learner Python in disposable WebAssembly workers inside the browser, so no server executes user code; checked 30 problems against independent solutions on 25,600 random inputs.
- Automated about 3,100 API, content and tool tests and 1,000 website tests, plus browser journeys in Chrome, WebKit and Firefox and a disaster rehearsal: encrypted backup, database loss, restore and version rollback.

Use only what you can explain. The fault tests were written in this audit: read `session_storm.mts` and run it before you claim it.

## 20 questions with answers from the code

1. **Why events and not just the latest code?** Feedback points at a moment and the replay rebuilds it. A final state cannot say that the test ran before the fix.
2. **What if the same batch arrives twice?** Each event has an id, a number and a digest. Same id, number and content: a duplicate, counted as stored. Same number with other content: 409, and nothing of that batch is stored.
3. **What if one is missing?** Later ones are kept, the hole is reported until it is filled. The session cannot end with a hole.
4. **How does nothing get lost offline?** An event goes into IndexedDB first and is removed only when the server has it. On closing the page, edits not stored yet are copied at once to localStorage, which does not wait.
5. **Tell me about a real bug there.** A-01: the copy made on closing said "I build on version 5". If version 6 was just being stored and arrived, the next opening found 6, called the copy outdated and dropped it, and the last words were gone. Now the copy also says what version 6 was going to be.
6. **Two tabs?** A Web Lock lets one tab record. Otherwise both would give out the same numbers.
7. **How do you retry?** Wait twice as long each time, up to 30 s, with some chance in it so that clients do not come back together; at once when the browser is online again. Smaller batches when the server keeps failing, so one bad event does not block the rest.
8. **How do you stop `while True`?** Python runs in a worker. When the time is up, the page ends the worker. The next one is loaded in advance.
9. **Is that a sandbox?** Against accidents and pasted code, with a policy that blocks the network. Not against an attacker of the browser.
10. **Can a learner cheat?** Yes, results come from their browser and hidden tests can be read. It is practice, so that is accepted. A contest would need a server.
11. **Why PostgreSQL as a queue?** `SELECT … FOR UPDATE SKIP LOCKED` gives each worker another job, and the job is saved together with its session. At thousands of jobs a second I would change it.
12. **A worker dies in the middle?** The job stays "running" with a time. When that is too old it is queued again, and after its last try it is given up. So a job may run twice and must not mind.
13. **Why no language model?** Private, free, the same answer each time, and testable. The price is that it compares words.
14. **How good is the feedback?** On 215 new sentences 87 of 101 praises were deserved and 39 of 82 wrong statements were asked about, before the last repairs. I labelled them with help, not independent people.
15. **Why did the repair not help on the sealed set?** I mended what the open set showed. Those were particular ways of speaking. That is why one keeps a sealed set.
16. **How is the sign-in protected?** Argon2id for passwords, a cookie that scripts cannot read, a row per session so it can be ended, a CSRF token, limits on attempts counted in the database.
17. **Can I read somebody else's session?** Every query asks for the owner; others get 404 and not 403, so they do not learn that it exists.
18. **How do you change the database safely?** Alembic migrations, each tried forward and back, and the older version run on the newer database.
19. **What breaks first with more users?** One process holds 50 busy learners with 95 of 100 answers within 137 ms at half a core. Next: a second process, then the pool of connections, then feedback jobs in a process of their own.
20. **What would you do differently?** Show it to five students in week one, and build a third of the features.

## What you must understand yourself

Events and idempotency · IndexedDB against localStorage, and why one can finish while the page closes · Web Workers and Web Locks · transactions, row locks, `SKIP LOCKED`, at-least-once · exponential backoff with jitter · cookies, CSRF, CSP, CORS · precision and recall, and why a test set must stay sealed · React effects and stale values · percentiles.
