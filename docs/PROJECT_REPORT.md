# Project report: what is done and what is left

19 December 2026, branch `phase-0-2/audio-pipeline`.

## In short

- The content and its recordings are finished for now.
- Steps 0 to 15, 17 and 18 of the website are done, out of 23. A learner can sign up, solve problems in the browser, take a full mock interview, record their answers and play them back, use every lesson, and answer every question and drill with review dates.
- Feedback from fixed rules works. Answers show it right away; the dashboard shows how it changes over time. The page that shows it for a whole session is still to come.
- The site runs on a developer's computer only. Nothing is deployed, and the audio is private.

## What is done

### Content

| Content | Amount |
|---|---:|
| Coding problems, each with tests, a rubric and a reference solution | 30 |
| Lessons: 16 course chapters, 30 AlgoHear lessons, 90 interviews | 136 |
| Questions: 287 knowledge, 40 resume, 32 behavioural, 20 system design | 379 |
| Drills, in eight kinds | 350 |
| Replay demos | 35 |
| Recorded clips, about 4.6 hours | 2,282 |

### Website

| Step | What it gives |
|---|---|
| 0 to 2 | Local setup, the API, and a database with 37 tables |
| 3 and 4 | Content and audio import, and the API routes that read them |
| 5 | Accounts: sign-up, sign-in, e-mail confirmation and password reset |
| 6 | Page layout, light and dark themes, and accessible components |
| 7 | Sign-up, sign-in, onboarding and settings pages |
| 8 | Python that runs safely inside the browser |
| 9 | Problem catalogue, practice room and session history |
| 10 | Learn page and lesson player, with sound, text mode and saved progress |
| 11 | Question pages: answer, check against the key points, rate, and review later |
| 12 | Drill pages for all eight kinds, including debugging code that runs in the browser |
| 13 | Interview simulator: an interviewer who responds to what you do, stage by stage |
| 14 | Recording spoken answers: kept through a reload, played back and deleted by the learner |
| 15 | Feedback from fixed rules, with a quote or test run behind every point. It compares words, so it can miss things |
| 17 | Learner dashboard: today's goal, streak, reviews due, progress, and what to do next with the reason |
| 18 | Admin pages: listening review of clips, reports, disputes, users, releases, jobs, switches and the audit log. Admins cannot see learners' answers |

`WEBSITE_BUILD_PLAN.md` has the details and known limits of each step.

### Checks on 19 December 2026

| Check | Result |
|---|---|
| Content and audio tool tests | 1,238 pass |
| API tests, with a real database | 815 pass |
| Website tests | 641 pass |
| Browser journeys in Chrome | 43 pass |
| Lint and type checks | clean |
| Fresh clone: install, build, and the first three test sets | pass (checked at step 10) |

These checks ran on one Mac. GitHub does not run any checks yet.

## What is left

### Website steps

| Step | What it adds |
|---|---|
| 16 | Review and replay of a session, with its feedback (**next**) |
| 19 | Turning recorded speech into text (optional) |
| 20 | Accessibility and phone layout review of every page |
| 21 | Privacy, security, data export and account deletion |
| 22 | Full browser tests, performance limits and automatic checks on GitHub |
| 23 | Deployment files and launch checklist |

### For the owner

1. **Listen to the recordings.** All 2,282 clips pass the automatic file checks, but none has a recorded listening review. Use **Audio clips** in the admin pages, which lists the ones to hear first. Start with `sd-leaderboard-walkthrough`, which may drop the word "update".
2. **Confirm the audio rights** in `content/audio/rights.json`. Public audio stays off until then.
3. **Before launch, choose** the hosting, domain name, e-mail sender, who may sign up, and review the terms and privacy policy (decisions D1 to D8 in `WEBSITE_BUILD_PLAN.md`).

### Known gaps

- The JavaScript lockfile is not in the repository. Direct packages have exact versions, but packages they depend on can change between installs. Commit the lockfile by step 22 at the latest.
- Practice drafts, exercise answers and unsaved question and drill answers stay in the browser after signing out (step 21).
- The recordings are not in this repository. A fresh clone works in text mode only.
