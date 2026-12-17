# Audio expansion status

This is the persistent tracker: a new session resumes from here and the run log below.

- **Plan:** `AUDIO_EXPANSION_PLAN.md`.
- **Inventory and gaps:** `docs/CONTENT_INVENTORY.md`.
- **Other docs:** `docs/QUESTION_BANK_PLAN.md`, `docs/INTERVIEW_LIBRARY_PLAN.md`, `docs/COMMUNICATION_COURSE_PLAN.md`, `docs/OFFLINE_INTERVIEWER_PLAN.md` and `docs/AUDIO_INTEGRATION_PLAN.md`.
- **Where these files live.** The directive asks for this file and the plan under `docs/`. They stay at the repo root, where the tooling and earlier sessions point.

## Current state (2026-12-15 08:30 UTC, after batch b57)

| Item | Value |
|---|---|
| Phase | Advanced expansion directive (2026-12-15). The daily generation limit had cleared by 08:15 UTC; the scheduled run generated b53-b57 (65 clips) and stopped at a checkpoint, not at a limit |
| Approval | owner, in chat 2026-12-14: up to about 109,500 prepaid credits, 1 take per clip, voices Matilda, Will, Eric, River, Alice, model `eleven_v4` |
| Expansion spent | 39,039 credits from the run log (the ledger also counts the 6 rejected requests at their estimates, conservatively) |
| Balance | 71,430. The account read 59,570 used at 08:27 UTC, an exact match with the run log |
| Overage | 0 at every check |
| Generated and validated | 1,089 clips, 1,044 unique files, 110.3 min measured; health check 0 hard failures, 1 clip for listening |
| Reused instead of generated | 25 clips (identical voice, model and text), about 250 credits saved |
| Failed | 0 bad files. One rejected request (b49, all-subsets-weak-02: the 429, never started) |
| Listening review | **none** for any clip, including the voice sample |
| Written, not generated (P1) | comparisons and weak variants are complete; course chapters 08-16 and the rest of 07, and the 15 AlgoHear core lessons remain |
| Written, not generated (P2) | 22 groups added 2026-12-15 for 90 interviews: 17 recoveries and 5 strong interviews, 249 clips (15 already exist as identical clips), 14,130 credits |
| Not written (P2) | 41 groups, about 345 clips, 27,340 credits at target size |
| Remaining plan + reserve | 55,402 + 7,350 = 62,752 -> fits; 15,297 not committed (`expansion report --balance 78049`) |
| Deadline | credits reset 2026-12-20 05:24 UTC |
| Phase 3 | paused |

## Progress by phase

| Phase | State | Notes |
|---|---|---|
| 2A audit | done | below |
| 2B problem packs | done | 30 packs, all pass `tests/test_problems.py` |
| 2C complete interviews | done (audio) | 20 strong, all generated |
| 2D weak variants, comparisons, recoveries | in progress | weak 28/30 complete; comparisons written, not generated; recoveries 17 of 25 written |
| 2E interviewer bank | done (audio) | 112 generic + 180 follow-up and hint clips |
| 2F course | written | 16 chapters; audio pending (P1) |
| 2G AlgoHear | half written | 15 core written, audio pending; 15 extra not written (P2) |
| 2H exercises, debugging, coaching | not started | P2 |
| 2I generation and preservation | in progress | the report now compares only remaining work with the balance (fixed 2026-12-15) |
| Interview count toward 90 | approved 2026-12-15 | 90 planned (30 strong, 30 weak, 30 recovery); the 22 added interviews are written and approved; see `docs/INTERVIEW_LIBRARY_PLAN.md` |

## Next steps, in order

1. When the limit resets: `account_get_usage`, then reconcile. Expect 52,951 used, or more if b49's charges posted differently. Then continue P1 with `expansion next --balance B --max-clips 16` from all-subsets-weak-02.
2. Write the remaining P2 scripts: the 8 planned recoveries first, then exercises, debugging and coaching. Validate. Generate P2 in inventory order: recoveries and the 5 new strong interviews come before AlgoHear extras, debugging and exercises.
3. Refresh the manifest, back up, and write `docs/AUDIO_GENERATION_FINAL_REPORT.md`.
4. Resume Phase 3.

## Failed or unusual requests

- **b34, course-order-strong-02.** A 409 with no result. Not retried; the generation was found on the flow and recorded (46 credits). No double charge.
- **b49, all-subsets-weak-02 and the next call.** A 429 daily limit, rejected before starting. The account showed no charge. The first is recorded as `failed` (conservative), the second was never reserved. 9 unsent reservations were released as `cancelled`.

## Open owner items

- [ ] Listen to the voice sample and a sample of every category. No clip has been reviewed by ear.
- [x] Extend to 90 interview variants: approved by the owner in chat on 2026-12-15. The recovery ceiling is now 22,500, and the unused headroom of written categories was lowered, so ceilings plus reserve come to 105,600, within the 109,500 cap.
- [ ] Decide on drafting-tool names in committed `source` and `disclosure` fields before any push (`docs/CONTENT_INVENTORY.md` §4).
- [ ] Two backups of the audio pack; confirm `rights.json`.

## History: the 2026-12-14 baseline

The original plan was 120 groups and 1,174 clips. It was replaced the same day by the 30-problem inventory (now 177 groups and 1,309 clips including the voice sample), before any expansion audio was generated.

### 2A: audit of existing assets (2026-12-14)

- 13 groups and 181 clips: 40 prompt-bank, 61 worked-interview, 40 contrast, 30 drill and 10 onboarding. 18,981 spoken characters.
- Ledger: 181 reserved and 181 generated, 0 failed, 0 unresolved, 0 regenerated. 18,900 credits, 20.97 minutes measured.
- Every file exists. 181 MP3s are in `private/audio` (23 MB), and `validate --assets` passed for all 181 on 2026-12-14.
- No duplicate spoken text across clips.
- Waste found: 2 takes were paid for every P0 clip, and only take 1 is used (12 take-2 files were downloaded). About 9,450 credits went on unused takes. The expansion uses 1 take.
- 1,631 used credits are not in the ledger: account 20,531 against ledger 18,900. They predate the ledger or came from use outside this pipeline. Not traced further.
- Five P0 problems already cover pair sum, binary-search bounds, bracket matching, tree traversal and grid BFS. Those are not written again.
- Five empty flows were created on 2026-12-14 by free `estimate_only` price checks. They cost nothing.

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
| reconcile | | | | | 2026-12-15 04:18 UTC, start of the advanced expansion directive: account 52,951 used of 131,000 (78,049 left), overage 0, status active, credit reset 2026-12-20 05:24:17 UTC. Equals the ledger + 1,631, so b49 posted exactly |
| b50 (probe) | 1 | 17 | 32,437 | 78,032 | all-subsets-weak-02: one gated request, 36 min after the 429, to check availability. It succeeded |
| b51 | 16 | 863 | 33,300 | 77,169 | all-subsets-weak-03..06, lru-cache-weak-01..06 (weak variants now 30/30), cmp-clarification, cmp-algorithm-selection |
| b52 (partial) | 11 | 642 | 33,942 | 76,527 | cmp-structure-justification, cmp-brute-force, cmp-optimization, cmp-complexity-weak and -strong. 429 daily_generation_limit_reached again on 5 of the last 8 calls (cmp-complexity-why, cmp-correctness-weak/-strong/-why, cmp-loop-invariants-weak); not retried, released as failed (conservative). 28 generations succeeded between 04:18 and 04:23. The pattern fits a rolling window of roughly 980 generations: slots free as old generations age out, with the bulk expected after 2026-12-16 00:32 UTC, 24 h after this run's first generation. This is an inference, not a published limit |
| reconcile | | | | | 2026-12-15 08:14 UTC, scheduled run run-20261215-0813: account 54,473 used of 131,000 (76,527 left), overage 0. Equals the ledger + 1,631 |
| b53 (probe) | 1 | 106 | 34,048 | 76,421 | cmp-complexity-why; daily limit had cleared |
| b54 | 16 | 993 | 35,041 | 75,428 | cmp-correctness, -loop-invariants, -recursion, -dynamic-programming, -testing (weak/strong/why), cmp-edge-cases-weak |
| b55 | 16 | 1,235 | 36,276 | 74,193 | cmp-edge-cases-strong/-why, cmp-debugging, -trade-offs, -uncertainty, -recovery; comparisons 48/48; course-01-technical-interviews-01..02 |
| b56 | 16 | 1,475 | 37,751 | 72,718 | course-01-technical-interviews-03..05, course-02-understanding-the-problem-01..05, course-03-initial-approach-01..05, course-04-thinking-aloud-01..03 |
| b57 | 16 | 1,288 | 39,039 | 71,430 | course-04-thinking-aloud-04..05, course-05-brute-force-01..05, course-06-optimization-01..05, course-07-data-structures-01..04 |
| b58 | 14 of 16 | 988 (+253 counted for 2 timeouts) | 40,280 | 70,189 | course-07-data-structures-05, course-08-recursion-02..05, course-09-dynamic-programming-01..02 and 04..05, course-10-correctness-01..05. course-08-recursion-01 and course-09-dynamic-programming-03 timed out waiting for the server (charge unknown), released as failed and counted at estimate, not retried. Paid generation stopped for the run |
| reconcile | | | | | 2026-12-15 08:27 UTC: account 59,570 used (71,430 left), overage 0. Equals the start-of-run reading + 5,097 charged in b53-b57, exact |
| reconcile | | | | | 2026-12-15 15:56 UTC: account 60,810 used (70,190 left), overage 0. Full reconciliation in `docs/automation/CREDIT_RECONCILIATION.md`: account = 1,631 pre-ledger + 18,900 base pipeline + 40,027 expansion clips + 252 for the two b58 timeouts, exact |
| b59 | 16 | 1,333 | 41,613 | 68,857 | course-08-recursion-01 and course-09-dynamic-programming-03 generated again (their b58 calls were charged 252 but returned no generation ids, and the flow could not be searched for them), course-11-complexity-01..05, course-12-testing-01..05, course-13-recovering-01..04 |
| b60 | 16 | 1,249 | 42,862 | 67,608 | course-13-recovering-05, course-14-uncertainty-01..05, course-15-defending-01..05, course-16-completing-01..05. The 16-chapter course is now fully voiced. Account before the batch: 62,143 used = 60,810 + 1,333 (b59), exact |
| b61 | 16 | 2,014 | 44,876 | 65,594 | AlgoHear lessons: hash maps, binary search, recursion, tree traversal, BFS, DFS, dynamic programming and heaps (two clips each) |
| reconcile | | | | | 2026-12-15 17:13 UTC: account 65,430 used (65,570 left), overage 0, no open reservations. Expected 65,406 (62,143 + 1,249 b60 + 2,014 b61); the 24-credit difference is unexplained and recorded as is |
| b62 | 16 | 1,871 | 46,747 | 63,699 | AlgoHear lessons: stacks, queues, linked lists, two pointers, sliding window, complexity, loop invariants (two clips each); rotated-search-recover-01..02 |
| b63 | 16 | 1,172 | 47,919 | 62,527 | rotated-search-recover-03..08 and -10, island-count-recover-01..08 and -10 (turn 09 of each reuses an existing clip) |
| b64 | 16 | 1,155 | 49,074 | 61,372 | fewest-coins-recover-01..10 (complete), lru-cache-recover-01..06 |
| b65 | 16 | 1,058 | 50,132 | 60,314 | lru-cache-recover-07, -08, -10 (complete; turn 09 reuses an existing clip), valid-search-tree-recover-02..10 (complete; turn 01 reuses an existing clip), course-order-recover-01..04 |
| b66 | 2 | 140 | 50,272 | 60,174 (expected) | course-order-recover-05..06 only. The next six calls were rejected by the provider before any generation ("Template has 1001 nodes, but the maximum is 1000": flow VXQyxxYy4thq4lTLcu3q is full). Not retried on that flow. Six reservations closed as failed (ledger counts their 369-credit estimate conservatively; the live account is expected to show no charge for them, to be confirmed at the next reconcile), eight closed as not-sent. Generation continues on new flow wxvZIsxwpKqcEn8Kv4Cl; fin.sh now reads the flow id from each pending file header. |
| b67 | 16 | 941 | 51,213 | 59,233 (expected) | first batch on flow wxvZIsxwpKqcEn8Kv4Cl. course-order-recover-07..10 (complete), longest-unique-window-recover-01..08 and -10 (complete; turn 09 reuses an existing clip), reverse-list-recover-01..03 |
| reconcile 17:24 UTC | – | – | – | 59,233 | Live account: 71,767 used of 131,000, overage 0, no open reservations. Matches the expected balance exactly, which confirms the six calls rejected in b66 were not charged. The ledger still counts their 369-credit estimate (conservative; ledger spent 70,847 vs live 71,767 differs for the earlier recorded reasons). |
| b68 | 16 | 890 | 52,103 | 58,343 (expected) | reverse-list-recover-04..10 (complete), duplicate-check-recover-01..09 |
| b69 | 16 | 1,005 | 53,108 | 57,338 (expected) | duplicate-check-recover-10 (complete), anagram-check-recover-01..10 (complete), anagram-groups-recover-01..05 |
| b70 | 16 | 949 | 54,057 | 56,389 (expected) | anagram-groups-recover-06..10 (complete), product-of-others-recover-01..10 (complete), sorted-search-recover-01 |
| b71 | 16 | 1,092 | 55,149 | 55,297 (expected) | sorted-search-recover-02..08 and -10 (complete; turn 09 reuses an existing clip), sorted-pair-sum-recover-01..08 |
| reconcile | – | – | 55,149 | 55,297 (live) | live account after b71: 75,703 used of 131,000; matches the expected balance exactly; overage 0 |
| b72 | 16 | 950 | 56,099 | 54,347 (expected) | sorted-pair-sum-recover-09..10 (complete), min-stack-recover-01..10 (complete), recent-requests-recover-01..04 |
| b73 | 16 | 940 | 57,039 | 53,407 (expected) | recent-requests-recover-05..08 and -10 (complete; turn 09 reuses an existing clip), cycle-check-recover-01..10 (complete), merge-sorted-lists-recover-01 |
| b74 | 16 | 946 | 57,985 | 52,461 (expected) | merge-sorted-lists-recover-02..08 and -10 (complete; turn 09 reuses an existing clip), tree-depth-recover-01..08 |
| b75 | 16 | 1,039 | 59,024 | 51,422 (expected) | tree-depth-recover-10 (complete; turn 09 reuses an existing clip), level-order-recover-01..08 and -10 (complete), stair-ways-recover-01..06 |
| b76 | 16 | 973 | 59,997 | 50,449 (expected) | stair-ways-recover-07..10 (complete), non-adjacent-sum-recover-01..10 (complete), merge-intervals-recover-01..02 |
| b77 | 16 | 984 | 60,981 | 49,465 (expected) | merge-intervals-recover-03..08 and -10 (complete; turn 09 reuses an existing clip), top-k-frequent-recover-02..10 (complete; turn 01 reuses an existing clip) |
| b78 | 16 | 950 | 61,931 | 48,515 (expected) | all-subsets-recover-01..10 (complete), anagram-groups-strong-01..06 |
| reconcile | – | – | 61,931 | 48,515 (live) | live account after b78: 82,485 used of 131,000; matches the expected balance exactly; overage 0 |
| b79 | 16 | 924 | 62,855 | 47,591 (expected) | anagram-groups-strong-07..12, -14, -16 (complete; turns 13 and 15 reuse existing clips), sorted-search-strong-01..08 |
| b80 | 16 | 1,029 | 63,884 | 46,562 (expected) | sorted-search-strong-09..12, -14, -16 (complete; turns 13 and 15 reuse existing clips), sorted-pair-sum-strong-01..10 |
| b81 | 16 | 839 | 64,723 | 45,723 (expected) | sorted-pair-sum-strong-11..12, -14, -16 (complete; turns 13 and 15 reuse existing clips), recent-requests-strong-01..12 |
| b82 | 16 | 895 | 65,618 | 44,828 (expected) | recent-requests-strong-14, -16 (complete; turns 13 and 15 reuse existing clips), non-adjacent-sum-strong-01..14 |
| b83 | 16 | 2,260 | 67,878 | 42,568 (expected) | non-adjacent-sum-strong-15 (complete), AlgoHear concept explainers: arrays, sets, deques, prefix sums, sorting, backtracking, binary search trees (01..02 each), balanced-trees-01 |
| b84 | 16 | 2,352 | 70,230 | 40,216 (expected) | AlgoHear concept explainers: balanced-trees-02, graph representation, topological sort, shortest paths, greedy, memoization, priority queues, tries (01..02 each); dbg-1-01-question |
| reconcile | – | – | 70,230 | 40,216 (live) | live account after b84: 90,784 used of 131,000; matches the expected balance exactly; overage 0, status active |
| b85 | 16 | 962 | 71,192 | 39,254 (expected) | debugging drills dbg-1-01 hint and explanation, dbg-1-02..05 (complete), dbg-1-06 question and hint |
| b86 | 16 | 1,227 | 72,419 | 38,027 (live) | after the audit: re-recorded 4 clips whose scripts had confirmed errors (duplicate-check-strong-16, cmp-trade-offs-strong, course-15-defending-03, ah-priority-queues-02; 440 moved from the reserve to their ceilings, reserve now 6,910, cap unchanged; old files kept in private/audio-superseded); debugging dbg-1-06 explanation, dbg-1-07..09 (complete), dbg-1-10 question and hint. Live account 92,973 used, matches exactly. Generation paused again per owner (one batch) |
| b87 | 16 | 1,032 | 73,451 | 36,995 (live) | debugging dbg-1-10 explanation, dbg-2-01..05 (complete). 16/16 transcripts PASS, mean WER 0.0; health 0 hard failures. Live account 94,005 used, matches exactly. Generation paused again per owner (one batch) |
| b88 | 16 | 987 | 74,438 | 36,008 (live) | debugging dbg-2-06..10 (set 2 complete), dbg-3-01 question. Transcripts: 14 PASS, 2 REVIEW_REQUIRED (dbg-2-07-hint and dbg-2-07-explanation: recognizer wrote "current's next" as "CurrentsNext" / "Current.Next"; not regenerated, flagged for owner listening); health 0 hard failures. Live account 94,992 used, matches exactly. Generation paused again per owner (one batch) |
| b89 | 16 | 911 | 75,349 | 35,097 (live) | debugging dbg-3-01 hint and explanation, dbg-3-02..05 (complete), dbg-3-06 question and hint. Transcripts: 14 PASS, 1 minor variation, 1 REVIEW_REQUIRED (number words written as digits; dbg-3-02-explanation heard "bound" for "bounds", flagged for owner listening, not regenerated); health 0 hard failures. Live usage first read 627 higher, then 911 a few minutes later: reporting delay, matches exactly. Generation paused again per owner (one batch) |
| b90 | 16 | 899 | 76,248 | 34,198 (live) | debugging dbg-3-06 explanation, dbg-3-07..10 (set 3 complete; all three debugging sets now recorded), ex-verbal-1-01..03. Transcripts: 14 PASS, 1 minor variation, 1 REVIEW_REQUIRED (dbg-3-10-hint heard as "Does it get counters using the key?"; flagged for owner listening, not regenerated); health 0 hard failures. Live account 96,802 used, matches exactly. Generation paused again per owner (one batch) |
| b91 | 16 | 690 | 76,938 | 33,508 (live) | verbal exercises ex-verbal-1-04..10 (set 1 complete), ex-verbal-2-01..09. 16/16 transcripts PASS, mean WER 0.0; health 0 hard failures. Live account 97,492 used, matches exactly. Generation paused again per owner (one batch) |
| b92 | 16 | 658 | 77,596 | 32,850 (live) | verbal exercises ex-verbal-2-10 (set 2 complete), ex-verbal-3-01..10 (set 3 complete), ex-verbal-4-01..05. 16/16 transcripts PASS, mean WER 0.0 (only "inorder" written as "in-order"); health 0 hard failures. Live account 98,150 used, matches exactly. Generation paused again per owner (one batch) |
| b93 | 16 | 659 | 78,255 | 32,191 (live) | verbal exercises ex-verbal-4-06..10 (set 4 complete), ex-verbal-5-01..10 (set 5 complete), ex-complexity-1-01. 16/16 transcripts PASS, mean WER 0.0 (only numbers written as digits); health 0 hard failures. Live account 98,809 used (first read lagged at 98,493), matches exactly. Generation paused again per owner (one batch) |
| b94 | 16 | 831 | 79,086 | 31,360 (live) | complexity exercises ex-complexity-1-02..10 (set 1 complete), ex-complexity-2-01..07. 16/16 transcripts PASS, mean WER 0.0 (only number words written as digits); health 0 hard failures. Live account 99,640 used, matches exactly. Generation paused again per owner (one batch) |
| b95 | 16 | 739 | 79,825 | 30,621 (live) | complexity ex-complexity-2-08..10 (set 2 complete), ex-complexity-3-01..10 (set 3 complete), ex-compare-1-01..03. Transcripts: 14 PASS, ex-complexity-2-09 POSSIBLE_TECHNICAL_ERROR ("trie" heard as "try", a common pronunciation; flagged for owner listening, not regenerated), ex-complexity-3-01 REVIEW_REQUIRED (spelling "memoised" only); mean WER 0.0062; health 0 hard failures. Live account 100,379 used, matches exactly. Generation paused again per owner (one batch) |
| b96 | 16 | 640 | 80,465 | 29,981 (live) | comparisons ex-compare-1-04..10 (set 1 complete), ex-compare-2-01..09. Transcripts: 14 PASS, 2 POSSIBLE_TECHNICAL_ERROR flagged for owner listening, not regenerated: ex-compare-1-09 ("deque" heard as "Dweck"; likely mispronounced, normally "deck"), ex-compare-2-06 ("trie" heard as "try"); mean WER 0.0079; health 0 hard failures. Live account 101,019 used, matches exactly. Generation paused again per owner (one batch) |
| b97 | 16 | 451 | 80,916 | 29,530 (live) | ex-compare-2-10 (comparisons complete), edge cases ex-edge-1-01..10 (set 1 complete), ex-edge-2-01..05. 16/16 transcripts PASS, mean WER 0.0; health 0 hard failures. Live account 101,470 used, matches exactly. Generation paused again per owner (one batch) |
| b98 | 16 | 1,310 | 82,226 | 28,220 (live) | ex-edge-2-06..10 (edge cases complete), coach-1-01..08-feedback, coach-2-01..03-feedback. 15/16 transcripts PASS; coach-1-08-feedback REVIEW_REQUIRED (heard "notice"/"use" for "noticed"/"used", likely blended past-tense endings; flagged for listening, not regenerated). Health 0 hard failures. Live account 102,780 used, matches exactly. Generation paused again per owner (one batch) |
| b99 | 16 | 1,448 | 83,674 | 26,799 (live) | coach-2-04..08-feedback, coach-3-01..09-feedback (coaching feedback complete), behave-intro, behave-difficult-bug (second voice). 14/16 transcripts PASS, 2 PASS_WITH_MINOR_VARIATION (coach-2-08 heard "derive" for "derived"; behave-intro US spelling). Health 0 hard failures. UNRECONCILED: per-call charges sum to 1,448 but live account rose 1,421 (102,780 to 104,201) after three reads; 27-credit gap equals behave-difficult-bug cost, possibly lagging. Not adjusted; recheck before next batch. Generation paused again per owner (one batch) |
| b100 | 16 | 482 | 84,156 | 26,290 (live) | behave-disagreement..behave-failure (9 behavioural questions), gym-explain30 x3, gym-explain60 x3, gym-defend-hash (second voice). 16/16 transcripts PASS, mean WER 0.0; health 0 hard failures. Live account 104,710 used, matches exactly. b99 27-credit gap resolved: live read 104,228 before b100 = 102,780 + 1,448 (reporting lag). Owner then asked to keep generating without pausing, up to the cap |
| b101 | 16 | 492 | 84,648 | 25,798 (live) | gym-defend-bfs/recursion, gym-complexity x3, gym-bug x3, gym-recover x3, gym-improve x3, gym-correctness-two-pointers/kahn (second voice). 16/16 transcripts PASS, mean WER 0.0; health 0 hard failures. Live account 105,202 used, matches exactly. Continuous run per owner |
| b102 | 16 | 423 | 85,071 | 25,375 (live) | gym-correctness-dp, gym-uncertainty x3, gym-summary x3 (second voice), intr-* x9 (interviewer interruptions, third voice). 15/16 transcripts PASS; gym-summary-stairs REVIEW_REQUIRED (heard "stairway" for "stair ways", likely word blending; flagged for listening, not regenerated). Health 0 hard failures. Live account 105,625 used, matches exactly. Continuous run per owner |
| b103 | 16 | 516 | 85,587 | 24,859 (ledger; live read 25,002) | intr-* x6 (third voice), pressure-* x10 (follow-up constraints). 16/16 transcripts PASS, mean WER 0.0; health 0 hard failures. UNRECONCILED at commit: live rose 373 (105,625 to 105,998) vs 516 per-call; likely reporting lag as in b99, recheck before b104. Cap checks use the higher ledger figure |
| b104 | 16 | 526 | 86,113 | 24,333 (live) | pressure-* x16 (follow-up constraints: anagrams, delimiters, courses, cycles, coins, islands, levels; third voice). 16/16 transcripts PASS, mean WER 0.0; health 0 hard failures. Live account 106,667 used, matches the ledger exactly; the b103 gap of 143 was reporting lag and is now resolved |
| b105 | 16 | 523 | 86,636 | 23,810 (live) | pressure-* x16 (windows, caches, intervals, stacks, products, rate limits; third voice). 15/16 transcripts PASS; pressure-circle-lockers REVIEW_REQUIRED only because the recogniser wrote US "neighbors" for the script's "neighbours" (spelling, not a heard error; left for listening, not regenerated). Health 0 hard failures. Live account 107,190 used, matches the ledger exactly |
| b106 | 16 | 463 | 87,099 | 23,347 (live) | pressure-* x15 (search, grids, stairs, top-k, trees, lists, subsets; third voice), sd-url-shortener (instructor). 16/16 transcripts PASS, mean WER 0.0; health 0 hard failures. Live account 107,653 used, matches the ledger exactly |
| b107 | 16 | 758 | 87,857 | 22,589 (live) | sd-* x6 (design prompts, instructor), sim-hint-direct and sim-switch-ok (second voice), studio-* x7 (approach comparisons, instructor). 14/16 transcripts PASS. studio-anagram-groups POSSIBLE_TECHNICAL_ERROR: heard "Assorted letters key" for "A sorted-letters key" (may be a run-together reading; flagged for listening, not regenerated). studio-course-order REVIEW_REQUIRED: "Khan's" for "Kahn's" (same sound; spelling only). Health 0 hard failures. Live account 108,411 used, matches the ledger exactly |
| b108 | 16 | 760 | 88,617 | 21,829 (live) | studio-* x16 (approach comparisons, instructor). 14/16 transcripts PASS; studio-merge-intervals ("neighbors" vs "neighbours") and studio-recent-requests ("amortised" vs "amortized") REVIEW_REQUIRED for spelling only. Health 0 hard failures. Live account 109,171 used, matches the ledger exactly |
| b109 | 7 | 313 | 88,930 | 21,516 (ledger; live read 21,829) | studio-* x7 (last approach comparisons, instructor). Plan complete: 0 credits of the plan left; the 64 clips still not generated are the draft module clips awaiting owner approval. 6/7 transcripts PASS; studio-stair-ways REVIEW_REQUIRED ("Plane" for "Plain", same sound). Health 0 hard failures. Live lag resolved after commit: account read 109,484, matching the ledger. Ledger total 109,484 is under the 109,500 cap |
| b110 | 16 | 582 | 89,512 | 20,934 (live) | First owner-approved module clips: cr-1 x8 (code review intros, instructor) and know-os-1 x8 (operating systems questions, interviewer-b). 15/16 transcripts PASS; cr-duplicate-sorts-input REVIEW_REQUIRED ("neighbors" vs "neighbours", spelling only). Health 0 hard failures. Live account 110,066 used, matches the ledger exactly. pytest 902 passed, 1 FAILED: test_ceilings_and_reserve_fit_the_approved_cap asserts the approved cap (now 111,650) is at most verified.balance_credits (110,469, read 2026-12-14). Generation paused pending the owner decision; the test was not changed |
| b111 | 16 | 461 | 89,973 | 20,473 (live) | know-cc-1 x8 (concurrency questions) and know-db-1 x8 (database questions), interviewer-b. 15/16 transcripts PASS; db-normalization REVIEW_REQUIRED (British vs American spelling of normalise/denormalise only). Health 0 hard failures; pytest 903 passed after the cap test was bounded by the account limit (owner choice). Live account 110,527 used, matches the ledger exactly |
| b112 | 16 | 472 | 90,445 | 20,001 (ledger; live read 20,125) | know-net-1 x8 (networking questions) and know-oop-1 x8 (object-oriented design questions), interviewer-b. 16/16 transcripts PASS. Health 0 hard failures; pytest 903 passed. UNRECONCILED at commit: live read 110,875 used, 124 below the ledger total 110,999; reporting lag seen before (b99, b103, b109) |
| b113 | 16 | 510 | 90,955 | 19,491 (live) | know-se-1 x8 (testing and engineering practice questions) and resume-1 x8 (resume walkthrough questions), interviewer-b. 16/16 transcripts PASS. Health 0 hard failures; pytest 903 passed. Live account 111,509 used, matches the ledger exactly (the b112 lag of 124 has resolved). All 64 owner-approved module clips recorded (b110 to b113, 2,025 credits); the plan has 0 clips and 0 credits left; 1,956/1,956 files pass |
| b114 | 16 | 495 | 91,450 | 18,996 (live) | First second-set knowledge clips, approved by the owner in chat 2026-12-16 ("Yes, record them") under the cap raised to 124,090: know-os-2 x8 (operating systems) and know-cc-2 x8 (concurrency), interviewer-b. 16/16 transcripts PASS (WER 0.0). Health 0 hard failures; pytest 951 passed. Live account 112,004 used, matches the previous live reading plus this batch exactly |
| b115 | 16 | 574 | 92,024 | 18,422 (live) | know-db-2 x8 (databases) and know-net-2 x8 (networking), second set, interviewer-b. 16/16 transcripts PASS (WER 0.0). Health 0 hard failures; pytest 951 passed. Live account 112,578 used, matches the previous live reading plus this batch exactly |
| b116 | 16 | 479 | 92,503 | 17,943 (live) | know-oop-2 x8 (object-oriented design) and know-se-2 x8 (testing and engineering practice), second set, interviewer-b. 16/16 transcripts PASS (WER 0.0). Health 0 hard failures; pytest 951 passed. Live account 113,057 used, matches the previous live reading plus this batch exactly. All 48 second-set clips recorded (b114 to b116, 1,548 credits, all 48/48 transcripts PASS); 2,004/2,004 files pass; 11,033 credits left under the 124,090 cap; reserve 6,910 untouched |
| b117 | 16 | 518 | 93,021 | 17,425 (live) | First third-set knowledge clips, approved by the owner in chat 2026-12-16 ("Yes, record them"): know-os-3 x8 (operating systems) and know-cc-3 x8 (concurrency), interviewer-b. 16/16 transcripts PASS (WER 0.0). Health 0 hard failures; pytest 999 passed. Live account 113,575 used, matches the previous live reading plus this batch exactly |
| b118 | 16 | 560 | 93,581 | 16,865 (live) | know-db-3 x8 (databases) and know-net-3 x8 (networking), third set, interviewer-b. 16/16 transcripts PASS (WER 0.0). Health 0 hard failures; pytest 999 passed. Live account 114,135 used, matches the previous live reading plus this batch exactly |
| b119 | 16 | 472 | 94,053 | 16,416 (live) | know-oop-3 x8 (object-oriented design) and know-se-3 x8 (testing and engineering practice), third set, interviewer-b. 15/16 transcripts PASS; oop-factory REVIEW_REQUIRED only because the recognizer heard the homophone "plain" as "plane" (left for the owner to listen; not re-recorded). Health 0 hard failures; pytest 999 passed. Live account read 114,584 right after the batch: 449 above the previous reading, 23 below the 472 the generation calls reported; not adjusted, rechecked after b120 |
| b120 | 8 | 273 | 94,326 | 16,248 (live) | resume-2 x8 (project and resume questions, second set, no example answers), interviewer-b. 8/8 transcripts PASS (WER 0.0). Health 0 hard failures; pytest 999 passed. Live account read 114,752: since the reading before b119 (114,135) the account rose 617 while the generation calls reported 745 for b119 and b120, so 128 credits reported by the calls are not yet shown as used; not adjusted. A later reading the same day showed 114,880, exactly 113,057 plus the 1,823 the calls reported for b117 to b120: the gap was billing delay, now closed. All 56 third-set and resume-2 clips recorded (b117 to b120, 1,823 credits reported by the calls); 2,060/2,060 files pass; 55/56 transcripts PASS, oop-factory awaits owner listening (homophone); reserve 6,910 untouched |
| b121 | 16 | 529 | 94,855 | 15,591 (live) | know-os-4 x8 (operating systems) and know-cc-4 x8 (concurrency), fourth set, interviewer-b, after the owner approved recording the fourth set and resume-3 in chat ("Yes, record them"). 16/16 transcripts PASS (WER 0.0). Health 0 hard failures; pytest passes. Live account 115,409 used, matches the previous live reading plus this batch exactly. The drafted question db-inner-vs-left-join repeated db-join word for word (the planner reused db-join's audio, no credits spent); it was removed, so the set is 55 clips |
| b122 | 16 | 483 | 95,338 | 15,108 (live) | know-db-4 x7 (databases), know-net-4 x8 (networking) and oop-decorator-pattern (first of know-oop-4), fourth set, interviewer-b. 16/16 transcripts PASS (WER 0.0). Health 0 hard failures; pytest passes. Live account 115,892 used, matches the previous live reading plus this batch exactly. One download first failed with HTTP 403 because a preview signature was copied wrongly; the completed generation was fetched again with the correct signature (no new generation, no extra credits) |
| b123 | 15 | 385 | 95,723 | 14,723 (live) | rest of know-oop-4 x7 (object-oriented design) and know-se-4 x8 (testing and engineering practice), fourth set, interviewer-b. 15/15 transcripts PASS (WER 0.0). Health 0 hard failures; pytest passes. Live account 116,277 used, matches the previous live reading plus this batch exactly |
| b124 | 8 | 289 | 96,012 | 14,434 (live) | resume-3 x8 (project and resume questions, third set, no example answers), interviewer-b. 8/8 transcripts PASS (WER 0.0). Health 0 hard failures; pytest passes. The first live reading after the batch still showed 116,277 (billing delay); a reading after the checks showed 116,566, exactly the previous reading plus 289. All 55 fourth-set and resume-3 clips recorded (b121 to b124, 1,686 credits reported by the calls; live 114,880 to 116,566, the same 1,686); 2,115/2,115 files pass; 55/55 transcripts PASS; 7,524 left under the 124,090 cap; reserve 6,910 untouched |
| b125 | 16 | 525 | 96,537 | 13,909 (live) | know-os-5 x8 (operating systems) and know-cc-5 x8 (concurrency), fifth set, interviewer-b. 15/16 transcripts PASS; os-numa REVIEW_REQUIRED (the recogniser wrote "Pneuma" for the acronym NUMA), left for the owner to listen to and not regenerated. Health 0 hard failures; pytest passes. Live account 117,091 used, matches the previous live reading plus this batch exactly |
| b126 | 16 | 584 | 97,121 | 13,325 (live) | know-db-5 x8 (databases) and know-net-5 x8 (networking), fifth set, interviewer-b. 15/16 transcripts PASS; db-backups REVIEW_REQUIRED only because the recogniser wrote "back up" as the single word "backup" (every other word matched), left for the owner to listen to and not regenerated. Health 0 hard failures; pytest passes. Live account 117,675 used, matches the previous live reading plus this batch exactly |
| b127 | 16 | 466 | 97,587 | 12,859 (live) | know-oop-5 x8 (object-oriented design) and know-se-5 x8 (testing and engineering practice), fifth set, interviewer-b. 15/16 transcripts PASS; oop-duck-typing REVIEW_REQUIRED (the recogniser wrote "duct" for "duck"), left for the owner to listen to and not regenerated. Health 0 hard failures; pytest passes. Live account 118,141 used, matches the previous live reading plus this batch exactly |
| b128 | 8 | 291 | 97,878 | 12,568 (live) | resume-4 x8 (project and resume questions, fourth set, no example answers), interviewer-b. 8/8 transcripts PASS (WER 0.0). Health 0 hard failures; pytest passes. Live account 118,432 used, matches the previous live reading plus this batch exactly. All 56 fifth-set and resume-4 clips recorded (b125 to b128, 1,866 credits reported by the calls; live 116,566 to 118,432, the same 1,866); 2,171/2,171 files pass; 53/56 transcripts PASS and 3 left for the owner to listen to (os-numa, db-backups, oop-duck-typing); 5,658 left under the 124,090 cap; reserve 6,910 untouched |
| b129 | 16 | 574 | 98,452 | 11,994 (live) | know-os-6 x8 (operating systems) and know-cc-6 x8 (concurrency), sixth set, interviewer-b. 15/16 transcripts PASS; cc-events REVIEW_REQUIRED only because the recogniser used the American spelling "synchronization" for the script's "synchronisation" (every other word matched), left for the owner to listen to and not regenerated. Health 0 hard failures; pytest passes. Live account 119,006 used, matches the previous live reading plus this batch exactly |
| b130 | 16 | 525 | 98,977 | 11,469 (live) | know-db-6 x8 (databases) and know-net-6 x8 (networking), sixth set, interviewer-b. 16/16 transcripts PASS (WER 0.0). Health 0 hard failures; pytest passes. Live account 119,531 used, matches the previous live reading plus this batch exactly |
| b131 | 10 | 306 | 99,283 | 11,163 (live) | know-oop-6 x8 (object-oriented design) and know-se-6 x2 (se-git-bisect, se-code-smells), sixth set, interviewer-b. The next two calls were rejected by the provider before any generation ("Template has 1001 nodes, but the maximum is 1000": flow wxvZIsxwpKqcEn8Kv4Cl is full); they were not retried on that flow, and their reservations and the four unsent ones (se-static-analysis, se-parametrized-tests, se-design-docs, se-secrets, se-deprecation, se-slo-error-budget) were released. 10/10 transcripts PASS (WER 0.0). Health 0 hard failures; pytest passes. Live account 119,837 used, the previous live reading plus exactly 306, so the rejected calls were not charged |
| b132 | 14 | 502 | 99,785 | 10,661 (live) | know-se-6 x6 (the rest of the testing and engineering set) and resume-5 x8 (project and resume questions, fifth set, no example answers), interviewer-b, on the new flow yeKd797mdmGwVhk9VNb0 (created after the previous flow filled; one call was sent first to confirm it worked). 14/14 transcripts PASS (WER 0.0). Health 0 hard failures; pytest passes. Live account 120,339 used, matches the previous live reading plus this batch exactly. All 56 sixth-set and resume-5 clips recorded (b129 to b132, 1,907 credits reported by the calls; live 118,432 to 120,339, the same 1,907); 2,227/2,227 files pass; 55/56 transcripts PASS and 1 left for the owner to listen to (cc-events, spelling only); 3,751 left under the 124,090 cap; reserve 6,910 untouched |
