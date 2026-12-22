# GitHub publication safety

`github.com/sogoyalz/thinktrace`: private, one branch published, 202 commits, one author.

**Answer: do not make it public today. It can be after about an hour of work:** licence (TT-18) and security contact (TT-19). Nothing secret has to be removed.

## Checks

| Check | Result |
|---|---|
| Passwords, keys, tokens in the files and in every published change | None. The password of the local database is a documented example |
| Audio, `.env`, key files, ever | None |
| Large files | Largest is `content/audio/manifest.json`, 2.9 MB. No limit is near |
| Personal data | The owner's name, GitHub name, contact address and the law that applies, all placed on purpose in the legal pages; author e-mail in each commit |
| Test data | Example addresses only |
| `.gitignore` | Covers recordings, settings, keys, local data and build output |
| Workflows | Read only, no secrets, actions fixed to exact versions |
| Names of AI tools in files or commit messages | None |
| Audio provider details | Plan, limits, dates, stock voice ids, working notes (TT-20) |
| Old local branch `backup/before-clean-history` | Only on this computer. Never push it |

## Before switching to public

- [ ] Licence chosen; LICENSE, README and CONTRIBUTING changed (TT-18)
- [ ] Security contact (TT-19)
- [ ] README says how the content and voices were made, and what the feedback cannot do (task H2)
- [ ] Decide about the audio working notes (TT-20). They stay in the history unless it is rewritten, which is a separate decision
- [ ] Old reports archived, numbers corrected (TT-13)
- [ ] Default branch renamed and protected (TT-23)
- [ ] Secret scan repeated on the final commit
- [ ] Everyone understands that a public repository can be copied at once, history included

## After

- [ ] Turn on secret scanning, dependency alerts and private vulnerability reports
- [ ] Look at the page without being signed in

Also worth knowing: once the repository is public, the hidden tests, answers and audio scripts can be read by anyone.
