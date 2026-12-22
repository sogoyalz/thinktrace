# Regeneration list (for the owner's approval)

> **Out of date.** From 15 December 2026, kept as a record and not updated. What is true now is in [STATUS.md](../../STATUS.md).

Audit of 2026-12-15. **Nothing on this list has been regenerated, and nothing will be without the owner's approval.**
No clip is listed only because the speech recognizer disagreed with it. Each entry has either:
- a script error confirmed against the problem files, or
- a pronunciation problem that both recognizers hear the same way. That still needs a person to listen before anything is regenerated.

Costs use the plan rate of 0.5 credits per character, assuming replacement text of about the same length. Any regeneration
would come out of the 7,350-credit reserve, which is never spent automatically.

## A. Generated clips with a confirmed script error (major)

Each of these was checked by hand against `problem.json`, the reference code and the problem's own follow-ups.

| Asset id | Severity | Problem | Suggested direction | Chars | ≈ Credits |
|---|---|---|---|---|---|
| duplicate-check-strong-16 | major | Advises "sort a copy" when memory is tight. A sorted copy also takes O(n) space; only an in-place sort saves memory, and the interviewer had ruled that out. | Say a sorted copy gives guaranteed n log n time but saves no memory; only an in-place sort is O(1) space, and it changes the input. | 190 | 95 |
| cmp-trade-offs-strong | major | Same error in the comparison's model "strong" answer. | Same correction. | 145 | 73 |
| course-15-defending-03 | major | "Sorting a copy would use less extra space" than the hash map. A copy is also linear, and for pair-sum the original indices would need copying too. | Name the real trade: in-place sort with two pointers is O(1) extra space but changes the input and loses the indices. | 172 | 86 |
| ah-priority-queues-02 | major | Says a max heap of everything "costs more when k is small", while the same clip says heapify is linear. Heapify plus k pops is n + k log n, no worse than n log k. | Keep the size-k min heap, but give the real reason: O(k) memory and it works on a stream. | 322 | 161 |
| **Subtotal** | | | | **829** | **≈ 415** |

The instructor clip `cmp-trade-offs-why` praises the strong line for naming each option's memory cost. Once
`cmp-trade-offs-strong` is fixed, that praise is accurate, so it needs no change.

## B. Generated clips with a possible pronunciation error (listen first)

Both recognizers heard these the same way. That is evidence for a listener, not a confirmed defect.

| Asset id | What both recognizers heard | Chars | ≈ Credits if confirmed |
|---|---|---|---|
| ivb-open-14 | "Keep going. **Unfollowing**." for "Keep going, I'm following." | 47 | 24 |
| fu-sorted-first-match-1 | "**he**" for the variable `hi` (spoken text has `hi`; read as "high" would be clearer) | 75 | 38 |
| merge-intervals-strong-12 | "sort **of** copy" for "sort **a** copy" | 54 | 27 |
| ah-deques-02 | "deque" heard as "**dequeue**" / "DQ". Dequeue is a different word, so this changes the meaning. | 325 | 163 |
| anagram-groups-recover-04 | spelled letters "a e t" heard as "an E.T." | 186 | 93 |
| **Subtotal if all are confirmed** | | **687** | **≈ 344** |

The owner said they will listen to ivb-open-14, fu-sorted-first-match-1 and merge-intervals-strong-12 themselves.
For `fu-sorted-first-match-1` and `ah-deques-02`, a spoken-text change should come before any regeneration:
- write "high" for `hi`;
- write "deck" for "deque", or say "double-ended queue" first.

## C. Queued scripts to correct before they are generated (no extra cost)

These clips have no audio yet. Fixing the script now costs nothing extra.
**The quality gate keeps them out of generation until they are corrected or the owner accepts them as written.**

| Asset id | Severity | Problem |
|---|---|---|
| studio-duplicate-check | major | "Sorting uses less memory" contradicts the studio entry it voices ("Sort a copy", O(n) space). |
| coach-2-07-feedback | minor | "About half the nodes" holds for a perfect tree, not for every complete tree. |
| dbg-1-08-explanation | minor | Explains only the first comparison, but every comparison is off by one. |
| dbg-2-08-hint | minor | Says the shorter list runs out first. Which list runs out depends on the values. |
| ex-edge-2-10 | minor | Assumes the midpoint overflows, which cannot happen with Python integers. Say "in a language with fixed-width integers". |

The replacement wording suggested for each one is in `private/audit/script_review/findings*.json`.
The scripts are owner-approved, so changing them is the owner's call.

## D. Optional: generated clips with minor or cosmetic findings

There are 27 such clips: 24 minor and 3 cosmetic, 5,319 characters in all, about 2,660 credits.

**Recommendation: do not regenerate these.** The fix belongs in the on-screen text or the coaching notes. Regenerate only after a person listens and the owner decides.
The full list is in [TECHNICAL_CONTENT_AUDIT.md](TECHNICAL_CONTENT_AUDIT.md).

## Totals

| Set | Clips | ≈ Credits | Needs |
|---|---|---|---|
| A: confirmed script errors | 4 | 415 | owner approves the new wording |
| B: pronunciation, if confirmed | up to 5 | up to 344 | a listener confirms |
| C: queued fixes | 5 | 0 extra | owner approves the new wording |
| D: optional minor fixes | 27 | ≈ 2,660 | not recommended |

A + B together cost about 759 credits, well within the 7,350 reserve, but only with the owner's approval.

**Confirmed defects by ear: 0.** No one has listened to the clips yet.
