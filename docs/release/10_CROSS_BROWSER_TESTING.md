# Browsers

29 December 2026. The same journeys through the whole site in the three engines, each with a database of its own. **Nothing is tried again after a failure** (`retries: 0`), here and on GitHub, so every failure below was looked into and none was explained away by a second try.

What this is not: Safari on an iPhone, a real Android phone, or Edge. WebKit is the engine under Safari and not Safari.

## First runs, before the repair of what they found

| Engine | Where | Commit | Passed | Failed | Skipped |
|---|---|---|---:|---:|---:|
| Chrome | Mac | `1368366` | 85 | 0 | 0 |
| WebKit 2405 | Mac | `1368366` | 81 | 0 | 4 |
| Firefox | Linux container | `b61caca` | 86 | 5 | 2 |
| Firefox | Linux container | `5c7d0ac` | 90 | 2 | 4 |
| WebKit | Linux container | `cfe3516` | 82 | 1 | 14 |

The runs at the last commit are in [19](19_REGRESSION_RESULTS.md). One more Firefox run was thrown away: the Mac fell asleep in the middle of it.

## The failures the audit left open

| Audit | Cause found | Kind |
|---|---|---|
| 7 journeys failed in Firefox | 2: the container had too little memory. 1: no sound device in it. 1: where a download lands when the browser runs on another machine. 3: the test pressed the Mac's Cmd key | The set-up of the test. All seven pass now |
| 5 files not run in Firefox | The run was stopped before them | All run now |
| 1 press lost in WebKit, in about 1,500 visits | Not proven. The likely cause is the fault below, found in Firefox: a page that moved between press and release | Site, repaired |

## What the first full Firefox run found

| Journey | Cause | Whose fault |
|---|---|---|
| Two waited for ever after the connection was lost | Firefox lets a request without a connection hang; "Saving…" stayed on the page | **The site.** Requests have a time limit now |
| A press on a button did nothing | The question about recording arrived between press and release, and moved the button | **The site.** Pages keep their shape while they load; `still.spec.ts` watches |
| The tab with an endless list grew to 4 GB | Python's memory had no limit | **The site.** 512 MB, then a message |
| Microphone question never answered | Firefox without a screen waits for ever | The test: it answers "no" itself |

The second run's two failures were tests that expected the runner's old version number and a learner who had never agreed to recording. Both were mistakes in the tests, made by the repairs of the first run.

The one failure in Linux WebKit was a wrong expectation too: that build cannot record, the page says so and offers nothing to choose, and the test looked for the choice. The test covers both cases now.

## What is skipped, and why

| Skipped | Where | Covered by |
|---|---|---|
| Two journeys that speak into the site with a sound file | WebKit, Firefox | Chrome. Only it can play a file in place of a microphone |
| Two that measure how far a page moves by itself | WebKit, Firefox | Chrome. Only it reports that |
| Ten that record | WebKit on Linux: built without `MediaRecorder` | WebKit on the Mac, which has it, and Firefox |

## On GitHub

`.github/workflows/checks.yml` runs Chrome on pull requests with the most important journeys, and all journeys in all three engines, in three parts each, when something lands on the main branch. A failure keeps its trace for a week. The file passes `actionlint`. It ran for the first time on 29 December 2026, for pull request 14: see [19](19_REGRESSION_RESULTS.md). The three engines run there only after a merge into the main branch. At the merge of pull request 14, `067f466`, every job passed on 29 December 2026 (run 52584816172): Chrome 95 journeys and 2 skipped, Firefox 93 and 4, WebKit 83 and 14, none failed. Status: FIXED AND VERIFIED.
