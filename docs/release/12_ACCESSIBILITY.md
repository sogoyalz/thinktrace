# Accessibility

29 December 2026. The aim is WCAG 2.2, level AA. **This is not a claim of conformance.** Programs find part of the problems; no person with a screen reader, and nobody the site is for, has tried it. What is checked on every page, and how, is in [ACCESSIBILITY.md](../ACCESSIBILITY.md). This report says what changed and what is left.

## Found and repaired in this work

| What | Who it hurt | Repair | Checked by |
|---|---|---|---|
| In a mock interview the way from the interviewer to the notes led through the code editor, which keeps Tab for itself. Each answer meant leaving the editor with Ctrl+M first, there and back | Keyboard, screen reader | "Go to your notes" and "Back to the interviewer", seen when they have the focus | `keyboard.spec.ts` |
| After a window closed in Safari the focus was gone | Keyboard, screen reader | The focus goes back to the button that opened it | journeys in WebKit |
| Pages moved while they loaded, so a press could miss its button | Shaky hands, zoomed pages | Pages keep their shape until the answers are there ([10](10_CROSS_BROWSER_TESTING.md)) | `still.spec.ts` |
| iPhones zoomed in on a field and stayed so; "Tests" out of sight at 320 px | Low vision, small phones | Larger text in fields; the bar fits ([07](07_MOBILE_VALIDATION.md)) | `phones.spec.ts` |

## The new screens of this version

| Screen | axe | Keyboard | Announced |
|---|---|---|---|
| Interviewer's questions about one's own words | Light, dark, phone | A whole interview | New lines appear in a log that is there from the start; the focus stays in the group of buttons |
| Second step for administrators | Yes | Yes | Errors are alerts |
| "Your clock says…" question about the time zone | Yes | Yes | Errors are alerts |
| The server's numbers on the admin overview | Yes | Nothing to press | – |
| Consent to record | Yes | Yes | – |
| Guide, common questions, plan | Light, dark, phone | An answer opens and closes by keys; the plan's weeks are buttons that say how much is done | What was saved is a toast; the focus goes to the page's heading |

## WCAG 2.2: the nine new criteria

| Criterion | Level | State | Evidence |
|---|---|---|---|
| 2.4.11 Focus not obscured | AA | PASS | The first 45 Tab stops of every page are looked at |
| 2.5.7 Dragging | AA | PASS | Pane sizes have buttons and arrow keys; the timeline takes a click |
| 2.5.8 Target size | AA | PASS | axe on every page, at phone width too |
| 3.2.6 Consistent help | A | PASS | The same links at the foot of every page |
| 3.3.7 Redundant entry | A | PASS | Nothing is asked twice, but the password to confirm a change |
| 3.3.8 Accessible authentication | AA | PASS | Every sign-in field names what it is, so password managers fill it; pasting is never blocked; no puzzles |
| 2.4.12, 2.4.13, 3.3.9 | AAA | Not aimed at | – |

PASS means: by programs and by reading the code.

## Results

| Journey | Chrome | Safari's engine | Firefox |
|---|---|---|---|
| Every page (about 60): axe, zoom, spacing, focus, movement | See [19](19_REGRESSION_RESULTS.md) for the final commit | the same | PASS |
| Pair Sum by keyboard, three ways | the same | the same | PASS |
| Mock interview by keyboard | PASS | PASS | See 19 |

## Left for a person

VoiceOver and NVDA, a real phone, Voice Control, the Windows high-contrast theme: the list with room for results is in [ACCESSIBILITY.md](../ACCESSIBILITY.md). Turning a screen reader on would have taken over the owner's Mac, so it was not done without asking. Status: PARTIALLY VERIFIED, HUMAN REVIEW REQUIRED.

Known weak points to try first: the code editor with a screen reader; long feedback pages, which say much and have many headings; the timer, which is announced only at a few moments.
