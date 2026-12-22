# Frontend audit

React 19, TypeScript in strict mode, Vite, Tailwind, TanStack Query, Zustand, Dexie, Monaco and Pyodide.

**Result:** in good order. 763 unit tests and 59 browser journeys pass. The main fault is how the site behaves when the server refuses a batch for ever (TT-01).

## The 16 journeys

| Journey | Result | Why |
|---|---|---|
| Open the app | Fully functional | Home, sign-in and public pages; browser tests, Lighthouse |
| Browse problems | Fully functional | 30 problems with filters and search; a null in the search gives an error (TT-01) |
| Listen to simulated interviews | Functional with limitations | 90 interviews. Sound only for admins and testers with the private files; everyone else reads the text |
| Complete a coding problem | Fully functional | Tried by hand and in `practice.spec.ts` |
| Run the tests | Fully functional | Loops, recursion, memory and output limits tried by hand |
| Record an explanation | Functional with limitations | Works with a fake microphone in Chrome; no real voice, phone or Safari on record |
| Take a mock interview | Functional with limitations | Works from start to review; can be clicked through (TT-03) |
| Get adaptive follow-ups | Partially functional | Follow-ups react to buttons, tests and time, not to what was said |
| Do a communication exercise | Fully functional | 120 exercises and 30 gym items, tested |
| Get technical feedback | Partially functional | Real quotes and moments, but word matching (TT-02) |
| Replay a session | Fully functional | Code, notes, tests and sound on one timeline |
| Seek in a replay | Fully functional | 6,000 random seeks, 0 wrong |
| Take an AlgoHear lesson | Fully functional | 30 lessons as text; sound as above |
| Open earlier sessions | Fully functional | History, filters and review; `dashboard.spec.ts`, `practice.spec.ts` |
| Export | Functional with limitations | ZIP of everything on the account, tested; no export of one session and no import |
| Delete a session | Fully functional | Session and account deletion; an account was deleted with its data in this audit |

10 fully functional, 4 with limitations, 2 partly. None is a demonstration only.

## Quality

| Subject | Finding |
|---|---|
| Structure | Pages load on demand. Features own their state; shared parts are in `components/ui` |
| State | Server data in TanStack Query, the practice room in its own store, unsent events in IndexedDB |
| Work survives | A reload, a lost connection and a second tab are tested. Permanent refusal is not handled well (TT-01) |
| Errors | Loading, empty and error states on the pages checked. The words are plain |
| Security | No raw HTML; strict page policy |
| Types | API types are generated and up to date |
| Lint | 13 exceptions, each with a reason. Two are about effect dependencies: `useSessionRecorder.ts:187`, `CodeEditor.tsx:164` |
| Size | 137 to 143 KiB of script for a first visit; limit 146 to 156. The editor and Python load only when needed |
| Dead code | `AudioPlayer.tsx`, `Tooltip.tsx` (TT-11) |
| Phones | No sideways scrolling at 360 px in tests; no real phone tried |

## Not verified

Firefox, Safari, real phones, a real microphone, screen readers (TT-22).
