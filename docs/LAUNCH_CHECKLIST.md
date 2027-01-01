# Launch checklist

What must be true before learners come in. Nothing here is ticked by a program: the owner ticks a line after doing it. `DEPLOYMENT.md` says how each technical step is done.

**Where it stands (31 December 2026):** a demo is online on free hosting ([HOSTING.md](HOSTING.md)). The launch this list is about, for real learners, has not happened, and nothing has been bought.

## 1. Decide

| | Decision | What the code does until you decide |
|---|---|---|
| [ ] | **D1** Sound on the public site. The owner chose it on 22 December 2026. The provider's public pages allow it, also after the paid plan ends. Still to do: say whether that is enough for you ([OWNER_DECISIONS.md](OWNER_DECISIONS.md), 3) | Public sound is **on**, also in the staging and production templates. For a text-only launch set `AUDIO_PUBLIC=false`, check that the page **Switches** does not turn it on again, and do not upload the clips. Admins and listed testers can still hear clips that are there |
| [ ] | **D2** Which hosts for the website, the API, the database and the files, and in which region? | Works with any. `DEPLOYMENT.md` lists what each must offer |
| [ ] | **D3** Offer "Continue with Google" at launch, next to e-mail and password? | Both exist. Google is off until the API has its two keys |
| [ ] | **D4** Offer speech to text at launch? It needs a bigger server | Off |
| [ ] | **D5** Any feedback beyond the fixed rules? | None |
| [ ] | **D6** Which domain, and which e-mail service? Any visitor statistics or error tracker? | No statistics, no tracker. E-mail works with any service that has SMTP |
| [ ] | **D7** Who may sign up: everyone, people with a code, or nobody yet? | The staging template asks for a code; the production one lets nobody in until you open it |
| [ ] | **D8** Terms, privacy notice and lowest age | Both texts are written, for people of 18 and over. They name the owner, the contact address and the law. They say the site is not open yet until `siteFacts.ts` names the hosts and the e-mail company |
| [ ] | **D9** How much may it cost in a month, and at what amount do you get a warning? | Nothing: no account exists. Set the provider's spending alert before anyone is invited |
| [ ] | **D10** Who answers learners, at which address, and how soon? | The contact address of the privacy notice |
| [ ] | **D11** How many people at first, and when does it end? Say how they are told, how they get a copy of their data, and when everything is deleted | One code lets in as many people as you make it for (`thinktrace-api create-invite --help`). Nothing ends by itself |
| [ ] | How long backups are kept | Nothing deletes them by itself. The privacy notice promises at most 30 days (`BACKUP_DAYS` in `siteFacts.ts`): 7 days at the provider and 30 for your own copies fit that |

## 2. Approve staging

- [ ] The owner says yes to each account, plan and domain, and to what it costs.
- [ ] The owner says yes to deploying to staging.

## 3. On staging

- [ ] `scripts/rehearse.sh` works on the version to be deployed, with `BACK_TO` set to the version before it, and all checks on GitHub pass.
- [ ] `thinktrace-api preflight` says no `FAIL`.
- [ ] An admin account exists, with a long password used nowhere else.
- [ ] A content release is active, and the numbers in the admin pages match `STATUS.md`.
- [ ] The API's log does not warn about `TRUSTED_PROXIES`.
- [ ] If Google is on: a client of its own for staging and one for production, each with its `https://…/api/v1/auth/google/callback`. A new person, a known person and an account with a password all get in. For production, the app is published in the Google Cloud console, with the site's name, its privacy page and its terms.
- [ ] A confirmation e-mail and a password reset arrive, and not as spam. Try two different mail providers.
- [ ] Sign up, solve a problem, record an answer, play it back, download your data, and delete the account. Then look in the bucket: the files are gone.
- [ ] The uptime check has sent you a test alarm, and so has the one for the worker (`/health/worker`).
- [ ] `ALERT_EMAIL` is set for the API and the worker.
- [ ] A backup was made from staging and `scripts/backup.sh practise` restored it.
- [ ] Speed measured there: reading routes under 200 ms for 95 of 100 requests, and the pages with Lighthouse.

## 4. Content and sound

- [ ] The clips on the admin page **Audio clips** that are listed first have been listened to, starting with `sd-leaderboard-walkthrough`, which may drop the word "update".
- [ ] The lessons, questions and feedback texts have been read by a person, as `CONTENT_REVIEW.md` describes. They are drafts made with AI help, and the pages say so.
- [ ] **The rights to the sound:** the owner decided on 22 December 2026 that every visitor hears the lessons, and `content/audio/rights.json` says so. The use policy and the use after the paid plan ends were looked up on 24 December 2026. Before the site opens, settle the open point in `OWNER_DECISIONS.md`, 3. The page **Switches** can turn sound off at once.

## 5. Legal and privacy

- [ ] Terms and privacy notice read by the owner: is every sentence true? For a small beta by invitation that is the step to take. Before sign-up opens to everybody, ask somebody who knows the law; many universities have a free legal service for students. The texts are not legal advice.
- [ ] `apps/web/src/lib/siteFacts.ts` is filled in. The owner, the contact address and the law are there; the hosts with the country of the data, and the e-mail service, come from `VITE_HOSTING` and `VITE_EMAIL_SERVICE` when the website is built. Somebody reads the contact address. The note "not open to the public yet" then goes away by itself.
- [ ] `LEGAL_DATE` there, and the versions in `legal.ts`, are the date of the final texts.
- [ ] Old backups are really deleted within `BACKUP_DAYS`.
- [ ] The same contact address is in `.github/SECURITY.md`.
- [ ] Accessibility statement reviewed.

## 6. Try it as a person

- [ ] The screen reader, phone and Windows checks in `ACCESSIBILITY.md`.
- [ ] Your own voice, with a normal microphone. If speech to text is on, check what it wrote.
- [ ] Five people who have never seen the site have been watched, as [pilot/README.md](https://github.com/sogoyalz/thinktrace/blob/13cdd7c/docs/pilot/README.md) describes, and what stopped them is mended.

## 7. Launch

- [ ] Section 3 again, on production. Its secrets are new, not copied from staging.
- [ ] The owner says yes to the launch.
- [ ] Open sign-up, first with codes (`thinktrace-api create-invite`) if you want a small start.
- [ ] For the first week, look at the admin page **Overview** and the log's errors every day.
