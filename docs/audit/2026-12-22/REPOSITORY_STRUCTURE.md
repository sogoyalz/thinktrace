# Repository structure

1,177 tracked files at commit `28d9a47`: 682 code files, 151 of them test files.

| Folder | Files | Holds |
|---|---:|---|
| `apps/web` | 381 | The website: React 19, TypeScript, Vite, Tailwind |
| `content` | about 475 | Problems, lessons, questions, drills, audio scripts, the interviewer's rules |
| `apps/api` | 178 | The API, its database, jobs and command line: FastAPI, SQLAlchemy, PostgreSQL |
| `docs` | about 45 | Guides, plans, older audits |
| `tests`, `tools` | 22, 20 | Checks of the content, and the audio tools |
| `scripts`, `infra` | 11, 7 | Start, backup, speed, rehearsal, server image |
| `.github` | 9 | Checks, dependency audit, templates |
| `packages/contracts` | 3 | The format of session events, shared by site and API |

Not tracked, on this computer only: `private/` (about 2.2 GB of recordings and backups), `.local/` (443 MB of test output), and `PROJECT_AUDIT.md`.

## How the parts talk

```text
content/ --import--> PostgreSQL --> API --> website --> learner
                                     ^         |
                                     |         +--> Pyodide worker runs the learner's Python
        events, answers, recordings -+
        job worker: join sound, feedback, exports, deletion
```

- **Content** is imported as a release that never changes. A started session keeps its release.
- **A session** is a numbered list of events. The browser keeps them until the server has them. Replay and feedback are worked out from that list.
- **Contracts** for events and routes are generated, and a check fails when they are out of date.

## Observations

- Clear layers; no unused packages were found by search. One circular import and a little dead code (TT-11).
- Longest files written by hand: `PracticeRoomPage.tsx` 695 lines, `admin_content.py` 677, `loaders.py` 672, `admin_site.py` 639. Long, but each has one subject.
- The root holds four audio planning files that a visitor does not need (TT-20).
- The default branch is called `phase-0-2/audio-pipeline`, an old working name (TT-23).

Every file: [FILE_BY_FILE_AUDIT.md](FILE_BY_FILE_AUDIT.md).
