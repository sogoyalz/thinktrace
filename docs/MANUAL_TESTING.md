# What a person still has to try

Programs cannot answer these. About two and a quarter hours in all, without the long listening. Write the date and what you saw; "not done" is a fine answer, a guess is not.

**Before you start:** `pnpm dev`, the content imported ([README](../README.md#run-it-on-your-computer)). For sound: `uv run thinktrace-api upload-audio` in `apps/api` (needs the private recordings).

## 1. Listening (30 minutes)

Open the listening page as [CONTENT_REVIEW.md](CONTENT_REVIEW.md#the-sound) says.

| | Try | Good when | Date, result |
|---|---|---|---|
| [ ] | The clips it puts first, beginning with `sd-leaderboard-walkthrough` | Every word is there. That one may have dropped "update" | |
| [ ] | One clip of each of the five voices | The voice fits; no cut at the end | |
| [ ] | Ten clips with "O of n log n", names of structures, or code | Said as an engineer would | |
| [ ] | One whole lesson and one whole interview on the site | Words on the page and sound agree | |

All 2,282 clips take about 4.6 hours. This sample is not a review of all of them.

## 2. Your own microphone (20 minutes)

| | Try | Good when | Date, result |
|---|---|---|---|
| [ ] | Chrome: start Pair Sum, allow the microphone, talk for two minutes while you code, end the session | The review plays your voice, and the place in the sound fits the code | |
| [ ] | Reload the page while recording | It says what happened; the part before is kept | |
| [ ] | Refuse the microphone | You can go on with notes, and it says how to allow it | |
| [ ] | Pull out or switch the microphone while recording | A clear message, no lost session | |
| [ ] | Delete the recording | It is gone from the review | |
| [ ] | The first line again, in Safari | The same | |

## 3. A real phone (20 minutes)

The site only listens on this computer, and phones allow the microphone only over https. Until there is a staging site, use the phone simulator of Xcode or Android Studio for the layout, and leave the rest open.

| | Try | Good when | Date, result |
|---|---|---|---|
| [ ] | Front page, a lesson, a question, a drill | No side scrolling; text can be read | |
| [ ] | Practice room with the keyboard open | You can still see what you type | |
| [ ] | Turn the phone; text at the largest size | Nothing is cut off | |
| [ ] | iPhone and Android: record, lock the phone, come back | It says what was kept | |

## 4. Without a mouse, and with a screen reader (40 minutes)

VoiceOver starts with Cmd+F5. [ACCESSIBILITY.md](ACCESSIBILITY.md) has the full list.

| | Try | Good when | Date, result |
|---|---|---|---|
| [ ] | Only the keyboard: sign up, solve Pair Sum, end, open the review | You never get stuck, also not in the code editor (Ctrl+M, then Tab) | |
| [ ] | VoiceOver in Safari: the same way | Each button says what it does; the results of the tests are read out | |
| [ ] | VoiceOver: play a replay and jump from a finding | You know where you are | |
| [ ] | Zoom to 200%; then the system setting for less motion | Nothing overlaps; nothing moves by itself | |

## 5. Reading (30 minutes)

| | Try | Good when | Date, result |
|---|---|---|---|
| [ ] | Five problems you know well | You would give them to a friend | |
| [ ] | One session of your own: read the feedback | Each quote is yours, and each remark is fair | |
| [ ] | Let someone who has never seen the site finish one session, without help | They finish. Write down where they stopped | |

Send what goes wrong as an issue, or write it here.

## 6. Your own Google account (10 minutes)

Needs the two Google keys in `.env` ([DEVELOPMENT.md](DEVELOPMENT.md#signing-in-locally)). The automatic tests use a stand-in, so only this shows that the keys and the address at Google are right.

| | Try | Good when | Date, result |
|---|---|---|---|
| [ ] | Continue with Google on the sign-up page, with an address that has no account yet | Google names the right app. You agree to the terms, and the account is there without a password | |
| [ ] | Sign out, then continue with Google again | You are in at once, in the same account | |
| [ ] | With an address that has a password account | It asks for that password once. The next time it does not | |
| [ ] | Press Cancel, or go back, at Google | The sign-in page says so in plain words, and nobody is signed in | |

## Tried without a person, 23 December 2026

None of this ticks a box above. It only says what is left for the person.

| Part | What was tried | What it leaves open |
|---|---|---|
| 1, listening | All 2,237 files (2,282 clips) measured: none missing, damaged, distorted or cut off, and no pause of a second. A second speech recogniser (`small.en`, offline) heard every file; 2,174 match their script exactly for it or for the first one. In eight of the other 63 both heard something that sounds different: `ivb-open-14`, `dbg-3-10-hint`, `ex-compare-1-09`, `fu-sorted-first-match-1`, `bd-good-05`, `studio-course-order`, `merge-intervals-strong-12`, `ah-hash-maps-01`. The second one hears "update" in `sd-leaderboard-walkthrough` | The owner then heard the eight: six are right, `dbg-3-10-hint` and `ex-compare-1-09` ("dweck" for "deque") are not. Whether the voices sound natural in the rest. No clip counts as heard because of the programs |
| 2, microphone | Chrome with a recording in place of the microphone: recorded, kept over a reload, played in the review, turned into text by the real speech model, and quoted in the feedback (`recording.spec.ts`, `transcript.spec.ts`) | A real voice in a real room, refusing or pulling out the microphone, Safari |
| 5, reading | The front page, signing up and starting Pair Sum, clicking only what the pages offer. Two things were wrong and are mended: signing up forgot the chosen problem, and the front page said that everything opens without an account. Three more were mended afterwards: a visitor could not read a problem before signing up, the list of topics had about 50 names for 30 problems, and the box for notes was cut off on a laptop | Whether a person who does not know the site understands it. This was not a participant of [the pilot](https://github.com/sogoyalz/thinktrace/blob/13cdd7c/docs/pilot/README.md) |
| 6, Google | The button opens Google's own page, which names ThinkTrace and takes the return address. Google accepts both keys: a made-up code is refused as `invalid_grant`, not `invalid_client` | Signing in with a real account, and each row of the table |
