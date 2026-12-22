# Backend and database audit

FastAPI, SQLAlchemy 2 (async), PostgreSQL 18, Alembic. 981 tests pass against a real database, with none skipped for a missing one.

## Routes

107 operations are in the API description, plus one local file route. "Owner" means that only the person who owns the data gets an answer.

| Router | Operations | Access | Result |
|---|---:|---|---|
| `auth.py` | 9 | open or signed in, limited | Works. TT-06, TT-24 |
| `account.py`, `profile.py` | 9 | owner, password for risky ones | Works; e-mail change tells the old address |
| `privacy.py` | 7 | owner | Works. TT-09 |
| `sessions.py` | 7 | owner | TT-01, TT-04 |
| `recordings.py`, `transcripts.py` | 11 | owner, quota | Works. TT-09 |
| `review.py`, `simulator.py` | 4 | owner | Works. TT-02, TT-03 |
| `attempts.py` | 3 | owner | TT-01, TT-02 |
| `dashboard.py` | 5 | owner | Works |
| `problems.py`, `catalog.py`, `questions.py`, `drills.py`, `learn.py` | 21 | reading is open; progress and bookmarks need an account | Works. TT-01 in the searches |
| `audio.py` | 2 and the local file route | flag, admin or confirmed tester | Works; links last five minutes |
| `health.py` | 2 | open | Works |
| `admin.py`, `admin_site.py`, `admin_content.py` | 27 | admin | Works; no learner answers are shown |

**Tried on all of them:** no sign-in, no CSRF token, wrong person, and odd input. See [SECURITY_AUDIT.md](SECURITY_AUDIT.md).

**Errors** have one shape with a code and a request number, and give nothing away. **Logs** are JSON without query strings or bodies.

## Database

| Check | Result |
|---|---|
| Tables | 39 and Alembic's own; every one has a primary key |
| Constraints | 42 foreign keys, 79 checks, 9 unique |
| Foreign keys without an index | 5 (TT-10) |
| Migrations | 12. Up, down to nothing and up again: no error, and no difference from the models |
| Deleting an account | Removes everything of the person; tried by hand |
| Content | One active release; seven older ones kept in the local database |

## Jobs

A queue in PostgreSQL with `SKIP LOCKED`, retries, time limits and a heartbeat. Files, feedback, exports and speech use it. The weak point is a job that kills the worker (TT-05).

## Design notes

- Events carry a number and a hash, so sending them twice does no harm, and a changed copy is refused.
- Rate limits are counted in PostgreSQL. Simple and correct; a busy site would want something lighter.
- Reads have no rate limit. The host has to stop floods.
