# Duplication and credit waste

> **Out of date.** From 15 December 2026, kept as a record and not updated. What is true now is in [STATUS.md](../../STATUS.md).

Audit of 2026-12-15. Raw output: `private/audit/duplication.txt`.

## Exact duplicates

| Check | Result |
|---|---|
| Same text and same voice generated twice as separate files | **0** |
| A queued clip that duplicates audio already generated | **0** |
| Same text recorded in different voices | 7 texts. Intentional: the two interview casts each need their own line. |
| Identical lines shared through one file | 11 files used by 45 extra clips. This saves credits rather than wasting them. |

## Near-duplicates (historical, about 489 credits)

These 7 generated clips are 92–97% similar in text to another generated clip. Most are problem statements read again at the start of a recovery interview. A recovery interview could have reused the strong interview's statement clip when the interviewer voice was the same.

| Clip | Credits |
|---|---|
| cycle-check-recover-01 | 80 |
| all-subsets-recover-01 | 56 |
| sorted-pair-sum-recover-01 | 78 |
| island-count-recover-01 | 81 |
| sorted-search-recover-01 | 60 |
| course-14-uncertainty-03 | 83 |
| level-order-recover-01 | 51 |
| **Total** | **489** |

These clips are not defects and should be kept. Possible saving for the future: the planning tool could warn when a new clip is more than 90% similar to an existing clip in the same voice.

## Confirmed waste

| Source | Credits | Notes |
|---|---|---|
| Base pipeline second takes | about 9,450 | The first 181 clips were generated with 2 takes each, 18,900 credits in all. One take per clip is used. Only 12 second takes were kept, in staging, and none is referenced. All later reservations (1,338) were single-take. |
| b58 timeouts | 252 | Two calls timed out. They were charged, but no audio came back, so the clips were regenerated later. |
| **Total** | **about 9,700** | |

No other waste was found:
- no clip was generated twice;
- no reservation is still open;
- no queued clip repeats existing audio.

## Risks still open

1. **Near-duplicate statements.** Future recovery or variant interviews could re-record a problem statement. The fix is a similarity check in `tools.audio.expansion gate`, which costs no credits.
2. **Concurrent runs.** Generation is protected by `private/ops/automation.lock`, and the scheduled task stops when the lock is less than 6 hours old. The task is currently disabled, not deleted, and the lock is held for the audit.
