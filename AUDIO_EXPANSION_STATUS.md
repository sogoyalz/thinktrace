# Audio expansion status

Plan: `AUDIO_EXPANSION_PLAN.md`. Dry run: `uv run python -m tools.audio.expansion report --balance <live balance>`.

| Item | Value |
|---|---|
| State | **Awaiting owner approval.** No paid expansion request has been made |
| Balance (verified 2026-12-14 via `account_get_usage`) | 110,469 remaining of 131,000; overage 0 |
| Credits reset | 2026-12-20 05:24 UTC |
| Verified rate | 0.495 credits/char/take, the same for all four speech models (MCP estimate, 50% discount) |
| Expansion spent | 0 |
| Clips generated | 0 of 1,174 planned |

## 2A: audit of existing assets (2026-12-14)

- 13 groups and 181 clips: 40 prompt-bank, 61 worked-interview, 40 contrast, 30 drill and 10 onboarding. 18,981 spoken characters.
- Ledger: 181 reserved and 181 generated, 0 failed, 0 unresolved, 0 regenerated. 18,900 credits, 20.97 minutes measured.
- Every file exists. 181 MP3s are in `private/audio` (23 MB), and `validate --assets` passed for all 181 on 2026-12-14.
- No duplicate spoken text across clips.
- Waste found: 2 takes were paid for every P0 clip, and only take 1 is used (12 take-2 files were downloaded). About 9,450 credits went on unused takes. The expansion uses 1 take.
- 1,631 used credits are not in the ledger: account 20,531 against ledger 18,900. They predate the ledger or came from use outside this pipeline. Not traced further.
- Five P0 problems already cover pair sum, binary-search bounds, bracket matching, tree traversal and grid BFS. Those are not written again.
- Five empty flows were created on 2026-12-14 by free `estimate_only` price checks. They cost nothing.

## Dry run (2026-12-14, balance 110,469, 1 take)

```
category             groups written approved  clips    chars  credits  ceiling   spent  fits
full-interview           20       0        0    400    60000    30000    30000       0  yes
contrast-pair            20       0        0    180    39960    19980    20000       0  yes
recovery-interview        4       0        0     40     8000     4000     4000       0  yes
interviewer-bank         38       0        0    382    35816    17908    18000       0  yes
course                   16       0        0     80    28000    14000    14000       0  yes
algohear                 16       0        0     32    16000     8000     8000       0  yes
exercise                  6       0        0     60    12000     6000     6000       0  yes
total                   120       0        0   1174   199776    99888   100000       0
reserve for retakes and fixes: 10469 credits
audio estimate: ~3.7 hours (222 min); MCP calls: 1174 generations + 294 download lookups
balance 110469: plan 99888 + reserve 10469 = 110357 -> fits; left unspent after plan and reserve: 112
approval: NOT approved: no paid generation
```

The same plan at 2 takes would cost 199,776 credits. It does not fit: only about half of it could be made.

## Progress by phase

| Phase | State | Notes |
|---|---|---|
| 2A audit | done | above |
| 2B problem packs | not started | 25 new packs; Wave 1 has 10 |
| 2C complete interviews | not started | |
| 2D contrasts and recoveries | not started | |
| 2E interviewer bank | not started | |
| 2F course | not started | |
| 2G AlgoHear | not started | |
| 2H exercises | not started | |
| 2I generation and preservation | tooling ready | `expansion.py` report and gate; 12 tests |

## Failed assets

None yet.

## Open owner items

- [ ] Approve the cap, the takes setting and the script-approval approach (plan §10).
- [ ] Phase 2 carry-over: listen to the P0 clips, make two backups of the pack, confirm `rights.json`.

## Resume point (2026-12-14, end of session: usage limit reached)

Owner directive received in chat (Master Audio Expansion Directive). It authorizes generation from prepaid credits once the safeguards pass. 1 take per clip is used, because only take 1 is ever kept.

Done:
- **Pipeline hardening:**
  - `expansion.py`: `gate --reserve` writes a reservation before each paid call; `release` closes reservations; `next` builds a deterministic batch queue.
  - `record_mcp` completes the reserved attempt.
  - New roles: `interviewer-b` (Eric), `candidate-b` (River), `instructor` (Alice), all premade. They are recorded in `config.json` and `rights.json`.
  - `speech.py` normalizes notation for speech (`auto_spoken`).
  - `reuse` turns play existing clips without generating anything.
  - Config: 0.5 credits/char, 1 take.
- The 1,631-credit gap is explained: `rights.json` shows it was used before this project started.
- **Inventory rebuilt** to the 30-problem curriculum: 176 groups, 1,305 clips, 202,780 chars, 101,390 credits planned, 8,700 reserve. It fits 110,469.
- **21 of 25 new problem packs** are written in `content/problems/`. Each reference solution and brute-force oracle passes its tests, including the randomized cross-checks.

Next steps, in order:
1. Write the last 4 packs: merge-intervals, top-k-frequent, all-subsets, lru-cache. The authoring helper is in the scratchpad (`packlib.py`); the repo JSON files are the source of truth.
2. Backfill the 5 P0 packs with `learning_objectives`, `approaches`, `edge_cases`, `communication_mistakes`, `follow_ups` (4) and `hints` (2), then get `tests/test_problems.py` fully green. 8 failures remain, all from these two items.
3. Set `inventory.approval` (owner directive 2026-12-14, `max_credits` about 109,500).
4. Phase 2E voice sample of about 6 clips: instructor, interviewer-b and candidate-b with technical terms.
5. Write P0 scripts: the `ivb-*` generic bank, `fu-*` for the 5 P0 problems (built from each problem's `follow_ups` and `hints`), and `*-weak` for the P0 problems.
6. Generation loop:
   - `account_get_usage`
   - `python -m tools.audio.expansion next --balance B`
   - `gate --reserve`
   - MCP `creative_generate_speech` with `generations_count=1`
   - `creative_get_generations`
   - `fetch_mcp`
   - `validate --assets`
7. Write the remaining docs the directive asks for. Phase 3 stays paused.

Paid expansion generation so far: none. Balance still 110,469 as of 2026-12-14.

## Run log (continuation directive, 2026-12-14)

Rule: before each batch, the balance passed to the gate is min(account remaining, 110,469 minus expansion spend in the ledger). The account's usage counter lags behind charges. All generation uses flow VXQyxxYy4thq4lTLcu3q at 1 take.

| Batch | Clips | Credits charged | Expansion spend total | Conservative balance after | Notes |
|---|---:|---:|---:|---:|---|
| voice-sample | 8 | 581 | 581 | 109,888 | new voices; owner listening review pending; files in private/voice-sample-2026-12-14 |
| b1 | 16 | 561 | 1,142 | 109,327 | ivb-open-01..14, ivb-understand-01..02 |
| b2 | 16 | 465 | 1,607 | 108,862 | ivb-understand-03..14, ivb-reason-01..04 |
| b3 | 16 | 386 | 1,993 | 108,476 | ivb-reason-05..14, ivb-optimize-01..06; account reconciled exactly at b2 (22,138 used) |
| b4 | 16 | 432 | 2,425 | 108,044 | ivb-optimize-07..14, ivb-implement-01..08; account reconciled exactly (22,956 used) |
| b5 | 16 | 354 | 2,779 | 107,690 | ivb-implement-09..14, ivb-test-01..10 |
| b6 | 16 | 445 | 3,224 | 107,245 | ivb-test-11..14, ivb-support-01..12 |
| b7 | 16 | 417 | 3,641 | 106,828 | ivb-support-13..14, ivb-conclude-01..14; interviewer bank complete (112 clips) |
| b8 | 16 | 652 | 4,293 | 106,176 | fu-pair-sum-1..4, hint-pair-sum-1..2, pair-weak-01..06, fu-sorted-first-match-1..4 |
| b9 | 16 | 609 | 4,902 | 105,567 | hint-sorted-first-match-1..2, sfm-weak-01..06, fu-balanced-delimiters-1..4, hint-balanced-delimiters-1..2, bd-weak-01..02; account reconciled exactly (25,433 used) |
| b10 | 16 | 663 | 5,565 | 104,904 | bd-weak-03,05,06, fu-tree-inorder-1..4, hint-tree-inorder-1..2, ti-weak-01..06, fu-shortest-grid-route-1; links now carry Expires 1797310800 |
| b11 | 16 | 572 | 6,137 | 104,332 | fu-shortest-grid-route-2..4, hint-shortest-grid-route-1..2, sgr-weak-01..06, fu-duplicate-check-1..4, hint-duplicate-check-1 |
| b12 | 16 | 611 | 6,748 | 103,721 | hint-duplicate-check-2, fu-anagram-check-1..4, hint-anagram-check-1..2, fu-anagram-groups-1..4, hint-anagram-groups-1..2, fu-product-of-others-1..3 |
| b13 | 16 | 590 | 7,338 | 103,131 | fu-product-of-others-4, hint-product-of-others-1..2, fu-sorted-search-1..4, hint-sorted-search-1..2, fu-rotated-search-1..4, hint-rotated-search-1..2, fu-sorted-pair-sum-1 |
| b14 | 16 | 608 | 7,946 | 102,523 | fu-sorted-pair-sum-2..4, hint-sorted-pair-sum-1..2, fu-longest-unique-window-1..4, hint-longest-unique-window-1..2, fu-min-stack-1..4, hint-min-stack-1 |
| b15 | 16 | 610 | 8,556 | 101,913 | hint-min-stack-2, fu-recent-requests-1..4, hint-recent-requests-1..2, fu-reverse-list-1..4, hint-reverse-list-1..2, fu-cycle-check-1..3; account reconciled before this batch (28,477 used = ledger) |
| b16 | 16 | 587 | 9,143 | 101,326 | fu-cycle-check-4, hint-cycle-check-1..2, fu-merge-sorted-lists-1..4, hint-merge-sorted-lists-1..2, fu-tree-depth-1..4, hint-tree-depth-1..2, fu-valid-search-tree-1 |
| b17 | 16 | 570 | 9,713 | 100,756 | fu-valid-search-tree-2..4, hint-valid-search-tree-1..2, fu-level-order-1..3, hint-level-order-1..2, fu-island-count-1..4, hint-island-count-1..2 |
| b18 | 16 | 513 | 10,226 | 100,243 | fu-course-order-1..4, hint-course-order-1..2, fu-stair-ways-1..4, hint-stair-ways-1..2, fu-non-adjacent-sum-1..4 |
| b19 | 16 | 583 | 10,809 | 99,660 | hint-non-adjacent-sum-1..2, fu-fewest-coins-1..4, hint-fewest-coins-1..2, fu-merge-intervals-1..4, hint-merge-intervals-1..2, fu-top-k-frequent-1..2 |
| b20 | 16 | 562 | 11,371 | 99,098 | fu-top-k-frequent-3..4, hint-top-k-frequent-1..2, fu-all-subsets-1..4, hint-all-subsets-1..2, fu-lru-cache-1..4, hint-lru-cache-1..2; P1 follow-up and hint queue complete; account reconciled exactly (31,902 used = ledger), no overage |
| b21 | 16 | 822 | 12,193 | 98,276 | duplicate-check-strong-01..16 (first P1 anchor interview); 11 identical lines in later anchors now share these files |
| b22 | 16 | 770 | 12,963 | 97,506 | anagram-check-strong-01..16 (interviewer-b and candidate-b cast) |
| b23 | 16 | 838 | 13,801 | 96,668 | product-of-others-strong-01..14 and 16 (15 shares the existing "And the cost?" file), rotated-search-strong-01 |
| b24 | 16 | 769 | 14,570 | 95,899 | rotated-search-strong-02..16, longest-unique-window-strong-01 |
| b25 | 16 | 728 | 15,298 | 95,171 | longest-unique-window-strong-02..16, min-stack-strong-01; account reconciled before this batch (35,101 used = ledger) |
| b26 | 16 | 745 | 16,043 | 94,426 | min-stack-strong-02..14 and 16 (15 shares an existing file), reverse-list-strong-01..02 |
| b27 | 16 | 825 | 16,868 | 93,601 | reverse-list-strong-03..13 and 15 (14 shared), cycle-check-strong-01..04 |
| b28 | 16 | 734 | 17,602 | 92,867 | cycle-check-strong-05..13, 15, 16 (14 shared), merge-sorted-lists-strong-01..05 |
| b29 | 16 | 763 | 18,365 | 92,104 | merge-sorted-lists-strong-06..12, 14, 16 (13, 15 shared), tree-depth-strong-01..07; account reconciled before this batch (38,133 used = ledger) |
| b30 (partial) | 4 | 190 | 18,555 | 91,914 | tree-depth-strong-08..11; stopped mid-batch at a usage limit, all 4 fetched and recorded; resume from tree-depth-strong-12 |
| b31 | 16 | 790 | 19,345 | 91,124 | tree-depth-strong-12..14, 16 (15 shared), valid-search-tree-strong-01..12; the 12 unsent b30 reservations were released as not-sent after the account showed 39,086 used (exactly the generated clips) |
| b32 | 16 | 732 | 20,077 | 90,392 | valid-search-tree-strong-13, 14, 16 (15 shared), level-order-strong-01..12 and 14 |
| b33 | 16 | 841 | 20,918 | 89,551 | level-order-strong-16, island-count-strong-01..12, 14, 16, course-order-strong-01 |
| b34 | 16 | 774 | 21,692 | 88,777 | course-order-strong-02..12, 14, 16, stair-ways-strong-01..03; the course-order-strong-02 call returned a 409 with no result, so it was not retried: the account showed exactly 46 credits more than expected (41,651 used), the flow held one completed generation of that line, and that generation was recovered instead of paying for a second one |
| b35 | 16 | 766 | 22,458 | 88,011 | stair-ways-strong-04..14, 16, fewest-coins-strong-01..04 |
| b36 | 16 | 817 | 23,275 | 87,194 | fewest-coins-strong-05..12, 14, merge-intervals-strong-01..07; account reconciled after this batch (43,806 used = ledger 42,175 + the standing 1,631 offset; no overage) |
| b37 | 16 | 681 | 23,956 | 86,513 | merge-intervals-strong-08..12, 14, 16, top-k-frequent-strong-01..09 |
| b38 | 16 | 743 | 24,699 | 85,770 | top-k-frequent-strong-10..12, 14, 15, all-subsets-strong-01..11 |
| b39 | 16 | 877 | 25,576 | 84,893 | all-subsets-strong-12..14, 16, lru-cache-strong-01..12; reconciled: 46,107 used = ledger 44,476 + 1,631, no overage |
| b40 | 16 | 829 | 26,405 | 84,064 | lru-cache-strong-14, 16, duplicate-check-weak-01..06, anagram-check-weak-01..06, anagram-groups-weak-01..02 |
| b41 | 16 | 676 | 27,081 | 83,388 | anagram-groups-weak-03..08, product-of-others-weak-01..06, sorted-search-weak-01..04 |
| b42 | 16 | 727 | 27,808 | 82,661 | sorted-search-weak-05..08, rotated-search-weak-01..06, sorted-pair-sum-weak-01..06 |
| b43 | 16 | 823 | 28,631 | 81,838 | sorted-pair-sum-weak-07..08, longest-unique-window-weak-01..06, min-stack-weak-01..06, recent-requests-weak-01..02 |
| b44 | 16 | 629 | 29,260 | 81,209 | recent-requests-weak-03..08, reverse-list-weak-01, 03..06, cycle-check-weak-01..05 |
| b45 | 16 | 770 | 30,030 | 80,439 | cycle-check-weak-06, merge-sorted-lists-weak-01..06, tree-depth-weak-01..06, valid-search-tree-weak-01..03; reconciled: 50,561 used = ledger 48,930 + 1,631, no overage |
| b46 | 16 | 763 | 30,793 | 79,676 | valid-search-tree-weak-04..06, level-order-weak-01..06, island-count-weak-01..06, course-order-weak-01 |
| b47 | 16 | 664 | 31,457 | 79,012 | course-order-weak-02..06, stair-ways-weak-01..06, non-adjacent-sum-weak-01..05 |
| b48 | 16 | 726 | 32,183 | 78,286 | non-adjacent-sum-weak-06..08, fewest-coins-weak-01..06, merge-intervals-weak-01..06, top-k-frequent-weak-01 |
| b49 (partial) | 6 | 237 | 32,420 | 78,049 | top-k-frequent-weak-02..06, all-subsets-weak-01; stopped by ElevenLabs 429 daily_generation_limit_reached on the 7th call (all-subsets-weak-02) and the 8th; both rejected before start, no retry. 9 never-sent reservations released as cancelled; all-subsets-weak-02 recorded as failed, so the ledger conservatively counts its 17.5 estimate (ledger spent 51,337.5). Account read 52,714 right after the stop, equal to ledger before b49 + 1,631, so the 237 for the six completed clips had not posted yet; expect 52,951 at next check |
