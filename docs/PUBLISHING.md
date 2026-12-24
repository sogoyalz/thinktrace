# Making the repository public

**The owner made it public on 24 December 2026.** Not every step before the switch was done first. A tick below means that it was looked up or run on that day; the rest is still to do.

## Before

- [x] Licence chosen; `LICENSE`, `README.md` and `CONTRIBUTING.md` changed.
- [x] `.github/SECURITY.md` names GitHub's private form.
- [ ] Provider details: kept or removed. They are public now, and stay in the history either way.
- [x] Every check on GitHub is green on the commit that is public: `7d52e31`, run 51585627754.
- [x] `git ls-files | grep -Ei '\.(mp3|wav|webm|m4a|pem|key|env)$'` prints nothing.
- [ ] A search for secrets in the files **and the whole history** finds nothing, on that very commit: `gitleaks git .` and `gitleaks dir .` in a fresh copy from GitHub. If one is ever found: withdraw the secret at its provider first. Removing it from the files is not enough. Gitleaks last ran on 23 December 2026 and found nothing. **It has not read the commits of 24 December**; they were only searched by hand, and nothing was found.
- [x] `backup/before-clean-history` is not among the branches of `git ls-remote --heads origin`.
- [ ] Eleven branches of finished work are still there beside the main one. They hold nothing that the main branch does not, and can be deleted.
- [ ] The files that old workflow runs stored are deleted, or have expired. They were looked through on 22 December 2026: nothing private, and nothing worth keeping. Runs since then store new ones of the same kind.
- [ ] New commits hide your e-mail address, if you want that. The ones that are public show it ([OWNER_DECISIONS.md](OWNER_DECISIONS.md), 7).
- [x] A fresh copy, made without being signed in to anything, starts with the steps in the README.

## The switch

- [x] GitHub: Settings, General, Danger Zone, Change visibility. Only the owner does this.

## Right after

Turned on, on 24 December 2026, and read back from GitHub afterwards: private vulnerability reports, secret scanning, push protection and the protection of the main branch. Secret scanning reports nothing found.

- [x] Private vulnerability reports, because the security policy points to them: Settings, Advanced Security, or

  ```bash
  gh api -X PUT repos/sogoyalz/thinktrace/private-vulnerability-reporting
  ```

- [ ] Open `/security/advisories/new` from another account and see the form.
- [x] Secret scanning with push protection.
- [ ] Dependency alerts.
- [x] Protect the main branch: no force push, no deletion, and *Website*, *Audio and content tools*, *API* and *Browser journeys* must pass. The owner can still pass over it.
- [ ] Settings, Actions: approval for workflows of everyone from outside. The workflows need no secrets and can only read.
- [ ] Look at the page without being signed in: README, pictures, links, licence.
