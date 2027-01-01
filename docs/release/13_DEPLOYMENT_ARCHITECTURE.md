# Deployment architecture

29 December 2026, a day before the demo went online on free hosting. **Nothing else is deployed or bought.** The steps are in [DEPLOYMENT.md](../DEPLOYMENT.md) (own domain, separate parts) and [HOSTING.md](../HOSTING.md) (one container, no domain). This report says which shape fits which stage and what was proven. Prices: [14](14_HOSTING_COSTS.md).

## Three stages, one codebase

| | A. Demonstration | B. Beta, 10 to 100 learners | C. Small production, up to about 1,000 |
|---|---|---|---|
| Website, API, worker | One container, `infra/hosting/Dockerfile` | The same container on a machine that does not sleep | Website on a static host; API and worker in a container each, `infra/Dockerfile` |
| Database | Free Postgres that sleeps | Small managed Postgres, always on | Managed Postgres with 1 GB of memory, 7 days of going back |
| Files | Private bucket | Private bucket | Private bucket |
| E-mail | None: no password reset | An e-mail service over SMTP | The same |
| Domain | Not needed | Needed by the e-mail service | Needed |
| Copies of one's own | By hand | `scripts/backup.sh daily` | The same |
| What fails first | The free hours, then the site stops for the month | One machine: a new version means about half a minute without the site | One database: no second one takes over |

No Kubernetes, no queue service, no Redis: the job queue and the limits live in Postgres. Twenty learners at once got their answers in 19 ms for 95 of 100 requests on one Mac (docs/audit), so size C has room before a second API container is worth its price.

**Going from A to B** changes settings, not code. That needed one repair: the container said "sends no e-mail" and "Render, Neon" for good; both are build settings now. **From B to C** the website and the API get two addresses under one domain; the database and the bucket stay.

## What is there

| Needed | Where | Status |
|---|---|---|
| Container images | `infra/Dockerfile`, `infra/hosting/Dockerfile`: pinned bases, no root, read-only file system in the rehearsal | PASS in the rehearsal |
| Settings | `infra/env/staging.env.example`, `production.env.example`, `render.yaml` | PASS |
| Settings checked at the start | `config.py` refuses to start in staging and production without https, a long secret, a bucket, an e-mail server, or with a trusted proxy of `*` | PASS (tests) |
| Settings tried for real | `thinktrace-api preflight`: signs in to the e-mail server, stores and deletes a file, makes sure strangers cannot read it | PASS with stand-ins; real providers NOT TESTED |
| Is it alive | `GET /health` | PASS |
| Can it do its work | `GET /health/ready`: tables fit this version, content active, bucket answers. New | PASS |
| Do jobs run | `GET /health/worker` | PASS |
| Going back | The previous image on the new database, rehearsed with `BACK_TO=<commit>` | PASS |

`/health/ready` treats a database from a *newer* version as fine, because that is what going back looks like, and an older one as "behind".

## External services

Configured means the code and settings exist and were tried with a stand-in. Verified outside means a real account was used. **None was.**

| Service | Settings | Configured | Verified outside | What the owner has to do |
|---|---|---|---|---|
| E-mail over SMTP | `EMAIL_BACKEND=provider`, `EMAIL_FROM`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `ALERT_EMAIL`; for the website's build `VITE_EMAIL_SERVICE` | Yes: encrypted, certificate checked, e-mails read back | No | Pick a service, prove the domain with its DNS records (SPF, DKIM), send to two mail providers |
| File storage (S3 kind) | `STORAGE_BACKEND=s3`, `S3_ENDPOINT`, `S3_REGION`, `S3_BUCKET`, `S3_ACCESS_KEY`, `S3_SECRET_KEY`; `VITE_MEDIA_ORIGINS` | Yes | No | A private bucket, a key for that bucket only, then `preflight` |
| Sign-in with Google | `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`; address to register `https://<API>/api/v1/auth/google/callback` | Yes, with forged, expired and reused replies | No | A client in the Google Cloud console, one per environment |
| Database | `DATABASE_URL` (the direct address, `?sslmode=require`) | Yes, Postgres 18 | No | A plan that may stay awake: the worker asks every second |
| Speech to text | `TRANSCRIPTION_ENABLED`, `SPEECH_MODEL`, image built with `SPEECH=1` | Yes, on this Mac | No | Leave it off at first: about 1.5 GB more memory |

Status: IMPLEMENTED — EXTERNAL VERIFICATION PENDING.
