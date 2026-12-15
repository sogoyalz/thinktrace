# Automation progress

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
