# 03 Installation and environment

**Verdict: PASSED, one defect repaired (A-06).** Evidence: [install_scenarios.txt](evidence/install_scenarios.txt), [restart_and_outage.txt](evidence/restart_and_outage.txt).

**Computer:** Apple M5, 10 cores, 16 GB, macOS; Node 26.15.0, pnpm 10.18.3, uv 0.11.3, ffmpeg 9.1. The database was PostgreSQL 16.16 without Docker, while the project uses 18.7; the rehearsal ([20](20_DOCKER_AND_DEPLOYMENT.md)) used the project's own.

| Situation | What happened |
|---|---|
| Clean copy, empty database, no settings file | Set up in 7 s with the packages already downloaded once |
| The same command again | 4 s, nothing doubled |
| `pnpm dev` before the set-up; Docker missing; port taken | A clear message each time |
| Set-up killed after 0.4, 0.8, 1.5, 2.5 and 4 s | Running it again repairs it every time |
| Start | Website and API answer after 6 to 10 s |
| No recordings in the copy | Lessons work as text, and `/health/ready` says ready |
| No ffmpeg | A note, and everything else works |
| Ctrl-C and start, four times | Ends within 1 s, ports free |
| The database goes away while it runs | 503, then 200 again by itself |
| The database is unreachable at the start | **Before: 470 to 734 lines of Python errors. After: two lines that say what to do** |

Not measured: a set-up with no packages downloaded, on a slow connection; Windows and Linux.
