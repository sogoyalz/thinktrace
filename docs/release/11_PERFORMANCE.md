# Speed

Status: **PASS in the laboratory; field data NOT TESTED.** Everything here is one MacBook pretending to be a slow phone. What visitors get can only be known once there are visitors.

## The profile

Chrome 159 at 412×823, the processor 4 times slower, 1.6 Mbit/s down, 0.75 up, 150 ms away, nothing cached. The built site and the API ran on the same computer. Middle value of 3 loads. Limits: main content 2.5 s, movement 0.1, answer to a press 200 ms.

`node scripts/paint.ts` measures it, as part of `bash scripts/perf.sh pages`, and fails above a limit. Until now only Lighthouse did this. It loads pages at full speed and estimates the rest, so it missed the worst fault: the front page jumping when its font arrived.

## Before and after

Before is commit `c7287b5`. Milliseconds, except movement.

| Page | Main content before | after | Moved before | after | Answer to a press |
|---|---|---|---|---|---|
| Front page | 1,588 | 1,564 | **0.239** | 0.002 | – |
| Learn | 2,092 | 1,980 | 0.001 | 0.002 | 32 |
| Problems | 1,712 | 1,448 | 0.002 | 0.002 | – |
| Questions | 1,760 | 1,596 | 0.048 | 0.048 | – |
| Sign in | 1,588 | 1,460 | 0.025 | 0.025 | 24 |
| Dashboard, signed in | 2,128 | 2,272 | 0.000 | 0.000 | – |
| One question, signed in | **2,680** | 2,260 | 0.000 | 0.000 | 56 |
| Debugging drills, signed in | 2,092 | 1,924 | 0.000 | 0.000 | 16 |

First paint is at about 1.15 s on every page, before and after. The dashboard became 0.14 s slower, because it now also fetches the shared recording code.

## What was changed

- **A stand-in font.** Until the site's font has loaded, the device's own is stretched to the same width, so lines break in the same places. Preloading the font also stopped the jump, but made every first paint 0.2 to 0.3 s later, so it was dropped.
- **Fewer small files.** A question asked for 29 files after the first script, six at a time. Code for recording and code for controls now travel in one file each: 15 files. The first script stays at 132 KB (gzip). Putting all shared code into the first script was tried too: it gained nothing and delayed the first paint by 0.3 s.
- **The storage library** (Dexie, 31 KB) loads after a question's words, not before.
- **Pages keep still while answers arrive** one after another, for signed-in learners on slow connections. With every answer delayed by 0.1 to 1 s, the interview set-up moved by 0.35, the dashboard by 0.26 and the drill lists by 0.28. Now none moves by more than 0.07. In a browser that has not seen the account before, the menu and the reminder about the e-mail address still arrive late, once. `e2e/still.spec.ts` holds the limit.

## What is large, and why it stays

| Part | Size (gzip) | When it loads |
|---|---|---|
| Code editor (Monaco) | about 870 KB in three files | Only where code is edited |
| Python (Pyodide) | several MB, kept by the browser | Only when a page can run code |
| First script | 132 KB: React 202 KB, router 98 KB and queries 32 KB before gzip | Always |

A run of learner code may take 512 MB of memory. Before, it could grow to 4 GB and end the whole tab.

## The API

Not changed in this respect since the [audit](../audit/): with 20 learners at once, half the answers took 8 ms or less, 95% took 19 ms or less, 99% 30 ms or less. On a free host's 0.1 processor the first start took 31 s and a wake-up 28 s.

## Not measured

- Real phones, real networks, and HTTP/2, which most hosts use and which makes many small files cheaper.
- The practice room on the slow profile: its editor is large, and it is meant for a computer.
