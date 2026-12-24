# Watching five people practise

**Status: not done.** Nobody has been watched yet. This folder holds what is needed. Leave every result empty until a person has produced it.

**What it answers:** where people get stuck, and whether they understand what the feedback says. **What it cannot answer:** whether anybody learns something. Five people are too few for that.

It runs on the owner's computer. No hosting is needed.

## Before the first person

- [ ] The owner agrees to the permission text below.
- [ ] The problem used has been read and approved by somebody who knows the subject. Pair Sum is the suggestion ([CONTENT_REVIEW.md](../CONTENT_REVIEW.md), the starter page).
- [ ] Five adults are asked, some sure of themselves with algorithms and some not. Not: anyone under 18, anyone you grade or employ, or anyone who may feel they cannot say no.
- [ ] You have done the whole session once yourself, with a watch.
- [ ] `private/pilot/` exists, with a copy of [sheet.csv](sheet.csv). Git ignores `private/`.

## Permission: read it out, and give it on paper

**Draft. The owner must approve it.** It covers being watched only. Using somebody's session to judge the feedback rules needs the separate consent in [CONSENT.md](../evaluation/CONSENT.md).

> I would like to watch you use a practice website for about 20 minutes. I am testing the website, not you.
>
> I will write down where you pause and what is unclear, under a code such as P03, not your name. I do not record you or the screen. You can type everything; you do not need the microphone. If you choose to speak, the website records your voice on this computer and turns it into text here. Nothing is sent anywhere, and I delete it today.
>
> The account is made for this session and I delete it afterwards, with everything in it. My notes are deleted within 90 days. I may tell others how many people managed something. I will not quote you unless you allow it separately.
>
> You can stop at any time, without a reason, and ask me to throw my notes away.
>
> [ ] I am 18 or older. [ ] I agree. Date: ________

Keep the answers apart from the sheet.

## Set up, for each person the same

1. Start the website and open a private browser window, so that nothing of anybody else is there.
2. Make an account called `P01`, `P02` and so on, with an address that is not real, such as `p01@example.com`.
3. Open the front page. Close everything else. Let the person choose between speaking and typing on the setup page, and write down which. Whoever speaks agrees on the screen first; delete the account the same day.
4. Prepare one session with a failed run, once, in an account of your own called `Example`. None of the examples on the site has one. Start Pair Sum, write the note "I check every value against a map, so it is O(n)", run the first code below, then the second, and end the session. Open its review in a second window that they do not see.

   ```python
   def pair_sum(nums, target):
       return [0, 1]
   ```

   ```python
   def pair_sum(nums, target):
       seen = {}
       for i, value in enumerate(nums):
           if target - value in seen:
               return [seen[target - value], i]
           seen[value] = i
       return []
   ```

## The session

Say this once, then be quiet:

> Imagine your interviewer wants to understand why your solution works. Start a practice session on Pair Sum, explain your plan, run a solution, and use the review to find one thing you would change. You can use notes or speak. You can stop at any time. I am testing the product. Your ability is not being graded.

| Minutes | What they do | What to watch, without steering |
|---|---|---|
| 0–2 | Start practising | The first click. Do they mix up lessons and practice? |
| 2–6 | Explain the plan | Do they know what is saved, and that typing is enough? |
| 6–10 | Run a solution | Do they connect a result with the code it belongs to? |
| 10–14 | Open the review and find a moment | The first thing they do there. What do they think "Signs found" and "Not checked" mean? |
| 14–18 | Explain what they would correct, and try again if they like | Is it about the reasoning, a test, or only the wording? |
| 18–20 | Talk | The questions below |

**When they are stuck,** count to twenty first. Then help with as little as possible, and write down the minute and your exact words. Write down whether it was the *website* or the *problem* that stopped them: only the first is a finding.

**Step in at once** if work may be lost, or if something private appears.

**If their first try is right,** they have no failed run to look at. Show them the session you prepared, and say that it is an example. It does not count as their failure.

**Ask at the end,** then wait. Do not defend the website.

1. Show me which part of your answer the site used.
2. What did the site actually know about your reasoning?
3. Was there a moment when it gave you the wrong impression?
4. If you solved this again tomorrow, what would you explain differently?
5. Which part would you remove?

Offer a second problem without asking for it. Whether they want one is worth more than a compliment.

**Afterwards:** delete the account in Settings.

## The sheet

One line for each person. `yes`, `no`, or empty when you did not see it. Empty is an honest answer; a guess is not.

| Column | `yes` means |
|---|---|
| `started_alone`, `ended_alone` | Without a word from you |
| `found_evidence` | Got from a finding to the moment in the replay |
| `label_understood` | Said in their own words that a label is about words found, not about being right |
| `specific_correction` | Named one thing in the reasoning or the code, not only "explain better" |
| `voluntary_retry` | Began another attempt without being asked |
| `work_lost`, `harmful_advice` | It happened. Write down what, at once |
| `first_obstacle`, `minute`, `help_given` | The first place where they stopped, when, and your exact words |

## What the numbers decide

Fixed before the first person, so that nobody moves the bar later.

| Result | Then |
|---|---|
| Any work lost, or confident advice that would do harm | Stop. Mend it before anyone else is asked |
| Fewer than 4 of 5 finish alone | Mend the way through practice first |
| Fewer than 3 of 5 find the evidence and name a real correction | Mend the review before the rules |
| 4 finish, and few understand the label | Change the words of the feedback first |
| All find the evidence, and nobody wants a second try | Ask whether the first one was worth it, before building more |
| None of these | Go on with hosting for a few invited people ([RELEASE_DECISION.md](../RELEASE_DECISION.md)) |

Rank what you saw by: lost work, then misleading feedback, then not being able to finish, then how often. Mend **one** thing, the biggest. Then repeat with five new people and the same task.

Publish only counts, such as "4 of 5". Never quotes, pictures or sessions.
