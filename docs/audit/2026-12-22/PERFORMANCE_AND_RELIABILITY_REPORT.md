# Performance and reliability

Apple M5, 10 cores, 16 GB, macOS, 22 December 2026. Everything ran on one computer, so there is no real network in these numbers.

## Pages

Production build in Chrome with Lighthouse: slowed processor (4 times) and phone network, middle of three runs.

| Page | First content | Main content (limit 4 s) | Blocked | Layout shift (limit 0.1) | Script | Performance | Accessibility |
|---|---:|---:|---:|---:|---:|---:|---:|
| Home | 0.76 s | 2.79 s | 0 ms | 0.001 | 137 KiB | 96 | 100 |
| Learn | 0.76 s | 3.09 s | 0 ms | 0.001 | 142 KiB | 94 | 100 |
| Practice | 0.76 s | 2.49 s | 0 ms | 0.001 | 143 KiB | 98 | 100 |
| Questions | 0.76 s | 2.79 s | 0 ms | 0.051 | 143 KiB | 96 | 100 |
| Sign in | 0.76 s | 2.48 s | 0 ms | 0.001 | 138 KiB | 98 | 100 |

## API

20 learners reading for 90 seconds: 2,188 requests, no failure, 24 a second.

| | Half within | 95 of 100 within | Slowest |
|---|---:|---:|---:|
| All 16 routes together | 11 ms | 24 ms | 104 ms |
| Slowest route, `/dashboard/summary` | 20 ms | 34 ms | 104 ms |

The project's limit is 200 ms for 95 of 100. This is a light load, not a stress test. Writing was not measured.

## In the browser

| | |
|---|---:|
| Python, first start | 1.5 s |
| Later runs | 1.2 to 1.5 s |
| Stop for an endless loop | 3 s |
| Replay of 20,000 events, build | 23 ms |
| Replay jump, 95 of 100 | under 0.01 ms |

One measurement series, in the development server.

## Reliability

| Situation | Result |
|---|---|
| Reload during a session or recording | Nothing lost; tested |
| Lost connection | Kept and sent later; tested |
| The same event sent twice | Stored once; tested |
| **Text the database cannot store** | **Session locked (TT-01)** |
| **Job that kills the worker** | **Repeats for ever (TT-05)** |
| One person storing a lot | No limit (TT-04) |
| Long recordings at once | Not measured (TT-09) |
| Backup and restore | Practised earlier on one Mac by the project; not repeated here |
| Full disk, days of running, many users | Not tested |
