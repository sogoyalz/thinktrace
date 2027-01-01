# Free hosting

How to put ThinkTrace online for good without paying and without a domain. `DEPLOYMENT.md` is the way with a domain and paid servers. `SHARING.md` is a link that lives only while your computer is on.

**Done.** The demo has been online since 30 December 2026 at https://thinktrace-x34g.onrender.com. It was tried before on one Mac, in a container as small as the free one.

## What runs where

| Part | Where | Free plan |
|---|---|---|
| Website, API and background worker, in one container | [Render](https://render.com), Ohio | 512 MB, a tenth of a processor, 750 hours and 5 GB of traffic a month |
| Database | [Neon](https://neon.com), Ohio | 1 GB, 100 compute hours a month |
| Lesson voices and recordings | A private bucket at Neon | 5 GB stored, 5 GB of traffic a month |

The website and the API share one address, `something.onrender.com`, so signing in works without a domain. Browsers get the voices straight from the bucket, through links that expire.

## What a free host means

- **It sleeps.** After 15 minutes without a visitor, the next one waits about a minute behind Render's waiting page. Do not keep it awake with a pinger: that would use up the database's hours in about 17 days.
- **It is slow.** Signing in takes 4 to 5 seconds, because checking a password is hard work on purpose.
- **It sends no e-mail.** Render's free plan blocks the usual mail ports. The site says so: addresses are not confirmed, and **a forgotten password cannot be reset**.
- **There are no backups** beyond what Neon can undo, the last 6 hours of the database. `scripts/backup.sh` works against it if you want your own.
- **When a month's allowance is used up, the site stops until the next month.** It does not send a bill, as long as no card is on file.
- Render itself says that free services are not meant for production. This is for showing the project.

The limits are from the companies' own pages on 26 December 2026 and can change.

## Put it online

You need about 30 minutes. **If either site asks for a card, stop**: this is meant to work without one.

### 1. Neon: a place for the data

1. In the [Neon console](https://console.neon.tech), create a project named `thinktrace` in **AWS US East (Ohio)**.
2. Open **Object storage** and create a bucket named `thinktrace`. Choose **Private**; it cannot be changed later.
3. Press **Connect**. Two tabs there have the four values that are needed next. Keep the page open, and paste them nowhere but in steps 2 and 3:
   - the connection string, with **Connection pooling off**
   - under **Storage**, `AWS_ENDPOINT_URL_S3`, `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY`

### 2. Your computer: fill it

In the folder that has the lesson voices:

```bash
bash scripts/online.sh
```

It asks for the four values, makes the tables, puts the content in, uploads the voices (300 MB) and checks everything. If it stops halfway, run it again. Then make your own account, **before** you sign up on the site with the same address:

```bash
bash scripts/online.sh --admin you@example.com
```

### 3. Render: start the site

1. Sign up at [Render](https://dashboard.render.com) with GitHub.
2. **New**, then **Blueprint**, and choose this repository. Render reads `render.yaml`.
3. It asks for four values, the same as before:

   | Render asks for | Value |
   |---|---|
   | `DATABASE_URL` | the connection string |
   | `S3_ENDPOINT` | `AWS_ENDPOINT_URL_S3` |
   | `S3_ACCESS_KEY` | `AWS_ACCESS_KEY_ID` |
   | `S3_SECRET_KEY` | `AWS_SECRET_ACCESS_KEY` |

4. **Deploy Blueprint.** The first build takes a while.

### 4. Look at it

- Open the address that Render shows, play a lesson, sign up as somebody new, and finish a short session.
- **Settings of the site**, such as who may sign up, are in the admin pages under **Switches**.
- Check that the site can tell visitors apart, because the limit on guessing passwords counts per visitor. Sign up or in from the computer, and from a phone that is off the Wi-Fi. Then, in Neon's SQL editor:

  ```sql
  select created_at, action, details->>'ip' as visitor from audit_log where action like 'auth.%' order by created_at desc limit 10;
  ```

  The two must have different marks. If they have the same one, everybody shares a single limit: see `client_ip_headers` in `infra/hosting/Caddyfile`.

## When it should not sleep

The same container on a paid plan is enough for a first group of learners: `docs/release/14_HOSTING_COSTS.md` has the prices. What changes:

- At Render, choose an instance that does not sleep. Paid ones may also send e-mail over port 587.
- Use a database that may stay awake: the worker asks it for jobs every second, so the free hours at Neon last about 17 days.
- For e-mail, set `EMAIL_BACKEND=provider`, `EMAIL_FROM`, `SMTP_HOST`, `SMTP_USERNAME`, `SMTP_PASSWORD` and `ALERT_EMAIL`, and `VITE_EMAIL_SERVICE` to the company's name, so that the privacy notice names it. If the database or the files are somewhere else, set `VITE_HOSTING` to a sentence that says who keeps what, in which country. Then build again.

## Later

- **A new version:** press **Manual Deploy** at Render. Pushing to GitHub alone changes nothing online. When the container starts, it brings the database and the content up to date by itself.
- **An older version:** Render can go back to an earlier deploy. The database is not taken back; `DEPLOYMENT.md` says which versions can read it.
- **Sign-in with Google:** at Render, add `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`, and at Google the address `https://YOUR-ADDRESS/api/v1/auth/google/callback`. People who use it need no password.
- **Take it offline:** at Render, **Suspend**. To delete the data as well, delete the project at Neon.
- **The values leaked:** rotate them at Neon, put the new ones in at Render, and run `bash scripts/online.sh --forget`.

## How it is made

`infra/hosting/` has the container: Caddy in front serves the website and passes `/api` and `/health` on to the API, which also runs the worker. `start.sh` takes the site's address from Render. `thinktrace-api serve --prepare` updates the tables when they are behind and imports the content when the database does not know it. The privacy notice names Render and Neon because the build tells it to (`VITE_HOSTING`).

Measured here with a tenth of a processor and 512 MB: 33 to 39 seconds from sleep to the first page, 135 MB of memory, 0.2 to 0.9 seconds for the list of problems.
