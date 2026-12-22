# Decisions for the owner

Each line needs a person who may decide. Nothing here has been decided for you. Everything else is prepared, so that a decision can be carried out at once.

**Blocks:** S publishing the source, B private beta, V version 1.0.

| | Decision | Blocks |
|---|---|---|
| [ ] | 1. A licence for the code | S |
| [ ] | 2. A licence for the words of the content | S |
| [ ] | 3. The recordings | B with sound, V |
| [ ] | 4. An address for security reports | S |
| [ ] | 5. The provider details in the files | S |
| [ ] | 6. The name and the protection of the main branch | S |
| [ ] | 7. Making the repository public | S |
| [ ] | 8. Hosting, domain and mail | B, V |
| [ ] | 9. How long the security log is kept: now 90 days for sign-ins, 365 for the rest | |
| [ ] | 10. People: reviewers for the content and the feedback, and the consent text | V |

## 1. A licence for the code

| Choice | Others may | Fits when |
|---|---|---|
| None (as now) | Read it on GitHub, nothing more | It is a portfolio piece and you want to keep every right |
| MIT | Do anything, if they keep the notice | You want it to be used, also in closed products |
| Apache-2.0 | The same, with a clear patent grant | As MIT, with more legal detail |
| AGPL-3.0 | Use and change it, but must publish their changes, also when they only run it as a website | You want it open and do not want a closed copy as a service |

A public repository needs no licence, but without one nobody may use or change the code, and it should not be called open source. None of the packages in use stands in the way of any choice; [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md) lists them. Once others have a copy under a licence, that copy keeps it.

**To carry it out:** replace `LICENSE`, and change the last section of `README.md` and the first paragraph of `CONTRIBUTING.md`.

## 2. A licence for the words

Problems, lessons, questions and scripts can have another licence than the code: all rights reserved, CC BY 4.0 (use with credit), or CC BY-NC-SA 4.0 (with credit, not for money, under the same terms). They are drafts made with AI help. In some countries such text may have little or no copyright protection; ask a lawyer if that matters to you.

## 3. The recordings

They were made with ElevenLabs on a paid plan, with ready-made voices. `content/audio/rights.json` holds what was looked up. **Public use is not confirmed**, so public sound is off and the files are not in the repository.

- [ ] Read the provider's current terms: commercial use after the plan ends, use inside a public website, and the rule for people under 18.
- [ ] Write the answer, the date and the address of the terms into `rights.json` (`bundled_in_public_demo`, `public_packaging_decision`).
- [ ] Keep single files from being handed out in bulk: "standalone redistribution" is a separate question.
- [ ] Listen to the clips ([CONTENT_REVIEW.md](CONTENT_REVIEW.md)).
- [ ] Only then turn on `AUDIO_PUBLIC`.

Without this, the site can open in text mode.

## 4. An address for security reports

Two ways that work: GitHub's private vulnerability reports (Settings, Security; only for public repositories), or an e-mail address you read. The first keeps your address out of it. **To carry it out:** write it into `.github/SECURITY.md` and [SECURITY.md](SECURITY.md).

## 5. Provider details in the files

`content/audio/rights.json`, `docs/audio/` and `docs/archive/` name the plan, its limits, credits and the public ids of ready-made voices. There is no key and no account number. They are harmless, but nobody needs them. Choose: leave them, or remove them from the files. **They stay in the history either way.** Rewriting it changes every commit and needs a separate yes.

## 6. The main branch

It is called `phase-0-2/audio-pipeline` and has no protection. Prepared: the checks also run for a branch named `main`.

- [ ] Rename it to `main` (GitHub: Settings, Branches). Old links keep working.
- [ ] Protect it: no force push, no deletion, and the checks *Website*, *Audio and content tools*, *API* and *Browser journeys* must pass. For a private repository this may need a paid plan; for a public one it is free.
- [ ] Do not publish the local branch `backup/before-clean-history`.

## 7. Making the repository public

[PUBLISHING.md](PUBLISHING.md) has the steps in order. Anyone can copy a public repository at once, history included, and it cannot be taken back. The hidden tests, answers and scripts become readable.

## 8. Hosting, domain and mail

[LAUNCH_CHECKLIST.md](LAUNCH_CHECKLIST.md) section 1 lists the choices, and [DEPLOYMENT.md](DEPLOYMENT.md) what each host must offer. All of them cost money or need an account.

## 10. People

- **Content:** 966 items to read, the most important first ([CONTENT_REVIEW.md](CONTENT_REVIEW.md)).
- **Sound:** 2,282 clips, about 4.6 hours.
- **Feedback:** at least two reviewers and learners who agree ([evaluation](evaluation)). The consent text needs your approval first.
- **Devices:** a phone, VoiceOver and a real microphone ([ACCESSIBILITY.md](ACCESSIBILITY.md)).
