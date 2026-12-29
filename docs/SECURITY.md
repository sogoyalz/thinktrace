# Security and privacy

How ThinkTrace protects learners and their data, what it is held to, and what is still open. Written in step 21, for a site that is not deployed yet.

To report a problem, use GitHub's private form rather than a public issue. [The security policy](../.github/SECURITY.md) says how.

## What is protected, and from whom

| What could go wrong | What stands in the way |
|---|---|
| Someone guesses a password | argon2id hashes, 5 tries a minute per address and per e-mail, the same answer and the same time for an unknown e-mail |
| Someone steals a sign-in | The cookie is HttpOnly, SameSite=Lax and, over https, `__Host-` and Secure. Only a hash is stored. Learners see their sign-ins and can end them |
| Someone has an administrator's password | The admin pages also need a code from the administrator's phone. See "The second step for administrators" |
| Someone at an open computer moves the account to their own address | It needs the password, the old address is told at once, and a new password stops the change |
| Someone gets in through Google with an address that is not theirs | Accounts are found by Google's number for the person, not by the address. An address that already has an account needs that account's password once. See "Signing in with Google" |
| Another site acts as the learner | A signed CSRF token on every change, an origin check, and one allowed origin for CORS |
| A learner reads someone else's data | Every query is limited to the signed-in user; someone else's id answers 404, like one that does not exist |
| A script is slipped into a page | React escapes text, and the page policy below refuses inline scripts and scripts from other sites |
| Learners' code reaches out | It runs only in the browser, in a worker with a policy of its own that allows this site's files and nothing else |
| Recordings leak | The storage is private; each play or download gets a link that soon expires, given only to the owner |
| Somebody finds a copy of the database | `scripts/backup.sh` encrypts copies when `BACKUP_KEY_FILE` is set. Passwords are hashes in it, but addresses and answers are readable without the encryption |
| Someone floods the site | The limits below. They do not replace a host's protection against large attacks |
| A package has a known problem | The dependency audit below |

Admins cannot see learners' answers, code or recordings in the admin pages. Whoever runs the database and the storage can.

## Text that cannot be stored

PostgreSQL refuses null characters and halves of surrogate pairs, and a learner's program can print both. `text_safety.py` replaces them in every JSON body, and refuses them in names, addresses and passwords. Whatever else the database refuses answers 422, not 500, so no browser sends it for ever. When the server will not take an event, the browser finds it, saves everything before it, and lets the learner end the session without it (`session.events_lost`).

## Headers

**Pages and files** (`apps/web/vite-plugins/securityHeaders.ts`). The development and preview servers send them. The build writes them to `dist/_headers`.

| Header | Pages | Workers (`/workers/*`) |
|---|---|---|
| `script-src` | `'self'` | `'self' 'wasm-unsafe-eval'`: Python is WebAssembly |
| `connect-src` | `'self'` and the API | `'self'` only: not even the API |
| `media-src` | `'self'`, `blob:`, the API, `VITE_MEDIA_ORIGINS` | none |
| `style-src` | `'self' 'unsafe-inline'`: the code editor writes its own styles | none |
| `frame-ancestors`, `base-uri` | `'none'` | `'none'` |

Everything else is `'none'` by default. All files also get `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Cross-Origin-Opener-Policy` and `Cross-Origin-Resource-Policy: same-origin`, a `Permissions-Policy` that leaves only the microphone, and HSTS when the API is on https.

**Hosting.** Cloudflare Pages reads `dist/_headers` as it is. Any other host has to be set up to send the same headers, **with the worker policy instead of the page policy on `/workers/*`**. Without it, learners' code could load scripts from other sites. If sound comes straight from a bucket, set `VITE_MEDIA_ORIGINS` to its address when building.

**The API** (`middleware.py`) serves no pages: its policy is `default-src 'none'`. Answers are `no-store` unless a route says otherwise, and `Cross-Origin-Resource-Policy` is `same-origin`, except for sound, which the player on the web app's origin has to load.

**Checks:** `vite-plugins/securityHeaders.test.ts` and `tests/test_middleware.py` read the headers. `e2e/security.spec.ts` tries to get out of the worker in a real browser, with and without the policy, and opens the built site. `e2e/accessibility.spec.ts` fails if any page breaks its own policy.

## Things that hang

A request is given up after 30 seconds of work, 90 for passwords, and answered with an error that says to try again (`DeadlineMiddleware`). The clock starts when the whole request has arrived, so a slow connection is not cut off. Before 29 December 2026 a database that froze held every page that needed it until it came back. `scripts/rehearse.sh` freezes the real one and watches.

A request that computes is another matter: giving up on it does not stop the work. The longest texts that the feedback and the interviewer read, 20,000 characters of notes or an answer and 64 kB of code, are therefore read in under a second whatever they say. Until 29 December 2026 a note that repeated “n squared” to its limit took minutes, and slowed everybody's pages (BUG-019). `test_the_longest_note_does_not_keep_the_server_busy` watches the kind of note that did it.

## Limits

Counted in Postgres in fixed windows, under a keyed hash of the address, e-mail or user. An IPv6 address counts as its /64 network, because one line has all of them to choose from. Answers are 429 with `Retry-After`.

| What | Limit |
|---|---|
| Sign in | 5 a minute per address, 5 a minute per e-mail |
| Create an account | 3 an hour per address |
| Ask for a password reset | 3 an hour per e-mail, 10 an hour per address |
| Continue with Google | 10 starts and 10 returns a minute per address. The password asked for when connecting counts as signing in, and a new account as any other |
| Use an e-mailed link | 10 a minute per address |
| Confirmation e-mails | 3 an hour per user |
| Codes for the second step | 5 a minute and 50 a day per administrator |
| Delete the account (password tries) | 5 an hour per user |
| Ask to change the e-mail address (password tries) | 5 an hour per user |
| Copies of the data | 5 a day per user, one at a time |
| Reports about a clip | 20 an hour per user |
| Any change by a signed-in user | 600 a minute per user |
| Request body | 1 MB; recording parts have their own limit |
| Recordings | `RECORDING_QUOTA_MB` per user, 30 minutes each |
| Speech to text | `TRANSCRIPTION_MINUTES_PER_DAY` per user |
| New practice sessions | 200 a day per user, and `MAX_OPEN_SESSIONS` (20) open at once |
| Saved answers | 1,000 a day per user |
| One practice session | `SESSION_MAX_EVENTS` (20,000) events and `SESSION_QUOTA_MB` (20) |
| All of a learner's sessions | `PRACTICE_QUOTA_MB` (200) |

**Storage limits** are checked while the learner's row is locked, so requests sent together cannot pass a limit that each alone would respect. The batch that ends a session may go up to 400 events and 2 MB over: otherwise a full session could never end. The sizes are those of the events as JSON; the database also keeps each version of the code and each run a second time, so plan for about twice as much.

**Review in step 21:** copies of the data and changes in general had no limit, and now do. Reading has none: the pages are cheap and mostly public, and the host should limit floods. Behind a proxy, `TRUSTED_PROXIES` has to list the proxy's address, or every visitor shares one address and one limit; the API logs a warning when it does not. It refuses `*`: then anybody could make up addresses and get around the limits.

## The second step for administrators

An administrator can change things for everybody, so a password (or Google) is not enough. Every route under `/admin` also asks for a code from an authenticator app, given in this browser in the last 12 hours (`viewer.require_admin`, `auth/second_step.py`).

- **Codes** follow the open standard for such apps (TOTP, RFC 6238), through the `pyotp` library. One earlier or later is taken too, because clocks differ. Each works once: the database remembers the last one, in a single statement, so of two requests with the same code one is refused.
- **The app's key is not stored.** It is made from `SESSION_SECRET` and a random value in the database. A copy of the database alone gives no codes.
- **Recovery codes:** ten, shown once, each good for one time, kept as hashes. Making new ones ends the old ones.
- **Setting it up** takes the password again, and never replaces one that is on: that takes a code. A password reset does not turn it off, so whoever reads an administrator's e-mail still needs the phone.
- **Where it is required:** in staging and production. `ADMIN_SECOND_STEP=false` turns that off, and `true` turns it on locally. Whoever has set it up is asked in any case.
- **Lost phone:** use a recovery code, turn the second step off in Settings, and set it up again. **Lost codes as well:** `thinktrace-api reset-second-step --email you@example.com` on the server. It turns the step off and ends every sign-in of that account. There is no way to do this over the web.
- **The security log** has every wrong code, every recovery code used, and every time it was turned on or off.

**What it does not do.** Codes can be typed into a false page that passes them on at once; passkeys would stop that, and codes do not. It protects the admin routes and not the administrator's own practice. Until an administrator has set it up, whoever has the password can do so first: set it up right after `create-admin`.

**Checks:** `tests/test_second_step.py`, a test that tries every admin route without the code, and `e2e/second-step.spec.ts`, which works the codes out by itself.

## Signing in with Google

Off until the API has both keys. It follows OpenID Connect, with the code flow and PKCE (`auth/google.py`, `routers/google.py`).

1. The website asks the API for the address at Google. The API makes three random values (state, nonce and PKCE verifier) and leaves them in a signed cookie that lasts 10 minutes and that scripts cannot read.
2. Google sends the browser back to the API with a code. The API goes on only if this browser has the cookie and the state fits, and it drops the cookie at once, so each try works once. A link from a stranger does nothing.
3. The API swaps the code at Google, over https, with the client secret. The secret never reaches the browser, and the request follows no redirects.
4. It checks what Google says: written by Google, for this app, not expired, with this sign-in's nonce, and an address that Google has confirmed. Anything else ends at the sign-in page, with a reason in plain words. The log says which check failed, without the code, the token or the person.
5. The person then gets the same session cookie as with a password.

**Who gets which account.** Google's number for the person decides (`google_accounts`). Somebody new first agrees to the terms; nothing is stored before that. If the address already has an account, its password is asked for once, and its owner gets an e-mail. Closed and invite-only sign-up hold for Google too.

**Addresses.** Only when Google runs the mailbox (gmail.com, or a company's or school's own domain at Google) does a new account count as confirmed. For any other address Google only knows that it was the person's once, so the usual e-mail is sent.

**Accounts without a password.** Deleting the account or changing its address then needs a sign-in from the last 10 minutes (`auth/confirm.py`). A password reset gives such an account a password as well.

**After a break-in.** A new password also disconnects Google when there was an old password, or when the address had never been confirmed: a stranger may have connected their own Google account. The owner connects theirs again with the new password.

**What is kept:** Google's number, next to the user. The key to the profile that Google sends along is dropped, and no lasting access is asked for. The signature of the ID token is not checked, because it comes straight from Google over https in answer to our own request; [Google's documentation](https://developers.google.com/identity/openid-connect/openid-connect) allows that.

**Status: tried with the stand-in only.** Nobody has written down a sign-in with a real Google account yet ([MANUAL_TESTING.md](MANUAL_TESTING.md), section 6). Without the two keys the button is not there, and signing in with a password does not depend on Google.

**Who can take access away.** Learners end their own sign-ins in Settings. An admin can suspend an account, which ends its sign-ins at once. Whoever owns the project at Google can delete the client or its secret, which stops Google sign-in for everybody; accounts with a password carry on, and the others get one with a password reset.

**Checks:** `tests/test_google_api.py` and `e2e/google.spec.ts` use a stand-in for Google (`tests/google_server.py`) and try forged, expired, changed, reused and stolen replies. The stand-in can only be on the same computer, and staging and production refuse to start with it. Neither can say whether the real keys are right: the owner tries that by hand ([MANUAL_TESTING.md](MANUAL_TESTING.md)).

## Privacy

**A copy of the data** (`privacy/export.py`). Settings makes a ZIP file with `data.json`, a `README.txt` and, if wanted, the sound. A job builds it. It can be downloaded for 24 hours by the signed-in owner, and the file is then deleted. `SECTIONS` lists every table that holds a learner's data, and `NOT_EXPORTED` says why any other table is left out. A test compares both with the database, so a new table cannot be forgotten.

**Deleting the account** (`privacy/deletion.py`) asks for the password, or for a fresh sign-in with Google when there is none. In one transaction it deletes the user, every row they own, their waiting jobs, and their entries in the security log. A job then deletes their files. What stays:
- one log entry, `account.deleted`, without whose it was;
- what an admin did to the account, without naming it;
- for up to 7 days, the finished jobs that deleted the files. They hold the user's random id;
- for about a day, rate-limit counts under a keyed hash;
- backups, for as long as they are kept. The privacy notice promises at most 30 days. Restoring one brings deleted accounts back, so `DEPLOYMENT.md` says how to delete them again.

**How long things are kept** (`privacy/housekeeping.py`, run by the worker every few minutes): recordings as long as the learner chose (until deleted, or 30, 90, 180 or 365 days), copies 24 hours, ended sign-ins and used e-mail links 30 days, sign-ins and failed tries in the security log `SIGNIN_LOG_DAYS` (90), and the rest of that log `ADMIN_LOG_DAYS` (365). The privacy notice names these times, and a test compares them with the defaults. The worker has to be running for any of this to happen.

**Where each kind of data is, and what ends it**

| Data | Where | Who can read it | Kept | What deletes it | In backups |
| --- | --- | --- | --- | --- | --- |
| Pieces of a recording being sent | The browser (IndexedDB), then storage under `recordings/<user>/<recording>/chunks/` | Its learner | Until the recording is joined | `recordings/finalize.py`; in the browser, once the server has them | Rows, not files |
| A recording | Storage, `recordings/<user>/<recording>/` | Its learner, through a link that lasts at most an hour | As long as the learner chose | `recordings/remove.py`; deleting the session or account | Row, not file |
| Its text and corrections | Database | Its learner | As long as the recording | Goes with the recording | Yes |
| Feedback that quotes the text | Database | Its learner | As long as the session | `speech/service.py` drops it with the recording, then makes it again from what is left | Yes |
| Notes, code, runs, answers | Database | Its learner | As long as the account | Deleting the session or account | Yes |
| A copy of the data | Storage, `exports/<user>/` | Its learner | 24 hours | A job queued when the copy is made | Row, not file |
| Work not sent yet | The browser only | Whoever uses that browser | Until it is sent | Signing out, if the learner agrees; deleting the account | No |

**Files that arrive late.** A job that ran out of time can still be storing a file while its recording is deleted. So a folder whose owner is gone is deleted twice: at once, and again two hours later, which is longer than any job that stores files may run. Until then such a file has no row, so nobody can get a link to it.

**Feedback made while words are deleted.** The job that makes feedback reads the words again, holding the session's row, just before it stores the result. If they changed, it starts over.

**What the interviewer reads.** In a mock interview the notes typed so far, and the text of a recording once there is one, are read on the server to choose the next question (`simulator/listen.py`). They go to no other company, nothing new is stored but the question that was asked, and no log contains them.

**In the browser** (`features/account/deviceData.ts`). Two small notes keep the pages from moving while they load: `thinktrace.shell` (signed in or not) and `thinktrace.agreed-to-recording.<user>`. Neither allows anything; both go when the account's data is cleared. Some work exists only there: answers to chapter exercises, answers not saved yet, and anything still being sent. Signing out looks for it. If there is any, the learner chooses to delete it, keep it or stay signed in. Otherwise everything the account left is cleared. Deleting the account clears it without asking. Other people's work in the same browser is left alone.

## In a deployment

- **Settings:** the API refuses to start in staging or production without https addresses, a long secret, a bucket and an e-mail server (`config.py`). `thinktrace-api preflight` then tries them, and fails if a stranger can read the bucket.
- **The image** (`infra/Dockerfile`) runs as a user without rights and cannot change its own code. `.dockerignore` lists the only files that get in, so recordings and `.env` cannot. The base images are pinned to exact contents.
- **Passwords** are checked four at a time in each process, because each check takes 64 MB on purpose. A flood of sign-ins waits instead of using up the memory.
- **The first admin** is made on the server. `create-admin` promotes an account that exists only when its address has been confirmed: anybody could have signed up with it.
- **E-mail** to an address that nobody has confirmed does not repeat the name typed at sign-up, which could be a stranger's advertisement. E-mail goes out only over an encrypted connection to a server whose certificate is valid. The password is never sent otherwise.

## Dependencies

`bash scripts/audit-deps.sh` looks up every Python and JavaScript package in public lists of known problems. `.github/workflows/dependency-audit.yml` runs it when packages change and every Monday. The workflow needs no secrets and can only read the code, and its actions are pinned to commits.

On 23 December 2026 the Python packages (74 for the audio tools, 115 for the API with its development tools) had no known problems. JavaScript had two, reviewed and listed in `pnpm-workspace.yaml`:

| Advisory | Package | Why it does not apply |
|---|---|---|
| GHSA-hrxw-jjj6-2g2j (high) | dompurify 3.4.17, inside monaco-editor 0.58.0 | Needs the option `SAFE_FOR_TEMPLATES`, which neither the editor nor this site uses |
| GHSA-qm7q-q8h9-jg8q (moderate) | the same | the same |

The editor ships its own copy of that library, so it cannot be replaced from outside. 0.58.0 was still the newest editor on 22 December 2026. Look again when it is upgraded.

## Known limits

- No outside expert has tested the site.
- A sign-in lasts `SESSION_DAYS` (30) from its last use, with no longest time: whoever comes back every month stays signed in. Learners can end it in Settings, and a new password ends all of them.
- While maintenance mode is on, nobody but an admin gets further than signing in or up, but new accounts can still be made. Close sign-up as well if that matters.
- A learner can see the hidden tests of a problem: they run in the browser. Nothing depends on them being secret.
- Someone with a learner's open browser can download their data without the password. Deleting the account does need it.
- An account cannot be disconnected from Google in Settings yet. A password reset does it when the account has a password.
- "Sign out everywhere" clears only the browser it is pressed in. Work kept in another browser stays there until someone signs in and out on it.
- Signing out in one tab does not stop a practice session open in another tab from keeping its last edits in the browser.
- Two-step sign-in exists for administrators only. Learners have a password or Google.
- Creating an account says when an address already has one, so someone can ask about 3 addresses an hour from one place. Hiding it would leave people who forgot their account without help. Signing in and asking for a new password do not tell.
- Results of tests come from the learner's browser and can be faked. They are for the learner alone: nothing is ranked, compared or certified.
- The browser's worker is not a sandbox for hostile code ([ARCHITECTURE.md](ARCHITECTURE.md)).
