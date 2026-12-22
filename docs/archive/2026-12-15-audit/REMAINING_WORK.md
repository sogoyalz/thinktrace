# Remaining work

> **Out of date.** From 15 December 2026, kept as a record and not updated. What is true now is in [STATUS.md](../../STATUS.md).

Audit of 2026-12-15. Ordered by what unblocks the most.

## 1. Before any more paid generation

| Item | Cost | Owner action |
|---|---|---|
| Correct 5 queued scripts (REGENERATION_REQUIRED.md §C), or accept them as written | 0 | approve the wording |
| Decide on the 4 confirmed script errors in generated clips (§A) | ≈ 415 credits, from the reserve | approve the new wording and the spend |
| Listen to the 9 clips in the critical review queue | 0 | listen in `private/review/index.html` |
| Re-enable the scheduled task and release the audit lock | 0 | approve resuming |

## 2. Audio library

- **Generate the remaining 371 queued clips** after step 1. This is about 17,267 credits, within the cap. It covers:
  - 120 exercises, 73 debugging, 57 pressure, 30 studio, 30 gym and 25 coaching;
  - 15 interruptions, 11 behavioral, 8 system design and 2 branching.
- **Listen to clips.** The review page has three queues:
  - critical: 9 clips;
  - educational: 316 clips;
  - full: 1,476 files.
  So far no clip has been checked by ear.
- **Apply loudness normalization at playback.** Voice medians differ by up to 2.1 LU.
- **Decide what to do with the 12 unused second takes in staging:** keep them or archive them. Do not delete them without approval.

## 3. Non-billable tooling fixes

- Make `tools.audio.health --out` accept a relative path. It currently crashes after writing its results.
- Add a near-duplicate warning (more than 90% similar text in the same voice) to `tools.audio.expansion gate`.
- Expand `tools.audio.transcript --ids` so it accepts a file of ids.
- Add the audit scripts in `scripts/audit/` to the documented workflow.

## 4. The application (most of the remaining work)

| Area | Phases | State |
|---|---|---|
| Web setup | 3 | Choose and commit a lockfile, install dependencies, then get lint, typecheck, test and build passing. **The install needs the owner's approval because it downloads packages.** |
| Local API and storage | 5 | not started |
| Problem view, editor, Python runner | 4, 6 | not started (content ready) |
| Event recorder, microphone, media | 7, 8 | not started |
| Interviewer playback (bank + policy) | 9, 16 | content and policy ready; no player |
| Reasoning Replay player | 10 | 35 demos ready; no player |
| In-app transcription | 11 | not started |
| Coaching and consistency engine | 12, 15 | content ready; no engine |
| AlgoHear and course UI | 13 | content and audio ready |
| Drills and gym | 17 | content ready, part of the audio queued |
| Sonification | 18 | not started |
| Library, progress, export | 20 | not started |
| Resilience, accessibility, privacy, end-to-end tests, evaluation | 21–25 | not started |
| Release, research, handoff | 27–29 | not started |

## 5. Content not written yet

Each module below needs content, tests and audio planned within the cap:

| # | Module |
|---|---|
| 7 | Code Review Simulator |
| 15 | Performance Review |
| 16 | Personalized Recommendations |
| 17 | Operating Systems |
| 18 | Concurrency |
| 19 | Databases |
| 20 | Networking |
| 21 | AI and Machine Learning |
| 22 | Object-Oriented Programming |
| 25 | Project and Resume Communication |
| 26 | Software Engineering and Testing |

## 6. Recommended next steps

1. **Owner decisions (about 1 hour):**
   - approve or reword the 5 queued scripts and the 4 generated fixes;
   - listen to the 9 critical clips;
   - approve resuming generation.
2. **Finish the queued 371 clips** under the quality gate, while credits are available before the 2026-12-20 reset.
3. **Start the application:**
   - set up the web scaffold with a lockfile;
   - build a first vertical slice: problem view, interviewer audio playback from the bank, and Reasoning Replay playback of one demo.
   This makes the existing 185 minutes of audio usable, and it is the first real playback test.
