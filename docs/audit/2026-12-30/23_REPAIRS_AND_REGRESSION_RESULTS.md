# 23 Repairs

All on the local branch `audit/2026-12-30`. No table, no route of the API, no package and no version changed. No test was removed or weakened. One test was rewritten (A-07): it checks the same facts, found by kind and not by position.

| Id | Commit | What changed | Test that holds it | Checked for real |
|---|---|---|---|---|
| A-01 | `272a4f5` | The draft also names the edit that was on its way, so it is recognised whether that edit arrived or not | 2 tests, both fail on the old code | 17 storms, 0 lost |
| A-02, A-03 | `cc3c651`, `37b56f5`, `cdd3eb2` | The rules compare more ways of naming a structure and a cost with the code, ask about costs that contradict themselves, and respect a correction. Revision 13 | 20 tests | 215 new cases, older sets unchanged |
| A-04 | `3d92d87` | Each connection asks for UTC | 1 test with a server in another zone | A real connection whose own zone is Chicago (the test); not a server set up that way |
| A-05 | `73a92a4` | The short address leads to the set-up page | 2 tests | Journeys in the browsers |
| A-06 | `aa18b2e` | Two lines and exit code 1 | 3 tests | Three commands without a database |
| A-07 | `56c5b51` | Jobs told apart by kind | The test itself | 32 rounds of the file under heavy load, then the still clock |
| A-08, A-09 | with the reports | Numbers corrected | – | [21](21_DOCUMENTATION_VERIFICATION.md) |

## Before and after

| | Before (`d4b4e76`) | After |
|---|---|---|
| API tests | 1,630 passed, 18 skipped, one failed once and passed when repeated | 1,654 passed, 18 skipped |
| Website unit tests | 1,022 passed | 1,026 passed |
| Content and tool tests | 1,464 passed | 1,464 passed |
| Typing lost when the page closes at the wrong moment | Yes | No |
| New feedback cases that agree with the label, open / sealed | 87 of 141 / 44 of 74 | 98 of 141 / 45 of 74 |
| Interviewer cases | 46 of 56 | 48 of 56 |
| Error when the database is unreachable | 470 lines or more | 2 lines |
| Speed | – | Not changed, not claimed |

Browser journeys: [24](24_SECOND_PASS_VERIFICATION.md).

## Judge it yourself

```bash
git log --oneline d4b4e76..audit/2026-12-30
git diff d4b4e76 audit/2026-12-30 -- apps
```
