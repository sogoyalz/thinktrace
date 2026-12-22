# ThinkTrace: full project audit

> **Out of date.** From 15 December 2026, kept as a record and not updated. What is true now is in [STATUS.md](../../STATUS.md).

| | |
|---|---|
| Date | 2026-12-15 |
| Branch | `phase-0-2/audio-pipeline` |
| Paused at | after batch b85, commit 2c6aa71 |
| Credits spent during the audit | 0 |
| Audio regenerated during the audit | none |

## Reports

| Report | Covers |
|---|---|
| [FINAL_AUDIT_SUMMARY.md](FINAL_AUDIT_SUMMARY.md) | direct answers to the 30 questions, and the gate decision |
| [PHASE_COMPLETION_MATRIX.md](PHASE_COMPLETION_MATRIX.md) | phases 0–30 and the 27 modules |
| [AUDIO_INVENTORY_REPORT.md](AUDIO_INVENTORY_REPORT.md) | every file, manifest and ledger reconciliation, statistics |
| [AUDIO_QUALITY_REPORT.md](AUDIO_QUALITY_REPORT.md) | decoding, loudness, peaks, silences and truncation for every file |
| [TRANSCRIPT_VERIFICATION_REPORT.md](TRANSCRIPT_VERIFICATION_REPORT.md) | every clip transcribed; a second recognizer on the flagged ones |
| [TECHNICAL_CONTENT_AUDIT.md](TECHNICAL_CONTENT_AUDIT.md) | every script read; every problem and challenge run in isolation |
| [CREDIT_RECONCILIATION_REPORT.md](CREDIT_RECONCILIATION_REPORT.md) | live balance, ledger, cap, and the correction to my earlier figure |
| [DUPLICATION_AND_CREDIT_WASTE_REPORT.md](DUPLICATION_AND_CREDIT_WASTE_REPORT.md) | duplicates and wasted credits |
| [REGENERATION_REQUIRED.md](REGENERATION_REQUIRED.md) | what to fix, by severity and cost, for the owner's approval |
| [REMAINING_WORK.md](REMAINING_WORK.md) | everything left, in order |
| [per_file_audit.csv](per_file_audit.csv) | one row per clip (1,892) with 7 separate status fields |
| [batch_audit.csv](batch_audit.csv) | one row per batch (86) |

Private evidence lives in `private/audit/`: raw measurements, transcripts, script-review findings and the full per-file JSON. It is not in git and is included in the backups.

## 1. Generation checkpoint

Paid generation was paused at 2026-12-15T19:01Z, between batches. At that point there were no open reservations.

- **The lock:** `private/ops/automation.lock` is held by the audit and records the checkpoint.
- **The scheduled task:** `audio-dataset-validation-expansion` is **disabled, not deleted**. Its last run, at 18:13 UTC, found the lock and stopped without changing anything.
- **Resuming:** both stay in place until the owner approves resuming.

## 2. Inventory, integrity and quality

See the three audio reports. In short, all 1,476 generated files decode cleanly and are accounted for, and the inventory found no problems of any kind. The detail:

| Check | Result |
|---|---|
| Orphan, duplicate, empty, partial or hash-mismatched files | 0 |
| Clipping | none |
| Peaks | below −1.0 dBTP |
| Cut-off endings | none |
| Quality flags | 1 natural-pacing flag and 3 slow-text warnings, all for review |

## 3. Transcripts

| Check | Result |
|---|---|
| Clips transcribed | 1,521 of 1,521 (100%) |
| Mean word error rate | 0.19% |
| Flagged by the first recognizer | 18 |
| Of those, resolved by the second recognizer or spelling-only | 13 |
| Still suspect: both recognizers hear the same wrong word | 5 |
| Regenerated on recognizer disagreement alone | none |

## 4. Content accuracy

| Check | Result |
|---|---|
| Scripts read | 1,892 clips in 225 groups |
| Findings | 0 critical, 5 major (4 generated, 1 queued), 28 minor, 4 cosmetic |
| Major findings checked by hand | all 5, against the problem files |
| Problem packs run in isolated subprocesses | 30 packs, 64 approaches; 445 case runs and 30,000 random comparisons with 0 failures |
| Debugging challenges | all 30 behave exactly as recorded |

## 5. Software checks (actual output)

| Command | Result |
|---|---|
| `uv run ruff check tools tests` | All checks passed |
| `uv run mypy` | Success: no issues found in 20 source files |
| `uv run pytest` | **845 passed**, 0 failed, 0 skipped. Before the fix: 833 passed, 1 failed. |
| `uv run python -m tools.audio.validate --scripts-only` | 225 groups, 1,892 clips, 197,232 spoken chars, 225 approved |
| `tools.audio.health --full` | 1,521 clips, 0 hard failures |
| `tools.audio.transcript` | 1,521 clips, mean WER 0.0019 |
| `pnpm format / lint / typecheck / test / build` in apps/web | **all fail**: dependencies not installed and no lockfile. Errors: "prettier: command not found", "vitest: command not found", "Cannot find module '@vitejs/plugin-react'". Installing needs a download, which needs the owner's approval. |
| Backend, API, integration and end-to-end tests | **none exist** |

About the pytest failure that was fixed:
- **The test:** `tests/test_replay.py::test_file_is_current`.
- **The cause:** `content/replay/demos.json` was older than its builder.
- **The fix:** I rebuilt the file with `uv run python -m tools.replay`, which costs no credits. No test was changed to make it pass.
- **The result:** 35 demos and 1,083 events.

**Code changes made during the audit.** None touches generation.

| Change | Why |
|---|---|
| `tools/audio/review.py` extended for the review page | see §8 |
| New test for reject decisions | covers the new decision type |
| `private/ops/backup.sh` | now also backs up `private/audit` |
| New audit scripts in `scripts/audit/` | the checks in this report |

## 6. Security and reliability

| Check | Result |
|---|---|
| API keys or secrets in tracked files | none. Only the header name `xi-api-key` in code, a fake key in tests, and the secret scanner's own pattern. |
| Secrets in git history | none: 0 matches for key or private-key patterns across all history |
| `.env` files | only `.env.example`. The key comes from the environment. |
| Private audio tracked by git | none: no audio or archive file in `git ls-files` |
| Git remote | none configured; nothing has been pushed |
| Signed download URLs in tracked files | only a fake one in a test |
| Retries | bounded: 2 retries on HTTP 429 with backoff of at most 60 s. A charge of unknown status means stop, never retry. |
| Timeouts | on every network and subprocess call (90 s generation, 60 s download, 20 s ffprobe) |
| Concurrency | the health check uses a bounded thread pool. Generation is one call at a time behind the lock. |
| Duplicate reservations | none: 0 clips with two generated events; 0 open reservations |
| Unsafe code execution | `tests/test_debugging.py` uses `exec` on repository content in-process. The content is trusted, but a malicious content change would run in the test process. The audit's own runner isolates code instead (`python -I` subprocess, CPU limit, timeout). |
| Unsafe paths | the download helper checks the URL's scheme and host. File names come from asset ids and digests, not from user input. |
| Dependency lockfiles | Python: `uv.lock` present. Web: **no lockfile**. |
| Dependency vulnerabilities | **not checked**. A vulnerability scan needs a download. |
| Small tool bug | `tools.audio.health --out <relative path>` crashes after writing its results |

## 7. Backups

| Item | Result |
|---|---|
| Earlier backup verified | `thinktrace-backup-20261215T173039Z`. Archive checksum OK in both locations; extracted into a scratch folder; all 1,757 files match their checksums. It was **out of date**: it lacked 224 audio files (b72–b85). |
| Refreshed after the audit | `thinktrace-backup-20261215T191730Z.tar.gz`, 193,008,376 bytes, in `private/backups` and `~/ThinkTraceBackups`. The two copies are identical. Extracted and verified: **2,049 files**. |
| Contents | all 1,476 audio files, ledger, manifest, transcript results, audit results, all content and scripts, tools, tests, `uv.lock` |
| Cloud | nothing uploaded |
| Older archives | kept; nothing deleted |

## 8. Review page

`uv run python -m tools.audio.review build` writes `private/review/index.html`, which works offline.

To open it, serve the private folder locally:

```bash
python3 -m http.server 8765 --bind 127.0.0.1 --directory private
```

Then open `http://localhost:8765/review/index.html`.

| Feature | What it does |
|---|---|
| Player | adjustable speed (0.75× to 2×) and auto-advance through the shown clips |
| Transcripts | expected and recognized text, with differences highlighted |
| Measurements | WER and CER, loudness, peak and silences |
| Statuses | the per-file status fields and the script-review findings with suggested text |
| Decisions | approve, flag or reject, with a reason (required to flag or reject) and a suggested action |
| Filters and search | queue, decision, issue, transcript check, category, voice and batch, plus text search |
| Queues | critical (9), educational (316), full (1,476 files) and the earlier sample (101) |
| Progress | saved in the browser as you go; "Resume at first unreviewed"; export and import as JSON |
| Recording decisions | `tools.audio.review apply <file>` records them. It rejects a decision made on a different file than the one now on disk. |

I tested the page in a browser:
- the queues and filters load;
- a clip plays;
- a decision saves.

The test decision was removed afterwards, so **no decision has been recorded**.

## 9. Application playback

**No application player exists, so playback in the app could not be tested.**

What was verified:
- every file decodes with ffmpeg;
- every file plays in a browser `<audio>` element on the review page;
- every Reasoning Replay demo resolves. All 35 demos were checked:

| Replay check | Result |
|---|---|
| Speech events | 496 |
| Clips missing or not generated | 0 |
| Durations | all equal the measured file durations |
| Event order | all in time order, with no overlapping speech |
| Code snapshots and test runs | 35 of each, present |
| Approach changes | 21 |
| Transcripts | each matches its clip's script |

All 35 demos are **prepared content, not a working replay feature**.

## 10. Quality gate

The full checklist and the recommendation are in [FINAL_AUDIT_SUMMARY.md](FINAL_AUDIT_SUMMARY.md#quality-gate).
