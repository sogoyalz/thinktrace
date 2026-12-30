# 18 Automated tests

**Verdict: PASSED.** Numbers of the last full run: [24](24_SECOND_PASS_VERIFICATION.md).

| Group | Tests | Time here |
|---|---:|---:|
| API, with a real database | 1,672, of which 18 need the speech model | 1.5 min in three parts |
| Website units | 1,026 in 82 files | 17 s |
| Content and tools | 1,464 | 55 s |
| Browser journeys | 102 | about 15 min in four parts |

**Coverage of the API: 97.0% of lines** (380 of 12,657 missed), 96% of lines and branches together. A first count said 90%; it missed code that runs under the async database library. The website's coverage could not be measured, because no tool for it is installed (A-19).

## Do the tests prove something?

- Repairs were taken out to see the new tests fail: the recorder's two fail on the old code.
- 971 broken solutions: none passes the problems' tests unnoticed.
- **Two tests were wrong.** The accessibility check looked at a "not found" page (A-05), and one job test relied on an order that does not exist (A-07).
- Clicks swallowed by smooth scrolling: the site does not use smooth scrolling, and no journey failed on a click.

**Weak spots:** journeys check that the program does what its author expected, not that people understand it. The feedback's own sets were written by the hand that wrote the rules.
