# Feedback, content and progress

## Feedback

Fixed rules look for words. They give no score, quote what they found and say "Not checked" when unsure. **None of this is a comparison with human judgement, which has not been done.**

Twenty sessions with 100 parts were written for this audit and labelled before the rules saw them:

| Kind of statement | Result |
|---|---|
| Good, 34 | 27 praised, 6 "Not checked", 1 missed, 0 warned about |
| Wrong, 8 | 4 warned about, 2 partly praised, 2 "Not checked" |
| A bare list of keywords | "Signs found" twice |

The project's own sealed set gives the same numbers as its report: 47 of 113 as wanted, 4 praised that should not be, 0 unfair warnings.

So: a warning can be trusted, praise means "the words are there", and silence means nothing. A learner who reads praise as "correct" is misled. The rules were left alone: tuning them to examples I wrote would only fit those examples and would spoil the sealed set.

## Content

| Check | Status |
|---|---|
| 444 files valid; every lesson, question and drill opens | PASS |
| 30 of 287 knowledge answers read | No technical mistake found |
| Reference solutions and debugging tasks run | PASS |
| Approval by a person | NOT TESTED: nobody has done it |
| Recorded clips | Not in the repository, so not heard. Stand-in tones were used |

## Progress and dates

| Check | Status |
|---|---|
| Local midnight for reviews in every time zone, 473,018 zone-days, with clock changes, leap day and year end | PASS |
| Time zone lost when onboarding is skipped | FIXED AND VERIFIED (BUG-001): a new account in Tokyo keeps `Asia/Tokyo` |
| A tab left open counted as practice | FIXED AND VERIFIED (BUG-002): ten hours open with two minutes of work was 600 minutes, now 7 |
| Reason for a recommendation | FIXED AND VERIFIED (BUG-004) |

Accounts made before the repair may still be on UTC. They cannot be told apart from people who chose it; the setting is under Settings.
