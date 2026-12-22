# Security and privacy

How ThinkTrace protects learners and their data, what it is held to, and what is still open. Written in step 21, for a site that is not deployed yet.

To report a problem, write to the owner privately rather than opening a public issue. [The security policy](../.github/SECURITY.md) says how. It needs a public address before launch.

## What is protected, and from whom

| What could go wrong | What stands in the way |
|---|---|
| Someone guesses a password | argon2id hashes, 5 tries a minute per address and per e-mail, the same answer and the same time for an unknown e-mail |
| Someone steals a sign-in | The cookie is HttpOnly, SameSite=Lax and, over https, `__Host-` and Secure. Only a hash is stored. Learners see their sign-ins and can end them |
| Someone at an open computer moves the account to their own address | It needs the password, the old address is told at once, and a new password stops the change |
| Another site acts as the learner | A signed CSRF token on every change, an origin check, and one allowed origin for CORS |
| A learner reads someone else's data | Every query is limited to the signed-in user; someone else's id answers 404, like one that does not exist |
| A script is slipped into a page | React escapes text, and the page policy below refuses inline scripts and scripts from other sites |
| Learners' code reaches out | It runs only in the browser, in a worker with a policy of its own that allows this site's files and nothing else |
| Recordings leak | The storage is private; each play or download gets a link that soon expires, given only to the owner |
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

## Limits

Counted in Postgres in fixed windows, under a keyed hash of the address, e-mail or user. Answers are 429 with `Retry-After`.

| What | Limit |
|---|---|
| Sign in | 5 a minute per address, 5 a minute per e-mail |
| Create an account | 3 an hour per address |
| Ask for a password reset | 3 an hour per e-mail, 10 an hour per address |
| Use an e-mailed link | 10 a minute per address |
| Confirmation e-mails | 3 an hour per user |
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

## Privacy

**A copy of the data** (`privacy/export.py`). Settings makes a ZIP file with `data.json`, a `README.txt` and, if wanted, the sound. A job builds it. It can be downloaded for 24 hours by the signed-in owner, and the file is then deleted. `SECTIONS` lists every table that holds a learner's data, and `NOT_EXPORTED` says why any other table is left out. A test compares both with the database, so a new table cannot be forgotten.

**Deleting the account** (`privacy/deletion.py`) asks for the password. In one transaction it deletes the user, every row they own, their waiting jobs, and their entries in the security log. A job then deletes their files. What stays:
- one log entry, `account.deleted`, without whose it was;
- what an admin did to the account, without naming it;
- for up to 7 days, the finished job that deleted the files. It holds the user's random id;
- for about a day, rate-limit counts under a keyed hash;
- backups, for as long as they are kept. The privacy notice promises at most 30 days. Restoring one brings deleted accounts back, so `DEPLOYMENT.md` says how to delete them again.

**How long things are kept** (`privacy/housekeeping.py`, run by the worker every few minutes): recordings as long as the learner chose (until deleted, or 30, 90, 180 or 365 days), copies 24 hours, ended sign-ins and used e-mail links 30 days, sign-ins and failed tries in the security log `SIGNIN_LOG_DAYS` (90), and the rest of that log `ADMIN_LOG_DAYS` (365). The privacy notice names these times, and a test compares them with the defaults. The worker has to be running for any of this to happen.

**In the browser** (`features/account/deviceData.ts`). Some work exists only there: answers to chapter exercises, answers not saved yet, and anything still being sent. Signing out looks for it. If there is any, the learner chooses to delete it, keep it or stay signed in. Otherwise everything the account left is cleared. Deleting the account clears it without asking. Other people's work in the same browser is left alone.

## In a deployment

- **Settings:** the API refuses to start in staging or production without https addresses, a long secret, a bucket and an e-mail server (`config.py`). `thinktrace-api preflight` then tries them, and fails if a stranger can read the bucket.
- **The image** (`infra/Dockerfile`) runs as a user without rights and cannot change its own code. `.dockerignore` lists the only files that get in, so recordings and `.env` cannot. The base images are pinned to exact contents.
- **E-mail** goes out only over an encrypted connection to a server whose certificate is valid. The password is never sent otherwise.

## Dependencies

`bash scripts/audit-deps.sh` looks up every Python and JavaScript package in public lists of known problems. `.github/workflows/dependency-audit.yml` runs it when packages change and every Monday. The workflow needs no secrets and can only read the code, and its actions are pinned to commits.

On 19 December 2026 the Python packages (74 for the audio tools, 92 for the API) had no known problems. JavaScript had two, reviewed and listed in `pnpm-workspace.yaml`:

| Advisory | Package | Why it does not apply |
|---|---|---|
| GHSA-hrxw-jjj6-2g2j (high) | dompurify 3.4.17, inside monaco-editor 0.58.0 | Needs the option `SAFE_FOR_TEMPLATES`, which neither the editor nor this site uses |
| GHSA-qm7q-q8h9-jg8q (moderate) | the same | the same |

The editor ships its own copy of that library, so it cannot be replaced from outside. 0.58.0 was still the newest editor on 22 December 2026. Look again when it is upgraded.

## Known limits

- No outside expert has tested the site.
- A learner can see the hidden tests of a problem: they run in the browser. Nothing depends on them being secret.
- Someone with a learner's open browser can download their data without the password. Deleting the account does need it.
- "Sign out everywhere" clears only the browser it is pressed in. Work kept in another browser stays there until someone signs in and out on it.
- Signing out in one tab does not stop a practice session open in another tab from keeping its last edits in the browser.
- Two-step sign-in does not exist, for admins either. An admin account rests on one long password. Add it before more than one person runs the site.
- Creating an account says when an address already has one, so someone can ask about 3 addresses an hour from one place. Hiding it would leave people who forgot their account without help. Signing in and asking for a new password do not tell.
- Results of tests come from the learner's browser and can be faked. They are for the learner alone: nothing is ranked, compared or certified.
- The browser's worker is not a sandbox for hostile code ([ARCHITECTURE.md](ARCHITECTURE.md)).
