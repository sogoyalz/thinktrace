# Reasoning replay, interviewer and feedback

**There is no AI model in the running product, apart from optional speech to text.** Replay is exact, the interviewer follows written rules, and feedback compares words. Descriptions of the project must say so.

## Replay: verified

The state at a moment is worked out from the event list with a binary search.

| Test | Result |
|---|---|
| 6,000 random jumps in 60 random sessions, against a simple model, with events in mixed order | 0 wrong |
| The same jump repeated | Same result |
| Build for 1,000 / 10,000 / 20,000 events | 0.5 / 7.3 / 23 ms |
| Jump, 95 of 100 | under 0.01 ms |

Not measured: how exactly the sound lines up with the code when a real microphone is used.

## Interviewer: works, reacts to buttons

8 stages, 26 signals, 44 rules, 4 hint levels, and recorded lines or text.

| Test | Result |
|---|---|
| 20,000 random interviews, 397,290 steps | No repeated line, no hint skipped, hints only when asked for or stuck |
| Stages reached, rules used | All 8; every event has a rule |
| Only buttons pressed, nothing said or written | All stages done in 37 seconds, with praise on the way (TT-03) |

It "adapts" to the learner's own report, test results, pauses and time. It does not understand an answer.

## Feedback on answers

287 knowledge questions, each answered in seven ways by a script. The scale is 0 to 3; "none" means no rating.

| Answer given | Result |
|---|---|
| The question's own key points | 3 for all 287 |
| **The same words in random order** | **3 for 208 (72%), 2 for 69, 1 for 8** |
| Every point denied | none for 280 |
| The answer to another question | none for 276 |
| Common mistakes stated as true | none for 233, 1 for 53 |
| "I am not sure" | none for all 287 |
| The question repeated | 1 for 17, 2 for 2 |

It recognises denial and unrelated answers well. It cannot tell a sentence from a pile of its words.

## Feedback on sessions

Six criteria, 0 to 3 each, so 18 at most. The candidate's lines of the project's own example interviews were used as notes.

| Input | Sessions | Mean of 18 | Range |
|---|---:|---:|---|
| Strong interviews | 25 | 16.9 | 16 to 18 |
| Recovery interviews | 30 | 14.8 | 9 to 18 |
| Weak interviews | 30 | 2.7 | 0 to 6 |
| **A strong interview for a different problem** | 25 | **13.7** | 8 to 18 |
| **Strong interviews with the words shuffled** | 25 | **12.5** | 7 to 16 |
| **One invented paragraph of nonsense** | 1 | **17** | |

- The strong interview beat the weak one for all 25 problems that have both.
- This does not show accuracy. The examples were written for this project, so the test is not independent.
- The last three rows show the limit: the rules reward the form of a good explanation (TT-02).

**Done well:** each point quotes the learner and links to the moment. Silence is "Not observed", not a bad mark. Learners can object, and an accepted objection no longer counts. The pages say that rules can be wrong.

## Speech to text

faster-whisper on the project's own server, off by default. One browser journey records a computer voice, makes text, uses it in feedback and corrects it. Accuracy with real voices and accents was not measured.
