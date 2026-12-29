# Contributing

Reports of mistakes are welcome: open an issue. Before writing code or content, ask in an issue first, so that no work is wasted. The owner decides what goes in. The [licence section of the README](README.md#licence) says what you may do with the project. What you send in is under the same licences.

## Set up

Follow [Run it on your computer](README.md#run-it-on-your-computer). [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) lists every command, setting and port.

## Make a change

1. Create a branch from the default branch.
2. Keep each change to one subject, with its tests and its documents.
3. Run the checks below.
4. Open a pull request. Say what changes for the learner, and how you tested it.

Commit messages start with the part of the site they change, then say what is different, for example `Practice: offer only the difficulties that have problems`.

## Checks

`pnpm check` runs everything but the browser journeys, in about a minute. These are its parts:

| Part | Command |
|---|---|
| Website | `pnpm check:web` |
| API (needs `pnpm db:up`) | `cd apps/api && uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest` |
| Content and tools | `uv run ruff check tools tests && uv run mypy && uv run pytest` |
| Whole site in Chrome | `pnpm test:e2e` |

After changing an API route, run `pnpm gen:api` in `apps/web` and commit the generated files. After changing a table, add an Alembic migration.

GitHub runs the quick checks and the most important browser journeys on every pull request. All journeys and the speed limits run after a change lands on the default branch.

After adding or updating a package, run `apps/api/.venv/bin/python scripts/third_party.py`.

## Rules that always hold

- Never commit secrets, recordings or learners' data. `.env`, `private/` and audio files are ignored by git on purpose.
- Learners' code runs only in their browser, never on a server.
- Every page works with a keyboard, with a screen reader and without sound.
- Feedback describes what happened in a session. It never judges a person, an accent or a chance of being hired.
- Do not change a test only to make it pass.
- Nothing that costs money, deploys or publishes happens without the owner's approval.

## Content

Problems, lessons and questions are files in `content/`. They must be original. Every problem needs a reference solution, tests that catch the common mistakes, and at least one large test. `uv run pytest` checks all of this.
