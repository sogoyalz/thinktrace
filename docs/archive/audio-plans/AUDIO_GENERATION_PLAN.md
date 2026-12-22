# ThinkTrace — Four-day ElevenLabs asset generation plan

> **Out of date.** From 14 to 18 December 2026, kept as a record and not updated. What is true now is in [STATUS.md](../../STATUS.md).

**Date:** December 14, 2026 · **Status:** proposed; no API calls or spending executed.  
**Read alongside:** PROJECT_PLAN.md. Exact expiration time, remaining credits, model rates and rights must be checked in the actual account. Target to complete critical generation on December 16, with December 17 for recovery and backup, assuming expiry around December 18. If earlier, prioritize P0 immediately. Do not wait to build the frontend.

## 1. Strategy: spend on durable educational assets, not infrastructure

The project must remain usable without a paid voice service. Generate original, pedagogically useful worked interviews and reusable prompts now. Keep scripts, captions, audio and manifest under stable IDs. Use local speech recognition for learner recordings later. Use local or browser speech for dynamic feedback if available and explicitly configured. A prerecorded clip is not a live adaptive agent; label it honestly.

ElevenLabs documentation describes paid-plan commercial-use rights and billing-cycle behavior. Account-specific plan terms and voice restrictions control. Verify the intended bundled application distribution separately from publishing standalone audio, derivative datasets, or redistributing rights to third parties. Do not include ElevenLabs output in a dataset to develop, train, fine-tune or improve AI models or services unless expressly permitted by terms. This plan uses audio as educational playback content. Do not use any candidate/student recording or cloned voice without explicit permission. Use stock voices with appropriate rights; no impersonation of professors, interviewers, or actual employers. Disclose that examples are AI-generated fictional dialogue.

## 2. Day 1: account and environment checklist

- Open ElevenLabs account billing/usage page. Record remaining balance B, paid plan type, exact expiry date/time/timezone, whether overage or pay-as-you-go enabled, rates for each candidate model/voice, concurrency and input limits. Confirm cancellation/renewal settings directly; do not let a coding agent modify billing.
- Read current terms, use policy, and voice-specific rights; capture dated source URLs/notes, non-sensitive generation receipts and plan evidence in a private folder. Keep invoice and API key private. If unsure about redistribution, keep audio private until clarified.
- Choose one instructor/interviewer voice and one candidate voice; optional second candidate only if budget. Stock voices, clear English, natural but moderate speed, distinct enough to identify roles. Names/IDs recorded privately. Do not imitate a real person or treat an accent as poor reasoning.
- Install/check Python, official ElevenLabs SDK or HTTP client, ffmpeg/ffprobe, JSON validation, test tooling. Pin dependency versions after checking official docs. Store `ELEVENLABS_API_KEY` in environment/keychain, not command-line arguments, frontend, git or logs. Use restricted key and provider spending limit if available. Disable paid overages manually if appropriate. No auto-billing changes.
- Create private working directory and scripts independently of full application. Confirm a local player can read desired output format. Prepare five to ten samples of short/long prompt, O(n), O(log n), negative numbers, code vocabulary, and two-speaker turns.
- Dry run only first; ask owner to approve exact spend cap. Check actual cost after a small authorized pilot before bulk. If API billing differs from estimate or remaining balance cannot be verified, stop rather than guess.

## 3. Content priorities

P0 is enough for a credible demo. P1/P2 optional only after P0 assets are usable. Prefer quality and diversity of teaching patterns over thousands of disconnected clips. Each script is original and reviewed for technical accuracy. Avoid copyrighted LeetCode text, actual interview recordings, student submissions, or proprietary employer questions.

| Priority | Asset category | Target count | Assumed average characters | Estimated characters |
|---|---|---:|---:|---:|
| P0 | Reusable interview prompts | 40 | 90 | 3,600 |
| P0 | Five good example interviews, ~12 turns each | 60 | 170 | 10,200 |
| P0 | Five flawed/recovery contrast interviews, ~8 turns each | 40 | 150 | 6,000 |
| P0 | Short feedback and communication drills | 30 | 130 | 3,900 |
| P0 | Onboarding and navigation prompts | 10 | 90 | 900 |
| | P0 subtotal | 180 | | 24,600 |
| P1 | Ten more good examples, ~12 turns | 120 | 170 | 20,400 |
| P1 | Ten contrast examples, ~8 turns | 80 | 150 | 12,000 |
| P1 | Concept introductions | 20 | 650 | 13,000 |
| P1 | Common mistakes and drill feedback | 50 | 130 | 6,500 |
| | P1 subtotal | 270 | | 51,900 |
| P2 | Additional advanced topics and scenarios | 150 | 170 | 25,500 |
| | Total illustrative inventory | 600 | | 102,000 |

These are estimates, not actual generated scripts, durations or credits. At verified effective 0.5 credits/character, P0 costs ~12,300 before reserve, P0+P1 ~38,250; at 1 credit/character, twice those amounts. Dialogue models or newer pricing may differ; check account-specific rates. Budget with actual submitted string lengths and any model-specific billing. Keep 20–25% reserve for quality fixes and reconciliation. Reserve is not automatic retry spend. Approximate P0 audio duration ~27 minutes at 6 characters/word and 150 words/min, not a guaranteed output length.

### Credit allocation tiers

| Remaining B | Recommended strategy (assumes verified 0.5 credit/char, 20% reserve) |
|---:|---|
| 5,000 | Up to ~8,000 chars; prompts + one or two complete good examples + a short contrast |
| 10,000 | Up to ~16,000 chars; prompts + five good examples, reduce contrast if necessary |
| 30,000 | Up to ~48,000 chars; all P0 + selected P1 |
| 60,000 | Up to ~96,000 chars; P0 + P1 + some P2 |
| 100,000 | Up to ~160,000 chars; full proposed inventory plus optional reviewed assets if justified |

At a 1-credit/character rate the character allowance halves. Formula: `max_chars = floor((B - reserve_credits - already_committed_credits) / verified_rate)`; for mixed models sum per-request estimates. No need to burn remaining credits if no valuable content or rights uncertain. Never turn on overages automatically.

## 4. Original example scripts: how they should sound

Use short separate turns for each speaker to synchronize code snapshots precisely. Normalize text for speech while keeping display text unchanged. Explain decisions naturally, not a long textbook lecture. Include one intentional mistake only when later coaching clearly labels/corrects it. A learner should hear how to recover from uncertainty, not a perfect memorized answer.

### 4.1 Pair Sum — good worked interview (starter script)

Problem contract: Return any pair of distinct indices with values summing to target, or an empty list if none. Input list may contain duplicates, negatives or be empty. Return indices in ascending order. Original problem wording to be finalized in content pack; do not copy a platform's text. Reference algorithm: scan left to right, check complement in seen map before storing current index; expected O(n) time and O(n) auxiliary space under ordinary hashing assumptions.

| ID | Speaker | Script (spoken text) | Code/teaching checkpoint |
|---|---|---|---|
| pair-good-01 | interviewer | Given a list of integers and a target, return two distinct positions whose values add to the target. If none exist, return an empty list. Walk me through your approach. | Starter code |
| pair-good-02 | candidate | First, can I assume that the numbers may include duplicates and negatives? And if several pairs are valid, is any one pair acceptable? | Clarification |
| pair-good-03 | interviewer | Yes. Return any valid pair in ascending index order, and never reuse the same index. | Contract |
| pair-good-04 | candidate | A simple approach is to try every pair. I would start the inner loop after the outer index, so I never reuse an element. That takes quadratic time and constant extra space. | Nested-loop alternative |
| pair-good-05 | candidate | I can avoid searching the remaining list repeatedly. For each value, I need its complement, which is the target minus the current value. A hash map can remember values I have already passed. | Optimization |
| pair-good-06 | interviewer | Why does looking only at earlier elements still find a valid pair? | Correctness probe |
| pair-good-07 | candidate | Any valid pair has an earlier and a later position. By the time I reach the later one, the earlier value is already in the map. So if a pair exists, I will find one when I reach its later position. | Invariant |
| pair-good-08 | candidate | I will check whether the complement is present before storing the current number. This order matters because a single three must not be paired with itself when the target is six. | Check before insert |
| pair-good-09 | candidate | Now I will implement the scan. For each index and value, I compute the complement, return the saved index and current index if it exists, otherwise remember the value. | Final implementation |
| pair-good-10 | interviewer | What examples would you test? | Testing probe |
| pair-good-11 | candidate | I would test a normal pair, two equal values such as three and three, one value alone, negative numbers, and an empty list. I will also test a list where no pair sums to the target. | Test cases |
| pair-good-12 | candidate | The expected time is linear because each element is visited once and hash map lookups are expected constant time. In the worst case for storage, the map contains a linear number of distinct values, so extra space is linear. | Complexity |

Reference code for synchronized trace (verify with independent oracle before approval):

```python
def pair_sum(nums, target):
    seen = {}
    for i, value in enumerate(nums):
        complement = target - value
        if complement in seen:
            return [seen[complement], i]
        seen[value] = i
    return []
```

Contrast/recovery script:

| ID | Speaker | Spoken text | Teaching purpose |
|---|---|---|---|
| pair-recover-01 | interviewer | Tell me how you would find two positions that add to the target. | Introduction |
| pair-recover-02 | candidate | I think I will put each value in a hash map, then check if its complement exists. That should be linear. | Flawed ordering intentionally |
| pair-recover-03 | interviewer | What would happen with a list containing only three and a target of six? | Counterexample |
| pair-recover-04 | candidate | Ah, if I insert the three first, the lookup finds the same index. That violates the distinct positions requirement. | Identify failure |
| pair-recover-05 | candidate | I will reverse those two operations. I will check the map first, then insert the value only if there is no match. | Correction |
| pair-recover-06 | interviewer | Can you justify why the corrected order works with two separate threes? | Probe |
| pair-recover-07 | candidate | The first three is recorded after its failed lookup. At the second three, the first index is already in the map, so the two returned indices are distinct. | Reasoning |
| pair-recover-08 | candidate | I will test the single three, the two threes, and a no-match case before submitting. | Recovery behavior |

Do not present intentionally incorrect early code as final correct solution; show exact revision at each turn and a clearly labeled correction. Do not generate audio until all scripts have been verified and approved for spending.

### 4.2 Remaining P0 script outlines (expand to full original turns)

- Sorted First Match: clarify sorted ascending list, return first index or -1. Compare scan vs lower-bound binary search; explain half-open interval [lo,hi), midpoint and termination; handle duplicates and empty list. Contrast candidate stops at arbitrary duplicate; interviewer requests first index; candidate adjusts invariant. Say “order of log n” clearly; do not claim binary search on unsorted arrays.
- Balanced Delimiters: only defined bracket characters, empty input valid. Explain stack of unmatched openers, matching closer, early failure, final empty stack, linear time/space. Contrast count-only logic fails on `([)]`; correction verifies nesting.
- Shortest Grid Route: unweighted traversable grid, four neighbors, start/end validated, return shortest edge count or -1. Explain queue, visited on enqueue, BFS layer invariant, why DFS doesn't guarantee shortest route, O(rows × cols). Contrast duplicate queueing or weighted assumption; correct without overstating failure of all alternative algorithms.
- Tree Inorder: defined binary tree JSON schema, return values left-root-right. Explain base case, recursive call stack, O(n) time/O(h) auxiliary excluding output. Contrast assuming O(log n) stack for all trees; discuss skewed case and alternative iterative stack.

For every lesson, write 8–12 turns, code trace anchors, one test run, one correctness justification, one edge-case prompt, complexity and optional recovery. Human review each before generation. Drafted script count is not a completed audio inventory.

## 5. Reusable prompt bank (first 40)

Use the interviewer voice for all. Keys stable; categories and stage permissions stored in JSON. These can be played on request in any matching practice stage.

| ID | Prompt | Category |
|---|---|---|
| intro-01 | Take your time to read the problem. Tell me when you're ready to begin. | setup |
| intro-02 | Can you summarize the problem in your own words? | understanding |
| clarify-01 | What assumptions are you making about the input? | assumptions |
| clarify-02 | Is there anything about the requirements you would like to clarify? | assumptions |
| clarify-03 | What should the function return if no valid result exists? | assumptions |
| clarify-04 | Can multiple different outputs be correct for this problem? | assumptions |
| clarify-05 | How would empty input affect your approach? | assumptions |
| approach-01 | Walk me through the simplest approach you can think of. | approach |
| approach-02 | What data structure are you considering, and why? | approach |
| approach-03 | Can you think of an alternative approach? | approach |
| approach-04 | What is the main bottleneck in your current solution? | approach |
| approach-05 | Is there work you could avoid repeating? | optimization |
| approach-06 | What trade-offs are you making between time and memory? | optimization |
| correct-01 | Why does your approach work? | correctness |
| correct-02 | What must remain true after each iteration? | invariant |
| correct-03 | How do you know your algorithm will terminate? | correctness |
| correct-04 | Could your approach overlook a valid solution? | correctness |
| correct-05 | Can you trace your algorithm on a small example? | correctness |
| correct-06 | What changes if the input includes duplicate values? | correctness |
| correct-07 | What would make this assumption invalid? | correctness |
| code-01 | Explain the next step you want to implement. | implementation |
| code-02 | What is the purpose of this variable or data structure? | implementation |
| code-03 | Has your implementation changed your original approach? | revision |
| code-04 | How will you handle the boundary of this loop? | implementation |
| test-01 | Which test would you run first? | testing |
| test-02 | Can you think of a case where this code might fail? | testing |
| test-03 | What do you expect this test to return? | testing |
| test-04 | How would you test the smallest valid input? | testing |
| test-05 | How would you test the no-solution case, if one is possible? | testing |
| test-06 | What did you learn from that failing test? | debugging |
| test-07 | What would you change to fix the observed failure? | debugging |
| complex-01 | What is the time complexity, and why? | complexity |
| complex-02 | How much additional memory does your solution use? | complexity |
| complex-03 | Does your time bound depend on any assumptions? | complexity |
| complex-04 | How does the input size affect the number of operations? | complexity |
| complex-05 | Are there cases where this approach performs differently? | complexity |
| support-01 | You can take a moment to think before answering. | support |
| support-02 | If you change your mind, explain what led to the change. | support |
| wrap-01 | Please summarize your final approach and its trade-offs. | wrap-up |
| wrap-02 | Is there anything you would improve if you had more time? | wrap-up |

Add targeted drills: explain brute force to optimized approach; justify invariant; define edge case; compare queue/stack; explain expected vs worst-case hash lookup; explain why nested loops aren't always quadratic; explain how to recover after a failed test. Feedback clips must be generic teaching statements, not claims about an actual user's recorded session unless backed by evidence at runtime. Keep prompts short and respectful, not scripted pressure or repeated demands to speak.

## 6. Audio file and manifest design

Generate each turn or prompt separately by default. This avoids needing forced alignment for every multi-speaker exchange. Use optional dialogue-with-timestamps endpoint for one complete showcase only after verifying rate, model/voice compatibility, alignment metadata and rights. Preserve original output plus normalized derivative if required. Use MP3 (supported sample rate/bitrate from API) for playback, avoid transcoding already-compressed media repeatedly. Capture actual duration via ffprobe. Each script ID references a code snapshot ID, not arbitrary fabricated audio timestamp.

```json
{
  "schema_version": 1,
  "asset_id": "pair-good-05",
  "priority": "P0",
  "category": "worked-interview",
  "lesson_id": "pair-sum-good",
  "speaker_role": "candidate",
  "display_text": "I need the complement: target - value.",
  "spoken_text": "I need the complement, which is the target minus the value.",
  "code_snapshot_id": "pair-snap-03",
  "voice_alias": "candidate_a",
  "voice_id": "<actual-approved-id>",
  "model_id": "<verified-available-model>",
  "output_format": "<verified-format>",
  "voice_settings": {},
  "request_digest": "<sha256-of-canonical-request>",
  "path": "audio/private/pair-good-05.mp3",
  "file_sha256": "<sha256>",
  "duration_ms": null,
  "estimated_credits": null,
  "actual_credits": null,
  "status": "draft",
  "review_status": "pending",
  "generated_at_utc": null,
  "rights_status": "verify-before-redistribution"
}
```

Use JSONL ledger and JSON manifest or SQLite ledger with exported JSON. States: draft -> reviewed -> queued -> in_flight -> generated -> validated -> approved_for_private_playback; public distribution separate explicit rights review. Error states: failed, ambiguous_charge, rejected, skipped_budget. Unknown usage = null, not zero. Include request ID if provider returns it, response status, estimated and reconciled actual spend, retry attempt, not API key. Use stable filenames independent of text, path sanitize IDs, no path traversal. Store raw text/display and normalized spoken versions for captions. Include `rights.json` describing plan, date, voice rights, permitted use and public packaging status, without account secrets.

## 7. Implement the generation CLI before running real requests

Proposed CLI commands (not yet implemented; coding agent must create and test them):

```sh
python -m tools.audio.plan --manifest content/audio/manifest.json --balance <B> --reserve-percent 20 --dry-run
python -m tools.audio.validate --scripts-only
python -m tools.audio.generate --priority P0 --limit 8 --max-credits <APPROVED_PILOT_CAP> --execute
python -m tools.audio.generate --priority P0 --max-credits <APPROVED_TOTAL_CAP> --resume --execute
python -m tools.audio.validate --assets --ffprobe
python -m tools.audio.pack --private --output ./private/thinktrace-audio-pack.zip
```

`--execute` plus explicit cap required for network. Default dry-run. Cap is cumulative per approved run/ledger scope; not reset by restart. Refuse ambiguous cap/balance. Do not use these illustrative commands before CLI exists. Never put API key on shell command line or in argument history.

### 7.1 Methods

1. `load_manifest(path)` validates schema, role/voice mapping, priority, unique IDs, approved script state, model-specific length and settings, canonical request fields. Reject unreviewed script or unknown model rate. Normalize Unicode/punctuation only intentionally; no hidden script changes.
2. `canonical_digest(request)` hashes exact text, voice/model/settings/output format and relevant seed/pronunciation configuration via stable sorted JSON. Changing any generation input invalidates cache. Never claim deterministic voice output, only deterministic request identity.
3. `estimate_cost(asset, verified_rates)` computes conservative charge; include all text submitted and rounding/multipliers if account rules specify. `plan` filters cache hits, orders P0 reusable prompts then complete lessons by group, uses group budget so partial interview not accidentally created when avoidable. Reserve 20%, report per-model subtotal, pending/ambiguous charges, complete/skipped groups and uncertainty.
4. `ledger.reserve(digest, amount)` transactionally checks remaining authorized cap and conservative balance before HTTP. Initially concurrency 1; increase only after provider limit and budget reconciliation verified. Record in-flight before request so crash cannot silently generate duplicate paid asset. Existing approved file verified by checksum => reuse with no request.
5. `generate(asset)` calls pinned official SDK or documented API `POST /v1/text-to-speech/{voice_id}` with correct model and format. Read official current SDK docs, validate signature; never hardcode a model just because an old tutorial used it. Respect request timeout, response content type, safe bounded response size, and rate limits. Stream bytes to temp file; only rename after file decoding and checksum. Optionally fetch documented alignment endpoint if required; separate cost. No user microphone data is sent.
6. Retry only safe cases: e.g. explicit non-billed validation or rate-limit failure verified by API semantics, bounded backoff with jitter, max 2 retries where authorized, honor Retry-After. A timeout or connection loss after request send may have charged; mark ambiguous and stop for reconciliation, do not automatically resend. No assumption of API idempotency. Never use a new key to circumvent limits.
7. `validate_audio` runs ffprobe safely (fixed args, bounded duration/files), checks nonempty decode, expected MIME, duration >0, checksum, no clipping/long blank where practical, transcript metadata and references. Automated checks cannot establish correct pronunciation/meaning; listen and review P0 manually. Flag suspicious duration relative to word count; do not reject solely from heuristic. Keep raw and normalized files linked with checksums.
8. `approve(asset)` records manual QA: speaker, intelligibility, technical correctness, matching script, appropriate pacing, missing phrases, weird artifacts, rights status. Corrections use new request digest/revision; preserve old files/charges for audit, only regenerate after approval within reserve.
9. `pack` produces private asset pack, manifest, transcripts/VTT or turn captions, code anchors, checksums, original scripts, usage ledger (redacted) and rights notes. Use paths relative to pack. Validate archive contents and test extraction into temp directory. Verify offline playback on a different browser/player.
10. `resume` loads ledger and checks files, cleans temp safely, skips approved cached assets, stops on unresolved ambiguous requests, reports all failed/skipped. No infinite batch, no background cron, no automatic subscription renewal.

### 7.2 Test cases for generator (all with fake API)

- Dry-run makes zero HTTP calls; no network with missing `--execute`, cap, approved scripts or rate.
- Duplicate request hash reuses file, changed voice/text/settings causes new key; invalid checksum is not a cache hit.
- Budget reserve transactional; cap enforced across retries/restarts; over-budget group skipped; unknown cost blocks.
- Response invalid/truncated, empty file, timeout after possible charge, 429 with Retry-After, 401 and bad voice; errors never log key or raw auth.
- Atomic writes, crash between API and manifest, ambiguous state, recover partial and no silent retry.
- Wrong speaker/incorrect script marked rejected; manifest can't label unreviewed output approved.
- Archive has no secrets, private raw account records or absolute paths. Checksums verify after extraction. Offline playback smoke test.

## 8. Quality review and audio synchronization

For individual turns, choose clip per role and maintain manifest duration; code snapshot is shown at start of corresponding turn unless authored anchor says otherwise. Compute sequence offsets from measured clip durations and explicit gap_ms, not estimated word count; use player elapsed for seek. Example lessons are predetermined and do not require runtime ASR. For optional single dialogue file, store provider timestamps and verify alignment against actual audio; map turns to start/end, flag uncertainty. Generate captions from authored script and verify spoken text; VTT can contain turn-level timings, not fake word timings. Ensure audio, captions and code all remain navigable separately.

Review rubric: correct content (mandatory), correct voice/role, natural pacing, technical terms pronounced intelligibly, complete utterance, no extra words, audible volume, rights verified for intended use. Listen to every P0 clip; sample optional P1/P2 and review all that will ship publicly. No automatic claim that ASR comparison proves correctness; avoid using ElevenLabs output as AI-model training/improvement dataset. Maintain text-only fallback for every clip.

## 9. Four-day execution sequence

| Day | Must complete | Stop condition |
|---|---|---|
| Dec 14 | Verify expiry/credits/rates/rights; draft P0 manifest; review first problem and scripts; implement dry-run and ledger tests; approve pilot | No real requests until approved cap and reviewed scripts |
| Dec 15 | Generate 5–10 samples, reconcile actual charges; complete 40 prompts + Pair Sum good/recovery; verify and back up | Stop on rate discrepancy, quality failure or ambiguous charge |
| Dec 16 | Generate remaining P0 complete lesson groups, drills; add P1 only if budget and time; manual QA | P0 playable and checksums validated before P1 |
| Dec 17 | Finish P0 gaps, inspect balances, regenerate only approved failed clips, final manifest/private pack, duplicate backup, offline playback | No dependency on active plan; no new risky generation near deadline |

Use actual expiration, not assumed date. Prioritize prompts, one complete lesson, then five full lessons; if time is short, skip bulk optional clips. User controls billing and approval. No need to finish ThinkTrace itself in these four days.

## 10. Deliverables and completion gate

- Private source manifest with actual reviewed text, stable IDs, generation settings and role/voice mapping.
- Real audio files, validated duration/checksum, captions and turn-to-code references for all generated clips.
- Redacted usage report: planned/actual credit balance, successful/failed/ambiguous requests, unused reserve, cache hits, missing items.
- Private backup in at least two locations; restore test and playback with internet off. Do not upload private pack or publish audio without verified rights and user approval.
- Separate rights review and public content packaging decision. Default source repository excludes audio until rights clear; ship text fallback or a small rights-cleared demo pack.
- CLI source, unit tests with fake API, setup instructions and no committed secrets. No need to renew ElevenLabs for core product.

## 11. Current sources / verification

- Billing and commercial use: https://elevenlabs.io/docs/overview/administration/billing
- Pricing (model and account rates can change): https://elevenlabs.io/pricing/api
- TTS model options: https://elevenlabs.io/docs/overview/capabilities/text-to-speech
- Dialogue endpoint and timing: https://elevenlabs.io/docs/api-reference/text-to-dialogue/convert-with-timestamps
- SDK: https://github.com/elevenlabs/elevenlabs-python
- Prohibited use policy (especially AI training/improvement and consequential decisions): https://elevenlabs.io/use-policy

This document is a plan and includes one drafted worked interview and a prompt bank, not 600 finished scripts or generated audio. The actual remaining account balance, exact expiry and redistribution permissions are not available to the planner. Confirm those before spending.
