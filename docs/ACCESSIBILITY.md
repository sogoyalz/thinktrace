# Accessibility

The aim is WCAG 2.2 at level AA on every page. This file says what is checked by programs, what a person has looked at, and what nobody has tried yet.

Last updated 29 December 2026. Passing these checks is not the same as meeting WCAG: nobody has tested the site with the people it is for, and no claim of conformance is made.

## Checked by programs

`apps/web/e2e/accessibility.spec.ts` opens every page in Chrome and in WebKit, the engine of Safari, about 60 in all: public pages, one of each kind of lesson, question and drill, the learner's pages with real sessions in them, and the admin pages. For each page it checks:

| Check                                                                              | WCAG          |
| ---------------------------------------------------------------------------------- | ------------- |
| axe rules for levels A and AA, in the light and dark themes and at phone width     | many          |
| One main heading                                                                   | 1.3.1, 2.4.6  |
| No sideways scrolling at 360 px, or at 200% zoom of a 1280 px window               | 1.4.10, 1.4.4 |
| No sideways scrolling and no cut-off text with wide text spacing                   | 1.4.12        |
| The first 45 Tab stops show a visible focus, are on the screen and are not covered | 2.4.7, 2.4.11 |
| Nothing moves when the device asks for reduced motion                              | 2.3.3         |

It also goes through the skip link, the shortcuts window and the pane edges with the keyboard alone. `keyboard.spec.ts` does Pair Sum that way, from the setup page to the review: into the code editor and out, a run, the notes, the question before the end, and from the feedback to the replay and back. It does so with reduced motion, in the light theme, and at 200% zoom in both themes. The other browser tests run axe on states that this one does not reach, such as open windows, a running interview and a recording. The component tests run axe too.

Programs find only part of the problems. They cannot tell whether words make sense, whether the order of things is logical, or what a screen reader really says.

## Browsers

| Browser | What ran | What was found |
|---|---|---|
| Chrome | Every browser test | |
| WebKit 2405, the engine of Safari, as Playwright ships it | Every browser test but those that need Chrome | Runaway recursion ended Python before it could say why: the learner now reads `RecursionError`. Recording, its file format and playing back work with a generated sound in place of a microphone |
| Firefox 1586, in a Linux container | The same | Requests that hung for ever without a connection, a button that moved under the pointer, Python without a memory limit: all repaired ([cross-browser](release/10_CROSS_BROWSER_TESTING.md)) |

WebKit and Firefox skip four tests: only Chrome can play a file in place of a microphone, and only Chrome says how far a page moves by itself. WebKit on a Mac is close to Safari, but it is not Safari on an iPhone.

## Found and fixed in step 20

- The edges between the practice room's panes could be moved with the keyboard but never showed the focus.
- The replay's slider had no height in a session where nothing happened.
- With wide text spacing, the header did not fit a phone, and neither did long headings.
- In high-contrast mode (Windows), main buttons lost their shape, and the timeline's marks, level meters, calendar days and the current page number could not be seen.
- The arrow of drop-down lists sat against the edge of the field.
- Hidden text for screen readers could make scrolling boxes wider or longer than they look.
- The skip link was not the first Tab stop in development builds.
- The shortcuts were only mentioned where they work. There is now a list at the bottom of every page. It has no key of its own, because single keys that work everywhere disturb screen readers and speech control (2.1.4).

## Found and fixed on 23 December 2026

- A button that was busy (Run examples, Submit, Save and others) lost the focus, because it was really disabled for that time. It now keeps the focus, says that it is busy and does nothing when pressed.
- When the browser refused the microphone, the message did not say that typing is enough.

## Looked at

Screenshots of these were looked at during step 20. This is not the same as using the site:

- home, problem list, a demo and the shortcuts window at 360 px
- problem list, demo and dashboard in high-contrast colours
- settings at 200% zoom in the dark theme

The look was redone on 22 December 2026. These were looked at again in the new one:

- every main page in the light and dark themes, and at 390 px
- home, Learn, problem list, a demo and dashboard in high-contrast colours

In high-contrast colours the chosen tab looked like the others. It now has a line around it.

WebKit ran the whole suite on the new look on 28 December 2026. An earlier run on 22 December 2026 was stopped part of the way, at the owner's wish. It had one finding: with a long lesson scrolled down, a turn button half under the player's bar counts as too small.

## Still to do by a person

None of these have been done. Please write the date, the browser and what you found next to each one.

| Check                                  | How                                                                                  | Result   |
| -------------------------------------- | ------------------------------------------------------------------------------------ | -------- |
| VoiceOver with Safari on a Mac         | Press Cmd+F5. Sign up, answer a question, finish a practice session, read its review | not done |
| VoiceOver in the code editor           | Write and run a solution. Check that lines, errors and test results are read         | not done |
| VoiceOver with Safari on an iPhone     | Lesson player, a drill, the menu                                                     | not done |
| NVDA with Firefox or Chrome on Windows | As the first check                                                                   | not done |
| Real high-contrast theme on Windows    | Every page once                                                                      | not done |
| Keyboard alone, without a program      | A whole mock interview, from setup to review. A program does this, and Pair Sum      | not done |
| A real phone                           | Text size at its largest, the on-screen keyboard over forms, recording               | not done |
| Voice Control                          | Say the names of buttons on the practice and review pages                            | not done |
| Safari itself, on a Mac                | Every page once; the first question about the microphone; a real recording            | not done |
| Firefox                                | `E2E_BROWSER=firefox pnpm test:e2e` after `pnpm exec playwright install firefox`      | not done |
| Recording with a real microphone       | Allow it, refuse it, unplug it while recording, play it back, in each browser        | not done |
| Recording on a phone                   | Lock the screen and take a call while recording; go offline and come back            | not done |
| Full keyboard access on a Mac          | Safari's Tab goes past links unless it is turned on in Safari's advanced settings    | not done |
| Captions match the sound               | While listening to the clips in the admin pages                                      | not done |

## Known limits

- The code editor is small on a phone. The plain text editor is used when the full one cannot load.
- Tab indents in the code editor. Ctrl+M (Ctrl+Shift+M on a Mac) makes it leave the editor; the text under the editor says so.
- The timeline's marks and the charts are pictures. The same facts are beside them in words ("All moments" and "Show these days as a list").
- The text of a recording is made by a computer and may be wrong. Learners can correct it.

## When you add a page

1. Add it to the list in `e2e/accessibility.spec.ts`.
2. Use the components in `src/components/ui`. They have the labels, focus styles and target sizes.
3. Show `Skeleton` while loading, `ErrorState` with a way to try again, and `EmptyState` with something to do.
4. Never use `outline-none` on something that can be focused: in Tailwind 4 it also cancels a later `outline-3`.
5. Give a scrolling box `relative` if it has `sr-only` text in it, and `tabIndex={0}` with a name if nothing in it can be focused.
6. A coloured mark that carries meaning needs `forced-color-adjust-none`, and the same fact in words.
