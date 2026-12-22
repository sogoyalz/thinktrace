# Audio validation report

> **Out of date.** From 15 December 2026, kept as a record and not updated. What is true now is in [STATUS.md](../../STATUS.md).

Written by the scheduled audit run. Source data: `private/review/health.json` (private) and
`docs/automation/AUDIO_VALIDATION_MANIFEST.json` (per-file measurements, cached by checksum).

## Latest audit (2026-12-15 15:20 UTC, run run-20261215T131106Z)

| Item | Value |
|---|---|
| Manifest clips with audio | 1,103 (1,058 unique files; 45 clips share an identical file) |
| Hard failures | 0 |
| Clean | 1,102 |
| Needs listening | 1 (`sgr-weak-02`, slow-for-text: 20 characters in 3.2 s) |
| Orphan files (on disk, not in manifest) | 0 |
| Unique audio | 112.6 min |
| `validate --assets` | 1,103/1,103 pass; 636 clips not generated yet (now includes dbg-1..3 and coach-1..3) |
| Spoken content against transcript | **not verified**: `transcript_check` is `not-run` for every clip |
| Charged but not fetched | 2 (`course-08-recursion-01`, `course-09-dynamic-programming-03`; see FAILED_AUDIO_FILES.json) |

`validate --assets` now reuses ffprobe durations by sha256 from `private/asset_checks.json` and
indexes the ledger once: 0.7 s against 45 s before (`--full` probes every file again).

## Not checked

- Whether the speech matches the transcript. No local speech-to-text engine is installed
  (`faster_whisper` not importable, no `whisper` binary). Installing one needs the owner's approval.
- Pronunciation, tone and naturalness. No clip has been reviewed by ear yet.

## Findings this run

- `content/audio/manifest.json` was stale at the start of the run: it listed 1,394 assets while the
  scripts define 1,624, and only 1,019 clips were checked instead of 1,024. Cause: the last content
  commits (exercise bank, AlgoHear extras, recovery interviews) did not re-export the manifest.
  Fixed by `uv run python -m tools.audio.plan --write-manifest`; a test now guards it.

## Findings, run run-20261215T131106Z

- No hard failures. 14 new clips (b58) decode and pass every check.
- `validate --assets` was slow because it re-probed every file with ffprobe on every call and rebuilt
  the ledger's attempt list for each clip. Both fixed, with tests (`tests/test_validate_cache.py`).
- Two generation calls timed out. The account shows both were charged, but their generation ids
  are unknown, so the audio was not fetched (see FAILED_AUDIO_FILES.json).
