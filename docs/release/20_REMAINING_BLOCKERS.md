# What is left, and who can do it

29 December 2026. **No confirmed fault of priority P0 or P1 is open.** What stands between 0.9.0 and 1.0 is mostly not code.

## Needs the owner or other people

| | What | Why nobody else can | Blocks | Time (a guess) |
|---|---|---|---|---|
| 1 | Two people judge the feedback, apart from each other: 89 statements, kit ready ([03](03_FEEDBACK_EVALUATION.md)) | Only labels by the author exist | 1.0, and any claim that the feedback is right | 2 h each |
| 2 | Somebody who teaches or interviews reads the content, the starter list of 25 first ([05](05_CONTENT_REVIEW.md)) | A program cannot approve a text | 1.0 | 3 h for the 25 |
| 3 | Hosting account and spending limit ([14](14_HOSTING_COSTS.md)) | Accounts and money | Beta longer than a day, 1.0 | 2 h |
| 4 | Domain, and an e-mail service with SPF and DKIM ([13](13_DEPLOYMENT_ARCHITECTURE.md)) | Accounts and money | Password reset for real, 1.0 | 1 h, then waiting |
| 5 | A client for sign-in with Google | The owner's Google account | That button only | 30 min |
| 6 | A place outside the server for daily copies, and a service that asks from outside whether the site is up ([15](15_MONITORING_AND_BACKUPS.md)) | Accounts | 1.0 | 1 h |
| 7 | iPhone, Android phone, iPad, Windows laptop ([07](07_MOBILE_VALIDATION.md)) | Real devices | 1.0 | 2 h |
| 8 | A real microphone with a real voice, speech to text included ([08](08_AUDIO_VALIDATION.md)) | A person's voice and yes | 1.0 | 20 min |
| 9 | VoiceOver or NVDA ([12](12_ACCESSIBILITY.md)) | Takes over the computer; needs a person's ear | 1.0 | 1 h |
| 10 | 10 to 20 students ([17](17_BETA_TESTING_PLAN.md)) | People | 1.0 | Two weeks |
| 11 | Reading the changed privacy notice and terms; a lawyer before the public gets in | Not a program's decision | Beta (owner), public (lawyer) | 1 h |
| 12 | Merging pull request 14, after which GitHub runs all three browsers | The owner decides what goes into the main branch | Proof that Firefox and WebKit pass there | 5 min |
| 13 | Two recordings said wrong, and the hint of Fewest Coins | New recordings cost credits | Nothing | 15 min |

## Known limits of the software

| What | How bad | Why it stays |
|---|---|---|
| The feedback and the interviewer compare words. In unseen cases about 3 of 10 wrong statements passed without a question, and 13 of 100 praises were not deserved | The main weakness of the product | More patterns make the known cases better, not the unknown ones. First people's judgement, then the next step |
| `concept_data.py` has to be written by hand for each new problem | A new problem costs hours | A price of rules without a language model |
| Results of tests can be faked, hidden tests can be read | None: nothing depends on them | Python runs in the learner's browser, on purpose |
| Python cannot be used on a slow phone in comfort: several MB, and an editor not made for phones | Phones: reading, notes, interviews | The practice room is meant for a computer |
| The question about a time zone, and other notices, can lie over the page for some seconds on small phones | Small | – |
| Recordings are not in the backups | If the bucket is lost, they are gone | A copy would keep what learners delete. The owner should agree |
| One database, one server | A new version means half a minute without the site | Right for this size |
| The review is long on a phone | Small | It is what people come to read. The beta will tell |
| Learners have no second step | A stolen password opens one learner's practice | After the beta |

## Not tried

A real host, bucket, mail service or Google; the workflow on GitHub; more than 20 learners at once; Windows; a database with a year of data in it.
