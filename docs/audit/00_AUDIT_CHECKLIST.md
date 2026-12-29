# Audit checklist

Started from `668ed9d` (0.9.0) in a fresh clone, branch `audit/full-0.9.0`, 28 December 2026.

| Phase | Area | Status |
|---|---|---|
| 0 | Protect the project, first measurements | PASS |
| 1 | Repository analysis | PASS |
| 2 | Fresh install | PASS |
| 3 | Docker and outages | PASS |
| 4 | PostgreSQL | FIXED AND VERIFIED (BUG-006) |
| 5 | API | PASS |
| 6 | Accounts | FIXED AND VERIFIED (BUG-001, 003); Google itself NOT TESTED |
| 7 | Website | FIXED AND VERIFIED (BUG-009, 010) |
| 8, 9 | The site used as six kinds of people | PASS, phones emulated |
| 10 | Content | PARTIALLY VERIFIED: works, but nobody has approved it |
| 11, 12 | Editor and Python | PASS |
| 13 | Interviewer | PASS |
| 14 | Audio | PARTIALLY VERIFIED: generated sound only |
| 15 | Replay | FIXED AND VERIFIED (BUG-007) |
| 16 | Feedback | PARTIALLY VERIFIED: no human judgement |
| 17 | Progress and review dates | FIXED AND VERIFIED (BUG-001, 002, 004) |
| 18 | Design | PASS |
| 19 | Screen sizes and browsers | PARTIALLY VERIFIED: no real devices; five files of journeys not run |
| 20 | Accessibility | PARTIALLY VERIFIED: programs only |
| 21 | Performance | PASS |
| 22 | Failure and recovery | FIXED AND VERIFIED (BUG-006, 009, 010) |
| 23 | Privacy and security | PASS, not an expert's test |
| 24 | Tests | PASS |
| 25 | GitHub checks | PARTIALLY VERIFIED: read, not run |
| 26 | Sharing and deployment | PARTIALLY VERIFIED: rehearsed, never online |
| 27 | Ready for 1.0 | Judged: no |
| 28 | Repairs | FIXED AND VERIFIED, eleven |
| 29 | Last run in a new clone | PASS: [23_FINAL_VALIDATION.md](23_FINAL_VALIDATION.md) |
