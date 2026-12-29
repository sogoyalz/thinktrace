# Design, accessibility and performance

## Screens

17 pages were measured in Chrome at 11 sizes from 320×568 to 2560×1440, and at the sizes that 125%, 133%, 150% and 200% zoom leave of a laptop screen: no sideways scrolling, nothing cut off, no script errors. The smallest touch area is 26 px high. These are emulated sizes, **not real phones**.

Small things left as they are: the hint text in two search fields is cut off on phones, and some topic lists repeat themselves ("Stack, stacks").

## Accessibility

| Check | Status |
|---|---|
| axe for levels A and AA on about 60 pages, light, dark and phone width, Chrome and WebKit | PASS |
| A whole problem by keyboard alone, also at 200% | PASS |
| Reduced motion, text spacing, visible focus | PASS |
| Screen readers, voice control, high contrast on Windows | NOT TESTED: needs a person |

This is not a statement that the site meets WCAG 2.2 AA.

## Speed

Built site, Lighthouse's slow phone, middle of three runs:

| Page | Score | Largest part visible | Blocked | Shift |
|---|---:|---:|---:|---:|
| Home | 94 | 3.1 s | 0 ms | 0.001 |
| Learn | 93 | 3.2 s | 0 ms | 0.001 |
| Practice | 97 | 2.6 s | 0 ms | 0.000 |
| Questions | 97 | 2.6 s | 0 ms | 0.001 |
| Sign in | 98 | 2.4 s | 0 ms | 0.024 |

2.5 s is called good, so four of five pages are slightly over it.

API with 20 learners at once, 2,299 requests, no errors: half within 8 ms, 95 of 100 within 19 ms, 99 of 100 within 30 ms. The slowest is `/dashboard/summary` (27 ms for 95 of 100). This is on a fast Mac; at the free host's size the lists of lessons and problems took 0.2 and 1.0 s.

Memory in one tab, after the browser was told to clean up:

| Use | Start | End |
|---|---:|---:|
| 132 page changes | 7.0 MB | 10.2 MB, flat after the 66th |
| 48 runs in a practice room | 20.1 MB | 23.7 MB |
| The room opened and left six more times | 23.6 MB | 24.3 MB |

Page elements and listeners return to where they started: no leak found.

No repair here was about speed, so there is no before and after. The one measured change is the time a learner waits after a database outage: from "leave this work out?" to an automatic retry.
