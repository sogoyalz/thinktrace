# Audio library audit

The files are private, in `private/audio`, and are not in Git. No request was sent to the provider and no credit was spent. **Nobody has listened to the recordings, and neither did this audit.**

## Totals

| | |
|---|---:|
| Script groups | 272 |
| Clips in the manifest | 2,282 |
| Clips present | 2,282 |
| Missing, or files that belong to no clip | 0 and 0 |
| Length | 4 h 36 min |
| Size | 306,151,705 bytes |
| Credits recorded | 129,191 |

## Five kinds of check, kept apart

| Check | How | Result |
|---|---|---|
| **1. Files** | Checksum, full decode, format | 2,282 of 2,282 right; all MP3, 44.1 kHz, mono, 128 kb/s |
| **2. Signal** | Length, peak, loudness, silence | No clipping (no peak at -0.1 dB or above); no length off by more than 150 ms; no silence over 1.5 s; loudness -27.2 to -18.8 dB, middle -23.4 |
| **3. Words** | Results of an earlier speech-to-text run, stored in the manifest | A result exists for all 2,282. It was not run again here |
| **4. Technical content** | Scripts validated, 272 of 272 approved | Approval means the script. No person's review of every script is on record |
| **5. Heard by a person** | | **0 of 2,282 (TT-16)** |

Doubles: 11 groups of identical files, 45 extra copies. All have the same words, so this is planned reuse.

Speed: 14.7 characters a second in the middle. Slowest 4.2 (`longest-unique-window-recover-03`), fastest 19.9 (`clarify-02`). Shortest clip 1.04 s, longest 66 s.

## By category

| Priority | Category | Clips | Minutes | Files right |
|---|---|---:|---:|---:|
| P0 | contrast-interview | 40 | 4.9 | 40 |
| P0 | drill | 30 | 3.4 | 30 |
| P0 | interviewer-bank | 142 | 9.1 | 142 |
| P0 | onboarding | 10 | 1.1 | 10 |
| P0 | prompt-bank | 40 | 2.1 | 40 |
| P0 | voice-sample | 8 | 1.4 | 8 |
| P0 | weak-variant | 30 | 3.2 | 30 |
| P0 | worked-interview | 61 | 9.6 | 61 |
| P1 | algohear | 30 | 8.9 | 30 |
| P1 | comparison | 48 | 7.1 | 48 |
| P1 | course | 80 | 15.4 | 80 |
| P1 | full-interview | 316 | 33.5 | 316 |
| P1 | interviewer-bank | 150 | 12.0 | 150 |
| P1 | weak-variant | 160 | 16.9 | 160 |
| P2 | algohear | 30 | 10.6 | 30 |
| P2 | behavioral | 33 | 2.6 | 33 |
| P2 | branching | 2 | 0.2 | 2 |
| P2 | coaching | 25 | 5.3 | 25 |
| P2 | code-review | 8 | 0.8 | 8 |
| P2 | communication-gym | 30 | 2.1 | 30 |
| P2 | debugging | 90 | 13.1 | 90 |
| P2 | exercise | 120 | 11.6 | 120 |
| P2 | full-interview | 79 | 9.7 | 79 |
| P2 | interruptions | 15 | 0.7 | 15 |
| P2 | knowledge | 287 | 21.1 | 287 |
| P2 | pressure | 57 | 4.2 | 57 |
| P2 | recovery-interview | 250 | 35.4 | 250 |
| P2 | resume | 40 | 3.0 | 40 |
| P2 | solution-studio | 30 | 3.7 | 30 |
| P2 | system-design | 41 | 23.2 | 41 |

## Hear these first

`sd-leaderboard-walkthrough` (may drop the word "update"), `ivb-open-14`, `non-adjacent-sum-strong-04`, `reverse-list-recover-02`, `rotated-search-recover-03`, `valid-search-tree-recover-02`, `dbg-3-10-hint`, `recent-requests-strong-11`, `anagram-groups-recover-04`, `studio-anagram-groups`.

## In the product

- Used by the lessons, the interviewer, the prompts and the examples. Every clip has text, so nothing depends on sound.
- Only admins and testers with a confirmed address can play them. The public switch is off by default.
- Links last five minutes. A copy of the repository has no sound.

## Rights

`rights.json` says "partially verified". Use in a public demo: unknown. Sharing the files on their own: "do not publish". Training or testing models: not allowed. See TT-17. The file's credit figure is old (TT-13).
