# Audio validation report

Written by the scheduled audit run. Source data: `private/review/health.json` (private) and
`docs/automation/AUDIO_VALIDATION_MANIFEST.json` (per-file measurements, cached by checksum).

## Latest audit (2026-12-15, run run-20261215-0813)

| Item | Value |
|---|---|
| Manifest clips with audio | 1,057 (1,012 unique files; 45 clips share an identical file) |
| Hard failures | 0 |
| Clean | 1,056 |
| Needs listening | 1 (`sgr-weak-02`, slow-for-text: 20 characters in 3.2 s) |
| Orphan files (on disk, not in manifest) | 0 |
| Unique audio | 103.9 min |
| `validate --assets` | 1,057/1,057 pass; 567 clips not generated yet |
| Spoken content against transcript | **not verified**: `transcript_check` is `not-run` for every clip |

Checks run per file by `tools.audio.health`: ffmpeg decode, existence, size, sha256 against the
manifest, format (mp3, 44.1 kHz, mono, bitrate), duration against the manifest and the text length,
internal pauses, edge silence, loudness, possible clipping, file naming (owner id + request digest),
files shared by different text, and unreferenced files.

## Not checked

- Whether the speech matches the transcript. No local speech-to-text engine is installed
  (`faster_whisper` not importable, no `whisper` binary). Installing one needs the owner's approval.
- Pronunciation, tone and naturalness. No clip has been reviewed by ear yet.

## Findings this run

- `content/audio/manifest.json` was stale at the start of the run: it listed 1,394 assets while the
  scripts define 1,624, and only 1,019 clips were checked instead of 1,024. Cause: the last content
  commits (exercise bank, AlgoHear extras, recovery interviews) did not re-export the manifest.
  Fixed by `uv run python -m tools.audio.plan --write-manifest`; a test now guards it.
