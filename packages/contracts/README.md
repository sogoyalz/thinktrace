# Contracts

Formats that the website and the API both depend on, written once as JSON Schema so neither
side can drift from the other.

| File | What it is |
|---|---|
| `session-events.schema.json` | One event in a practice session's log (JSON Schema 2020-12): the envelope (`schema_version`, `event_id`, `seq`, `t_ms`, `type`, `payload`) and the payload of each event type |
| `fixtures/session-events.json` | Events that must pass (`valid`) and events that must fail (`invalid`), each with the reason |
| `legal-versions.json` | The versions of the terms and notices people can agree to. The website sends the current one; the API refuses any other |

## Who uses them

- **The API** checks every event it receives against the schema
  (`apps/api/thinktrace_api/sessions/contracts.py`) and refuses an event that breaks it, or
  has an unknown type, with 422. It reads the schema from this folder the first time it checks
  an event, so the API's container image must include `packages/contracts` (Step 23).
- **The website** uses TypeScript types generated from the schema:
  `apps/web/src/lib/contracts/sessionEvents.ts`. Never edit that file by hand.
- **The tests:** `apps/api/tests/test_session_contracts.py` runs every fixture through the
  API's check, so a fixture that stops passing (or starts passing) fails the tests.

## Changing the schema

1. Edit `session-events.schema.json`, and add fixtures for the new or changed events, both a
   valid one and the invalid cases that matter.
2. Run `pnpm --dir apps/web gen:contracts` to regenerate the website's types, and fix what no
   longer type-checks.
3. Run the API tests (`cd apps/api && uv run pytest`) and `pnpm check`.

Events already stored keep the shape they were written with. A change that would make a stored
event invalid needs a new `schema_version`, not an edit to the old shape.
