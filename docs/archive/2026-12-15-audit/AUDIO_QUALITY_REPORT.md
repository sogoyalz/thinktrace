# Audio integrity and quality

> **Out of date.** From 15 December 2026, kept as a record and not updated. What is true now is in [STATUS.md](../../STATUS.md).

Audit of 2026-12-15. Coverage is 100% of generated audio: 1,476 files, used by 1,521 clips. Every file was decoded fresh, and no cached result was reused.

## Integrity

Integrity was checked with `tools.audio.health --full`. Its output is `private/audit/health_full.json`.

| Check | Result |
|---|---|
| File exists, not empty, sha256 matches the manifest | 1,476 / 1,476 |
| Full ffmpeg decode with no errors | 1,476 / 1,476 |
| Format | mp3, 44.1 kHz, mono, 128 kb/s, every file |
| Hard failures | 0 |
| Warnings | 3 "slow for its text": course-11-complexity-02, longest-unique-window-recover-03, sgr-weak-02 |

All 3 warnings are within normal speaking range: the line reads slowly because it spells out letters or is a deliberate pause. They are marked PASS_WITH_MINOR_VARIATION and placed in the full review queue.

## Measured quality

Script: `scripts/audit/quality.py`. Output: `private/audit/quality.json`. Each file is decoded to PCM, then measured with:
- EBU R128 loudness, using ffmpeg's ebur128 filter;
- true peak;
- clipped samples;
- leading, trailing and internal silences;
- the speech ratio;
- the level of the last 50 ms, to catch endings that are cut off.

| Measure | Result |
|---|---|
| Integrated loudness | −26.4 to −17.9 LUFS |
| Highest true peak | −1.0 dBFS; nothing reaches 0 dBFS |
| Clipped samples | 0 in every file |
| Abrupt endings (loud last 50 ms) | 0 |
| Long leading or trailing silence | 0 |
| Flags | 1: longest-unique-window-recover-03 ("Try a, b, b, a.", 3.6 s) has a speech ratio of 0.47 |

The flagged clip spaces out spelled letters on purpose. That is natural pacing, not a defect, but it is in the review queue.

### Per voice

| Voice | Files | Median LUFS | Spread (std dev) |
|---|---|---|---|
| Alice (instructor) | 169 | −23.1 | 0.29 |
| Matilda (interviewer, coach, narrator) | 556 | −22.1 | 0.81 |
| Will (candidate) | 345 | −23.7 | 0.46 |
| Eric (interviewer-b) | 155 | −24.2 | 0.74 |
| River (candidate-b) | 251 | −23.5 | 0.39 |

The medians differ by 2.1 LU at most, Matilda against Eric. The app should apply loudness normalization at playback, either a fixed gain per file or one target for the whole library, so that voices do not jump in level within an interview. That work is for the app and costs no credits.

## Status per file

| Field | PASS_AUTOMATED | PASS_WITH_MINOR_VARIATION | Other |
|---|---|---|---|
| integrity | 1,521 | 0 | 0 |
| audio_quality | 1,518 | 3 | 0 |

Queued clips (371) are NOT_VERIFIED because they have no audio yet. The per-file record is in [per_file_audit.csv](per_file_audit.csv).

## Limits

These checks measure the signal. They cannot judge:
- prosody, meaning whether stress and rhythm sound natural;
- odd emphasis;
- whether the voice sounds like the intended speaker.

Only listening can show those. So far no file has been checked by ear.
