# Phones and tablets

Status: **emulation PASS in Chrome and WebKit; real devices NOT TESTED.** Emulation changes the size and the touch input of a desktop browser. It has no real on-screen keyboard, no notch and no phone's memory limits.

## What was tried

34 pages, signed in and signed out, among them a running practice session, a running interview, a review and a replay. Each at 14 sizes: 320×568, 375×812, 390×844, 393×852, 412×915, 430×932 and 768×1024, upright and on their side.

| Check | Chrome | WebKit 27.2 |
|---|---|---|
| No page scrolls sideways, nothing sticks out | PASS | PASS |
| Fields have text of at least 16 px, so an iPhone does not magnify the page | FIXED AND VERIFIED | FIXED AND VERIFIED |
| Buttons and links large enough or far enough apart (WCAG 2.5.8) | PASS | PASS |
| Bars that stay in view cover less than 30% | FIXED AND VERIFIED | FIXED AND VERIFIED |
| Dialogs fit or scroll inside, and their last button can be reached | PASS | PASS |
| The focus goes back to what opened a dialog | PASS | FIXED AND VERIFIED |
| The menu reaches its last entry and closes after a choice | PASS | PASS |
| Going back returns to the same place in a long list | PASS | PASS |
| Notes stay in view while half the screen is taken, as by a keyboard | PASS | PASS |
| Turning a tablet at once after typing keeps notes and code | PASS | PASS |

`apps/web/e2e/phones.spec.ts` keeps the main checks for the future: 15 kinds of page at 10 sizes, turning a tablet, and a dialog on a phone on its side. Firefox: see [10_CROSS_BROWSER_TESTING.md](10_CROSS_BROWSER_TESTING.md).

## Mended

| Problem | Who met it | Now |
|---|---|---|
| Menus for theme and speed had 14 px text. iPhones magnify the page on touching such a field, and leave it so | iPhone | 16 px on every touch screen |
| The lesson player covered 36% of a 320×568 screen, and more when magnified | Small phones, people who zoom | It stays in view only where it leaves room for the words |
| "Tests" lay outside the row of parts in an interview, with nothing to show that it was there | 320 px wide | All five fit |
| After closing a dialog the focus was lost in Safari, because Safari gives a tapped button no focus | VoiceOver on iPhone and Mac | It goes back to the button |

## Notes

- **Notch and rounded corners:** the page does not ask for the area behind them (`viewport-fit=cover` is not set), so the browser keeps the page clear of them.
- **The code editor on phones:** Monaco's makers do not support phone browsers. It took typing in emulation. On a real phone, selecting and correcting text may be hard. The simulator can be done with notes only.
- **A message can lie over the notes for six seconds** on a small phone ("Welcome back…"). It can be closed.

## For a person with real devices

Phones allow the microphone only over https; [SHARING.md](../SHARING.md) describes a temporary link, which needs the owner's yes. Write "not done" where it was not done.

| Device | Try | Good when | Result |
|---|---|---|---|
| iPhone, Safari | Sign in, start Pair Sum, type notes, then code, run it | The page is not magnified; you see what you type; Run works | NOT TESTED |
| iPhone, Safari | Record 30 s, lock the phone, unlock, come back | It says what was kept; the review plays it | NOT TESTED |
| iPhone, Safari | Lesson: play, switch to another app and back | Sound and words still agree | NOT TESTED |
| iPhone with a notch, on its side | Practice room, interview, menu | Nothing under the notch | NOT TESTED |
| Android, Chrome | The first two rows | The same | NOT TESTED |
| Android, Chrome | Go back with the system's gesture from a dialog, a question, a session | The page before comes back, no work lost | NOT TESTED |
| iPad, Safari | Practice room, turn it several times while typing | Notes, code and the cursor's line stay | NOT TESTED |
| Windows laptop, Chrome or Edge | Scale 125% and 150%; practice room; Ctrl+M, then Tab leaves the editor | Nothing cut off | NOT TESTED |
| Mac, Safari | A whole interview with the voice | Review and replay work | NOT TESTED |
