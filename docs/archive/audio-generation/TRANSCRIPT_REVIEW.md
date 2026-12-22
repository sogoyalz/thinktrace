# Transcript verification, 2026-12-15

> **Out of date.** From 15 December 2026, kept as a record and not updated. What is true now is in [STATUS.md](../../STATUS.md).

A local speech recognizer transcribed every generated audio file. Each transcript was compared word by word with the
clip's script (`spoken_text`), after both texts were normalized.
- **QA only.** The audio is never used to train or tune any model. This follows ElevenLabs' Prohibited Use Policy §12.
- **Evidence, not proof.** A disagreement means "listen to this", not "this clip is wrong". No clip is regenerated on
  recognizer disagreement alone.

## Setup

| | |
|---|---|
| Machine | Apple M5, 16 GB; local only, nothing uploaded |
| Primary engine | mlx-whisper, `mlx-community/whisper-large-v3-turbo` (Apple GPU): about 0.55 s per clip, 0.76 GB |
| Second opinion | faster-whisper `small.en`, int8 on CPU: about 2 s per clip, an independent model family size |
| Not used | whisper.cpp needs a compiled binary or a global Homebrew install; on this hardware mlx gave the same accuracy with no global install |
| Isolation | optional `stt` dependency group in the project environment (`uv run --group stt ...`) |
| Cache | transcripts keyed by file SHA-256, model and model revision; comparisons are recomputed every run, so normalizer fixes never need new transcription |
| Benchmark | 40 clips across every category and voice: mlx large-v3-turbo mean WER 0.22%, faster-whisper small.en 0.19%, faster-whisper large-v3-turbo 0.22% |

## Results (1,151 files, normalizer v4)

| Status | Files |
|---|---:|
| PASS (every word matches) | 1,123 |
| PASS_WITH_MINOR_VARIATION (WER ≤ 5%, no technical word) | 23 |
| POSSIBLE_TECHNICAL_ERROR | 1 |
| POSSIBLE_TRUNCATION | 1 |
| REVIEW_REQUIRED | 3 |
| TRANSCRIPTION_FAILED | 0 |

Mean word error rate is 0.13%. The first pass, with normalizer v3, flagged 36 clips. Almost all of those were the
recognizer or the normalizer, not the audio, and the normalizer was extended with a test for each case:
- words that sound the same: queue and "cue", breadth and "breath", aloud and "allowed";
- British and American spellings: practise, recognise;
- hesitation sounds: "hmm" and "ah";
- spelled-out letters: "a b b" written as "abb";
- plural numbers: "3s";
- number ranges and lists: "1-4" and "10-5-12";
- "a hundred" written as "100";
- split compounds: "in order" and "in queue".

## Listening list

| Clip | Script | Primary heard | Second opinion | Verdict |
|---|---|---|---|---|
| ivb-open-14 | "Keep going, I'm following." | "Keep going. Unfollowing." | same | **listen**: "I'm" may be swallowed |
| fu-sorted-first-match-1 | "before lo and from hi onward" | "from He onward" | same | **listen**: the voice may read the variable `hi` as "he". If so, change the script to "high" and regenerate (one clip, about 40 credits, from the quality reserve once confirmed) |
| merge-intervals-strong-12 | "I'd sort a copy" | "I'd sort of copy" | same | **listen**: "a" may be reduced |
| tree-depth-strong-14 | "a balanced tree" | "a balance tree" | PASS | cleared by the second opinion |
| rotated-search-weak-03 | "You compare with the middle" | "You can pair with the middle" | PASS | cleared by the second opinion |

These three clips are listed in `FAILED_AUDIO_FILES.json` under `needs_listening`. They are placed first in the review
page's sample: run `uv run python -m tools.audio.review build` and open `private/review/index.html`. No clip has been
listened to or approved by a person yet.

## Count reconciliation (2026-12-15 17:20 UTC)

My earlier progress report listed only four of the five status categories. It left out `REVIEW_REQUIRED` (3 clips), so its counts summed to 1,148. The verification file itself covers all 1,151 clips:

| Status | Clips | Which |
|---|---|---|
| PASS | 1,123 | |
| PASS_WITH_MINOR_VARIATION | 23 | |
| REVIEW_REQUIRED | 3 | tree-depth-strong-14, rotated-search-weak-03, merge-intervals-strong-12 |
| POSSIBLE_TRUNCATION | 1 | ivb-open-14 |
| POSSIBLE_TECHNICAL_ERROR | 1 | fu-sorted-first-match-1 |
| **Total** | **1,151** | |

The three clips waiting for listening come from three categories, not two:

- `ivb-open-14` is the truncation flag;
- `fu-sorted-first-match-1` is the technical-error flag;
- `merge-intervals-strong-12` is one of the three `REVIEW_REQUIRED` clips.

The other two `REVIEW_REQUIRED` clips were cleared by the second recognizer. They are not on the listening list, and their status in the verification file is unchanged.

`sgr-weak-02` passes transcript verification. It is on the owner's listening list for a different reason: the file health check found it slow for its text length.

### Kept separate

| Measure | Count | Basis |
|---|---|---|
| File integrity | 1,151 of 1,151 pass (1,183 after b63) | decode, checksum, duration, format |
| Automated transcript verification | 1,146 pass (clean or minor); 5 flagged; 2 of the 5 cleared by a second recognizer | local speech recognition only; this says nothing about pronunciation quality or naturalness |
| Manual listening review | 0 clips reviewed | waiting for the owner |
| Confirmed defects | 0 | none confirmed; no clip regenerated |

Clips from b62 onwards have not been transcribed yet. They will be checked in the next verification run.
