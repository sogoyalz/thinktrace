# Deployment readiness

**Not ready for the public. Prepared for a private staging site** once TT-01 and TT-05 are fixed and the owner has chosen the hosts.

| Subject | State |
|---|---|
| Server image | Built and tested on GitHub for each change; runs without root |
| Website build | Passes, with security headers written for the host |
| Settings | Weak or missing ones stop the start; `preflight` tests the rest |
| Database | Migrations work in both directions |
| Backups | Script and practised restore, on one Mac |
| E-mail | Code and tests; no real service tried |
| File storage | Works with a stand-in; no real bucket tried |
| Monitoring | Health routes and alert e-mails; no outside monitor |
| Rollback | An older content release can be made active; for the code, the older image |
| Hosts, domain, e-mail service | **Not chosen (TT-21)** |

The rehearsal script was not repeated in this audit. The project recorded a pass on 19 December.

## Order

1. Fix TT-01 and TT-05, then TT-04.
2. The owner decides hosts, region, domain, e-mail and cost.
3. Fill in `siteFacts.ts`.
4. Staging, with sign-up by invitation. Do section 3 of `docs/LAUNCH_CHECKLIST.md`.
5. Check there that `/workers/*` gets the worker policy, that visitors' addresses are seen correctly behind the proxy, and that the bucket is private.
6. A few invited people use it. Then decide about a public beta.
