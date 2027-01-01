# 15 Privacy and data

**Verdict: PASSED for what was tested.** This was no attack by a specialist. Evidence: [privacy_probe.txt](evidence/privacy_probe.txt), [api_access.md](evidence/api_access.md).

| Check, with made-up accounts | Result |
|---|---|
| Another learner's sessions, notes, recordings, copies | Refused everywhere |
| A request from another website | 403 |
| Signing out | The cookie stops working at once |
| Unknown e-mail or wrong password | The same answer |
| Guessing passwords | Stopped at the 6th try |
| Admin | Second step asked for when hosted; the same code works once |
| Recording without agreeing | Refused |
| A copy of one's data | Complete, without password hashes or keys, gone after 24 hours |
| Deleting the account | Needs the password; rows and files go. Finished jobs keep a random number for up to 7 days, as documented |
| Learners' code | Its worker can reach nothing, not even the API |
| Packages | No known weakness except two in the editor's copy of a library, looked at and accepted ([dependency_audit.txt](evidence/dependency_audit.txt)) |

Not tried: changing a signed file link in a live bucket (unit tests cover it), a test by a specialist, a review of the legal texts by a lawyer.

The author's e-mail address stands in the public commits. [OWNER_DECISIONS.md](../../OWNER_DECISIONS.md) explains the choices.
