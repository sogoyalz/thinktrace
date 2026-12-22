# Privacy, accessibility and licensing

## Privacy

| Subject | State |
|---|---|
| What is kept | Account, answers, code, recordings, transcripts, hashed internet addresses. The notice lists it |
| Visitors' statistics, trackers | None |
| Agreement | Terms at sign-up, recording asked for separately. The version is not checked (TT-06) |
| Download | ZIP with all personal data; a test compares it with the database tables |
| Deletion | Asks for the password; removes data and files. Tried by hand |
| Time limits | Recordings as the learner chooses; copies 24 hours; ended sign-ins 30 days; security log without end (TT-08) |
| Admins | Cannot see answers, code or recordings in the admin pages. Whoever runs the database can |
| Age | 18 and over, by the person's own word |
| Legal texts | Written and name the owner, the address and the law. Not reviewed by a lawyer, and not complete until hosts are named (TT-21) |

This is a technical review, not legal advice.

## Accessibility

Goal: WCAG 2.2 AA. **Not proven**, because no person has checked it.

- **By programs, passing:** axe in both themes and on about 60 pages, headings, zoom to 200%, text spacing, 360 px width, visible focus, reduced motion. Lighthouse gives 100 on five pages.
- **By a person: 0 of 10 checks** (TT-22). The most important are VoiceOver in the code editor and a whole interview with the keyboard.

Say "tested with automatic tools". Do not say "fully accessible" or "WCAG compliant".

## Licences

| Part | Licence | Notes |
|---|---|---|
| Own code and content | All rights reserved | The text says "This repository is private" (TT-18) |
| Packages | Mostly MIT, Apache 2.0 and BSD | psycopg is LGPL 3.0 and some are MPL 2.0: fine to use unchanged, keep their notices |
| Pyodide and Python packages in it | MPL 2.0 and others | Served to visitors: keep the licence files |
| Fonts | SIL Open Font License | |
| Recordings | Provider's terms | Open (TT-17) |

No third-party notice file exists for the served site. Add one before launch.
