# 01 Executive summary

ThinkTrace 0.9.0 does what it says, on one computer, driven by programs. Installation, practice, interviews, recording, plan, copy of one's data, deletion, backup and going back a version all work. Nine defects were confirmed and repaired; ten known limits stay, one of them serious.

## Numbers

| | |
|---|---:|
| Files in the repository / opened by name / of those product source | 1,464 / about 300 / 80 |
| API operations tried | 123 of 123 |
| Pages opened, each in 10 sizes | 57 |
| Migrations applied and taken back | 21 of 21 |
| Tests in the last full run, without browsers: passed / failed / skipped | 4,144 / 0 / 18 |
| Browser journeys in the last full run: passed / failed / skipped | 296 / 0 / 10, in Chrome, WebKit and Firefox |
| New tests | 28 |
| Defects confirmed / repaired / left open | 19 / 9 / 10 |
| Content items looked at | 341 of 1,086 |
| New feedback cases | 215 |
| Interviewer cases | 56, and 60,000 random interviews |
| Journeys of the brief completed | 10 of 10 |
| Checks that were blocked | 6 ([00](00_AUDIT_CHECKLIST.md)) |

## The ten findings that matter most

1. **Feedback is silent on about half of newly worded wrong statements** (open, A-16).
2. **No user, no reviewer.** Nothing here shows that it helps anybody learn.
3. **Typing could be lost** when the page closed in a very short moment (repaired, A-01).
4. **The documents promised better feedback than new sentences get** (corrected, A-08).
5. **A promise in FEEDBACK.md was not kept:** the code was not compared with plain descriptions (repaired for plain wording, A-02).
6. **A learner who corrected a mistake was still asked about it** (repaired, A-03).
7. **A shortened problem address was "not found", and an accessibility test checked that error page** (repaired, A-05).
8. **No real phone, voice or screen reader** has been tried.
9. **The interviewer loses its thread** with unusual words and long answers (open, A-17).
10. **Too wide for one student.** Every further feature makes the first two worse.

Details: [22](22_BUGS_AND_ROOT_CAUSES.md), [23](23_REPAIRS_AND_REGRESSION_RESULTS.md). What to do: [27](27_PRIORITIZED_ROADMAP.md). Verdict and scores: [28](28_FINAL_VERDICT.md).
