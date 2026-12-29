# Beta with 10 to 20 students

Status: **material ready; BLOCKED on people and on a place to run it. Nobody has been invited and there are no results.**

The plan is in [docs/beta](../beta/README.md) and is not repeated here. What the brief asked for, and where it is:

| Asked for | Where |
|---|---|
| Invitation and introduction, tasks, how long each takes | [WELCOME.md](../beta/WELCOME.md) |
| Questions afterwards, anonymous | [QUESTIONS.md](../beta/QUESTIONS.md) |
| How to report a fault without giving anything away | [BUG_REPORT.md](../beta/BUG_REPORT.md) |
| What is counted, and what is not | [README.md](../beta/README.md), "What is counted" |
| Consent, deletion, age | WELCOME.md; `/privacy` and `/terms` on the site |
| When to stop, and what counts as good, decided beforehand | README.md, "Decide before, not after" |

**The numbers come from one command**, `thinktrace-api beta-report --since YYYY-MM-DD`: started, finished, left in the middle, came back, feedback called wrong. It reads only what the site stores anyway, prints counts and no person, and warns below five learners. Tested in `apps/api/tests/test_beta.py`.

**Not done on purpose:** no tracking, no invitation links, no accounts for participants, no example results. The tasks were walked through by a program ([19](19_REGRESSION_RESULTS.md)); that shows that they can be done, not that people understand them.

**Needed from the owner:** a place to run it, a read of the privacy notice, the yes to invite, and the people.
