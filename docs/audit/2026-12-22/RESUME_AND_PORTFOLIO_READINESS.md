# Resume and portfolio readiness

**It can go on a resume now as a personal project in private testing, if it is described honestly.** A link to the code has to wait for the publication steps, and a link to a live site for a host.

## Description

> ThinkTrace is a website for practising technical interviews out loud. Learners solve Python problems in the browser, explain their reasoning, take a mock interview with a rule-based interviewer, and replay the session with speech, code and test runs on one timeline.

**For GitHub (short):** Practise technical interviews out loud: solve, explain, then replay what you said and wrote.

## Bullets

Use three or four. Each figure is in [AUDIT_EVIDENCE.md](AUDIT_EVIDENCE.md).

- Built a full-stack interview practice site (React, TypeScript, FastAPI, PostgreSQL) with 107 API operations and 39 tables, covered by 3,100+ automated tests, 59 of them full browser journeys.
- Designed an event-sourced session recorder with an offline outbox and a replay engine; 6,000 random seeks matched a reference model with no error, and a 20,000-event session builds in 23 ms.
- Ran learners' Python in the browser with Pyodide in a web worker under its own security policy, so no untrusted code reaches the server; loops, recursion and memory floods stop without breaking the page.
- Checked 64 solutions to 30 problems with 64,000 randomized comparisons, and set limits in CI for page weight, load time and API speed (95th percentile under 35 ms on every read route, 20 simulated users, local machine).

If AI tools helped to write the code, say so when asked, and claim only what you can explain and change yourself.

## Technologies seen in use

React 19, TypeScript, Vite, Tailwind CSS, TanStack Query, Zustand, IndexedDB (Dexie), Monaco, Pyodide and WebAssembly, Python 3.12, FastAPI, SQLAlchemy 2, Pydantic, PostgreSQL, Alembic, Docker, GitHub Actions, pytest, Vitest, Playwright, axe, Lighthouse, Locust, ffmpeg, faster-whisper (optional).

Not to be listed as used: any cloud host, Kubernetes, Redis, a language model for feedback.

## What you cannot claim

| Do not say | Because |
|---|---|
| "AI-powered feedback" or "AI interviewer" | Both are written rules |
| "Accurate" or "expert" feedback | Never measured; can be fooled (TT-02, TT-14) |
| "Improves interview results" | No study |
| "Used by" any number of people | No users yet |
| "Live", "deployed", "production" | Never deployed (TT-21) |
| "WCAG compliant" | No person has checked (TT-22) |
| "Professionally recorded" or "expert-reviewed content" | Computer voices, AI-assisted drafts, no review (TT-15, TT-16) |
| "Security audited" by a third party | It was not |

## Demo, about three minutes

1. The front page: a replay example, code and words together.
2. Open Pair Sum and type a short plan in the notes.
3. Run a wrong solution, see the failed test, fix it, submit.
4. End the session. Show one feedback point and jump from it to its moment.
5. Show an endless loop being stopped.
6. Say one limit out loud: "Feedback compares words; it can be fooled, and here is how I measured that."

Do not show recordings in public until the rights are settled.

## Questions to expect

1. Why store events and not only the last state? How do you deal with gaps and doubles?
2. What happens if the connection drops in the middle of a session?
3. Why run Python in the browser? What can a hostile user still do?
4. How does the replay find the code at a moment, and what does it cost?
5. Why a queue in PostgreSQL? What happens if a worker dies?
6. How do you stop cross-site requests, and why is SameSite not enough?
7. How does feedback work, and when is it wrong?
8. How do you change content without breaking sessions that have started?
9. How do you delete a person's data completely? What about backups?
10. What would you do differently?

TT-01, TT-05 and TT-02 are good, honest answers to "tell me about a bug" and "what is weak".

## Decisions to be able to defend

Events with numbers and hashes; content releases that never change; no server execution; rules instead of a language model; cookie sessions instead of tokens in the browser; PostgreSQL for queue and limits; private recordings with links that expire.

## What stands between here and resume-ready

| | Task |
|---|---|
| Must | Explain and change the core code yourself (H3); licence and contact before sharing the code (G1, G2); fix TT-01 before a demo |
| Should | Honest README (H2), old documents archived (F1), demo video (H1) |
| Nice | A live site (F2), measured feedback (B2) |
