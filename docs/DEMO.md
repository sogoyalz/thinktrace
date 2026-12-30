# The Pair Sum demonstration

Four minutes, on your own computer. A browser test (`apps/web/e2e/demo.spec.ts`) goes through it with the texts of this page, so it works as long as that test passes. [PORTFOLIO.md](https://github.com/sogoyalz/thinktrace/blob/13cdd7c/docs/PORTFOLIO.md) has the short pitch, and answers to likely questions.

**Say at the start:** it runs on this computer and has never been online. The attempts are made up for the demonstration, and no learner has used it.

## Before

1. Start the website: `pnpm dev`. Create an account for this, with an `example.com` address. To lose the yellow line about the e-mail, open the link in the newest file in `.local/outbox`.
2. Go through it once from start to end. Delete both sessions afterwards on the History page.
3. Make pictures, for when something fails on the day:

   ```bash
   mkdir -p .local/demo && DEMO_PICTURES="$PWD/.local/demo" pnpm --filter @thinktrace/web exec playwright test e2e/demo.spec.ts
   ```

## The first try

Open Practice, Pair Sum, and start the session. Type this in the notes:

<!-- first note -->
```text
I put each value in the map before I look for its partner, so the partner is always there and no index is used twice.
```

And this in the editor, in place of all that is there. Then press **Submit**. It passes 6 of 9 tests:

<!-- first code -->
```python
def pair_sum(nums, target):
    seen = {}
    for i, value in enumerate(nums):
        seen[value] = i
        if target - value in seen:
            return [seen[target - value], i]
    return []
```

**Say:** "This sounds right. The tests say it isn't. The Python ran in this page; no server runs a learner's code."

## The review

End the session. The review opens by itself.

| Show | Say |
|---|---|
| Correctness: "Check this" | "The reason and the tests don't go together. It doesn't say why, because fixed rules can't know" |
| The question above the findings | "Which indices were in the map when you looked up the first value? With 3, 2, 4 and the target 6, the first 3 finds itself" |
| Under that question, beside "In a test run", press **Show … in the replay**. Scroll down to the code | "The code is rebuilt from the events, as it was when the tests ran. These are the ones that failed" |
| **Back to where you were** | |

## The second try

Press **Practise this problem again**. It starts empty, and the first attempt stays as it was. Notes:

<!-- second note -->
```text
I look for the partner before I store the value, because otherwise a value could pair with itself. When I reach the second value of a pair, the first is always in the map already. O(n) time and O(n) space, because the map can hold every value.
```

Code, in place of all that is there:

<!-- second code -->
```python
def pair_sum(nums, target):
    seen = {}
    for i, value in enumerate(nums):
        if target - value in seen:
            return [seen[target - value], i]
        seen[value] = i
    return []
```

Submit, and end the session. Correctness now says "Signs found": the tests pass, and the rules recognise two reasons, that no pair can be missed and that you look before you store. They still ask you to try it on an input of your own. Open "Show me an input to try".

## Say what it cannot do

- "**The rules do not understand.** They know about 200 ideas and mistakes. On cases written before the rules saw them, 87% of the praise was deserved and 70% of the wrong statements were asked about, and on the newest ones only about half; I wrote those cases myself, and nobody else has judged them yet. That is why there is no score."
- An example to try: "I use one variable for the minimum, because the minimum never changes when something is popped", on Min Stack. It is wrong. The review quotes it, does not say so, and gives an input that shows it.
- "Nobody outside the project has tried it yet. Watching five people comes next."

## If something fails

Show the pictures from `.local/demo`, or the example on the front page, which needs no account.
