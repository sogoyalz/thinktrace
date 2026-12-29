# Tests, GitHub checks and deployment

## Suites after all repairs

| Suite | Passed | Failed | Skipped |
|---|---:|---:|---:|
| API | 1,424 | 0 | 0 |
| Content and tools | 1,424 | 0 | 0 |
| Website units | 899 | 0 | 0 |
| Chrome journeys | 80 | 0 | 0 |
| WebKit journeys | 76 | 0 | 4 |

20 tests are new. No test was removed or weakened. Three journeys were changed so that they no longer depend on Chrome's keys and error page, and one is now skipped, not failed, where no speech model is installed.

That API and tools have the same number is a coincidence.

## GitHub checks

Read, not run. They are well made: actions pinned by commit, no secrets, each job limited in rights. One gap mattered: **the journeys run only in Chrome**, which is how a button that did nothing in Safari got through. Recommended: a WebKit job, weekly or before a release (about 6 minutes in three parts).

## Deployment

| Check | Status |
|---|---|
| `scripts/rehearse.sh`: image, https, database, worker, bucket, mail, sound on and off, backup, restore, back to `668ed9d` and forward | PASS |
| Container for the free host at a tenth of a processor and 512 MB | PASS: 31 s to the first start with an empty database, 28 s after sleep, 126 MB |
| Temporary public link | NOT TESTED: it would have shared the site |
| A real host, bucket, mail service, Google | NOT TESTED |

Recommendation: for showing the project, the free host in `HOSTING.md`, by invitation. For real learners, a paid server that does not sleep, managed PostgreSQL with daily backups, and working e-mail, because without it nobody can reset a password.
