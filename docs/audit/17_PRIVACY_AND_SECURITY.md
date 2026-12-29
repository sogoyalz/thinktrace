# Privacy and security

Checked on this computer only. This is good housekeeping, not a security test by an expert.

| Check | Status |
|---|---|
| No access between accounts; admin pages closed to learners | PASS |
| CSRF token and origin needed for every change | PASS |
| Passwords stored with argon2; no hash in the export | PASS |
| Learners' code cannot reach the network or the page | PASS |
| Content security policy on the built site | PASS |
| Logs without e-mail addresses, passwords or learners' words | PASS |
| Deleting an account removes every row and file | PASS: a file-deletion job stays, holding only a random folder id |
| Copy of one's data | PASS |
| Known kinds of keys and passwords, searched for in files and history | PASS: only the example database address |
| Production container: API documentation and internal files hidden | PASS |

Known limits: admins have no second step at sign-in, and the author's e-mail address is in the public commit history (`OWNER_DECISIONS.md`, 7).
