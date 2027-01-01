# 20 Docker, checks on GitHub, and deployment

**Verdict: PASSED as a rehearsal on this Mac. Never verified on a real host by this audit.** Full output: [docker_rehearsal.txt](evidence/docker_rehearsal.txt).

`scripts/rehearse.sh` ran in a virtual machine of its own (4 processors, 3 GB), so no existing container or volume was touched. All of it worked:

- image and website built; https; database; private bucket; e-mail to a test server; preflight check
- sign-up, an interview handed in, its feedback, a file from the bucket, a limit that made-up addresses cannot get around
- two journeys in Chrome on the built site, one with a recording
- sound on, stopped at once with the switch, and off by the setting
- the database frozen: an error after 10 s and not endless waiting, then back without a restart
- an encrypted copy, 44 tables compared, the database lost and brought back: site up after 5 s
- **back to the version before this audit on the same database, and forward again**
- stopping takes 1 s

**Checks on GitHub** (read, not run): actions pinned to exact commits, few rights, three browser engines on the main branch, packages looked up weekly. `shellcheck` runs there and was not run here, because it is not installed.

**Missing before learners come:** a host, a domain, a mail sender, copies kept somewhere else, someone who is told when it breaks (`ALERT_EMAIL` is empty by default). One person cannot be on call; plan for the site to be down sometimes.
