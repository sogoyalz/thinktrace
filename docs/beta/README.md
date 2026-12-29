# A small beta: 10 to 20 computer science students

**Nobody has been invited, and there are no results.** This folder is what the owner needs to run one. Whoever takes part gets three pages: [WELCOME.md](WELCOME.md), [QUESTIONS.md](QUESTIONS.md) and [BUG_REPORT.md](BUG_REPORT.md).

## What it should find out

1. Can somebody start and finish without help?
2. Is the feedback right, and does it tell them what to do next? The rules were only measured on written cases ([03](../release/03_FEEDBACK_EVALUATION.md)).
3. Does the interviewer feel as if it had listened?
4. Do they come back without being asked?

It cannot show that the site makes anybody better at interviews. That takes a comparison, more people and more time.

## Before the first invitation

| Step | How |
|---|---|
| Choose where it runs | Free: from your own computer, `scripts/share.sh`, while the lid is open ([SHARING.md](../SHARING.md)). For a week or more: size B in [14_HOSTING_COSTS.md](../release/14_HOSTING_COSTS.md) |
| Read the privacy notice and the terms as a stranger would | `/privacy`, `/terms`. Participants must be 18 |
| Sign-up by invitation only | `SIGNUP_MODE=invite`, then `thinktrace-api create-invite`. `share.sh` does both |
| Second step for your own administrator account | Settings, "Second step for the admin pages" |
| A copy of the database every day, and one try at getting it back | [DEPLOYMENT.md](../DEPLOYMENT.md), "Backups" |
| Go through [WELCOME.md](WELCOME.md) yourself, on another person's computer and on a phone | About an hour |
| Two people first, next to you, in silence | Write down where they stop. Mend that, then invite the others |

Say in the invitation who you are, what it takes (an hour, then as they like for two weeks), that it is unpaid or what they get, that they can stop at any time, and how to have everything deleted.

## What is counted

Only what the site stores anyway. No tracking was added and none should be. On the server:

```bash
thinktrace-api beta-report --since 2027-01-15
```

| Question | Where the number is |
|---|---|
| Finished the welcome questions | `beta-report` |
| Finished a first practice session, a mock interview | `beta-report`: finished, of those who started |
| Left in the middle | `beta-report`: unfinished for more than a day |
| Came back | `beta-report`: another day. The day is the learner's own |
| Is the feedback useful, is it right | The questions, and `beta-report`: parts called wrong. The reasons are in the admin pages, Disputes |
| Errors | Admin page Overview: answers that failed, in the last hour. Longer: count `"level": "ERROR"` in the log |
| Reported problems | The bug form, and `beta-report` for the lessons' sound |

The command prints counts of the group and nothing about one person. With fewer than five learners it says that even counts give people away. The questionnaire is anonymous: do not ask for names in it, and do not put it next to the site's data to find out who said what.

## Decide before, not after

Write these down now, so that the results cannot move them. They are a suggestion.

| If | Then |
|---|---|
| Fewer than 8 of 10 finish the first practice session without help | Mend the start before anything else |
| Fewer than 7 of 10 call the feedback right most of the time | Read every dispute. No public launch |
| Anybody loses work, or sees somebody else's | Stop the beta, find out why |
| Fewer than 3 of 10 come back in the second week without a reminder | It is a demonstration, not yet a product |

With ten people, one person is ten percent. Read the comments before the counts.

## Afterwards

1. Write down what was found in one page: numbers as "so many of so many", quotes only with permission and without names.
2. Delete the accounts that are not wanted any more, and the questionnaire's answers when the page is written.
3. Update [21_VERSION_1_RELEASE_DECISION.md](../release/21_VERSION_1_RELEASE_DECISION.md).
