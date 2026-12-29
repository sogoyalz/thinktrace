# Master checklist: from 0.9.0 towards 1.0

Started 28 December 2026 on `improvement/thinktrace-1.0-readiness`, which begins at the last audit commit `9bc6f8c`. The version stays 0.9.0. It is a draft pull request, number 14, since 29 December. Nothing is merged, deployed or published as a site.

Status words: PASS, FAIL, FIXED AND VERIFIED, PARTIALLY VERIFIED, IMPLEMENTED — EXTERNAL VERIFICATION PENDING, HUMAN REVIEW REQUIRED, BLOCKED, NOT APPLICABLE, NOT TESTED.

| ID | Priority | What | Evidence at the start | Parts | Depends on | Plan | Accepted when | Checked by | Status | Needs somebody else |
|---|---|---|---|---|---|---|---|---|---|---|
| REL-001 | P0 | Audit work preserved | 11 commits on `audit/full-0.9.0`, bundle and tag made | git | none | Keep the branch, work on `improvement/thinktrace-1.0-readiness` | Bundle verifies, no commit lost | `git bundle verify` | PASS | Owner's approval to push and open the pull request |
| REL-002 | P0 | The 11 earlier repairs checked again | docs/audit/20_BUG_REGISTER_AND_FIXES.md | web, api, scripts | REL-001 | Reproduce each on 668ed9d and on this branch | All 11 hold, BUG-011 has an automated test | tests, journeys | FIXED AND VERIFIED, all 11 (01) | – |
| REL-003 | P0 | Feedback praises the use of words | docs/audit: 1 bare word list praised, 2 of 8 wrong statements partly praised; sealed set 4 of 37 | api feedback, web review page | none | A concept layer: relations between ideas, misconceptions, contradictions, uncertainty | No wrong statement praised in the misconception suite; at least 95% of explicit praise deserved on unseen cases | tests/unseen_feedback.py, one run on sealed cases | FIXED AND VERIFIED on written cases; HUMAN REVIEW REQUIRED (02, 03) | People's ratings |
| REL-004 | P0 | Framework to measure feedback | Earlier sets have all been seen | api tests, tools/evaluation.py | none | New sealed set (180 cases, 30 problems), critical misconception suite, old against new on the same data | Raw counts per kind and part, repeatable | command in 03_FEEDBACK_EVALUATION.md | PARTIALLY VERIFIED: kit for two reviewers ready (03) | Two independent reviewers |
| REL-005 | P0 | The interviewer does not react to what is said | docs/audit/03: fixed policy, buttons only | simulator in three engines, web room, session events | REL-003 | Follow-up questions from the shared concept layer, fixed policy as fallback | Different meaningful answers give different questions; no repeats; ends; survives a reload | unit fixtures, journeys | FIXED AND VERIFIED on written candidates; HUMAN REVIEW REQUIRED (04) | – |
| REL-006 | P1 | Learning content | docs/audit: 25 of 30 problems have no human-checked explanation | content, tools | none | Review all, repair defects, honest review states | Validators, reference solutions and links pass; nothing marked approved | tools tests, content review page | HUMAN REVIEW REQUIRED: code checked, texts read, nothing approved (05) | A teacher or engineer has to approve |
| REL-007 | P1 | Known UX faults | long dashboard, cut-off search hints on phones, repeated topics, no sign-in link in the room | web | none | Repair each | Seen in a browser at phone and desktop size | journeys, screenshots | FIXED AND VERIFIED (06) | – |
| REL-008 | P1 | Phones and tablets | Emulated only | web | REL-007 | Walk 8 sizes, both directions, repair what breaks | No sideways scrolling, no covered controls | script over all pages, checklist for devices | PASS in emulation, 34 pages at 14 sizes in two engines; real devices NOT TESTED (07) | Real iPhone, Android phone, iPad, Windows laptop |
| REL-009 | P1 | Recording and speech-to-text | Synthetic sound only; 6 tests skip without the model | web, api | none | Synthetic fixtures for each condition, own test set-up with the model | Microphone released, nothing lost silently | tests | PASS with artificial sound; a person's voice NOT TESTED (08) | A person with a real microphone |
| REL-010 | P1 | Second step for administrators | docs/audit: password only | api auth, web sign-in | none | One-time codes (RFC 6238), recovery codes, a rescue command | Admin pages closed without the second step; codes work once | tests, journey | FIXED AND VERIFIED with a test authenticator; not yet with a real phone (09) | Owner sets it up for the real account |
| REL-011 | P2 | Accounts still on UTC | BUG-001 repaired new accounts only | web settings, api | none | Ask once when the device says otherwise, never change silently | Shown only when the zones differ and the learner never chose | tests | FIXED AND VERIFIED (09) | – |
| REL-012 | P1 | Browsers in CI | CI runs Chrome only; Firefox 7 failures, 5 files not run; one lost WebKit click | workflow, e2e | none | Find each cause, run three browsers in CI | Every failure explained by evidence | runs per browser | FIXED AND VERIFIED here in three engines (10, 19); the workflow: IMPLEMENTED — EXTERNAL VERIFICATION PENDING | GitHub has to run the new workflow |
| REL-013 | P1 | Speed | LCP 3.1 s and 3.2 s on two pages | web build | none | Measure, then cut what blocks the first paint | LCP at most 2.5 s on the defined profile | Lighthouse, before and after | PASS: 1.4 to 2.3 s on the defined profile (11) | Field data needs real visitors |
| REL-014 | P1 | Accessibility | 82 of 100; screen reader not tried | web | REL-005, REL-007 | axe on the new screens, keyboard journeys | No serious axe finding, every journey by keyboard | journeys | PASS for what programs can find; PARTIALLY VERIFIED, HUMAN REVIEW REQUIRED (12) | A person with VoiceOver or NVDA |
| REL-015 | P1 | One command to set up, start and check | Content import is a separate step | scripts, package.json | none | `pnpm setup`, `dev`, `check`, `test:e2e` | New clone to running site with two commands; a second start harms nothing | new clone | FIXED AND VERIFIED in a new clone (18, 19) | – |
| REL-016 | P1 | Hosting, costs, configuration | Production score 60 | infra, docs | none | Compare 3 sizes with today's official prices; check settings at start | Container rehearsed on this computer | scripts/rehearse.sh | IMPLEMENTED — EXTERNAL VERIFICATION PENDING: rehearsed on this computer, prices looked up (13, 14) | Provider account, domain, e-mail sender, Google client |
| REL-017 | P1 | Monitoring, backups, recovery | 10 s until a frozen database is noticed; restore checks counts | api, scripts, docs | none | Contents compared after a restore, disk and age checks, recovery times measured | Restore gives the same contents, times written down | rehearsal | IMPLEMENTED — EXTERNAL VERIFICATION PENDING: contents compared, outages rehearsed (15) | A place outside the server for the copies |
| REL-018 | P1 | Security and privacy | No open finding of high priority | api, web, docs | REL-005, REL-010 | Review the new endpoints, words for learners | No learner's words in logs | tests, review | PASS for our own review; no outside expert (16) | Lawyer for the final terms |
| REL-019 | P2 | Beta package | None | docs/beta | none | Instructions, tasks, questions, bug form | Ready to hand out | read through | Material ready; BLOCKED on people (17) | 10 to 20 students |
| REL-020 | P2 | README and portfolio text | Present, no walk-through of feedback | README, docs | all | Pictures, diagram, limits, short project text | Every claim has evidence | read through | PASS | – |
| REL-021 | P0 | Everything once more in a new clone | docs/audit/09 | all | all | 40-step list of the brief | Every step named with its result | new clone | PASS: 40 steps, three faults found and mended on the way (19) | – |

## Where the work stands

- 28 December: audit kept safe, checklist written, 180 held-out cases labelled and committed before any rule was changed.
- Feedback rebuilt on a concept layer (rules 12). Four sets of cases, each labelled before its first run: praise deserved in 145 of 166 cases (87%); at least 95% on two of the four sets, not in general. One of 364 wrong statements still gets partial praise, a known exception.
- The interviewer asks about the learner's own words, in all three engines, with the fixed rules as fallback.
- 29 December: the 11 earlier repairs proven on the old and the new version; dashboard, search, topics and practice room mended (one of them lost work on leaving, BUG-014); time zones; a second step for administrators; content read again, and four tests added where wrong solutions passed.
- Then recording, phones, three browsers, speed, accessibility by keyboard, hosting and its costs, backups that compare contents, security, a beta package, set-up with one command, README.
- The final regression found two more: a wrong reason for a suggested chapter (BUG-022), and a stop of `pnpm dev` that hung about once in thirty (BUG-023).

## Every fault found in this work

Reports have the details. The audit's own eleven are in [docs/audit/20](../audit/20_BUG_REGISTER_AND_FIXES.md) and [01](01_PREVIOUS_AUDIT_VERIFICATION.md).

| ID | Priority | What happened | Report | Status |
|---|---|---|---|---|
| BUG-012 | P3 | Eight data files would have failed the format check on GitHub | 01 | FIXED AND VERIFIED |
| BUG-013 | P2 | A sentence before a pause ended up to 10 s late in the replay | 08 | FIXED AND VERIFIED |
| BUG-014 | P1 | Leaving the practice room and coming straight back showed old work, and typing there replaced the newer | 06 | FIXED AND VERIFIED |
| BUG-015 | P2 | A right sentence with "because then" was warned about | 06 | FIXED AND VERIFIED |
| BUG-016 | P2 | "Getting started" replaced a time zone the learner had chosen | 01 | FIXED AND VERIFIED |
| BUG-017 | P3 | UTC could not be chosen again | 01 | FIXED AND VERIFIED |
| BUG-018 | P1 | After going back a version, learners with a mock interview could not open their history | 15 | FIXED AND VERIFIED |
| BUG-019 | P1 | One long, repeated note could keep the server busy for minutes | 16 | FIXED AND VERIFIED |
| BUG-020 | P2 | The beginning of the interviewer's question was out of sight on a laptop | 04 | FIXED AND VERIFIED |
| BUG-021 | P3 | The exercise on costs did not fit 23 of 30 problems | 02 | FIXED AND VERIFIED |
| BUG-022 | P3 | "Course 1, because it comes after Course 3", for somebody who skipped ahead | 19 | FIXED AND VERIFIED |
| BUG-023 | P3 | Ctrl-C on `pnpm dev` could leave the API running, with its port taken | 18 | FIXED AND VERIFIED |
| No number | P2 | Recording could start before the earlier consent was known; a muted microphone recorded silence without a word; "Saving…" for ever without a connection; learner code could take 4 GB; a press missed its button because the page moved | 08, 10, 11 | FIXED AND VERIFIED |

## If somebody goes on from here

1. [20_REMAINING_BLOCKERS.md](20_REMAINING_BLOCKERS.md): what is left, and who can do it. Nearly all of it needs a person, a device or an account.
2. Before any change to the feedback's rules: write and commit unseen cases first ([03](03_FEEDBACK_EVALUATION.md)).
3. Before any new version on a server: `scripts/rehearse.sh` with `BACK_TO` set to the version before.
