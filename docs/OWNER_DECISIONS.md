# Decisions for the owner

Each line needs a person who may decide. Nothing here has been decided for you. Everything else is prepared, so that a decision can be carried out at once.

**Blocks:** B private beta, V version 1.0.

| | Decision | Blocks |
|---|---|---|
| [x] | 1. A licence for the code: MIT | |
| [x] | 2. A licence for the words of the content: CC BY-NC-SA 4.0 | |
| [ ] | 3. The recordings | B with sound, V |
| [x] | 4. An address for security reports: GitHub's form, on since 24 December 2026 | |
| [ ] | 5. The provider details in the files | |
| [ ] | 6. The name of the main branch. It is protected since 24 December 2026 | |
| [x] | 7. Making the repository public: done on 24 December 2026 | |
| [ ] | 8. Hosting, domain and mail | B, V |
| [ ] | 9. How long the security log is kept: now 90 days for sign-ins, 365 for the rest | |
| [ ] | 10. People: reviewers for the content and the feedback, and the consent text | V |

## 1 and 2. The licences

**Decided on 22 December 2026 and carried out:** MIT for the code, CC BY-NC-SA 4.0 for the teaching content, no licence for the recordings, the name and the logo. [LICENSING.md](LICENSING.md) says which file belongs where. Once others have a copy under a licence, that copy keeps it.

## 3. The recordings

They were made with ElevenLabs on a paid plan, with ready-made voices. `content/audio/rights.json` holds what was looked up. **Decided on 22 December 2026:** sound is what sets ThinkTrace apart, so every visitor can hear it on the website. The files are not in the repository.

- [x] Use after the paid plan ends, the use policy and the rule for people under 18: looked up on 24 December 2026 in the provider's own help pages and terms. What was made during a paid plan may be used commercially without an end, also after it. Access to the copies on their side is not promised, so keep the backup. Products aimed at people under 18 need their written yes; ThinkTrace is for adults. The site says that the voices are computer-made.
- [ ] Decide whether those public pages are enough for you, or whether you want an answer to you in writing. They are not legal advice, and they leave out services in beta. No page was found that calls the model of these recordings, `eleven_v4`, a beta, nor one that says it is not.
- [x] Write the answer, the date and the address of the terms into `rights.json` (`bundled_in_public_demo`, `public_packaging_decision`).
- [ ] Keep single files from being handed out in bulk: "standalone redistribution" is a separate question.
- [ ] Listen to the clips ([CONTENT_REVIEW.md](CONTENT_REVIEW.md)).
- [x] Turn on `AUDIO_PUBLIC`. It is now the default. Set it to `false` for text only.

## 4. An address for security reports

Prepared: `.github/SECURITY.md` sends people to GitHub's private form, which keeps your address out of it. GitHub offers the form only for public repositories. **It is on since 24 December 2026.** If you would rather have an e-mail address there, say which.

## 5. Provider details in the files

`content/audio/rights.json` and `docs/audio/` name the plan, its limits, credits and the public ids of ready-made voices. There is no key and no account number. They are harmless, but nobody needs them. Choose: leave them, or remove them from the files. **They stay in the history either way.** Rewriting it changes every commit and needs a separate yes.

## 6. The main branch

It is called `phase-0-2/audio-pipeline`. Prepared: the checks also run for a branch named `main`.

- [ ] Rename it to `main` (GitHub: Settings, Branches). Old links keep working.
- [x] Protect it: no force push, no deletion, and the checks *Website*, *Audio and content tools*, *API* and *Browser journeys* must pass. Done on 24 December 2026. After a new name, look whether the protection went along.
- [ ] Do not publish the local branch `backup/before-clean-history`.

## 7. Making the repository public

**Done by the owner on 24 December 2026.** Anyone can copy a public repository at once, history included, and it cannot be taken back. The hidden tests, answers and scripts are readable. What is left is in [PUBLISHING.md](https://github.com/sogoyalz/thinktrace/blob/13cdd7c/docs/PUBLISHING.md).

**Your e-mail address** stands in all commits, as author and as committer. No file holds that address; the legal pages name another one, on purpose. It is not new: several public repositories of the same account already show it in their commits.

The history was left as it is. What can still be chosen; B and C no longer undo that the address was public:

| Choice | What it does | What it costs |
|---|---|---|
| A. Leave the history, hide the address from now on (suggested) | New commits use GitHub's address for you | Nothing. The old commits show it, as your other repositories do |
| B. Rewrite the authors of all commits | Every commit gets the hidden address. Tried on a copy: all commits kept, files exactly the same | Every commit gets a new number, so the reports that name commits are wrong until they are corrected. Needs a forced push. GitHub may keep the old commits reachable by their number until its support removes them, so a new repository is cleaner |
| C. A new repository that starts with one commit | The old commits are no longer shown there. Copies made before stay | The history of the work is gone from view, and with it a good part of what a portfolio shows |

For A, once, in this repository: `git config user.email "<the address GitHub shows under Settings, Emails>"`, and turn on "Block command line pushes that expose my email". B and C need a separate yes.

## 8. Hosting, domain and mail

[LAUNCH_CHECKLIST.md](LAUNCH_CHECKLIST.md) section 1 lists the choices, and [DEPLOYMENT.md](DEPLOYMENT.md) what each host must offer. All of them cost money or need an account.

## 10. People

- **Content:** 1,086 items to read, the most important first ([CONTENT_REVIEW.md](CONTENT_REVIEW.md)).
- **Sound:** 2,282 clips, about 4.6 hours.
- **Feedback:** at least two reviewers and learners who agree ([evaluation](evaluation)). The consent text needs your approval first.
- **Devices:** a phone, VoiceOver and a real microphone ([ACCESSIBILITY.md](ACCESSIBILITY.md)).
