# What the interviewer does, rule by rule

Written by `uv run python -m tools.simulator --table` from `content/simulator/policy.json`. Do not change it by hand.

The interviewer follows these rules, and may ask one question about the learner's own words in place of a rule's line (below). Both work by fixed rules, without a language model. It never says that an answer was right. What sets a rule off is a button that the learner presses, or something that the room sees: code, a test run, the clock, a quiet spell, or certain words in the text of a recording. The first rule for the stage counts, and else the one for any stage.

- **or** between two lines: the first one that has not been said yet in this interview. No line is said twice.
- **the problem's own question**: the next follow-up that belongs to the problem and that stage.
- **the next hint**: one step up the ladder below. A new stage starts it again.
- When nothing is left to say, the learner is told so and carries on.

## Questions about the learner's own words

After most buttons the website sends the notes and the code to its API, which also has the text of recordings, if the learner agreed to transcription. It picks at most one question (`apps/api/thinktrace_api/simulator/listen.py`), in this order:

1. about a sentence that states something known to go wrong, or that the problem does not promise. The question is a small input or a question that shows it, never the correction;
2. about words and code that do not go together, such as a map that is not in the code, or a cost that does not fit the plan;
3. about what is still open at that moment: how the plan works, why it works, the time, the memory, where a cost comes from, or an input to test. Something the learner was unsure of comes first.

A question about the input is answered from the problem's own facts, if they have the answer. After two lines about a failing test there is a third way in. A question that belongs to the problem is left out when the learner's words answer it already.

The question takes the place of the rule's line. After "I answered the question" the stage also waits for the answer, so an answer can lead to another question. A stage has at most 1, 2 or 3 of them, as the learner chose, and none comes twice, so an interview always ends. When there is nothing to ask, or no answer within a second and a half, the rule below decides alone. The step keeps which question was asked, why, and the sentence in the notes that led to it.

The reading compares words with patterns. It can miss a slip, or a reason said in an unusual way. So it only ever asks.

## How the rules run

Three programs run these rules: this repository's reference (`tools/simulator.py`), the website (`apps/web/src/features/simulator/engine.ts`) and the API (`apps/api/thinktrace_api/simulator/engine.py`). All three are tested against the same interviews in `content/simulator/fixtures.json`. A session keeps the rules of the content release that it began with.

What stood behind each step is kept with it as `basis`: `room`, `notes`, `recording` or `button`. A recording shows that the microphone was on, not that the answer was right. With only a button, the website offers one short question to answer in the notes, once in each stage. It may be left, and changes none of this.

## The rules

| Stage | When | The interviewer says | Next stage | Why |
|---|---|---|---|---|
| opening | session begins | “Hi, thanks for joining. We have about forty minutes, and I'm mostly interested in how you think.”<br>“Please think out loud as you go. If you're unsure about something, just say so.”<br>“I'll read the problem once, and the full text is on your screen as well.” | understanding | greet, invite thinking aloud, then present the problem (its text is on screen) |
| understanding | learner restates the problem | “Walk me through the example. What should the answer be, and why?” | the same | check understanding on the example |
| understanding | learner asks about the input or output | “What exactly are the inputs, and what should the function return?” **or** “What should happen if the input is empty?” | the same | turn the question back to what is on the page |
| understanding | learner states an assumption aloud | “There's more than one way to read that part. Which reading are you using, and why?” | the same | make the assumption explicit |
| understanding | learner starts coding before any approach is stated | “No need to rush into code. A minute spent on the approach usually saves five later.”<br>the problem's own question about assumption **or** “What exactly are the inputs, and what should the function return?” **or** “What should happen if the input is empty?” | the same | slow down and probe an assumption first |
| understanding | learner states a working but slow approach | “Which part dominates the running time?” | optimization | ask where the time goes |
| understanding | learner states an efficient approach | “Why that approach? What about the problem points you toward it?” | approach | ask why that approach |
| understanding | learner answers the interviewer's last question | “Can you make up a small example of your own, one the given example doesn't cover?” **or** “What's the simplest approach that would work, even if it's slow?” | the same | one more example of their own, then on to a first idea |
| understanding | no progress in this stage for the app's stuck threshold | “It can help to try one small example by hand before thinking about the algorithm.” **or** the next hint **or** “Let's step back. What do we know for sure so far?” | the same | suggest a hand example, then hints |
| understanding | the learner's tests pass | “Convince me that would always give the right answer.” **or** “Is there another way you considered? What made you choose this one?” | implementation | it works before the interviewer heard an approach: ask for the argument, then go on from the code |
| approach | learner names an algorithm without saying why | “Convince me that would always give the right answer.” | the same | ask for justification |
| approach | learner states time and space cost | the problem's own question about reasoning **or** “What stays true every time your loop runs?” | the same | one reasoning probe |
| approach | learner answers the interviewer's last question | “Before you code, summarize the plan in two or three sentences.” **or** “Keep talking as you write. What is this part doing?” | implementation | ask for a short plan summary, then the code |
| approach | the stated cost contradicts the reference analysis | “Are you sure about that? Take another look.” | the same | invite a second look |
| approach | learner starts writing code after an approach | “Before you code, summarize the plan in two or three sentences.” | implementation | ask for a short plan summary |
| approach | no progress in this stage for the app's stuck threshold | the next hint **or** “Let's step back. What do we know for sure so far?” **or** “Try the smallest case that isn't trivial. What happens?” | the same | hint ladder, then step back |
| approach | the learner's tests pass | “Convince me that would always give the right answer.” **or** “Is there another way you considered? What made you choose this one?” | implementation | it works before the interviewer heard an approach: ask for the argument, then go on from the code |
| optimization | learner states time and space cost | the problem's own question about optimization **or** “Where is your solution doing the same work more than once?” | the same | point at repeated work |
| optimization | the stated cost contradicts the reference analysis | “Are you sure about that? Take another look.” | the same | invite a second look |
| optimization | learner states an efficient approach | “Why that approach? What about the problem points you toward it?” | approach | ask why the better approach works |
| optimization | learner answers the interviewer's last question | “What's the worst case, and what input causes it?” **or** “Suppose the input had a hundred million items. What would break first?” | the same | look for the input that hurts most |
| optimization | no progress in this stage for the app's stuck threshold | the next hint **or** “Let's step back. What do we know for sure so far?” **or** “Try the smallest case that isn't trivial. What happens?” | the same | hint ladder, then step back |
| optimization | learner starts writing code after an approach | “Before you code, summarize the plan in two or three sentences.” **or** “Keep talking as you write. What is this part doing?” | implementation | ask for a short plan summary |
| optimization | the learner's tests pass | “Convince me that would always give the right answer.” **or** “Is there another way you considered? What made you choose this one?” | implementation | it works before the interviewer heard an approach: ask for the argument, then go on from the code |
| implementation | learner writes code without explaining for a while | “Keep talking as you write. What is this part doing?” | the same | ask to narrate |
| implementation | learner abandons the current approach | “Switching approach is fine. Before you do, tell me what made you change your mind.” | approach | allow it, ask for the reason |
| implementation | learner says the code is finished | the problem's own question about implementation **or** “What does each variable hold at any moment?” | the same | one implementation probe |
| implementation | learner answers the interviewer's last question | “How would you test this?” | testing | ask for tests |
| implementation | no progress in this stage for the app's stuck threshold | “Take a second and read the last few lines out loud.” **or** the next hint **or** “Let's step back. What do we know for sure so far?” | the same | re-read, then hints |
| implementation | the learner's tests pass | “How would you test this?” | testing | the code works: ask what else to test |
| testing | a test the learner runs fails | “One of your outputs doesn't look right. Which one, and why?” **or** “Trace the example through your code, line by line.” | the same | point at the wrong output |
| testing | learner changes the code after a failure | “Good catch. How do you know the fix didn't break anything else?” | the same | the tests failed, the code changed and now they pass: ask how the fix was checked |
| testing | the learner's tests pass | the problem's own question about testing **or** “What if there's no valid answer at all?” | the same | one testing probe |
| testing | learner answers the interviewer's last question | “What are the final time and space costs of your solution?” | conclusion | ask the final cost |
| testing | no progress in this stage for the app's stuck threshold | “Trace the example through your code, line by line.” **or** the next hint **or** “Let's step back. What do we know for sure so far?” | the same | trace, then hints |
| conclusion | learner states time and space cost | the problem's own question about complexity **or** “Where does that cost come from in your code?” | the same | probe where the cost comes from |
| conclusion | learner answers the interviewer's last question | “Summarize your solution in a few sentences, as if to a teammate.” | the same | ask for a summary |
| conclusion | the stated cost contradicts the reference analysis | “Are you sure about that? Take another look.” | the same | invite a second look |
| conclusion | learner says they are done | “Do you have any questions for me?”<br>“That's all for today. Good luck with your practice.” | done | close |
| any | learner asks for a hint | the next hint **or** “Let's step back. What do we know for sure so far?” **or** “Try the smallest case that isn't trivial. What happens?” | the same | next hint level |
| any | no speech for the app's long-silence threshold (a check-in only; silence is never scored) | “Where's your head at right now?” **or** “Take your time. Silence while you think is fine.” | the same | check in once, then reassure; silence is never penalised |
| any | learner apologises for pausing | “Take your time. Silence while you think is fine.” | the same | pauses are fine |
| any | the stated cost contradicts the reference analysis | “Are you sure about that? Take another look.” | the same | invite a second look |
| any | a few minutes remain | “We're short on time, so let's leave that and move to testing.” | testing | move to testing |
| any | the session's time is over | “We're at time, so let's stop here.”<br>“That's all for today. Good luck with your practice.” | done | stop |
| any | a run passes some tests and then runs out of time | “Where is your solution doing the same work more than once?” **or** “Which part dominates the running time?” **or** “What's the worst case, and what input causes it?” | the same | right but too slow: point at repeated work |

## The hints

| Step | What it is |
|---|---|
| 1 | generic nudge |
| 2 | problem hint, level one |
| 3 | problem hint, level two |
| 4 | direct: the app then shows the problem's key idea as text |
