# Comparing the feedback with people

**Status: not done.** No person has annotated any session, so nothing is known about how often the feedback agrees with a human reviewer. This folder holds what is needed to find out. Do not fill in results that nobody produced.

What programs can measure is in [BASELINE.md](BASELINE.md). It is not an answer to the question below.

## The question

For each of the six parts of an explanation: do people who judge independently see what the rules say they found? And do those people agree with each other? If they do not, there is nothing to compare the rules with.

## What is needed

- At least 30 sessions from at least 10 people who agreed to it ([CONSENT.md](CONSENT.md)), over at least 8 problems. Fewer can test the procedure, not the feedback.
- At least two reviewers who can solve these problems and have not worked on the rules ([ANNOTATION_GUIDE.md](ANNOTATION_GUIDE.md)).
- The owner's go-ahead before anybody's session is used.

## Steps

1. **Samples.** Put one JSON file for each session in `private/evaluation/samples/` (git ignores `private/`). Leave out names, addresses and anything else that says who it was.

   ```json
   {
     "id": "s-014",
     "source": "learner",
     "person": "p-07",
     "consent": {"version": "1", "date": "2027-01-15"},
     "problem_id": "pair-sum",
     "statements": ["I would keep each value I have seen in a map."],
     "code": "def pair_sum(nums, target): ...",
     "tests": "9 of 9 passed"
   }
   ```

   `source` is `learner`, or `written` for scripts made to try out the procedure. A `learner` sample without `consent` is refused. `person` is a random code, the same for all sessions of one person, so that ten sessions of one learner do not count as ten people. The list that says who has which code stays apart from the samples.
2. **Review pages.** `uv run python -m tools.evaluation page --reviewer r1` makes one page that works offline. It never shows what the rules found, and each reviewer gets the samples in another order. The page saves its answers as a file.
3. **Agreement.** Put the files in `private/evaluation/answers/` and run `uv run python -m tools.evaluation agree`. It gives, for each part, how often two reviewers agree and Cohen's kappa, then the same for the rules against the reviewers where those agree. Three mistakes are counted apart, always as "so many of so many": praise for something that is wrong or not there, good explanations that were missed, and warnings without a reason. "Check this" is not read as "wrong", because it only asks the learner to look again. What was left out, and why, is counted too.
4. **Reading it.** Agree on the bar before looking. Suggested: kappa between reviewers of at least 0.6, or the guide is unclear and must be mended first. Then report every number, also the poor ones, with the count of samples.

`--written` makes a page from the project's own teaching scripts, to try the procedure. Results from those are marked "procedure only" and say nothing about the feedback.

## Keeping it reproducible

The report names the version of the rules, the number of samples, people, problems and reviewers, and the SHA-256 of the samples and of each answer file. The rules do not see a sample's `tests` line; reviewers do. Say so with the results. The rules must not be tuned on these samples and then measured on them again: keep a third aside.

## If a reviewer stops halfway

The page keeps the choices in the browser. "Save my answers" also gives a file, and "Go on from a saved file" loads it again, on another computer too. Each file names the samples it was made for. When the samples change, old files are refused instead of being counted: make the pages again before anybody starts.
