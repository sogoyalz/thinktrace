# Recording and speech to text

Status: **PASS with artificial sound; a person's voice in a real room NOT TESTED.** No real microphone was used for this work.

## The way of a recording

| Step | Tried with | Result |
|---|---|---|
| Asks for agreement before the first recording; opens no microphone without it | Tests, Chrome and WebKit | PASS |
| Agreement cannot be saved: nothing is recorded | Tests | PASS |
| Microphone refused | Journey, Chrome and WebKit | PASS: says how to allow it, typing goes on |
| No microphone | Journey, Chrome and WebKit | PASS: says so |
| Muted microphone | Journey, Chrome and WebKit | FIXED AND VERIFIED: it recorded silence and said nothing. After 8 silent seconds it now asks to check the microphone |
| Microphone pulled out while recording | Journey, Chrome and WebKit | PASS: stops, keeps what there was |
| Microphone that gives no data at all | Seen while writing that journey | PASS: "Nothing was recorded. Check your microphone" |
| Plain that it is on | The bar stays in view while recording, in words, with clock and level | PASS |
| Released after stopping, leaving the page, checking an answer, or a failed start | Tests count open microphones | PASS |
| Recorded again | The new one replaces the old one only when it has started | PASS |
| Reload while recording | Journey | PASS: kept, closed, sent; does not start again by itself |
| Limit of 30 minutes, device full | Tests | PASS: stops, says why, keeps the parts before |
| Connection lost while sending | Tests | PASS: goes on where it was, sends nothing twice |
| Server refuses or has no room | Tests | PASS: stays on the device, learner chooses to try again or delete |
| Somebody else signs in on the device | Tests | PASS: another learner's recordings are never sent |
| Joined with FFmpeg, played in the review and in the history | Journeys | PASS |
| In step with the code in the replay | Journey and API tests with the times of the parts | PASS |
| Deleting | Journeys and API tests | PASS: sound, text and the feedback that quoted it |

## Speech to text

`pnpm test:speech` runs the real model (`small.en`) on artificial sound and passed on 28 December 2026: 52 engine tests and 4 browser journeys in 1 min 41 s.

| Sound | Expected | Result |
|---|---|---|
| Ordinary, slow and fast speech | The words | PASS |
| Quiet (35 dB down) and too loud | The words | PASS |
| Noise behind the voice | The words | PASS |
| A pause of ten seconds | The words, and passages that end where the voice does | FIXED AND VERIFIED (BUG-013) |
| One word; a recording that breaks off | What was said | PASS |
| Silence, noise alone, a hum | No words made up | PASS |
| Broken file, model missing, a failure on the way | The learner reads what happened, nothing is lost, and it can be tried again | PASS |

[SPEECH.md](../SPEECH.md) has the error rates. They come from computer voices and say nothing about nervous people, accents or poor rooms.

## With a real microphone

Only with that person's yes, and with sound they are willing to share. About 20 minutes; the table is in [MANUAL_TESTING.md](../MANUAL_TESTING.md#2-your-own-microphone-20-minutes). In addition:

1. Mute the microphone on the device, start recording, wait ten seconds: the notice appears. Unmute and speak: it goes.
2. Record two minutes while you code. End the session. The words must fit the code in the replay, within about a second.
3. Read the transcript next to what you said. Write down technical words that are wrong.
4. Sit a minute without a word, with the microphone on: no words may be made up.
5. Delete the recording. Sound, transcript and quotes must be gone.
