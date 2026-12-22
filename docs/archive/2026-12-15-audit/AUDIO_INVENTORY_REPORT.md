# Audio inventory

> **Out of date.** From 15 December 2026, kept as a record and not updated. What is true now is in [STATUS.md](../../STATUS.md).

Audit of 2026-12-15, taken at the pause checkpoint after batch b85 (commit 2c6aa71), with 0 open reservations.

Every figure below was computed from the files on disk, the manifest and the ledger. The inventory script is `scripts/audit/inventory.py` and its output is `private/audit/inventory.json`. No figure was copied from an earlier report.

## Files on disk (backup archives excluded)

| Area | Audio files | Role |
|---|---|---|
| private/audio | 1,476 | canonical library: one file per generated take in use |
| private/incoming | 1,488 | staging copies made during download (1,476 match canonical files byte for byte) |
| private/voice-sample-2026-12-14 | 8 | the voice-approval sample the owner listened to |
| private/preview | 2 | early previews |
| **Total** | **2,974** | **1,490 distinct byte contents** |

- Canonical library size: 198 MB.
- No audio file is tracked by git. `git ls-files` shows no mp3, wav, zip or tar files.

## Reconciliation

| Check | Result |
|---|---|
| Manifest clips | 1,892: 1,521 generated (`validated`) and 371 queued (`reviewed`, script approved, no audio) |
| Distinct files referenced by the manifest | 1,476, equal to the canonical files on disk |
| Files shared by several clips | 11 files, used by 45 extra clips. These lines are intentionally identical, such as a generic line reused in several interviews, so they were recorded once. |
| Orphan files in private/audio | 0 |
| Identical bytes stored under two names | 0 |
| Empty, partial or temporary files | 0 |
| Generated clip with no file, or file with no generated event | 0 / 0 |
| Recorded sha256 differs from the file on disk | 0 |
| Clips with more than one generated event | 0 |
| Open reservations | 0 |
| Staging files with no canonical file | 12 |

The 12 staging files are the unused second takes from the base pipeline:
- `private/incoming/{clarify-01, clarify-02, intro-01, intro-02, sfm-recover-01..08}/take2.mp3`.
- None is referenced, and the second takes were charged (see the duplication report).
- They are kept, not deleted.

**The manifest is in step with the files:** every validated clip points to a file that exists and whose hash matches. Earlier in the project the manifest fell 230 clips behind the scripts. That was fixed then, and a test now keeps the two in sync.

## Ledger

| Event | Count |
|---|---|
| reserved | 1,519 |
| generated | 1,476 |
| failed | 14 |
| cancelled (never sent) | 29 |

The 14 failures break down as follows:
- 6 were 429 daily-limit rejections, with no charge.
- 2 were b58 timeouts. These were charged 252 in total and produced no audio.
- 6 were rejected at the flow node limit, with no charge.

Every failed clip was later generated once, in a new reservation.

## Statistics (generated audio)

| Measure | Value |
|---|---|
| Generated clips | 1,521 |
| Distinct files | 1,476 |
| Total measured duration | 11,102.6 s (185.0 min) |
| Mean / median clip | 7.5 s / 6.1 s |
| Shortest / longest | 1.04 s / 27.68 s |
| Model | eleven_v4 for all 1,521 |
| Clips written but not generated | 371 (about 34,500 characters, about 17,267 credits) |
| Duplicate recordings | 0 identical; 7 near-identical pairs (see the duplication report) |

### By category

| Category | Groups | Clips | Generated | Queued | Minutes |
|---|---|---|---|---|---|
| full-interview | 25 | 395 | 395 | 0 | 43.1 |
| interviewer-bank | 38 | 292 | 292 | 0 | 21.0 |
| recovery-interview | 25 | 250 | 250 | 0 | 35.4 |
| weak-variant | 30 | 190 | 190 | 0 | 20.1 |
| exercise | 12 | 120 | 0 | 120 | 0 |
| debugging | 3 | 90 | 17 | 73 | 2.5 |
| course | 16 | 80 | 80 | 0 | 15.3 |
| worked-interview | 5 | 61 | 61 | 0 | 9.6 |
| algohear | 30 | 60 | 60 | 0 | 19.5 |
| pressure | 5 | 57 | 0 | 57 | 0 |
| comparison | 16 | 48 | 48 | 0 | 7.1 |
| prompt-bank | 1 | 40 | 40 | 0 | 2.1 |
| contrast-interview | 5 | 40 | 40 | 0 | 4.9 |
| drill | 1 | 30 | 30 | 0 | 3.4 |
| solution-studio | 2 | 30 | 0 | 30 | 0 |
| communication-gym | 2 | 30 | 0 | 30 | 0 |
| coaching | 3 | 25 | 0 | 25 | 0 |
| interruptions | 1 | 15 | 0 | 15 | 0 |
| behavioral | 1 | 11 | 0 | 11 | 0 |
| onboarding | 1 | 10 | 10 | 0 | 1.1 |
| voice-sample | 1 | 8 | 8 | 0 | 1.4 |
| system-design | 1 | 8 | 0 | 8 | 0 |
| branching | 1 | 2 | 0 | 2 | 0 |
| **Total** | **225** | **1,892** | **1,521** | **371** | **185.0** |

### By voice

Voices are counted from the voice id in the metadata. Who actually speaks in each file is not verified.

| Voice | Roles | Generated clips | Queued |
|---|---|---|---|
| Matilda | interviewer, coach, narrator | 581 | 43 |
| Will | candidate | 345 | 0 |
| River | candidate-b | 251 | 0 |
| Eric | interviewer-b | 175 | 72 |
| Alice | instructor | 169 | 256 |

Each role maps to exactly one voice across the whole manifest. No interview changes cast partway through.

### By problem

All 30 problems have audio, with 32 to 40 clips each. Another 405 generated clips belong to no single problem: the interviewer bank, AlgoHear, the course, onboarding and similar.

### By batch

One row per batch is in [batch_audit.csv](batch_audit.csv). It has 86 rows: the base pipeline plus b1–b85, each with its commit, reservations, generations, failures, credits and backup coverage.

## Queue: the 371 clips

The 371 queued clips **include** the 153 advanced-module clips. They are not counted twice.

| Group | Clips |
|---|---|
| pressure | 57 |
| solution-studio | 30 |
| communication-gym | 30 |
| interruptions | 15 |
| behavioral | 11 |
| system-design | 8 |
| branching | 2 |
| **Advanced modules subtotal** | **153** |
| exercise | 120 |
| debugging | 73 |
| coaching | 25 |
| **Total** | **371** |

Five of the queued scripts should be corrected before they are generated; see REGENERATION_REQUIRED.md, section C.
