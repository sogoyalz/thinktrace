# Phase completion report

Every phase of `PROJECT_PLAN.md`, judged against its gate on 22 December 2026. The product changed on 17 December from a local program for one person to a website with accounts (`docs/WEBSITE_BUILD_PLAN.md`). Where that replaced part of a phase, the row says so.

**Reading the status:** VERIFIED COMPLETE means the main gate was checked in this audit by a test or by hand. A listed defect does not undo that unless it breaks the gate.

| Status | Phases |
|---|---:|
| PARTIALLY IMPLEMENTED | 15 |
| VERIFIED COMPLETE | 11 |
| NOT STARTED | 5 |
| **Total** | **31** |

## Phases 0 to 30

| Phase | Status | Evidence | Missing or wrong |
|---|---|---|---|
| 0. Audit and requirements | VERIFIED COMPLETE | PROJECT_PLAN.md, AGENTS.md, two ADRs, AUDIENCE.md | ADRs after 0001 were never written; later decisions are in WEBSITE_BUILD_PLAN.md |
| 1. Speech scripts | VERIFIED COMPLETE | 272 script groups, 2,282 clips, all pass `tools.audio.validate`; five first problems grew to 30 | No human reading of all scripts on record (TT-15) |
| 2. Audio pipeline and export | PARTIALLY IMPLEMENTED | All 2,282 files present, checksums right, all decode; ledger, resume and caps tested | Gate needs a review of all P0 clips and clear rights: neither done (TT-16, TT-17) |
| 3. Repository bootstrap | VERIFIED COMPLETE | Fresh clone installs, builds and tests offline; GitHub checks green on the newest commit | None |
| 4. Content schemas, first problem | VERIFIED COMPLETE | JSON Schema and Pydantic validation, contracts generated for TypeScript, 30 problems shown in the site | None |
| 5. API, storage, sessions | VERIFIED COMPLETE | 39 tables, 12 migrations up and down cleanly, 981 API tests; grew from one local user to accounts | TT-01, TT-04 |
| 6. Editor and runner | VERIFIED COMPLETE | Monaco, Pyodide in a worker with its own policy; loops, recursion, memory and output tried by hand | Separate origin replaced by a worker policy; TT-07 |
| 7. Event recorder and outbox | PARTIALLY IMPLEMENTED | Sequence numbers, hashes, IndexedDB outbox, resend without doubles; tests for reload and lost connection | Gate "large inputs rejected safely" holds, but a null character locks the session (TT-01) |
| 8. Microphone and media | PARTIALLY IMPLEMENTED | Consent, chunks, resume, ffmpeg conversion, delete; browser test with a fake microphone | No real microphone or Safari test on record (TT-22) |
| 9. Scripted interviewer, first slice | VERIFIED COMPLETE | Full session from setup to stored record without a model or paid service | TT-03 |
| 10. Replay and review | VERIFIED COMPLETE | 6,000 random seeks over 60 sessions matched a simple model, 0 wrong; browser tests | Real microphone calibration not measured |
| 11. Local transcription | PARTIALLY IMPLEMENTED | faster-whisper worker, corrections with revisions, limits; off by default | Tried only with the computer's voice; whisper.cpp replaced by faster-whisper |
| 12. Evidence and rule feedback | PARTIALLY IMPLEMENTED | Quotes tied to moments, "not observed" never punished, over 20 fixtures, disputes | Word matching can be fooled (TT-02); no actual user recording judged |
| 13. AlgoHear lessons | VERIFIED COMPLETE | 30 lessons, text and sound, saved progress; every lesson opens in the browser test | None |
| 14. Optional language model feedback | NOT STARTED | Deliberately left out (decision D5) | Whole phase |
| 15. Speech and code consistency | PARTIALLY IMPLEMENTED | 60 exercises with evidence, complexity claims compared with known costs | No analysis of the learner's own code structure; false positives not measured |
| 16. Adaptive interviewer | PARTIALLY IMPLEMENTED | 44 rules, 26 signals, 8 stages; 20,000 random interviews without repeat or hint jump | Reacts to buttons, tests and time, not to meaning (TT-03) |
| 17. Communication drills | VERIFIED COMPLETE | Eight kinds, 350 drills, all opened and checked in the browser test | None |
| 18. Algorithm trace and sound | NOT STARTED | No code found by search | Whole phase; AlgoHear covers a part in words |
| 19. Content expansion | PARTIALLY IMPLEMENTED | 30 problems (goal 15 to 20), 281 tests, 64 approaches, 0 mismatches in 64,000 comparisons | Human content review (TT-15) |
| 20. Library, progress, export and import | PARTIALLY IMPLEMENTED | History with filters, dashboard, export as ZIP, deletion | Import and tags do not exist |
| 21. Resilience and performance | PARTIALLY IMPLEMENTED | Speed limits in the checks, measured replay and API | Low disk and very long sessions not tested; TT-04, TT-05, TT-09 |
| 22. Accessibility and polish | PARTIALLY IMPLEMENTED | axe, zoom, keyboard and contrast on about 60 pages | No manual check done (TT-22) |
| 23. Privacy and security | PARTIALLY IMPLEMENTED | Policies, CSRF, ownership, rate limits, export, deletion, dependency audit; probes in this audit | TT-01, TT-04, TT-08; no outside test |
| 24. End-to-end suite | VERIFIED COMPLETE | 59 journeys in Chrome | Chrome only |
| 25. Evaluation harness | NOT STARTED | Nothing found | Whole phase (TT-14) |
| 26. Documentation | PARTIALLY IMPLEMENTED | README, development, deployment, security and accessibility guides | Old documents contradict (TT-13); no other person has tried the setup |
| 27. Release and deployment | PARTIALLY IMPLEMENTED | Image, build, backups, preflight, rehearsal on one Mac | No deployment, no static demo, no tag (TT-21) |
| 28. Research preparation (optional) | NOT STARTED | Nothing found | Whole phase |
| 29. Portfolio and handoff | PARTIALLY IMPLEMENTED | README with pictures, project report | No demo video; bullets are in this audit |
| 30. Extensions | NOT STARTED | Accounts and storage on a server were built earlier than planned | Other languages, live speech, teacher content |

Objectives, requirements and gates are in `PROJECT_PLAN.md`, lines 434 to 560. Requirement by requirement: [REQUIREMENTS_TRACEABILITY_MATRIX.md](REQUIREMENTS_TRACEABILITY_MATRIX.md).

## Audio expansion

| Part | Target | Found | Status |
|---|---|---|---|
| Interviewer bank | generic lines, follow-ups and hints for 30 problems | in the 272 groups; used by the simulator | VERIFIED COMPLETE |
| Interview variants | 90 | 90: 25 full, 30 weak, 25 recovery, 5 contrast, 5 worked | VERIFIED COMPLETE |
| Course | 16 chapters | 16 | VERIFIED COMPLETE |
| AlgoHear | 30 lessons | 30 | VERIFIED COMPLETE |
| Knowledge questions | 240 at first, 288 later | 287 | VERIFIED COMPLETE; one short of six modules of 48 |
| Drills | 300 questions and exercises | 350 drills and 379 questions | VERIFIED COMPLETE |
| Recording | every approved script | 2,282 of 2,282 | VERIFIED COMPLETE for files |
| Listening by a person | all P0 clips, a sample of the rest | 0 | NOT STARTED (TT-16) |
| Rights for public use | written decision | open | BLOCKED on the owner (TT-17) |

## The 23 website steps

Every step in `WEBSITE_BUILD_PLAN.md` has code and passing tests. Two are not finished by their own "done when" lists: step 20 (checks by a person) and step 23 (staging and production).
