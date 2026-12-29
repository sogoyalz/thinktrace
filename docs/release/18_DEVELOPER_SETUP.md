# Setting it up and checking it

29 December 2026, tried in a new clone with an empty database. The commands are in [DEVELOPMENT.md](../DEVELOPMENT.md).

| Command | What it does | In the new clone |
|---|---|---|
| `pnpm bootstrap` | Checks the tools, installs, starts the database, makes the tables, loads the content | PASS, see below |
| `pnpm dev` | Database, API and website | PASS: both answer 3 s after the start |
| `pnpm check` | Every check but the journeys, as GitHub runs them; goes on after a failure and names each | See [19](19_REGRESSION_RESULTS.md) |
| `pnpm test:e2e` | The journeys, with a database of their own | See 19 |
| `pnpm test:speech` | What needs the speech model | PASS on 28 December ([08](08_AUDIO_VALIDATION.md)) |

It is `bootstrap` and not `setup`, because `pnpm setup` belongs to pnpm and changes the shell's settings.

## When something is wrong

| Situation | What happens | Status |
|---|---|---|
| Docker is stopped | "Docker is not running. Start it first …" Nothing is changed | PASS |
| A tool is missing | Named, with the address to get it. All missing ones at once | PASS |
| Packages not installed | `pnpm check` says to run `pnpm bootstrap` | PASS |
| Port 5433 is taken | Docker's message, then what to stop | PASS |
| Port 5173 or 8765 is taken, or `pnpm dev` is started twice | Says so and starts nothing | PASS |
| The database runs but cannot be reached yet | The first `bootstrap` of the new clone failed here, the second worked. It waits up to 30 s now | FIXED. Seen once in ten starts and not again, so the cause (the virtual machine passes the port on late) is likely, not proven |
| Content is missing or has a mistake | The mistake is printed; the site starts with what it had | PASS |
| Run a second time | 5 s, nothing changed, nothing deleted | PASS |
| Ctrl-C | API and website stop, both ports are free, the database goes on | FIXED AND VERIFIED. About once in 30 stops the API's reloader locked itself and kept its port for ever (BUG-023: two stop signals close together, a fault in uvicorn). It is ended after 5 s now |

`pnpm bootstrap` never deletes data or a settings file. The only command that deletes the local database is written out in DEVELOPMENT.md, marked as such.

The shell scripts are checked with `shellcheck`, here and on GitHub.
