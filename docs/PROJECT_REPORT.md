# Project report: what is done and what is left

19 December 2026, branch `phase-0-2/audio-pipeline`.

## In short

- The content and its recordings are finished for now.
- All 23 steps of the website are built. It can be deployed, but is not: that needs your decisions and approval. Step 20 still needs checks by a person: a screen reader, a real phone and Windows. A learner can sign up, solve problems in the browser, take a full mock interview, record their answers and play them back, use every lesson, and answer every question and drill with review dates.
- Feedback from fixed rules works. Answers show it right away, a finished session can be replayed with its feedback, and the dashboard shows how it changes over time.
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
| 16 | Replay of a session with its code, notes, tests and sound, and feedback that leads to the moment it rests on. Also a library of 35 examples |
| 17 | Learner dashboard: today's goal, streak, reviews due, progress, and what to do next with the reason |
| 18 | Admin pages: listening review of clips, reports, disputes, users, releases, jobs, switches and the audit log. Admins cannot see learners' answers |
| 19 | Recorded speech as text, made on our own server, used by the feedback and correctable by the learner. Switched off until you turn it on |
| 20 | Accessibility: every page checked for phones, zoom, keyboard and contrast, a list of shortcuts, and a lighter first load |
| 21 | Privacy: download everything, delete the account, choose how long recordings are kept, see and end sign-ins. Stricter browser security, limits, and a check for packages with known problems |
| 22 | Speed limits for the pages and the API, every check in a GitHub workflow, the JavaScript lockfile, and two more browser journeys |
| 23 | Everything needed to put the site online: server image, website build, e-mail sending, settings for staging and production, backups with a practised restore, a deployment guide and a launch checklist. All of it was rehearsed on one Mac |

After step 23 the look of the whole site was reviewed: one plain typeface for all words, calmer colours, clear list rows, a front page that opens on the example replay, a tidier dashboard, and the interview simulator in the menu.

`WEBSITE_BUILD_PLAN.md` has the details and known limits of each step.

### Checks on 19 December 2026

| Check | Result |
|---|---|
| Content and audio tool tests | 1,377 pass |
| API tests, with a real database | 977 pass |
| Website tests | 760 pass |
| Browser journeys in Chrome | all 58 pass |
| Speed limits, pages and API | hold (the API's were last measured at step 22) |
| Lint and type checks | clean |
| Known problems in packages | none in Python; two in a JavaScript library, reviewed, do not apply |
| Rehearsal of a deployment, with two journeys on the built site | passes |
| Clean copy of the repository: install and every check above | passed at step 22, without the private recordings |

These checks ran on one Mac. `.github/workflows/checks.yml` runs the same ones on GitHub, apart from the rehearsal. They passed there at steps 22 and 23. The speech to text journey is skipped there, because it needs a Mac voice and the speech model.

## What is left

No building step is left. What remains needs you, and `LAUNCH_CHECKLIST.md` has it as one list.

1. **Listen to the recordings.** All 2,282 clips pass the automatic file checks, but none has a recorded listening review. Use **Audio clips** in the admin pages, which lists the ones to hear first. Start with `sd-leaderboard-walkthrough`, which may drop the word "update".
2. **Confirm the audio rights** in `content/audio/rights.json`. Public audio stays off until then.
3. **Choose** how long backups are kept, the hosting, domain name, e-mail sender, who may sign up, and read the terms and the privacy notice, then fill in the facts they need in `apps/web/src/lib/siteFacts.ts` (decisions D1 to D8 in `WEBSITE_BUILD_PLAN.md`).
4. **Try the site with a screen reader and on a real phone.** `ACCESSIBILITY.md` has the checklist.
5. **Record yourself once with speech to text switched on.** It has only been tried with the computer's own voice. `DEVELOPMENT.md` says how.
6. **Approve staging.** Nothing is deployed, bought or signed up for until you say so.

### Known gaps

- No real host, bucket, e-mail service or managed database has been tried yet. The rehearsal uses stand-ins.
- No outside expert has tested the security. `SECURITY.md` lists the known limits.
- The recordings are not in this repository. A fresh clone works in text mode only.
