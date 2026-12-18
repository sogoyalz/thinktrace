"""Checks session events against packages/contracts/session-events.schema.json.

The same file gives the web app its TypeScript types (`pnpm gen:contracts`), so the browser and
the API cannot disagree about an event's shape. Each event is checked against the definition
for its own type, which gives clearer errors than checking against the union of all of them,
and an unknown type is refused.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError, best_match

from thinktrace_api.config import REPO_ROOT

SCHEMA_PATH = REPO_ROOT / "packages" / "contracts" / "session-events.schema.json"
SCHEMA_VERSION = 1


@dataclass(frozen=True)
class EventContract:
    schema: dict[str, Any]
    # Event type -> a validator for an event of that type.
    validators: dict[str, Draft202012Validator]

    @property
    def types(self) -> frozenset[str]:
        return frozenset(self.validators)


def load_contract(path: Path = SCHEMA_PATH) -> EventContract:
    schema: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    defs: dict[str, Any] = schema["$defs"]
    validators: dict[str, Draft202012Validator] = {}
    for option in schema["oneOf"]:
        name = option["$ref"].removeprefix("#/$defs/")
        event_type = defs[name]["properties"]["type"]["const"]
        # The definition plus every $def, so its $refs resolve inside this document.
        validators[event_type] = Draft202012Validator({"$ref": f"#/$defs/{name}", "$defs": defs})
    return EventContract(schema=schema, validators=validators)


@lru_cache(maxsize=1)
def contract() -> EventContract:
    return load_contract()


def _where(path: Any) -> str:
    parts = [str(p) for p in path]
    return ".".join(parts) if parts else "the event"


def _describe(error: ValidationError) -> str:
    """The broken rule, without echoing the value that was sent (it may be the learner's code)."""
    where, rule, limit = _where(error.absolute_path), error.validator, error.validator_value
    if rule == "required":
        return f"{where}: {error.message}."  # names a property of the schema, not a sent value
    if rule in ("const", "enum"):
        allowed = list(limit) if rule == "enum" and isinstance(limit, list) else [limit]
        return f"{where} must be one of: {', '.join(json.dumps(v) for v in allowed)}."
    messages = {
        "type": f"{where} must be of type {limit}.",
        "maxLength": f"{where} is longer than {limit} characters.",
        "minLength": f"{where} is shorter than {limit} characters.",
        "maxItems": f"{where} has more than {limit} items.",
        "minimum": f"{where} must be at least {limit}.",
        "maximum": f"{where} must be at most {limit}.",
        "pattern": f"{where} does not have the expected format.",
        "additionalProperties": f"{where} has a property the contract does not define.",
    }
    return messages.get(str(rule), f"{where} does not match the contract ({rule}).")


def event_problem(event: Any) -> str | None:
    """Why `event` breaks the contract, in one line, or None if it is valid."""
    if not isinstance(event, dict):
        return "Each event must be a JSON object."
    event_type = event.get("type")
    validator = contract().validators.get(event_type) if isinstance(event_type, str) else None
    if validator is None:
        return f"Unknown event type {event_type[:40]!r}." if isinstance(event_type, str) else "type is missing."
    error = best_match(validator.iter_errors(event))
    return None if error is None else _describe(error)
