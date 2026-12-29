# Monitoring, backups and recovery

29 December 2026. Everything here ran on one Mac, with `scripts/rehearse.sh`: the real container, Postgres in Docker, and stand-ins for the bucket and the e-mail server. **No outside service watches anything yet, and no copy lies outside this computer.** What to set up is in [DEPLOYMENT.md](../DEPLOYMENT.md), "Watching it" and "Backups".

## What went wrong before, and what happens now

| What fails | Before | Now | Seen in |
|---|---|---|---|
| The database freezes, but keeps its connections | Pages loaded for ever; it took 10 s to notice | `/health`, `/health/ready` and `/health/worker` say so within 4 s, a learner gets an error after 10 s, and the site answers again at once when it is back, without a restart | Rehearsal |
| One request hangs | It held its connection until somebody gave up | Ended after 30 s (90 for passwords), logged, e-mailed | Tests |
| One text takes minutes to read (BUG-019) | One learner could slow every page | Under a second for the longest text allowed | Tests, about 180 hostile texts |
| The bucket does not answer, or its disk is nearly full | Seen when a learner's recording failed | Checked every five minutes, logged as an error, e-mailed, shown to the administrator | Tests |
| New program, old tables | The first page that needed the new table failed | `/health/ready` says `behind` | Tests, rehearsal |
| Back to the version before | A learner with a mock interview could not open their history (BUG-018) | Everything opens | Rehearsal |

## What is watched

| Signal | Where | Private data in it |
|---|---|---|
| Alive | `GET /health` | None |
| Can do its work: database, tables, content, storage | `GET /health/ready` | None |
| Jobs run | `GET /health/worker` | None |
| Last hour: answers, failures, P50, P95, memory of the container | Admin page Overview, "The server" | None: numbers only |
| Every request | Log, one JSON object a line: method, path without its question part, status, duration, request id | No address, e-mail, answer or code |
| Errors | The same log, and e-mail to `ALERT_EMAIL`, at most one an hour after the first | The kind of error and the request id |

The request id is in the answer's error too, so a learner can quote it. There is no error service from another company: it would get data that the privacy notice does not mention, and the e-mails do for a beta. What that leaves out: nobody is told when the whole container is gone, or the mail server. That takes an uptime service that asks from outside. **Not set up.**

## Backups

`scripts/backup.sh daily` makes a copy, encrypts it (AES-256), restores it into a throwaway database, compares it, deletes copies older than 30 days, and tells a watching service that it ran.

"Compares" used to mean the number of rows in each table. Now it is also a sum over everything in each table, so one changed digit is noticed. That was tried: one digit was changed in a copy, and the check refused it. So did the others: wrong password, no password, an empty password file, a dead database.

| | Rehearsed | Status |
|---|---|---|
| Copy, encrypted, compared | 43 tables, same rows and contents, 1 s for a small database | PASS |
| Database deleted, new one from the copy | Site back after 4 s; the learner signs in and opens both mock interviews with their feedback | PASS |
| Previous version on the new database | A sign-in and 14 addresses, all answer. Back after 2 s | PASS |
| And forward again | The same | PASS |
| Backups made by the provider | – | NOT TESTED: no provider |
| Copies kept somewhere else, every day | – | NOT TESTED: the owner has to choose the place |

## What can be lost, and how long it takes

| | With daily copies | With the provider's own backup too |
|---|---|---|
| Work lost at most | One day | Minutes, within what the plan keeps (6 hours to 7 days) |
| Time to get back | About an hour, nearly all of it for a person to notice, decide and type | The same |

An hour is an estimate, not a measurement. The machine's part took seconds here with a small database.

**Recordings are not in the copies.** A second place for them would also keep what learners delete. If the bucket is lost, they are gone; notes, code and feedback are not. The owner should know this and agree.

**People who deleted their account** are back after a restore from an older copy. The steps in DEPLOYMENT.md say how to delete them again.

Status: IMPLEMENTED — EXTERNAL VERIFICATION PENDING.
