# Automation progress

> **Out of date.** From 15 December 2026, kept as a record and not updated. What is true now is in [STATUS.md](../../STATUS.md).

Checkpoint file for the scheduled audio validation and expansion runs. Each run appends a section.
A new run resumes from the last "Stopped at" line and from `NEXT_STEPS.md`.

## run-20261215-0813 (started 2026-12-15 08:13 UTC)

- First scheduled run. Lock written to `private/ops/automation.lock`. No open ledger reservations.
- Audit: 0 hard failures; 1 clip for listening (`sgr-weak-02`, slow-for-text). The manifest was stale
  (1,394 of 1,624 assets) and was re-exported; `tests/test_manifest_sync.py` now guards it.
- Integration: audio pack built and self-verified in a temp dir (979 clips at the time, all
  checksums match). `apps/web` tests could not run: no `pnpm-lock.yaml` and no installed
  dependencies (see NEXT_STEPS). The web app has no audio consumer yet, as expected for Phase 3.
- Credits at start: 54,473 used of 131,000 (76,527 left), overage 0.
- Generated b53 (probe, 1 clip), b54 and b55 (16 each): 33 clips, 2,334 credits. Comparisons 48/48.
- Generated b56 and b57 (16 each): course chapters 01-06 complete, 07 clips 01-04.
- Reconciled at 08:27 UTC: account 59,570 used = 54,473 + 5,097, exact; overage 0.
- `validate --assets` took over 10 minutes this time against seconds earlier in the run: it
  probes every file with ffprobe on each call and keeps no cache, and the machine was under load.
  The results were correct. See NEXT_STEPS.
- Stopped at a checkpoint after b57, with the queue unfinished, so that nothing would be left
  unrecorded if the session ran out. Lock removed.

### End-of-run report (run-20261215-0813)

| Item | Value |
|---|---|
| Audio files discovered | 1,089 clips with audio in the manifest; 1,044 unique files on disk; 0 orphan files |
| Validated / passed / failed | 1,089 / 1,089 / 0 (`validate --assets` and `tools.audio.health`: 0 hard failures) |
| Needs manual review | 1 (`sgr-weak-02`, slow-for-text). Spoken content is not verified for any clip (no speech-to-text engine) |
| Repaired / regenerated | 0 / 0 (no broken audio found) |
| Newly generated | 65 clips in b53-b57 (comparisons 48/48 complete; course chapters 01-06 and part of 07) |
| Total unique audio | 110.3 min |
| Credits used this run | 5,097 |
| Remaining balance (API) | 71,430 of 131,000 (59,570 used), overage 0, reset 2026-12-20 05:24 UTC |
| Bugs found and fixed | the manifest lagged the scripts by 230 clips, so the health check and the pack silently skipped clips. It was re-exported, and `tests/test_manifest_sync.py` now fails when it drifts |
| Tests | ruff clean, mypy clean, pytest 267 passed, 0 failed; `validate --scripts-only` 206 groups / 1,624 clips |
| Not tested | `apps/web` (no lockfile, no installed dependencies; no audio consumer exists yet) |

Remaining plan: 44,642 credits of written scripts not yet generated (course 07-16, 30 AlgoHear
lessons, 25 recovery and 5 strong interviews, 12 exercise sets), plus 7,350 reserve. That leaves
about 19,400 for debugging, coaching and the advanced modules, which are not written yet.

## run-20261215T131106Z (started 2026-12-15 13:11 UTC)

- No lock held by another run; lock written. No open ledger reservations at start.
- Audit: 0 hard failures; 1 clip for listening (`sgr-weak-02`, unchanged). No speech-to-text engine.
- Repair: nothing to repair.
- Integration: audio pack built and self-verified (1,044 clips at the time, all checksums match).
  `apps/web` tests still cannot run (no lockfile or dependencies); no audio consumer yet, as expected.
- Improvement: `validate --assets` 45 s -> 0.7 s (ledger digest index; ffprobe durations reused by
  sha256; `--full` to re-probe). Tests added.
- Credits at start: 59,570 used of 131,000 (71,430 left), overage 0, equal to the ledger.
- b58: 14 of 16 clips generated and fetched (988 credits), course 07-10. Two calls timed out
  (`course-08-recursion-01`, `course-09-dynamic-programming-03`). They were released as failed,
  counted at estimate and not retried. Paid generation stopped for the run.
- Reconciled at 15:20 UTC: account 60,810 used = 59,570 + 1,240 = 988 + 160 + 92, so both
  timed-out calls were charged. Their audio was not fetched (generation ids unknown).
- Debugging challenges: 30 in `content/debugging/` with buggy/fixed code and cases; scripts
  dbg-1..3 (90 clips). The new tests found 5 defects in the draft, all fixed:
  - `leftover-tail`: wrong expected value;
  - `every-other`: the buggy code crashed on every input;
  - `popped-from-end`: the "buggy" code was a correct queue;
  - `range-off-by-one`, `depth-base`: the bug broke every case.
- Coaching: 25 evidence-linked lines in `content/coaching/feedback.json`; scripts coach-1..3.
- Advanced modules not started: they need owner-approved ceilings (NEXT_STEPS item 3).

### End-of-run report (run-20261215T131106Z)

| Item | Value |
|---|---|
| Audio files discovered | 1,103 clips with audio in the manifest; 1,058 unique files on disk; 0 orphan files |
| Validated / passed / failed | 1,103 / 1,103 / 0 (`validate --assets` and `tools.audio.health`: 0 hard failures) |
| Needs manual review | 1 (`sgr-weak-02`, slow-for-text). Spoken content is not verified for any clip (no speech-to-text engine) |
| Repaired / regenerated | 0 / 0 (no broken audio) |
| Newly generated | 14 clips in b58 (course 07-10); 2 more were charged but not fetched (timeouts) |
| Total unique audio | 112.6 min |
| Credits used this run | 1,240 (API), of which 252 bought audio that was not fetched |
| Remaining balance (API) | 70,190 of 131,000 (60,810 used), overage 0, reset 2026-12-20 05:24 UTC |
| Bugs found and fixed | `validate --assets` quadratic ledger scan and repeated ffprobe calls; 5 defects in the debugging draft (above); a wrong phase reference in the new script notes |
| Tests | ruff clean, mypy clean, pytest 393 passed, 0 failed; `validate --scripts-only` 212 groups / 1,739 clips |
| Not tested | `apps/web` (no lockfile, no dependencies; no audio consumer yet) |
| Written, not voiced | dbg-1..3 (90 clips), coach-1..3 (25 clips) |

Remaining: the owner decides about the two b58 timeouts, then b59 onward continues the course. The
written plan still to generate is 42,916 credits, plus a 7,350 reserve. The advanced modules wait on
owner-approved ceilings.

## Interactive session, 2026-12-15 15:40–16:30 UTC (owner directive "December 15 Progress Review")

| Measure | Value |
|---|---|
| Audio files discovered | 1,151 clips in 1,106 unique files (45 clips reuse an identical file) |
| Integrity verified (decode, format, hash, naming) | 1,151 / 1,151; 0 hard failures |
| Transcript verification completed | 1,151 / 1,151 (local recognizer, QA only) |
| Transcript passed | 1,146 (1,123 exact, 23 minor variation) |
| Awaiting listening | 3 confirmed by two recognizers, plus 2 timing flags (slow-for-text) |
| Manual listening completed / approved | 0 / 0. No person has listened yet; nothing is recorded as approved |
| Confirmed audio defects | 0 (none can be confirmed without listening) |
| Scripts validated | 212 groups, 1,739 clips |
| Generated this session | 48 clips (b59–b61), 4,596 credits, every charge matched |
| Course | all 16 chapters voiced |
| Unique audio duration | 123.6 min |
| Live balance | 68,857 read at 16:13 UTC; 65,594 expected after b60 and b61 |
| Tests | ruff, mypy and pytest all pass |
| Backups | two verified copies, checksums match |

Other work this session:
- Exact credit reconciliation (`CREDIT_RECONCILIATION.md`).
- Neutral provenance wording on 245 `source` fields, with a private record of the earlier wording.
- Debugging contracts completed: root cause, fix, failing test, expected and actual result, and a shared rubric.
- The review page now shows the recognizer's transcript and differences.
- The scheduled task was rewritten for the owner's directive.

## Interactive session, 2026-12-15 16:35 UTC onwards (owner: "continue with the advanced modules and replay demos")

- **Advanced modules A–H are written and tested** (`docs/ADVANCED_MODULES.md`):
  - A: 57 pressure scenarios;
  - B: 30 solution comparisons, with every approach run against its tests;
  - C: the branching simulator (policy, engine, 60 fixtures);
  - D: 30 gym drills;
  - E: 60 consistency scenarios, with labels confirmed by running the code;
  - F: 10 behavioural prompts, with no invented answers;
  - G: 15 interruption drills;
  - H: 8 system design topics.
- **Reasoning Replay:** 30 demos from existing validated audio, built by `tools/replay.py`.
  - Sync is at clip level, from measured durations.
  - Code snapshots are reference implementations; test results are real.
  - No audio was generated or duplicated.
- **Inventory:** the module ceilings were added (10,000 in all) and the headroom of the written categories was lowered. Ceilings plus reserve now total 103,650, within the 109,500 cap. 13 new script groups (153 clips, about 5,390 credits) are queued, not generated.
- **Refactor:** the problem-test helpers moved to `tools/problems.py`, shared by the tests and the replay builder.
- **Checks:**
  - ruff and mypy are clean;
  - 834 tests passed (433 before this session);
  - `validate --scripts-only` shows 225 groups and 1,892 clips;
  - assets: 1,151 of 1,151 files pass;
  - replay is up to date.
- **No credits were spent in this session.**
