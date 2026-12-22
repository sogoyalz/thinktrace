# Transcript verification

> **Out of date.** From 15 December 2026, kept as a record and not updated. What is true now is in [STATUS.md](../../STATUS.md).

Audit of 2026-12-15. Every generated clip was transcribed locally and compared with its script. The audio never left the machine and was not used to train or tune any model.

## Coverage

| Item | Value |
|---|---|
| Generated clips | 1,521 (1,476 distinct files; 45 clips reuse an identical file) |
| Transcribed and compared | **1,521 of 1,521 (100%)** |
| Engine | mlx-whisper, `mlx-community/whisper-large-v3-turbo`, revision `a4aaeec0636e…` |
| Cache key | file sha256 + engine + model revision. Results for a changed file or model are never reused. Normalizer v4, verifier v1. |
| Run | 245.7 s, finished 2026-12-15T19:08:26Z |
| Mean word error rate | 0.19% |
| Results | `docs/automation/TRANSCRIPT_VERIFICATION.json`, with WER and CER per clip. The copy from before this run is in `private/audit/TRANSCRIPT_VERIFICATION.before.json`. |

Before this run, 1,151 clips were covered. The audit added the remaining 370.

## First recognizer

| Status | Clips |
|---|---|
| PASS | 1,468 |
| PASS_WITH_MINOR_VARIATION | 35 |
| POSSIBLE_TECHNICAL_ERROR | 7 |
| POSSIBLE_TRUNCATION | 1 |
| REVIEW_REQUIRED | 10 |

## Second recognizer on the 18 flagged clips

Engine: faster-whisper `small.en` int8, a different model family. Results: `private/audit/second_opinion_fw_small.json` and `second_opinion_summary.json`.

| Outcome | Clips | Audit transcript status |
|---|---|---|
| Second recognizer matches the script, so the first one misheard | 8: tree-depth-strong-14, rotated-search-weak-03, recent-requests-strong-11, non-adjacent-sum-strong-04, anagram-check-recover-10, rotated-search-recover-03, valid-search-tree-recover-02, ah-deques-01 | PASS_WITH_MINOR_VARIATION |
| Spelling, apostrophe or an accepted pronunciation only | 5: reverse-list-recover-02 and -05 (current's/currents), tree-depth-recover-04 (its/it's), dbg-1-02-hint (neighbours/neighbors), ah-tries-01 ("trie" is said "try") | PASS_WITH_MINOR_VARIATION |
| Both recognizers hear the same wrong word | 5: ivb-open-14, fu-sorted-first-match-1, merge-intervals-strong-12, ah-deques-02, anagram-groups-recover-04 | **POSSIBLE_PRONUNCIATION_ERROR**: in the critical review queue |

Notes on specific clips:
- **ivb-open-14:** the first recognizer reported "possible truncation" because two words were missing. The audio measurements show a normal ending: trailing silence and the level of the last 50 ms are both normal. The real issue is that "I'm following" is heard as "unfollowing".
- **non-adjacent-sum-strong-04:** the first recognizer wrote the spoken digit lists as numbers ("27931"). The second recognizer wrote them as separate digits, so this is a recognizer formatting issue, not a defect.

## Final transcript status (all 1,892 clips)

| Status | Clips |
|---|---|
| PASS_AUTOMATED | 1,468 |
| PASS_WITH_MINOR_VARIATION | 48 |
| POSSIBLE_PRONUNCIATION_ERROR | 5 |
| NOT_VERIFIED (queued, no audio yet) | 371 |

## What this can and cannot show

- Agreement between the recognizer and the script is strong evidence that the words are present. It cannot show correct emphasis, a natural tone, or that each line is spoken by the intended voice.
- Every clip flagged by recognizer disagreement is regenerated only if a person listens and confirms the problem. None has been regenerated on that basis.
- **Manual listening so far: 0 clips.** `content/audio/listening_review.json` does not exist yet.

## Tool note (non-billable)

A run with a relative `--out` path crashes at its final print, after the results are already written. That command is `tools.audio.health --out <relative path>`, and the crash is `ValueError: not in the subpath`. Pass an absolute path until this is fixed.
