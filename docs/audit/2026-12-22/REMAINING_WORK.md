# Remaining work

22 December 2026, commit `28d9a47`. Findings (`TT-..`) are described once, in [COMPLETE_PROJECT_AUDIT.md](COMPLETE_PROJECT_AUDIT.md). How to do each task is in [REMEDIATION_ROADMAP.md](REMEDIATION_ROADMAP.md).

## All tasks

| Task | What | Finding | Priority | Effort |
|---|---|---|---|---|
| A1 | Clean null and surrogate characters everywhere, and stop endless retries | TT-01 | P0 | half a day |
| A2 | Give up on jobs that kill the worker | TT-05 | P0 | 2 hours |
| A3 | Limits on sessions and stored events | TT-04 | P0 for open sign-up | 1 day |
| A4 | Check the terms version; expire old log entries | TT-06, TT-08 | P1 | 3 hours |
| B1 | Interviewer asks for evidence before praise | TT-03 | P1 | 1 to 2 days |
| B2 | Build the evaluation set | TT-14 | P1 | 1 to 2 weeks, mostly people's time |
| B3 | Decide on the parts of the first plan that were not built | none | P2 | 1 hour to decide |
| C1 | Make the answer check harder to fool | TT-02 | P1 | 3 to 5 days |
| C2 | Human review of content | TT-15 | P1 | 20 to 40 hours of reading |
| C3 | Speed check for Sorted First Match | TT-12 | P3 | 2 hours |
| C4 | Clear message for unusual exceptions | TT-07 | P3 | 1 hour |
| D1 | Measure line coverage | TT-28 | P2 | 3 hours |
| D2 | Stream large files; indexes | TT-09, TT-10 | P2 | 1 day |
| D3 | Remove dead code and the cycle | TT-11 | P3 | 2 hours |
| E1 | Manual accessibility checks | TT-22 | P1 | 1 to 2 days |
| E2 | Firefox and WebKit in the browser tests | TT-22 | P2 | 1 day |
| F1 | Archive old reports and correct the numbers | TT-13 | P1 | half a day |
| F2 | Choose hosts and run staging | TT-21, TT-27 | P1 for a site | 2 to 4 days |
| G1 | Choose the licence; reword readme and guide | TT-18 | P0 for public | 1 hour |
| G2 | Public security contact | TT-19 | P0 for public | 15 minutes |
| G3 | Take working notes of the audio project out of the public tree | TT-20 | P1 | 2 hours |
| G4 | Protect the branch, rename it to `main` | TT-23 | P1 | 30 minutes |
| G5 | Settle the audio rights and listen | TT-16, TT-17 | P1 for audio | 1 day |
| H1 | Short demo video | none | P2 | half a day |
| H2 | Readme for visitors: honest limits, how it was made | TT-02, TT-03, TT-15 | P1 | 1 hour |
| H3 | Practise defending the design | none | P1 | 2 to 4 days |

Effort is an estimate for one person who knows the project.

## Only the owner can do these

- Choose the licence (G1) and what happens to the audio working notes (G3).
- Read the content (C2) and listen to the recordings (G5).
- Read the audio provider's current terms and write down the decision (G5).
- Choose hosts, domain, e-mail service and who may sign up (F2).
- Try a screen reader, a real phone and a real voice (E1).
- Approve any push, publication, download or cost.

## Never built from the first plan

| Planned | Phase | State |
|---|---|---|
| Structured feedback from a language model | 14 | left out on purpose |
| Algorithm traces with sound | 18 | not started |
| Session import and tags | 20 | not started; export exists |
| Evaluation set, metrics and human labels | 25 | not started (TT-14) |
| Public static demo and version tag | 27 | not started |
| Literature review and study plan | 28 | not started; optional |
| Demo video | 29 | not started |
