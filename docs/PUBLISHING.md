# Making the repository public

Do these in order. Nothing here has been done. Decisions 1, 2 and 4 to 7 in [OWNER_DECISIONS.md](OWNER_DECISIONS.md) come first.

## Before

- [ ] Licence chosen; `LICENSE`, `README.md` and `CONTRIBUTING.md` changed.
- [x] `.github/SECURITY.md` names GitHub's private form.
- [ ] Provider details: kept or removed.
- [ ] Every check on GitHub is green on the commit to be published.
- [ ] `git ls-files | grep -Ei '\.(mp3|wav|webm|m4a|pem|key|env)$'` prints nothing.
- [ ] A search for secrets in the files **and the whole history** finds nothing, on that very commit: `gitleaks git .` and `gitleaks dir .` in a fresh copy from GitHub. If one is ever found: withdraw the secret at its provider first. Removing it from the files is not enough.
- [ ] `git ls-remote --heads origin` shows only the branches meant for the public. `backup/before-clean-history` is not among them.
- [ ] The files that old workflow runs stored are deleted, or have expired. They were looked through on 22 December 2026: nothing private, and nothing worth keeping. Runs since then store new ones of the same kind.
- [ ] You are fine with your e-mail address in every commit, or have chosen another way ([OWNER_DECISIONS.md](OWNER_DECISIONS.md), 7).
- [ ] A fresh copy, made without being signed in to anything, starts with the steps in the README.

## The switch

- [ ] GitHub: Settings, General, Danger Zone, Change visibility. Only the owner does this.

## Right after

- [ ] At once, because the security policy points to it, turn on private vulnerability reports: Settings, Advanced Security, or

  ```bash
  gh api -X PUT repos/sogoyalz/thinktrace/private-vulnerability-reporting
  ```

  Then open `/security/advisories/new` from another account and see the form.
- [ ] Turn on secret scanning with push protection, and dependency alerts.
- [ ] Protect the main branch.
- [ ] Settings, Actions: approval for workflows of everyone from outside. The workflows need no secrets and can only read.
- [ ] Look at the page without being signed in: README, pictures, links, licence.
