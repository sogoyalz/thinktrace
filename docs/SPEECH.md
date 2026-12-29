# Speech to text

ThinkTrace asks people to explain out loud. This page says when those words reach the feedback, what that needs, and how well it was measured to work.

## What a learner is told

A recording has two uses, and they are kept apart:

| | Listening to it again | Read for the feedback |
|---|---|---|
| Needs | The learner's agreement to record | The same, and a second agreement to have it turned into text, and a server that can do it |
| If something is missing | | The page says so before the session, beside the microphone, and above the feedback |

Nothing is recorded until the learner presses **Start recording**. The sound is turned into text on ThinkTrace's own server. It is never sent to another company.

The text can be corrected on the review page, and the feedback is then made again. Deleting a recording deletes its sound, its text and the feedback that quoted it, also while it is still waiting or being listened to.

## When it works

`transcription_ready` in `/health` is true when all of this is so:

- `TRANSCRIPTION_ENABLED` is true, and the TRANSCRIPTION switch in the admin pages is not off;
- a worker is running that can transcribe, with the package and the model's files in place. Each worker looks for them itself and says so with its heartbeat, so this also holds when the worker is on another computer.

It says that the files are there, not that every recording will succeed. When one fails, the learner reads that and can try again. If the graphics chip fails, the worker goes on with the CPU.

## Measurements

23 December 2026, Apple M5 (10 cores, 16 GB). Twenty technical sentences, each said by the computer's own voices: British, Australian and Indian English, 171 technical terms in all. "In noise" adds hiss 10 dB below the voice. `uv run --extra speech python -m tests.hear_sentences cpu` in `apps/api` repeats the measurement on another computer; its sentences are cut together a little differently, so its numbers differ slightly.

| Model and where it runs | Times as fast as speaking | CPU time for 5½ minutes | Most memory | Words wrong, clean / noise | Terms heard, clean / noise |
|---|---|---|---|---|---|
| `small.en`, graphics chip (chosen by `auto` on this Mac) | 26 / 27 | 9 s | 1.3 GB | 1.5% / 3.7% | 168 / 160 |
| `small.en`, CPU, 4 threads | 7.6 / 6.9 | 165 s | 1.1 GB | 1.4% / 4.5% | 168 / 157 |
| `small.en`, CPU, 2 threads | 5.3 | 119 s | 1.2 GB | 1.4% | 168 |
| `small.en`, CPU, 8 threads | 2.8 | 642 s | 1.1 GB | 1.4% | 168 |
| `large-v3-turbo`, graphics chip, noise only | 22 | 8 s | 2.4 GB | 2.3% | 164 |
| `large-v3-turbo`, CPU, noise only | 3.9 | 328 s | 2.3 GB | 2.9% | 162 |

- **These are computer voices reading clear sentences. They are not learners.** Nothing here says how well a nervous person in an ordinary room is heard. That needs people ([pilot](https://github.com/sogoyalz/thinktrace/tree/13cdd7c/docs/pilot)).
- The engine calls its support for Apple's graphics chip experimental. That is why the worker goes on with the CPU if it fails. `SPEECH_DEVICE=cpu` never uses it.
- More than four threads made it slower.
- Telling the model the technical words beforehand found one to six more terms, but turned the ordinary word "market" into "map". Inventing a technical word is worse than missing one, because the feedback would praise it. It is not used.
- With speech about other things, and with hiss alone, no setting made up technical words.
- The larger model hears a little better in noise and needs twice the memory. `small.en` stays the default.
- `pnpm test:speech` repeats a smaller check with the real model: ordinary, quiet (35 dB down), too loud, slow and fast speech, noise, a ten-second pause, one word, a recording that breaks off, and silence, noise and a hum, in which no words may be found. All twelve passed on 28 December 2026.
- The model ended a sentence at the next word, even when ten silent seconds lay between them, so the replay showed it too long. Passages now end where the voice does.
- Not measured: Linux servers, and NVIDIA chips.

A server without a graphics chip needs about 1.5 GB more memory for the worker, and about 10 seconds for a minute of speech on a CPU like this one. A small rented server will be slower: measure it before switching this on.

## Why on the server and not in the browser

| | On our own server | The browser's own speech recognition | A model that runs in the browser |
|---|---|---|---|
| Where the sound goes | Only to ThinkTrace | In Chrome, to another company by default | Nowhere |
| Cost while running | A bigger server | None | None |
| What each learner needs | Nothing | A browser that has it; not the same everywhere | A download of many megabytes, and a fast computer |
| Corrections, deleting, another device | One copy, already built | Would have to be built | Would have to be built |

The second breaks the promise that recordings stay with ThinkTrace. The third is possible and would suit a public site without a large server, but needs a new package and has not been tried.
