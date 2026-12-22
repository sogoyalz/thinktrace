# Credit reconciliation

> **Out of date.** From 15 December 2026, kept as a record and not updated. What is true now is in [STATUS.md](../../STATUS.md).

Checked 2026-12-15 15:56 UTC against the live account (`account_get_usage`) and `private/ledger.jsonl`.

## Result: no unexplained discrepancy

| Part | Credits | Source |
|---|---:|---|
| Used before the project ledger existed | 1,631 | account 20,531 vs ledger 18,900 at the 2026-12-14 audit; not traced further (predates the pipeline) |
| Base pipeline (P0/P1, 181 clips, 2 takes each) | 18,900 | ledger `generated` events, 0.996 credits per character. About 9,450 of this bought second takes that are not used |
| Expansion clips (877 clips, 1 take) | 40,027 | ledger `generated` events, 0.497 credits per character |
| b58 timeouts (2 calls, charged, no audio returned) | 252 | account delta at 15:20 UTC: 1,240 = 988 fetched + 160 + 92 |
| **Total** | **60,810** | **equals the account's `character_count` exactly** |

The 6 calls rejected with `429 daily_generation_limit_reached` (342 credits at estimate) were never
charged. The ledger counts them as `failed` at their estimate, so `Ledger.spent()` is 342 above the
account. That is deliberate: it errs on the safe side.

## Why the progress report looked inconsistent

The 2026-12-15 09:16 CST report said "project ledger usage is approximately 41,500". That figure
was the **expansion-only** spend from `expansion report` (its `spent` column covers inventory
groups only). It does not include the 18,900 of the base pipeline. Labelling it as the whole
ledger was an error in the report. The ~17,174 gap the owner noticed is that base pipeline spend,
less timing differences between the readings.

## Safe budget from here (after b59)

| | Credits |
|---|---:|
| Account remaining after b59 (70,190 − 1,333) | 68,857 |
| Written scripts not yet generated (from `expansion report`) | see the latest run log; about 41,600 |
| Quality-correction reserve (not spent automatically) | 7,350 |
| Billing safety floor | 3,000 |

Generation continues only through `expansion gate`, which checks the balance, the category
ceilings, the approval cap and duplicates for every batch.
