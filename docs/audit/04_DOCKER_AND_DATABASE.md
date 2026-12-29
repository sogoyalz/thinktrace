# Docker and the database

All in a Docker machine made for this audit (4 processors, 4 GB).

| Check | Result | Status |
|---|---|---|
| `pnpm db:up`, twice | Healthy both times | PASS |
| Database stopped, killed, or its container made again on the same volume | The API recovers without a restart; saved work is still there | PASS |
| What a learner sees meanwhile | Was a 500 "not to be tried again"; now a 503 that is tried again | FIXED AND VERIFIED (BUG-006) |
| Database frozen, not stopped | A request fails after 10 s, `/health` after 12 s | PASS, slow |
| Migrations up, all the way down, and up | Same schema; `alembic check` finds no difference | PASS |
| The same content imported again over learners' work | All 41 tables identical, row for row | PASS |
| Backup, and restoring it into an empty database | 41 tables with the same rows, in 1 s | PASS |
| Newer database under the older version `668ed9d`, then forward | Every checked page answers | PASS |
| Malformed input, 3,449 requests | No server error | PASS |

A backup from a real provider and a restore with thousands of learners: NOT TESTED.

To repeat: `BACK_TO=668ed9d bash scripts/rehearse.sh` covers the last three rows.
