# 02 Repository and architecture

**Verdict: PASSED.** The code matches [ARCHITECTURE.md](../../ARCHITECTURE.md); no part in the picture is missing or pretended.

## Size at `d4b4e76`

| Part | Files | Lines |
|---|---:|---:|
| Website `apps/web/src` | 433 | 62,700, of which 9,822 generated |
| Browser journeys `apps/web/e2e` | 30 | 5,020 |
| API `apps/api/thinktrace_api` | 157 | 28,100 |
| API tests | 75 | 17,500 |
| Content tools and their tests | 51 | 9,000 |
| Scripts and infrastructure | 27 | 2,100 |
| Content | 481 | 146,000 |

401 commits between 14 and 30 December 2026. That pace is the first thing a reviewer will ask about ([25](25_INTERNSHIP_PORTFOLIO_REVIEW.md)).

## The parts

- **Website:** React, with the practice room, the replay, the interviewer and the Python worker all in the browser.
- **API:** one FastAPI program, 123 operations. The worker for jobs runs inside it on a computer and as a process of its own when hosted.
- **PostgreSQL** holds accounts, content releases, events and the jobs. No Redis, no queue, no search server.
- **Files:** a folder, or a private S3 bucket.
- **Shared contract:** the format of an event is a JSON schema in `packages/contracts`; types for the website are generated and checked.

## Judgement

| Decision | Judgement |
|---|---|
| Sessions as numbered events, kept in the browser first | Right for this product, because feedback and replay need moments. It is the best part of the project, and it held under test ([09](09_EVENT_SYSTEM_AND_REPLAY.md)) |
| Jobs as rows in PostgreSQL | Right for this size: saved with what they belong to, nothing more to run |
| Learners' Python in the browser | Right: no server runs strangers' code. The price is that results can be faked and hidden tests can be read, which the documents say |
| The interviewer's rules three times (browser, API, tools) | Defensible for working offline, and shared cases hold them together. Still the most expensive choice to maintain |
| Feedback by about 200 hand-written ideas | Honest and private, but it reaches a ceiling ([12](12_FEEDBACK_ENGINE_EVALUATION.md)) |
| An admin area with second step, switches, beta numbers, audit log | More than a product without users needs. It works; do not extend it |

No rewrite is justified.
