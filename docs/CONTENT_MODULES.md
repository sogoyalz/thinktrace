# Content modules 7, 17–22, 25 and 26

Written 2026-12-15 at the owner's request. All content is an AI-assisted draft for ThinkTrace and needs the owner's review.

**Audio scripts are drafts** (`review_status: draft`). They cannot be generated until the owner approves them and they are added to the expansion inventory with a ceiling.

| Module | Content | Items | Verified by `tests/test_knowledge.py` | Draft audio |
|---|---|---|---|---|
| 17 Operating systems | `content/knowledge/os.json` | 8 questions | structure, spoken text equals the script | `know-os-1`, 8 clips |
| 18 Concurrency | `content/knowledge/concurrency.json` | 8 questions, 3 runnable examples | each example produces the result the question states | `know-cc-1`, 8 clips |
| 19 Databases | `content/knowledge/databases.json` | 8 questions, 4 SQL examples | each runs in in-memory SQLite: index use, transaction rollback, left join, parameterised query | `know-db-1`, 8 clips |
| 20 Networking | `content/knowledge/networking.json` | 8 questions | structure | `know-net-1`, 8 clips |
| 22 Object-oriented programming | `content/knowledge/oop.json` | 8 questions, 6 runnable examples | encapsulation, composition, polymorphism, substitution, injection, abstract classes, mutable defaults | `know-oop-1`, 8 clips |
| 26 Software engineering and testing | `content/knowledge/testing.json` | 8 questions, 2 runnable examples | boundary cases and a retry test with a fake | `know-se-1`, 8 clips |
| 25 Project and resume communication | `content/resume/prompts.json` | 8 prompts, shared structure | no example answers, by design (a test fails if one is added) | `resume-1`, 8 clips |
| 7 Code review simulator | `content/code_review/reviews.json` | 8 reviews over 7 problem packs | the improved version passes every authored test for its problem; each correctness counterexample breaks the submission and passes the fix; each side effect is shown by running the code; each requirement finding is checked in the source | `cr-1`, 8 clips |

## Each knowledge question

| Field | Content |
|---|---|
| question | the spoken question |
| level | intro, core or deeper |
| key points | at least 3 points a strong answer covers |
| follow-ups | further questions an interviewer might ask |
| common mistakes | errors to watch for in an answer |

The learner answers aloud, and feedback compares the answer with the key points.

## Draft audio

| Item | Amount |
|---|---|
| Clips | 64 |
| Characters | 4,079 |
| Credits | about 2,040 at the plan rate |
| Voices | questions in the interviewer voice; code-review intros in the instructor voice |

After the queue and the reserve, the remaining headroom under the 109,500 cap is about 13,000 credits, so the drafts fit. Recording them needs the owner's approval.

## Still to write

These modules do not have content yet:
- Performance Review (module 15);
- Personalized Recommendations (module 16).

Both depend on session data from the app more than on static content.
