# What hosting would cost

Prices read on the providers' own pages on **29 December 2026**, in US dollars, without tax. They change: look again before buying. Nothing was bought.

## What a learner uses

Measured in this version, except where it says assumed.

| | Amount | From |
|---|---|---|
| First visit with a run of code | about 8 MB (site 1 to 2, Python 6.3), then kept by the browser | the built files |
| Later visits | about 1 MB | assumed |
| A practice session in the database | up to 0.1 MB | 18 kB of events in the largest test session, doubled for the second copy, with room for longer ones |
| A recording | 0.36 MB a minute (48 kbit/s) | `limits.ts` |
| Lesson voices | 300 MB in all, 1.1 MB a minute heard | the recordings |

An **active learner** is assumed to do 12 sessions a month, record 100 minutes, listen back once and hear 30 minutes of lessons. That gives, a month: 15 MB from the site, 70 MB of sound, 36 MB of new recordings, 1.2 MB in the database. Recordings are counted for three months.

| Active learners | From the site | Sound | Files kept | Database growth a month | E-mails a month |
|---|---|---|---|---|---|
| 10 | 0.15 GB | 0.7 GB | 1.4 GB | 12 MB | 30 |
| 100 | 1.5 GB | 7 GB | 11 GB | 120 MB | 300 |
| 1,000 | 15 GB | 70 GB | 108 GB | 1.2 GB | 3,000 |

A thousand active learners are, on average, 12 practising at the same time; 40 at a busy hour (assumed).

## Three ways

### A. Demonstration: $0

[Render free](https://render.com/docs/free) and [Neon free](https://neon.com/docs/introduction/plans.md): 512 MB, 750 hours; 100 compute hours, 1 GB of data, 5 GB of files and 5 GB of traffic. It sleeps after 15 minutes, needs up to a minute to wake, cannot send e-mail (Render's free plan blocks ports 25, 465 and 587), and stops when the hours are used up. Fine for showing the project, **not for a beta**: nobody could reset a password. About 70 active learners would use up the 5 GB of sound.

### B. Beta: about $15 a month for up to 100

| Part | Choice | A month |
|---|---|---|
| Website, API and worker in one container | [Render](https://render.com/pricing), 512 MB, always on | $7 |
| Database | Render Postgres, 256 MB, 3 days of going back | $6 |
| Its disk | $0.30 a GB, 1 to 5 GB | $0.30 to $1.50 |
| Files | [Cloudflare R2](https://developers.cloudflare.com/r2/pricing/): 10 GB free, traffic free | $0 to $0.05 |
| E-mail | [Resend free](https://resend.com/pricing): 3,000 a month, 100 a day | $0 |
| Domain | about $12 a year (assumed) | $1 |
| **Together** | | **$14 to $16** |

The container took 126 MB at rest in 512 MB. **Measure it there before inviting anybody**: checking a password takes 64 MB, four at a time, and joining a recording needs `ffmpeg` in the same memory. If it is tight, 2 GB cost $25 instead of $7.

*Cheaper:* [Fly.io](https://fly.io/docs/about/pricing/) lists 1 GB for $6.70 and its developer Postgres for $4: about $12 with a domain. A rented server (Hetzner and others) is about €7 with backups according to other sites; its own price page could not be read without a browser, so that is not confirmed. The owner then does the updates, the firewall and the database alone. Not suggested for one person who also reads feedback.

### C. Small production: about $60 to $105 a month for up to 1,000

| Part | Choice | A month |
|---|---|---|
| Website | Cloudflare Pages, free plan | $0 |
| API | Render, 1 processor, 2 GB | $25 |
| Worker | Render, 512 MB | $7 |
| Database | Render Postgres, 1 GB of memory | $19 |
| Its disk | 15 GB, a year of practice | $4.50 |
| Files | R2, 108 GB, 98 of them paid at $0.0185 | $1.80 |
| E-mail | [Amazon SES](https://aws.amazon.com/ses/pricing/), $0.10 for 1,000, or Resend Pro | $0.30 or $20 |
| Domain | | $1 |
| **Together** | | **$59 to $78** |
| 7 days of going back instead of 3 | Render's Pro workspace | + $25 |

Neon instead of Render's database, always awake at its smallest size (0.25 units × 730 hours × $0.106 = $19.30, storage $0.35 a GB) costs about the same and brings 7 days of going back, at $0.20 a GB of changes.

## By number of learners

| Active learners | Suggested | A month | For each learner |
|---|---|---|---|
| 10 | B (A only to show it) | about $14 | $1.40 |
| 100 | B | about $15 | $0.15 |
| 1,000 | C | $60 to $105 | $0.06 to $0.11 |

Speech to text is not in these numbers. It needs about 1.5 GB more memory for the worker: at Render the step from $7 to $25.

## What could make it dearer

- **R2 gets dearer on 1 January 2027**, from $0.015 to $0.0185 a GB; the new price is used above. It hardly matters here.
- Traffic from Render above 5 GB a month costs $0.15 a GB. Sound does not count, because browsers get it from the bucket.
- Resend's free plan stops at **100 e-mails a day**: invite a class of 100 over several days.
- Nothing limits a bill by itself. Set a spending alert before anybody is invited (decision D9 in [LAUNCH_CHECKLIST.md](../LAUNCH_CHECKLIST.md)).
- The time of the person who runs it is not in here, and is the largest cost.
