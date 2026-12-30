# 04 Code quality and technical debt

**Verdict: PASSED.** Formatting, lint and strict types are clean in both languages. About 40 places switch a rule off, and no note says "to do" in the code.

## Debt, most important first

| What | Where | Why it matters | When |
|---|---|---|---|
| The interviewer's rules exist three times | browser, API, tools | Each change is made three times. Shared cases catch differences | Only if the rules change often |
| Ideas as hand-written word patterns, 2,170 lines | `feedback/concept_data.py` | More patterns bring less each time ([12](12_FEEDBACK_ENGINE_EVALUATION.md)) | Stop adding; get human labels first |
| One long file of rules, 1,479 lines | `feedback/session_rules.py` | Hard to read as a whole; order matters | When it is next opened |
| The practice room, 780 lines, and the recorder, 805 | `PracticeRoomPage.tsx`, `recorder.ts` | The two hardest files. The recorder's comments are good, and it still had A-01 | Learn them before an interview |
| Two admin routers of about 670 lines | `admin_content.py`, `admin_site.py` | Only long | Never, unless they grow |
| Coverage of the website is not measured | no tool for it installed | 1,000 tests, but nobody knows what they miss (A-19) | Within a month |

No dead part, no copied library and no secret in the files read was found. Dependencies are pinned, and there are few for a project of this size.

How it was read: about 300 files were opened by name, 80 of them source files of the product, chosen by risk (recorder, uploader, runner, sessions, feedback, planner, sign-in, privacy, jobs). The rest was searched and exercised, not read line by line.
