# 06 Database and migrations

**Verdict: PASSED.** Evidence: [migrations.txt](evidence/migrations.txt), [docker_rehearsal.txt](evidence/docker_rehearsal.txt).

- 21 migrations, one head (`0021`). Each was applied alone, taken back and applied again; every way back restores the schema that was there before.
- The models and the migrations agree: `alembic check` finds nothing to do.
- A start from nothing takes 2.8 s, one by one.
- Backup, loss of the database and return from the encrypted copy: 44 tables with the same rows and contents.
- The version before the audit runs on the database of the version after it. There is no new migration.
- Deleting an account removes its rows and files. For up to 7 days finished jobs still hold the random number of the account, which [SECURITY.md](../../SECURITY.md) says.

A migration that takes back a column loses what was in it. That is normal, and the reason to go back with a copy and not with `downgrade`.

Not tested: migrations on millions of rows.
