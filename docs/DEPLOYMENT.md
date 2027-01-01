# Deployment

How to put the website online with a domain and paid servers. **This has not been done**: only a demo on free hosting is online ([HOSTING.md](HOSTING.md)). Every step here needs the owner's approval first: no account, domain or paid plan may be made without it. `LAUNCH_CHECKLIST.md` says what must be true before real learners may come in.

## The parts

| Part | What runs it | From this repository |
|---|---|---|
| Website | A static host with a CDN, such as Cloudflare Pages | `scripts/build-site.sh` |
| API | A container host | `infra/Dockerfile` |
| Worker: recordings, feedback, copies of data, deleting files | The same host, the same image, the command `worker` | `infra/Dockerfile` |
| Database | Managed Postgres 18 | migrations in the image |
| Recordings and clips | A private S3-compatible bucket | |
| E-mail | Any e-mail service that offers SMTP | |

**One domain for both.** The website and the API must be under one domain of yours, such as `www.example.com` and `api.example.com`. The free addresses that hosts give out (`something.pages.dev` and `something.fly.dev`) are two sites to a browser, which then does not send the sign-in cookie: nobody could stay signed in. So even staging needs the domain. (Without a domain, the website and the API have to share a single address: `HOSTING.md` does that on a free host, and `SHARING.md` from your own computer.)

Staging and production share nothing: each has its own database, bucket, keys and website build.

## Rehearse it first

```bash
bash scripts/rehearse.sh
```

This builds the image and the site and runs everything on your own computer behind https, with the settings of `infra/env/staging.env.example`. It goes through the steps below, uses the site from outside, practises and records in Chrome, freezes the database, and builds a lost database again from an encrypted backup. It also checks what a visitor hears with sound on, with the switch turned off, and with `AUDIO_PUBLIC=false`. It takes about three minutes and needs Docker and Chrome. The bucket and the e-mail server are stand-ins, so it says nothing about a real provider's. With `--keep` it stays open to look at.

To rehearse going back as well, name the version that is online now. Its image then takes over the database that the new one has written to:

```bash
BACK_TO=<commit> bash scripts/rehearse.sh
```

Add `BACK_DB=0016` when that version is from before 24 December 2026 (see "Going back" below).

## The first time

1. **Database.** Create it in the same region as the container host. Copy the *direct* address, not the pooled one, and end it with `?sslmode=require`. The worker asks for new jobs every second, so a database that sleeps when idle never will: choose the plan with that in mind.
2. **Bucket.** Create it private, and leave every form of public access off. Make a key that can read, write and delete in this bucket only. No CORS rules are needed: the browser only plays or downloads files from it. Leave versioning off, or files that learners delete would be kept.
3. **E-mail.** Let the service send for your domain, which means adding the DNS records it asks for. Take the SMTP name, user and password.
4. **API.** Build the image and give it to the host in the way the host asks:

   ```bash
   docker build -f infra/Dockerfile --build-arg SOURCE_COMMIT="$(git rev-parse HEAD)" -t thinktrace-api .
   ```

   Most hosts run on Intel and AMD processors. On a Mac with Apple silicon, add `--platform linux/amd64`, or let the host build it.

   The host needs to know:
   - the port, 8080, and the health check, `GET /health`. The check has to send the API's own name as `Host`, since the API refuses other names;
   - the settings in `infra/env/staging.env.example` or `production.env.example`, typed into the host's own secret store. Never fill in the file itself;
   - at least 512 MB of memory for each container. This is a guess to start from: measure it there.
5. **Tables and content.** Run these once in the image, with the same settings:

   ```bash
   thinktrace-api db upgrade
   ```

   ```bash
   thinktrace-api import-content --activate
   ```

   ```bash
   thinktrace-api create-admin --email you@example.com
   ```

   Once the website is up, sign in and open `/admin` at once: it asks you to set up an authenticator app. Until you do, anybody with the password could ([SECURITY.md](SECURITY.md)).
6. **Worker.** Run the same image with the command `worker`. Exactly one is enough. On staging, `WORKER_IN_API=true` lets the API do its work, so one container will do.
7. **Check it.** This signs in to the e-mail server, stores and deletes a test file, and makes sure that strangers cannot read the bucket. It must not say `FAIL`:

   ```bash
   thinktrace-api preflight
   ```
8. **Website.** Build it with the addresses of this environment, and upload the folder:

   ```bash
   VITE_API_BASE_URL=https://api.example.com VITE_MEDIA_ORIGINS=https://address-of-the-bucket bash scripts/build-site.sh
   ```

   The bucket's address is the start of the links that the API gives out: `S3_ENDPOINT`, without the bucket's name. For staging, add `VITE_HIDE_FROM_SEARCH=true`.
9. **The proxy.** Open the site and read the API's log. If it says "a proxy is not listed in TRUSTED_PROXIES", set `TRUSTED_PROXIES` to the host's range of proxy addresses, from its documentation. Until then all visitors share one sign-in limit. If a CDN also stands in front of the API, its addresses belong in the list too.
10. **Clips**, if visitors are to hear the lessons. From the computer that has them, with `STORAGE_BACKEND=s3` and the `S3_` settings in the shell: `thinktrace-api upload-audio`. This puts licensed audio on somebody else's server, so settle the open points in [OWNER_DECISIONS.md](OWNER_DECISIONS.md), 3, first. `AUDIO_PUBLIC` is on in both templates: with the clips there, every visitor hears them. Set it to `false` for a text-only site.

**Speech to text** (decision D4) is off. To offer it, build the worker's image with `--build-arg SPEECH=1` and put the model's files on a disk the worker can read, with `SPEECH_MODEL` set to that folder. The image never holds the model, and nothing downloads it by itself. `preflight` in the worker says whether it loads. Expect to need more memory and processor time, and measure before switching it on.

## Every new version

1. All checks on GitHub pass, and `scripts/rehearse.sh` works.
2. Make a backup.
3. Run `thinktrace-api db upgrade` from the new image, before the new version starts. Most hosts call this a release or pre-deploy command. If it fails, do not go on: the old version is still running.
4. Start the new API and worker, then upload the website.
5. Run `thinktrace-api preflight`.

For a moment the old version runs on the new tables. So a migration may add things, but may remove or rename one only in a later version, when nothing uses it any more.

**Going back:** start the previous image and upload the previous website. Leave the database as it is. `db downgrade` deletes data, so it is not a way back.

One exception: to go back to a version from before 24 December 2026, whose database is revision 0016, first run `thinktrace-api db downgrade 0016 --yes` from the *new* image, with the API and worker stopped. That version cannot read a session set to "Speak and type" and would answer that learner's history with an error. The step deletes nothing a learner made: "Speak and type" becomes "speak", and "Not checked" becomes "Not observed".

Version 0.9.0 as it was on 28 December 2026 (`668ed9d`) needs no such step: it runs on today's tables as they are. So that this stays true, a new choice for a session gets a column of its own and never a new key in `practice_sessions.settings`, which older versions refuse to read. `BACK_TO=668ed9d bash scripts/rehearse.sh` checks it with a real mock interview.

**New content** needs no new tables: deploy the image, run `import-content`, look at the release in the admin pages, and activate it there.

**The website's files.** `_headers` gives the security policies, and tells browsers to keep files with a hash in their name. The `404.html` in each folder of files stops the host from answering a missing script with the app's page. `SECURITY.md` says what a host that does not read `_headers` needs.

## Watching it

- **Uptime:** have a service ask for `https://api.example.com/health` every minute or so, and send you an e-mail when it fails. It answers 503 when the database is gone. Watch the website's own address too.
- **The worker:** have the same service ask for `https://api.example.com/health/worker`, as a second check. The worker has no address of its own, so it leaves a sign of life in the database every minute. This answers 503 when none came for 4 minutes (`stopped`), or when a job has been due for an hour (`stuck`). If the worker stops, recordings stay unfinished and deleted files stay in the bucket. Do not let the host restart the API because of this check. The admin page **Overview** shows the same.
- **Everything learners need:** ask for `https://api.example.com/health/ready` right after each new version, and every five minutes or so. It answers 200 only when the tables fit this version, a content release is active and the bucket answers, and says which of them is missing. It is not for the host's own health check: a restart repairs none of these.
- **Files:** the worker looks at the bucket every five minutes, and at the room on its disk. When the bucket does not answer, or less than 500 MB is left, it logs an error, which is e-mailed.
- **Errors:** set `ALERT_EMAIL` to your address for both the API and the worker. The first error is e-mailed at once, and later ones are gathered into at most one e-mail an hour. It goes through the same mail server as everything else, so it cannot tell you that the mail server is down.
- **Logs** are one JSON object a line, without answers, passwords or visitors' addresses. (The warning about `TRUSTED_PROXIES` names one address, normally the proxy's.) Errors have `"level": "ERROR"`.
- **Speed and memory:** the admin page **Overview** shows the last hour: how many answers, how many failed, how long half and 95 of 100 took, and the memory in use out of what the container may have. Each API process counts for itself and starts again with it. For longer, search the log: every request has `duration_ms`.
- **Something that hangs** is ended after 30 seconds (90 for passwords) and logged as `a request took too long`, which is e-mailed too.
- **Before the first learner:** measure on the real host, since every number so far comes from one Mac. The API does not compress its answers. If the host's proxy does not either, the list of lessons is about 40 kB.

## Backups

Two kinds, because each covers what the other does not:

| | What it is for | How |
|---|---|---|
| The provider's own | Going back to a moment before a mistake | Turn it on and choose how far back. At Neon, for example, the limit is 6 hours on the free plan and 7 or 30 days on the paid ones (checked 19 December 2026) |
| A copy of your own | The provider, or your account there, is gone | `scripts/backup.sh daily`, every day once learners are there, and `make` before every new version |

Make a password for the copies once, and keep it apart from them, for example in a password manager. Without it nobody can open them, you included:

```bash
openssl rand -base64 32 > ~/thinktrace-backup-key
```

```bash
DATABASE_URL="..." BACKUP_KEY_FILE=~/thinktrace-backup-key BACKUP_DIR=/private/place bash scripts/backup.sh daily
```

This makes an encrypted copy, restores it into a throwaway database, compares every table's rows and contents with the original, and deletes copies older than 30 days. It ends with an error if any of that goes wrong. Let the computer's own scheduler (`cron`, `launchd`, a systemd timer) start it, on a computer that is not the server. A backup that silently stopped is the usual way to have none: give `BACKUP_PING_URL` the address of a service that e-mails you when the daily visit does not come.

**What can be lost, and how long it takes.** With a daily copy, at most a day of practice; with the provider's own backup, minutes. Getting a site back from a copy took under a minute in the rehearsal with a small database. With real data and a real host, count on an hour, most of it for a person to notice and decide.

**How long.** The privacy notice promises at most 30 days (`BACKUP_DAYS` in `apps/web/src/lib/siteFacts.ts`): 7 days for the provider's and 30 for your own copies fit that. `daily` deletes your old copies; `make` alone does not. Something that a learner deletes stays in backups until then.

**What is not in them.** The bucket. The clips can be uploaded again. Learners' recordings cannot: if the bucket is lost, they are too. Keeping a second copy would also keep what learners delete, so the suggestion is to accept this and say so in the privacy notice.

### Practise a restore

Before launch, then every three months:

```bash
bash scripts/backup.sh practise .local/backups/<file>.dump
```

It restores into an empty database that it then throws away, and compares every table's rows, a sum over everything in them, and the revision with what was backed up. `daily` does the same each time.

### A real restore

1. Stop the API and the worker, so that nothing new is written.
2. If only some data is wrong, go back with the provider's own backup, into a *new* database. Otherwise create an empty one, take the copy out with `bash scripts/backup.sh open <copy> <folder>`, and run `pg_restore --no-owner --exit-on-error -d <address> <folder>/dump`.
3. **Delete again what learners deleted.** Anyone who deleted their account after the backup is back in it. If the old database can still be read, list the users that are in the new one and not in the old one, and delete them before anybody can sign in. If it cannot, the log entries `account.deleted` say how many there were, but by design not who.
4. Point `DATABASE_URL` at the new database, run `db upgrade` and `preflight`, and start the API and the worker.
5. Recordings whose files were deleted since the backup are listed but do not play.

## Secrets

They live in the host's secret store and nowhere else. To change one:

| Secret | What happens |
|---|---|
| `SESSION_SECRET` | Open pages must be reloaded. Sign-in limits start again. Authenticator apps give wrong codes: open the admin pages with a recovery code, turn the second step off and set it up again |
| `GOOGLE_CLIENT_SECRET` | Add a second secret in the Google Cloud console, set it, restart the API, try it, then delete the old one there. Nobody is signed out |
| `DATABASE_URL`, `S3_*`, `SMTP_*` | Make the new one, set it, restart the API and the worker, run `preflight`, then delete the old one |
