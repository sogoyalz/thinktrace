# Credit reconciliation

> **Out of date.** From 15 December 2026, kept as a record and not updated. What is true now is in [STATUS.md](../../STATUS.md).

Audit of 2026-12-15. **No credits were spent during the audit.**

## Live account reading

The reading was taken at about 19:10 UTC with the account usage tool, which is read-only and free.

| Item | Value |
|---|---|
| Used | 91,746 of 131,000 |
| Remaining | **39,254** |
| Overage | 0 |
| Status / tier | active / creator |
| Next reset | 2026-12-20 05:24 UTC |

## The account matches the records exactly

| Component | Credits |
|---|---|
| Used before this project | 1,631 |
| Charged on the 1,476 generated takes (ledger `generated` events) | 89,863 |
| Charged on 2 b58 timeouts that returned no audio | 252 |
| **Total** | **91,746**, equal to the live reading |

The figure has also been confirmed batch by batch:
- After b84 the live reading was 90,784.
- b85's ledger total is 962.
- 90,784 + 962 = 91,746.

No adjustment was needed or made.

The ledger's own "spent" figure is **90,826**, which is 963 more than the generated total. The extra is deliberate: failed calls are counted at their estimated cost whenever the charge was uncertain. So the ledger can only overstate spend, never understate it.

## Reserved credits

- **Open reservations: 0.** Every reservation has ended as generated, failed or cancelled.
- **Reserve for retakes and fixes: 7,350.** It is set aside and never spent automatically.

## The approved cap

The owner approved spending up to **109,500** prepaid credits on the audio expansion. The cap counts expansion spend only, measured from the baseline of 20,531 used before the expansion. The cap has not been raised.

| Item | Credits |
|---|---|
| Expansion spend, by the ledger | 70,967 |
| Expansion spend, by the account (91,746 − 20,531) | 71,215, the more conservative figure |
| Headroom under the cap | 38,285 to 38,533 |
| Remaining queue (371 clips) | 17,267 |
| After the queue: under the cap | about 21,000 |
| After the queue: left on the account | about 21,987 |
| Category ceilings + reserve | 96,300 + 7,350 = 103,650, within the cap |

### Correction to an earlier statement

Earlier today I said the remaining work left "about 18,670 under your 109,500 cap" and would finish "about 1,300 under the cap". **Both figures were wrong.** They counted the base-pipeline spend against the cap, but the cap covers expansion spend only.

The correct figures are in the table above:
- about 38,300 of headroom now;
- about 21,000 left under the cap after the whole queue.

The queue is the same size as stated before: 371 clips and about 17,267 credits.

## Safely available

After the queue and the reserve, about **13,600** credits remain under the cap (38,285 − 17,267 − 7,350). Even that requires the owner to approve new scripts; nothing is committed to it.

The account resets on 2026-12-20. Any balance left after the reset does not change the cap.

## Discrepancies

There are none. Account, ledger and manifest agree. The only difference is the conservative 963 in the ledger, explained above.

## Waste found (historical)

See [DUPLICATION_AND_CREDIT_WASTE_REPORT.md](DUPLICATION_AND_CREDIT_WASTE_REPORT.md).
- The base pipeline recorded two takes per clip, about 9,450 credits for takes that are not used.
- The 252 credits on the b58 timeouts bought no audio.
