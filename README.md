# ThinkTrace

**Learn to think, code and communicate like a software engineer.**

[![Checks](https://github.com/sogoyalz/thinktrace/actions/workflows/checks.yml/badge.svg)](https://github.com/sogoyalz/thinktrace/actions/workflows/checks.yml)

ThinkTrace is a website for practising technical interviews. It trains the part most coding sites leave out: explaining your thinking while you solve the problem.

![The front page, with a weak and a strong answer to the same question](docs/images/home.png)

**Status: version 0.9.0.** All parts are built. A demo is online at [thinktrace-x34g.onrender.com](https://thinktrace-x34g.onrender.com), on free hosting: it sleeps when nobody uses it, so the first page can take up to a minute. It sends no e-mail, so a forgotten password cannot be reset there. No person has approved the teaching content yet, the feedback has not been compared with what people would say, nobody but its owner has used it, and it has not been tried on a real phone. That is why this is not 1.0. [STATUS.md](docs/STATUS.md) has the details.

- [Why it exists](#why-it-exists)
- [How it works](#how-it-works)
- [The interviewer and the feedback](#the-interviewer-and-the-feedback)
- [What is inside](#what-is-inside)
- [What it does not do](#what-it-does-not-do)
- [Run it on your computer](#run-it-on-your-computer)
- [How it is built](#how-it-is-built)
- [Tests](#tests)
- [What comes next](#what-comes-next)
- [Contributing](#contributing)
- [More documents](#more-documents)

## Why it exists

Most practice sites check one thing: does your code pass the tests? An interview asks for more. You also have to:

- say what you are assuming;
- compare approaches and choose one;
- explain why your solution is correct and what it costs;
- test your own work and recover from mistakes;
- stay clear when you are unsure or interrupted.

Many people can solve a problem but struggle to talk through it. That is a skill, and it improves with practice. ThinkTrace gives you a place to practise it.

It is written for adults: university students, job seekers and working engineers.

ThinkTrace is an independent student project. Sourav Goyal designs, builds and runs it alone; there is no company behind it.

## How it works

1. **Learn.** Follow a course on explaining your reasoning, and go through example interviews turn by turn. Some show a weak answer next to a strong one.
2. **Practise.** Solve a problem in Python, answer a question or do a short drill. Say your answer out loud, type it, or both.
3. **Check.** Only after you answer do you see the points a good answer covers. Tick the ones you reached, then rate how it went.
4. **Come back.** Questions and drills return on a review date: sooner if they were hard, later if they were easy.

**With an interview ahead**, an account can make a plan: say what it is for, when it is and how much time you have, and get a list for every week. What you do anywhere on the site is ticked off by itself. The practice days can go into your own calendar as a file.

![A plan for six weeks, with the steps of the first one](docs/images/plan.png)

### An example

A debugging drill shows this code and says that it sometimes returns the same position twice:

```python
def pair_sum(nums, target):
    seen = {}
    for i, x in enumerate(nums):
        seen[x] = i
        if target - x in seen:
            return [seen[target - x], i]
    return []
```

You find an input that fails, fix your own copy, run it in the browser and explain the cause. Then you compare your explanation with the real one: each value is stored before the check, so with `[3, 2, 4]` and a target of 6, the 3 pairs with itself.

### The bigger idea

The goal is to connect what you said, what you wrote and which tests you ran on one timeline. Feedback points to the exact moment it is about, and you can replay the session from there. You can take a full mock interview, with an interviewer who asks about your own words, and record yourself while you talk.

![The practice room: the problem, the code editor and the tests](docs/images/practice-room.png)

![The review: one thing to do next, and findings that each quote the learner's own words](docs/images/review.png)

## The interviewer and the feedback

Both work by fixed rules. No language model reads, writes or judges anything, and nothing you say leaves the server.

![A mock interview: the interviewer asks about a sentence in the notes](docs/images/interview.png)

**The interviewer** goes through six stages, from understanding the problem to summing up. After each step it reads your notes, and the text of a recording if there is one, and picks the one thing most worth asking about: a statement that does not hold, words that do not fit your code, a cost without its memory, a step without a reason. It quotes your sentence, asks once, and goes on. With nothing to ask, or no connection, it follows its script. It never says that something is right or wrong. [INTERVIEWER.md](docs/INTERVIEWER.md)

**The feedback** looks for six parts of a good explanation. For each part it shows the sentence, code or test run it rests on, says what the rules cannot know, and has a button for "This is wrong". It gives no score, because an earlier version did, and an audit showed that the numbers followed words and not reasoning. [FEEDBACK.md](docs/FEEDBACK.md)

How good is it? Measured on 464 written cases, each labelled before the rules first saw it:

| | Before | Now |
|---|---:|---:|
| Cases where it said what the label says | 112 of 464 | 319 of 464 |
| Wrong statements it asked about | 66 of 243 | 171 of 243 |
| Its praise that was deserved | – | 145 of 166 |

So on these cases it misses about 3 of 10 wrong statements, and 1 in 8 times it praises something it should not. **On newer sentences it does worse:** of 215 cases written for an audit on 30 December 2026, it agreed with the label in 131 and asked about 39 of 82 wrong statements, so about half passed without a question. The labels are the project's own, not other people's. [How this was measured](docs/release/03_FEEDBACK_EVALUATION.md), [the audit](docs/audit/2026-12-30/12_FEEDBACK_ENGINE_EVALUATION.md)

## What is inside

| Part | What you get |
|---|---|
| Course | 16 chapters on explaining your reasoning, from understanding the problem to summing up |
| AlgoHear | 30 lessons that explain algorithms in words |
| Interviews | 90 example interviews to learn from |
| Coding problems | 30 original problems, such as Pair Sum, Merge Intervals and LRU Cache, each with hints and tests |
| Knowledge questions | 287 on operating systems, concurrency, databases, networking, object-oriented programming and testing |
| Personal questions | 40 about your resume and 32 behavioural |
| System design | 20 questions |
| Drills | 350 short exercises, in eight kinds |
| Guide | Six parts on getting an internship: when to apply, the stages, the coding interview, questions about you, how to practise, the day itself. Each names its sources |
| Plan | The weeks up to your interview, made by fixed rules from your date, your time and what you want more of |

### The drills

| Drill | Amount | What you do |
|---|---:|---|
| Spoken exercises | 120 | Explain an idea, compare two, work out a cost or list edge cases |
| Communication gym | 30 | Give a short answer against the clock |
| Interruptions and recovery | 15 | Answer an interviewer who cuts in, then get back on track |
| Interview under pressure | 57 | Say what breaks when the problem changes |
| Spoken debugging | 30 | Find the bug, fix it and run the cases |
| Code review | 8 | List what you would change in someone else's code |
| Speech and code consistency | 60 | Decide whether the code does what its author says |
| Solution studio | 30 | Choose between approaches and say why |

## What it does not do

- It does not predict whether you will be hired, and it gives no score for a session.
- It cannot tell whether your reasoning is right. It shows which signs of it the rules found, and may miss some or be fooled.
- No language model reads or judges your answers.
- It does not judge your accent, emotions or personality.
- It is for practice, not for help during a real interview.
- It does not run your code on a server. Your Python runs only in your own browser.

**How it was made:** the problems, lessons and questions are original drafts written with AI help. A program checks their structure, and runs every reference solution. People still have to review them. The voices in the recordings are made by a computer.

Everything also works as text, so sound and a microphone are never required. The pages are built for keyboards, screen readers, phones, and light and dark themes.

## Run it on your computer

### What you need

| Tool | Version |
|---|---|
| Node.js | 24 or newer |
| pnpm | 10.18.3 |
| Python | 3.12 |
| uv | 0.11 or newer |
| Docker with Compose | any recent version; Colima works |
| ffmpeg | tested with 9.1; prepares spoken answers for playing |

### First time

1. Start Docker. With Colima, run `colima start`.

2. From the top folder of the repository, install everything and load the content:

   ```bash
   pnpm bootstrap
   ```

3. Start the API and the website:

   ```bash
   pnpm dev
   ```

4. Open http://127.0.0.1:5173.

No settings file is needed. `.env.example` lists every setting, if you want to change one.

### After that

- `pnpm dev` starts everything, and loads the content again if its files changed. Ctrl-C stops the API and the website; the database keeps running until `pnpm db:down`.
- E-mails are not sent. Each one is written to `.local/outbox/`; open the newest file to find its link.

### If something goes wrong

| What you see | What to do |
|---|---|
| "Docker is not running" | Start Docker, then run `pnpm dev` again |
| "Port 8765 is taken" | `pnpm dev` is running already, perhaps in another window |
| Pages say there is no content, or that it could not be loaded | Look for "The content was not loaded" where `pnpm dev` runs: the reason is above it |
| "Too many attempts" when signing in | Wait a minute. The API allows five sign-ins a minute from one address. |
| Lessons have no sound | This is expected: the recordings are not in the repository. Every lesson also works as text. |

## How it is built

| Part | Made with |
|---|---|
| Website | React 19, TypeScript, Vite, Tailwind CSS, TanStack Query, Monaco editor |
| API | Python 3.12, FastAPI, SQLAlchemy, Alembic |
| Database | PostgreSQL |
| Running learners' Python | Pyodide, in a Web Worker inside the browser |
| Tests | Vitest, Playwright, axe and pytest |
| Hosting | Docker; the demo runs in one container at Render, with the database and the voices at Neon |

```mermaid
flowchart LR
  subgraph Browser
    UI[Website] <-->|code, results| PY[Python in a worker]
    UI <--> DB1[(Work not sent yet)]
  end
  subgraph Server
    API[API] <--> PG[(PostgreSQL)]
    W[Worker: feedback, sound, copies] <--> PG
    API & W <--> ST[(Private files)]
  end
  C[Content files] -->|checked, imported| PG
  UI <-->|events in batches| API
```

Some parts that were interesting to build:

- **A session is a list of numbered events**, never a final state. The browser keeps each event in its own database until the server has it, so a lost connection loses nothing and sending twice does no harm. The replay rebuilds the code of any moment from the list.
- **No server runs a learner's code.** Python runs in a worker under its own security policy, with limits on time, output and memory. An endless loop is stopped and the editor stays usable.
- **The interviewer's rules exist three times**, in the browser, the API and the content tools, and shared test cases hold them to the same answers. So an interview goes on without a connection.
- **Going back is rehearsed.** One command builds the production container, freezes its database, loses it, brings it back from an encrypted copy, and then puts the previous version on the new database. It found two faults that no other test had.

Measured on one Mac, not with real visitors: the largest part of the front page shows after 1.6 s on a slowed-down connection and processor, a press is answered in 16 to 56 ms, and 95 of 100 answers of the API take 19 ms with 20 learners at once. [Speed](docs/release/11_PERFORMANCE.md)

The content is kept as files. A command checks them and loads them into the database. The API sends them to the website and stores each learner's answers and progress.

| Folder | What it holds |
|---|---|
| `apps/web` | The website |
| `apps/api` | The API, the database migrations and the content importer |
| `content` | Problems, lessons, questions, drills and audio scripts |
| `packages/contracts` | The format of practice session events, shared by the website and the API |
| `tools`, `tests` | Tools that check the content and make the audio, and their tests |
| `infra`, `scripts` | The local database and the start-up scripts |
| `docs` | Plans, status and guides |

[ARCHITECTURE.md](docs/ARCHITECTURE.md) has pictures of how the parts work together, and what each choice costs.

## Tests

Run these from the top folder:

```bash
# Website, API and content tools: format, lint, types, tests and build (needs Docker)
pnpm check

# The whole site in Chrome, about 15 minutes (needs Docker and Google Chrome)
pnpm test:e2e
```

`E2E_BROWSER=webkit` or `firefox` runs the same journeys in another engine. What ran, what failed first and why: [cross-browser](docs/release/10_CROSS_BROWSER_TESTING.md), [last full run](docs/release/19_REGRESSION_RESULTS.md).

## What comes next

| Step | Who |
|---|---|
| A small beta with 10 to 20 students ([ready to hand out](docs/beta/README.md)) | The owner invites |
| Two people rate the feedback, apart from each other ([kit](docs/evaluation/README.md)) | Two reviewers |
| Somebody who teaches this reads the problems and lessons | A reviewer |
| Real phones, a real microphone, a screen reader | People with the devices |
| Hosting, e-mail and a domain, about $15 a month for a beta ([costs](docs/release/14_HOSTING_COSTS.md)) | The owner decides |

Version 1.0 waits for these. What is judged and how: [the decision](docs/release/21_VERSION_1_RELEASE_DECISION.md).

## Audio

Sound is what sets ThinkTrace apart: every visitor can hear the lessons, with a weak and a strong answer side by side. The recordings are not in this repository, so a fresh copy of it is silent and works as text until they are added ([docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) says how).

## Contributing

Start with [CONTRIBUTING.md](CONTRIBUTING.md). To report a security problem, follow the [security policy](.github/SECURITY.md).

## More documents

| Document | What it covers |
|---|---|
| [STATUS.md](docs/STATUS.md) | What works, what was checked, what is left |
| [FEEDBACK.md](docs/FEEDBACK.md) | What the feedback says, how it is made, and what it cannot tell |
| [ACCESSIBILITY.md](docs/ACCESSIBILITY.md) | What is checked for accessibility, and what a person still has to try |
| [SECURITY.md](docs/SECURITY.md) | How learners and their data are protected, and the known limits |
| [SHARING.md](docs/SHARING.md) | How to show the site to people you know, with a free temporary link |
| [HOSTING.md](docs/HOSTING.md) | How to put the website online for free, without a domain |
| [DEPLOYMENT.md](docs/DEPLOYMENT.md) | How to put the website online, back it up and restore it |
| [LAUNCH_CHECKLIST.md](docs/LAUNCH_CHECKLIST.md) | What must be decided, checked and approved before learners come in |
| [DEVELOPMENT.md](docs/DEVELOPMENT.md) | Every command, setting and port, and how the code is organised |
| [All documents](docs/README.md) | The full list, by subject |

## Licence

- **Code:** MIT, see [LICENSE](LICENSE).
- **Teaching content** (`content/` and `docs/automation/`, except Python files): CC BY-NC-SA 4.0, see [content/LICENSE.md](content/LICENSE.md). It is a draft that no person has reviewed in full.
- **Not licensed:** the ThinkTrace name and logo, the wording of the terms and the privacy notice, and the recordings, which are not in this repository.
- **Packages of others** keep their own licences: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
