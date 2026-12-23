# A review of all the code, 23 December 2026

One program read the code of the whole project, looked at each security feature against the code, mended what was wrong and wrote this down. It starts at `898b4d4`, the end of phase 3. Nothing was deployed or published, no recording was made, and no credits were spent.

**In one line:** two ways to lose or keep the wrong data were found and mended, the limits on signing in are harder to get around, and no way was found for one learner to reach another's work.

**No outside expert, learner, screen reader, phone or real microphone was part of this.** The teaching content is as unapproved as before: 0 of 966 items.

## What was read, and what was not

| Part | How |
|---|---|
| The API (`apps/api/thinktrace_api`), with its first migration and the load test | Every line |
| The website (`apps/web`): pages, features, components, libraries, styles, build plugins | Every line, but not the two files that a program writes from the API and the event schema |
| Every browser journey (`apps/web/e2e`) | Every line |
| Content and audio tools (`tools`), `scripts`, `infra`, `.github` | Every line |
| Unit tests: 159 files of the API, the website and the tools | **Only in part:** the ones next to a change, most of the shared helpers, and a search for tests that are skipped, that sleep or that are left on `only`. All of them were run |
| `docs` | The ones that say how things are now. Not the archive, nor the audit of 22 December |
| `content` (480 files), lockfiles, pictures, the event schema with its examples, and two large result files of the audio check | **Not read.** Programs check their form |
| The engineering plan outside the repository | **Not read:** the computer did not allow the file to be opened. The plans in the repository were used |

## Found and mended

"Shown first" is the test that failed before the change and passes after it.

### Heavy

| What was wrong | Mended in | Shown first |
|---|---|---|
| **Words of a deleted recording could stay.** Feedback that was begun before the recording became text, and stored after it, was not deleted with the recording it quotes | `15943c0` | `test_feedback_begun_before_there_were_words_is_deleted_with_them` |
| **Typed work could be lost.** While the browser was still storing an earlier edit, the copy kept for a crash or a reload was wiped, though it held newer text | `a8773db` | `recorder.test.ts`: "keeps a copy of what was typed while an earlier edit was still being stored" |

### Middle

| What was wrong | Mended in | Shown first |
|---|---|---|
| Someone signing in with the old password at the very moment it was being reset, or the account suspended, got in and stayed in | `15d6ae9` | `test_a_sign_in_does_not_outlive_a_change_made_while_the_password_was_checked` |
| The limits on tries counted single IPv6 addresses. One home line has billions of them, so the limits could be walked around. A /64 network now counts as one | `15d6ae9` | `test_addresses_of_one_ipv6_network_share_their_limits` |
| `create-admin` made an admin of any account with that address, also one that a stranger had signed up with and nobody had confirmed | `e566984` | `test_create_admin_does_not_promote_an_address_nobody_confirmed` |
| Many sign-ins at once could use up the server's memory: each check of a password takes 64 MB. Four at a time are checked now | `15d6ae9` | `test_only_a_few_passwords_are_checked_at_once` |
| One recording that the server failed on, every time, kept all later ones from being sent | `28026c0` | `upload.test.ts`: "sends the others when the server fails on one of them" |
| Lists said "No sessions yet", or "No open disputes", when the last page became empty and the pages before it were full | `ac3a2d4` | `HistoryPage.test.tsx`: "goes to the page before when the last session of a page is deleted" |
| Feedback on 23 problems suggested a "does the code match?" drill by a link that gave its answer away (`self-pair-buggy`) | `5c78dac` | `replay.test.tsx`: "links to a drill by its number when its id would give the answer away" |

### Light

| What was wrong | Mended in | Shown first |
|---|---|---|
| Letters outside ASCII in a security token or in the signature of a file link gave an error 500. They are refused now, like any wrong one | `15d6ae9` | `test_a_csrf_token_with_other_letters…`, `test_a_signature_with_other_letters_is_only_wrong` |
| A date in the year 1 gave an error 500 on the dashboard's API | `b248837` | One more case in `test_dashboard_api.py` |
| E-mail to an address nobody had confirmed repeated the name typed at sign-up, so a stranger could send an advertisement through the site | `15d6ae9` | `test_a_link_to_an_address_nobody_confirmed_repeats_no_name` |
| Creating a second account in the same browser left the first one signed in on the server | `15d6ae9` | `test_signing_up_ends_the_sign_in_that_was_there` |
| The address to go back to after signing in could hold a backslash, a tab or a line break. No way was found to use it to leave the site: the router refuses that. It is refused earlier now | `f50b9ce` | Four more cases in `paths.test.ts` |
| Pressing "Check my answer" twice, while a recording was being kept, added a code review finding twice | `94aeb66` | `DrillPage.test.tsx`: "adds what was written once…" |

**One expectation in an old test was changed on purpose:** `test_a_trusted_proxy_says_who_the_visitor_is` wanted the whole IPv6 address and now wants its network.

## Tests

- **The failure on GitHub.** Run 51275423744 of `898b4d4` failed in one browser journey out of 74. The test reloaded the page while its own stand-in for the server was halfway through an answer. With a pause put into it, it failed here 2 of 2 times with GitHub's message, and passed 2 of 2 after the change (`2aa944d`).
- **A unit test that looked once instead of waiting.** The test of the reset page failed in the first full run here: it looked at the address a moment before the page had cleaned it. It waits now (`4bca6fd`), and the four full runs since then passed. 30 runs of that file alone, with the old test, did not bring the failure back, so the cause comes from reading the code, not from a repeat.
- **Who may use what** (`8bd6739`, `tests/test_access.py`). It goes through every route of the API. Without a sign-in all but a written list must refuse. Then a second learner, and an admin, try everything of somebody else's: sessions, answers, recordings, text, findings, copies and sign-ins. All of it is refused. A new route that nobody has thought about fails the test.

## Security, feature by feature

| Feature | What the code does | Verdict |
|---|---|---|
| Passwords and signing in | argon2id; the same answer and time for an unknown address; limits by address and by e-mail | Sound, after the changes above |
| Sessions and cookies | A random token, stored as a hash; HttpOnly, SameSite=Lax, `__Host-` and Secure over https; can be ended one by one | Sound. No longest time: see "Left" |
| Requests from other sites (CSRF) | A signed token on every change, a check of the origin, one allowed origin | Sound |
| Reset and other e-mail links | One use, short life, only a hash is stored, the token stands after the `#` and is taken out of the address | Sound |
| Google | Code flow with PKCE, state and nonce; accounts found by Google's number; a password account needs its password once | Sound **against the stand-in**. Not tried with the real Google |
| Who sees whose data | Every query names the owner; a stranger's id answers 404 | Sound; now tested for every route |
| Admin pages | Each route asks for the role. They show no answers, code or recordings | Sound. No second step at sign-in |
| Limits and input | Counted in the database; sizes and forms checked; learners' text can be stored safely | Sound, after the changes above |
| Files | Private, links that expire, sizes counted, sound checked by ffmpeg which may open no other files | Sound |
| Copy and deletion | A test compares both with the tables | Sound, after the first change above |
| Headers and content policy | Strict for pages, stricter for the worker; tried in a real browser | Sound, as long as the host sends them |
| Learners' code | Only in the browser, in a worker that reaches nothing. No server runs it | Sound; not a sandbox for hostile code |
| Logs | No answers, passwords or addresses of visitors | Sound |
| Secrets | A search of our own through every file and the whole history found only throwaway passwords of local databases. **Gitleaks is not installed on this computer and was not run** | Nothing found |
| Packages | Python: none known. JavaScript: the two of the editor that were accepted before | As before |
| Docker and GitHub | Base images and actions pinned, no root, read-only rights, no secrets needed | Sound |

"Sound" means that this reading found nothing more to mend. It is not a certificate.

## Left, and why

| What | Weight | Why it was left |
|---|---|---|
| No second step at sign-in for admins | Middle | A new feature, and the owner's decision ([SECURITY.md](SECURITY.md)) |
| A sign-in has no longest time: each visit gives it 30 more days | Light | A choice of the owner between safety and comfort. Now written in [SECURITY.md](SECURITY.md) |
| New accounts can be made while maintenance mode is on | Light | Signing in has to work then. Closing sign-up is a switch of its own. Now written down |
| Two admins who take each other's rights at the same moment could leave none | Light | There is one admin. `create-admin` on the server mends it |
| Marking a lesson as not finished and finished again counts its minutes again | Light | It may have been heard again. Only the learner's own numbers change |
| The notice about unsent recordings says "Not connected" also when the server is in trouble | Light | Only wording; it tries again either way |
| Real Google, real host, bucket and mail; phones, screen readers, microphones; learners | Heavy | Needs people |
| Approval of the content, and feedback compared with people | Heavy | Needs people. 0 of 966 items are approved |

One suspicion turned out wrong and changed nothing: that `scripts/backup.sh practise` would call a good copy bad when the host sorts names in another way. It does not.

## Documents put right

- [PHASE_3_REPORT.md](PHASE_3_REPORT.md) and [STATUS.md](STATUS.md) said that phase 3 was not pushed and had not run on GitHub.
- [DEVELOPMENT.md](DEVELOPMENT.md) still described placeholder pages, "Draft" notices and a cleanup missing at sign-out. None of that is so any more.
- [ARCHITECTURE.md](ARCHITECTURE.md) said that the worker sends e-mail. The API does.

## Results

On one Mac (Apple M5), 23 December 2026. The website's checks ran on the last change to the code, `28026c0`; the API and the tools did not change after theirs. After that only documents changed.

| Check | Result |
|---|---|
| Format, lint, types, generated files, notices, build | Clean |
| API tests, with a real database, in six parts at once | 1,227 passed, 1 skipped (it needs the speech model) |
| Website unit tests | 865 passed |
| Content and tool tests | 1,415 passed |
| Browser journeys in Chrome, in five parts at once | 73 passed, 1 skipped (it needs the speech model). This was before the last change (`28026c0`, sending recordings). After it, the journeys for recording, practice, the simulator, accounts and security were run again and passed; the others were not |
| Known problems in packages | None new |
| Speed: 20 learners at once | 95 of 100 answers within 19 ms, no errors in 2,142 requests |
| Speed: largest part of a page visible, simulated slow phone, middle of three runs | 2.5 to 3.6 seconds on five pages. 2.5 is called good, the limit here is 4 |

**Not run:** Safari's engine, on the owner's decision; Firefox, which is not installed; the rehearsal of a deployment (`scripts/rehearse.sh`); Gitleaks. GitHub had not run these changes when this was written.

**Going back** is a revert of the branch. No table changed. The API's answer about a suggested drill has one more field, `position`.
