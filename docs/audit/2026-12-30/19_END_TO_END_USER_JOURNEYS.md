# 19 User journeys

"Live" is [live_journeys.mts](evidence/live_journeys.mts): one new learner in Chrome against the built site and a real server, output in [live_journeys.txt](evidence/live_journeys.txt). The other names are tests in `apps/web/e2e`, run in the second pass ([24](24_SECOND_PASS_VERIFICATION.md)). All were driven by programs.

| # | Journey | How | Verdict |
|---|---|---|---|
| 1 | New user: account, address confirmed, first questions, lesson, out and in again, progress kept | Live | PASSED |
| 2 | Coding: a wrong solution (1 of 2), a right one (9 of 9), explanation, feedback, replay from start to end | Live | PASSED |
| 3 | Mock interview through all stages, questions about one's own words, review, opened again | `simulator`, `interviews`, `interviewer`, `retry` | PASSED |
| 4 | Recording with a made-up voice, played, reload, deleted | `recording`, `transcript` (its text part needs the speech model), `media_probe` | PASSED; real microphone NOT TESTED |
| 5 | Plan of six weeks, steps tick themselves, new date, calendar | Live and `plan` | PASSED |
| 6 | Offline: work goes on, reload, back online, nothing lost | Storms ([09](09_EVENT_SYSTEM_AND_REPLAY.md)), `interviews` | PASSED. **Refreshing while still offline cannot open the page** (A-11); the work is there afterwards |
| 7 | Account: settings, copy of the data, deletion | `signup`, `account`, `reset`, `privacy_probe` | PASSED |
| 8 | Text only: lesson, problem, interview and feedback without a microphone | Live (no microphone was given), `learn`, `interviews` | PASSED |
| 9 | Returning learner: review dates 4, 6 and 17 days, then 1 after "could not answer" | Live, with the dates in the test database moved | PASSED |
| 10 | The server is killed while typing, and again right after the end | Live | PASSED. The jobs had just finished at the second kill; jobs that lose their worker are proved by `test_jobs.py` |

Not there, and not a defect: conversation by voice with the interviewer, other languages than Python, practising with a friend.
