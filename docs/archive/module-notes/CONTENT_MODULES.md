# Content modules 7, 17–22, 25 and 26

> **Out of date.** Working notes of 15 to 18 December 2026, kept as they were. Numbers and "not generated yet" are of those days. [STATUS.md](../../STATUS.md) says what is true now.

Written 2026-12-15 at the owner's request. All content is an AI-assisted draft for ThinkTrace and needs the owner's review.

**Audio scripts are approved and recorded.** The owner approved recording all 64 clips in chat on 2026-12-15. They were added to the expansion inventory (categories code-review, knowledge and resume) and recorded in batches b110 to b113. Approval to record is not a record of the owner listening to each clip.

| Module | Content | Items | Verified by `tests/test_knowledge.py` | Audio clips |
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

## Module audio

| Item | Amount |
|---|---|
| Clips | 64 |
| Characters | 4,079 |
| Credits | about 2,040 at the plan rate |
| Voices | questions in the interviewer voice; code-review intros in the instructor voice |

Recorded 2026-12-15 in batches b110 to b113: 64 clips, 2,025 credits charged. The owner raised the approved cap to 111,650 credits used for this. Live usage after b113 was 111,509 of the 131,000 prepaid credits, with no overage. Transcript checks flagged two clips, for British vs American spelling only: cr-duplicate-sorts-input (neighbours) and db-normalization (normalise, denormalise). See AUDIO_EXPANSION_STATUS.md.

## Second question set

On 2026-12-16 a second set of 8 questions was added to each knowledge module: 48 questions in all,
14 of them with a runnable Python or SQL example that `tests/test_knowledge.py` runs. The audio
scripts are `know-os-2`, `know-cc-2`, `know-db-2`, `know-net-2`, `know-oop-2` and `know-se-2`
(3,122 spoken characters). The owner approved recording them in chat on 2026-12-16 ("Yes, record
them"); they were recorded in b114 to b116 (48 clips, 1,548 credits, all 48 transcripts pass).

## Third question set and second resume set

On 2026-12-16 a third set of 8 questions was added to each knowledge module (48 questions, 12 with
runnable Python or SQL examples that `tests/test_knowledge.py` runs), and 8 more resume prompts
(still without example answers). The audio scripts are `know-os-3`, `know-cc-3`, `know-db-3`,
`know-net-3`, `know-oop-3`, `know-se-3` and `resume-2`: 56 clips, 3,676 spoken characters. The
owner approved recording them in chat on 2026-12-16 ("Yes, record them"); they were recorded in
b117 to b120 (56 clips, 1,823 credits). 55 of 56 transcripts pass; `oop-factory` is marked for
listening because speech recognition heard "plain" as "plane".

## Fourth question set and third resume set

On 2026-12-16 a fourth set of questions was added to the knowledge modules (47 questions: 8 per
module except databases, which has 7; 11 with runnable Python or SQL examples that
`tests/test_knowledge.py` runs), and 8 more resume prompts (still without example answers). A
drafted eighth database question, on inner and left joins, was dropped because it repeated
`db-join` word for word. The audio scripts are `know-os-4`, `know-cc-4`, `know-db-4`, `know-net-4`,
`know-oop-4`, `know-se-4` and `resume-3`: 55 clips, 3,396 spoken characters. The owner approved
recording them in chat on 2026-12-16 ("Yes, record them"). All 56 were recorded in batches b125 to b128 for 1,866
credits. 53 transcripts matched the script exactly; three are flagged for the owner to listen to,
because the speech recogniser wrote a different word for one term (`os-numa`: "Pneuma" for NUMA;
`db-backups`: "backup" for "back up"; `oop-duck-typing`: "duct" for "duck"). None of them has been
re-recorded.

## Fifth question set and fourth resume set

On 2026-12-16 a fifth set of 8 questions was added to each knowledge module (48 questions, 12 with
runnable Python or SQL examples that `tests/test_knowledge.py` runs), and 8 more resume prompts
(still without example answers). Before writing, each question was compared with every existing
question by wording and by topic; two drafts that repeated existing material (Python threads for
network-bound work, already in `cc-gil`, and finding unmatched rows, already in `db-join`) were
replaced. The audio scripts are `know-os-5`, `know-cc-5`, `know-db-5`, `know-net-5`, `know-oop-5`,
`know-se-5` and `resume-4`: 56 clips, 3,756 spoken characters, about 1,880 credits. The owner approved
recording them in chat on 2026-12-16 ("Yes, record them"). All 56 were recorded in batches b125 to b128 for 1,866
credits. 53 transcripts matched the script exactly; three are flagged for the owner to listen to,
because the speech recogniser wrote a different word for one term (`os-numa`: "Pneuma" for NUMA;
`db-backups`: "backup" for "back up"; `oop-duck-typing`: "duct" for "duck"). None of them has been
re-recorded.

## Sixth question set and fifth resume set

On 2026-12-17 a sixth set of 8 questions was added to each knowledge module (48 questions, 9 with
runnable Python or SQL examples that `tests/test_knowledge.py` runs), and 8 more resume prompts
(still without example answers). Before writing, each question was compared with every existing
question by wording and by topic; the closest pair (`resume-own-mistake` and
`resume-did-not-go-to-plan`) shares about a quarter of its key words. The audio scripts are
`know-os-6`, `know-cc-6`, `know-db-6`, `know-net-6`, `know-oop-6`, `know-se-6` and `resume-5`:
56 clips, 3,846 spoken characters, about 1,920 credits. The owner approved recording them in chat on
2026-12-17 ("Yes, record them"). All 56 were recorded in batches b129 to b132 for 1,907 credits; the
first flow reached the provider's 1,000-node limit during b131, so the last 14 clips were recorded on
a new flow (the two rejected calls were not charged). 55 transcripts matched the script exactly;
`cc-events` is flagged only because the speech recogniser spelled "synchronisation" with a z, and it
has not been re-recorded. To make room under the 124,090 cap, the unused
headroom of ten fully recorded categories was lowered by 1,950 credits in all (see `ceiling_changes`
in `content/audio/expansion/inventory.json`); the reserve is unchanged.

## System design walkthroughs and more behavioural questions

On 2026-12-18 the owner asked in chat to use all the remaining ElevenLabs credits on new audio. The
system design module grew from 8 to 20 topics (web crawler, distributed cache, unique ids, ride
matching, video streaming, ticket booking, leaderboard, job scheduler, product search, metrics,
payments and a code judge were added). Every topic now has a spoken walkthrough of about 800 to 950
characters (`walkthrough`, voiced as `<id>-walkthrough`), and the file has a short framing paragraph
(`framing`, voiced as `sd-intro`). The behavioural module grew from 10 to 32 questions; like the
first ten, they have a structure and what to include or avoid, and no example answers. Before
writing, each new question was compared with the existing ones, and three drafts that overlapped
were replaced.

The audio scripts are `sd-2`, `sd-walk-1`, `sd-walk-2`, `sd-3` and `behave-2`: 55 clips, recorded
in batches b133 to b136 for 10,579 credits. To fit them, categories that were fully recorded are now
judged by what their clips actually cost rather than by the estimate (the owner's choice), the
reserve was reduced to what retakes had already used, and the cap was raised to the account limit
of 131,000 (see `ceiling_changes` in `content/audio/expansion/inventory.json`). 48 of the 55
transcripts matched the script exactly, 6 differ by one word, and `sd-leaderboard-walkthrough` may
have dropped the word "update"; none has been re-recorded, and no one has listened to them yet.

## Still to write

These modules do not have content yet:
- Performance Review (module 15);
- Personalized Recommendations (module 16).

Both depend on session data from the app more than on static content.
