# Core product: what changed, and what it is worth

24 December 2026. Work on the default branch at `17e3baa`, in five branches. It was merged the same day with pull request 7, as `7d52e31`. Nothing is deployed. This report describes the work at that point, with the feedback rules of revision 9; [FEEDBACK_REPORT.md](FEEDBACK_REPORT.md) has what changed since.

**In short:** spoken words now reach the feedback where the server can listen, and the site says plainly when they do not. The feedback praises wrong statements far less. **It still cannot tell whether an argument is right.** Nobody outside the project has used any of this.

## 1. What was built

| | Before | Now |
|---|---|---|
| **Speech** | Somebody could speak for a whole interview and read feedback that ignored it | The setup page, the room and the review each say whether spoken words count. The server knows beforehand whether it can listen. It uses the graphics chip where there is one, and the CPU if that fails |
| **Feedback** | A reason with the right words was "Signs found" | "Not checked", with the quote, and an input on which a well-known wrong idea fails. Costs are compared with how the solution works |
| **First visit** | A box to tick for the microphone | Speak and code, type and code, or speak and type, and what each gives. Nothing is recorded before "Start recording" |
| **Review** | The same warning and the same exercise several times | One warning, one question, one next step, each exercise once |
| **Tests** | 1 or 2 website tests failed in some full runs | They wait for the state they check. No limit was raised |
| **Journeys** | No interview in one sitting without a reload; the connection was only blocked for one address | Three whole interviews: only typed, only spoken, and with the connection really gone |

The search route `/api/v1/search` was looked at and left alone: every list has its own search, so connecting it would add a feature nobody asked for. Decide after people have tried the site ([DEVELOPMENT.md](DEVELOPMENT.md)).

## 2. Before and after

**Feedback**, 113 cases sealed before the change, run once on each version ([FEEDBACK_REPORT.md](FEEDBACK_REPORT.md)):

| | Before | After |
|---|---:|---:|
| Wrong statements praised | 26 of 37 | 4 of 37 |
| Wrong statements recognised | 5 of 37 | 9 of 37 |
| Praise that was deserved | 67% | 90% |
| Right statements praised | 52 of 67 | 36 of 67 |
| Right statements noticed and quoted | 52 of 67 | 56 of 67 |
| Right statements called wrong | 0 | 0 |
| "Not checked" | – | 34% |
| Exactly the wanted label | 52.2% | **41.6%** |
| Always saying "found" | 53.1% | 53.1% |

The last two rows are not hidden: by exact agreement the rules are worse than before, and worse than a constant answer, because "Not checked" is never the wanted label.

**Speech**, 171 technical terms in 5½ minutes of computer voices ([SPEECH.md](SPEECH.md)). Before, only the CPU was used:

| | CPU, 4 threads | Graphics chip |
|---|---:|---:|
| Times as fast as speaking | 7.6 | 26 |
| CPU time | 165 s | 9 s |
| Terms heard, clean and in noise | 168 / 157 | 168 / 160 |
| Words wrong, clean and in noise | 1.4% / 4.5% | 1.5% / 3.7% |

**Website tests that failed by chance:** 1, 2, 0, 0, 0 in five full runs before; none in five after. With the computer loaded four times over, 19 in four runs before and 2 after. Those two waited for the first page to be drawn at all.

## 3. What is still weak

- **The feedback does not understand.** 28 of 37 wrong statements are not called wrong; 24 of those are "Not checked" or "Not observed", 4 are praised. Right explanations in plain words were fully seen in 1 of 14 cases.
- A learner who reads "Not checked" may find it unhelpful. Nobody has been asked.
- The language model that comes with macOS was tried. It called 35 of 37 wrong statements wrong, and also 34 of 58 right ones. It is not used.
- All cases are synthetic, written with computer help by the same hand as the rules, with labels nobody else checked.
- Speech was measured with computer voices, never with a nervous person in an ordinary room. Linux servers and NVIDIA chips were not measured.
- A site without the speech model still cannot read spoken words. It says so.

## 4. Tests

On one Mac, with all five branches together:

| | Result |
|---|---|
| API, with a real database | 1,343 passed: 1,337 without the speech package, as on GitHub, and 6 that need it |
| Content and tools | 1,423 passed |
| Website | 888 passed |
| Browser journeys in Chrome, with the real speech model | 79 passed, none skipped |
| Types, lint, format, generated API types, build | Clean |
| Speed limits | Every page and every API route within its limit |
| Rehearsal of a deployment | Every step passed, with the two new database revisions, sound on and off, and a backup restored. Going back to `17e3baa` first failed: that version could not list a session set to "Speak and type". With the step now in [DEPLOYMENT.md](DEPLOYMENT.md) it passed, back and forward again |

**Skipped or not done:** Safari and WebKit, on the owner's decision. Firefox. Real phones, a real microphone, screen readers. Gitleaks was not available this time; the new commits were searched for keys and names by hand, and nothing was found. On GitHub all six jobs passed on the merged commit (run 51585627754). There, the spoken interview and the journey for speech to text are skipped, because its computers have neither the voice nor the model.

## 5. Speed and what it needs

- API with 20 learners at once: 95 of 100 answers within 29 ms (24 ms in the audit, on another run), no errors in 1,827 requests.
- Largest part of a page visible, on Lighthouse's simulated slow phone: 2.5 to 3.6 seconds on five pages. 2.5 is called good; the limit here is 4. It was not worked on.
- Speech on this Mac: about 2 to 3 seconds for a minute of speech on the graphics chip, about 8 on the CPU, with 1.1 to 1.3 GB of memory.
- A rented server without a graphics chip needs about 1.5 GB more memory, and will be slower than this Mac. Measure it first.
- Nothing that costs money was added, and no new package.

## 6. Privacy

- Sound and text stay on ThinkTrace's own server. Nothing is sent to another company.
- Recording and turning a recording into text are two separate agreements. Choosing "Speak and code" agrees to neither.
- Deleting a recording deletes the sound, the text and the feedback that quoted it. The spoken interview checks that the folder on the disk is gone. A second job looks again later, for files that arrived late.
- The feedback prototype with a language model ran on this Mac on written test cases, never on anything of a learner.

## 7. What only people can do

1. Approve the permission text and the problem for the five people, then watch them ([pilot](pilot/README.md)). The text now covers speaking, so it needs a new yes.
2. Speak into a real microphone, in Chrome, in an ordinary room.
3. Compare the feedback with one's own judgement ([evaluation](evaluation/README.md)).
4. Write down what learners really say when they are wrong. That would help the rules more than another round of rules.
5. Review the teaching content, and listen to the recordings.

## 8. Order of merging

Each branch contains the ones above it, so one pull request from the last brings everything:

1. `fix/browser-test-stability`
2. `fix/transcription-experience` (database revision 0017)
3. `improve/practice-onboarding`
4. `improve/feedback-reliability` (database revision 0018)
5. `test/complete-interview-journeys`

After it, run `uv run thinktrace-api db upgrade`. Feedback made before it is no longer shown, because it praised what nobody had checked: the review of an old session offers to make it again, and the dashboard fills as that happens.

## 9. Ready for five people to try?

**Yes, on the owner's computer,** once the permission text and the problem are approved, somebody has gone through the whole session once with a real microphone, and `/health` says `transcription_ready: true`. **Not on the internet:** there is no hosting.

## 10. Does it do what it promises?

**The practice, yes. The judgement, no.**

A learner can now speak through a whole interview, see their own words, correct them, and get back to the moment each one belongs to. That was broken, and works.

It cannot tell them whether their reasoning is right. It used to pretend, and now mostly does not. Whether practising here makes anybody better at explaining is not known.
