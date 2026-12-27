# ThinkTrace

**Learn to think, code and communicate like a software engineer.**

[![Checks](https://github.com/sogoyalz/thinktrace/actions/workflows/checks.yml/badge.svg)](https://github.com/sogoyalz/thinktrace/actions/workflows/checks.yml)

ThinkTrace is a website for practising technical interviews. It trains the part most coding sites leave out: explaining your thinking while you solve the problem.

![The front page, with an example session that connects what was said to the code](docs/images/home.png)

**Status: version 0.9.0.** All parts are built and work on your own computer. The site is not online; [one command](docs/SHARING.md) gives a copy of it a temporary public link. No person has approved the teaching content yet, the feedback has not been compared with what people would say, and the site has not been tried on a real phone. That is why this is not 1.0. [STATUS.md](docs/STATUS.md) has the details.

- [Why it exists](#why-it-exists)
- [How it works](#how-it-works)
- [What is inside](#what-is-inside)
- [What it does not do](#what-it-does-not-do)
- [Run it on your computer](#run-it-on-your-computer)
- [How it is built](#how-it-is-built)
- [Tests](#tests)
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

## How it works

1. **Learn.** Follow a course on explaining your reasoning, and go through example interviews turn by turn. Some show a weak answer next to a strong one.
2. **Practise.** Solve a problem in Python, answer a question or do a short drill. Say your answer out loud, type it, or both.
3. **Check.** Only after you answer do you see the points a good answer covers. Tick the ones you reached, then rate how it went.
4. **Come back.** Questions and drills return on a review date: sooner if they were hard, later if they were easy.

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

The goal is to connect what you said, what you wrote and which tests you ran on one timeline. Feedback points to the exact moment it is about, and you can replay the session from there. You can take a full mock interview, with an interviewer who responds to what you do, and record yourself while you talk. Written answers are compared with their key points, with your own sentence shown for each one found. The comparison follows fixed rules and looks at words, not meaning, so it gives no score.

![The practice room: the problem, the code editor and the tests](docs/images/practice-room.png)

![The review: one thing to do next, and findings that each quote the learner's own words](docs/images/review.png)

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

1. Install the packages, from the top folder of the repository:

   ```bash
   pnpm install
   (cd apps/api && uv sync)
   ```

2. Start Docker. With Colima, run `colima start`.

3. Start the database, the API and the website together:

   ```bash
   pnpm dev
   ```

4. In a second terminal, load the content. Until this is done, the pages have nothing to show.

   ```bash
   cd apps/api
   export DATABASE_URL=postgresql://thinktrace:thinktrace_dev@127.0.0.1:5433/thinktrace
   uv run thinktrace-api import-content --activate
   ```

5. Open http://127.0.0.1:5173.

No settings file is needed. `.env.example` lists every setting, if you want to change one.

### After that

- `pnpm dev` starts everything. Ctrl-C stops the API and the website; the database keeps running until `pnpm db:down`.
- Run step 4 again when the files in `content/` change.
- E-mails are not sent. Each one is written to `.local/outbox/`; open the newest file to find its link.

### If something goes wrong

| What you see | What to do |
|---|---|
| "Docker is not running" | Start Docker, then run `pnpm dev` again |
| Pages say there is no content, or that it could not be loaded | Load the content (step 4) |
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
# Website: format, lint, types, tests and build
pnpm check

# API (needs the database: pnpm db:up)
(cd apps/api && uv run ruff check . && uv run mypy && uv run pytest)

# Content and audio tools
uv run ruff check tools tests && uv run mypy && uv run pytest

# The whole site in Chrome, about 15 minutes (needs Docker and Google Chrome)
pnpm test:e2e
```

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
