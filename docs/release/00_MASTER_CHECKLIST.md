# Master checklist: from 0.9.0 towards 1.0

Started 28 December 2026 on `improvement/thinktrace-1.0-readiness`, which begins at the last audit commit `9bc6f8c`. The version stays 0.9.0. Nothing here has been pushed or published.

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
| REL-008 | P1 | Phones and tablets | Emulated only | web | REL-007 | Walk 8 sizes, both directions, repair what breaks | No sideways scrolling, no covered controls | script over all pages, checklist for devices | NOT TESTED | Real iPhone, Android phone, iPad, Windows laptop |
| REL-009 | P1 | Recording and speech-to-text | Synthetic sound only; 6 tests skip without the model | web, api | none | Synthetic fixtures for each condition, own test set-up with the model | Microphone released, nothing lost silently | tests | NOT TESTED | A person with a real microphone |
| REL-010 | P1 | Second step for administrators | docs/audit: password only | api auth, web sign-in | none | One-time codes (RFC 6238), recovery codes, a rescue command | Admin pages closed without the second step; codes work once | tests, journey | FIXED AND VERIFIED with a test authenticator; not yet with a real phone (09) | Owner sets it up for the real account |
| REL-011 | P2 | Accounts still on UTC | BUG-001 repaired new accounts only | web settings, api | none | Ask once when the device says otherwise, never change silently | Shown only when the zones differ and the learner never chose | tests | FIXED AND VERIFIED in tests; journey to be run again (09) | – |
| REL-012 | P1 | Browsers in CI | CI runs Chrome only; Firefox 7 failures, 5 files not run; one lost WebKit click | workflow, e2e | none | Find each cause, run three browsers in CI | Every failure explained by evidence | runs per browser | NOT TESTED | GitHub has to run the new workflow |
| REL-013 | P1 | Speed | LCP 3.1 s and 3.2 s on two pages | web build | none | Measure, then cut what blocks the first paint | LCP at most 2.5 s on the defined profile | Lighthouse, before and after | NOT TESTED | Field data needs real visitors |
| REL-014 | P1 | Accessibility | 82 of 100; screen reader not tried | web | REL-005, REL-007 | axe on the new screens, keyboard journeys | No serious axe finding, every journey by keyboard | journeys | NOT TESTED | A person with VoiceOver or NVDA |
| REL-015 | P1 | One command to set up, start and check | Content import is a separate step | scripts, package.json | none | `pnpm setup`, `dev`, `check`, `test:e2e` | New clone to running site with two commands; a second start harms nothing | new clone | PARTIALLY VERIFIED: works here, new clone comes with REL-021 | – |
| REL-016 | P1 | Hosting, costs, configuration | Production score 60 | infra, docs | none | Compare 3 sizes with today's official prices; check settings at start | Container rehearsed on this computer | scripts/rehearse.sh | NOT TESTED | Provider account, domain, e-mail sender, Google client |
| REL-017 | P1 | Monitoring, backups, recovery | 10 s until a frozen database is noticed; restore checks counts | api, scripts, docs | none | Contents compared after a restore, disk and age checks, recovery times measured | Restore gives the same contents, times written down | rehearsal | NOT TESTED | A place outside the server for the copies |
| REL-018 | P1 | Security and privacy | No open finding of high priority | api, web, docs | REL-005, REL-010 | Review the new endpoints, words for learners | No learner's words in logs | tests, review | NOT TESTED | Lawyer for the final terms |
| REL-019 | P2 | Beta package | None | docs/beta | none | Instructions, tasks, questions, bug form | Ready to hand out | read through | NOT TESTED | 10 to 20 students |
| REL-020 | P2 | README and portfolio text | Present, no walk-through of feedback | README, docs | all | Pictures, diagram, limits, short project text | Every claim has evidence | read through | NOT TESTED | – |
| REL-021 | P0 | Everything once more in a new clone | docs/audit/09 | all | all | 40-step list of the brief | Every step named with its result | new clone | NOT TESTED | – |

## Where the work stands

- 28 December: audit kept safe, checklist written, 180 held-out cases labelled and committed before any rule was changed.
- Feedback rebuilt on a concept layer (rules 12). Four sets of cases, each labelled before its first run: praise deserved in 145 of 166 cases (87%); at least 95% on two of the four sets, not in general. One of 364 wrong statements still gets partial praise, a known exception.
- The interviewer asks about the learner's own words, in all three engines, with the fixed rules as fallback.
- 29 December: the 11 earlier repairs proven on the old and the new version; dashboard, search, topics and practice room mended (one of them lost work on leaving, BUG-014); time zones; a second step for administrators; content read again, and four tests added where wrong solutions passed.

## Next

1. REL-008 phones and tablets, REL-009 recording.
2. REL-012 browsers in CI, REL-013 speed, REL-014 accessibility.
3. REL-016 to REL-020, then REL-021 on the last commit.
