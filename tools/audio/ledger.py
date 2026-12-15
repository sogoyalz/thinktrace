"""Append-only JSONL ledger of every paid-request attempt.

Spend accounting is conservative: anything that may have been charged counts.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

# Events whose estimated cost counts toward the cap when no actual cost is known.
CHARGEABLE = {"generated", "failed", "ambiguous"}
TERMINAL = {"generated", "failed", "ambiguous", "rate_limited"}


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class AttemptState:
    asset_id: str
    digest: str
    event: str
    entry: dict[str, Any]


class Ledger:
    def __init__(self, path: Path):
        self.path = path
        self.entries: list[dict[str, Any]] = []
        self._generated_index: dict[str, dict[str, Any]] | None = None
        self._indexed_len = -1
        if path.exists():
            for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if line.strip():
                    try:
                        self.entries.append(json.loads(line))
                    except json.JSONDecodeError as exc:
                        raise ValueError(f"{path}:{n}: corrupt ledger line: {exc}") from exc

    def append(self, **entry: Any) -> dict[str, Any]:
        entry = {"ts": _now(), **entry}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, sort_keys=True) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        self.entries.append(entry)
        return entry

    def attempts(self) -> list[list[dict[str, Any]]]:
        """Group entries into attempts: each 'reserved' starts one."""
        out: list[list[dict[str, Any]]] = []
        open_by_attempt: dict[str, list[dict[str, Any]]] = {}
        for e in self.entries:
            aid = str(e.get("attempt_id"))
            if e.get("event") == "reserved":
                rec = [e]
                out.append(rec)
                open_by_attempt[aid] = rec
            elif aid in open_by_attempt:
                open_by_attempt[aid].append(e)
        return out

    def spent(self) -> float:
        """Conservative credits consumed by this ledger."""
        total = 0.0
        for rec in self.attempts():
            final = rec[-1]
            event = final.get("event")
            est = float(rec[0].get("estimated_credits") or 0)
            if event == "reserved":  # never finished: may have been charged
                total += est
            elif event in CHARGEABLE:
                actual = final.get("actual_credits")
                total += float(actual) if actual is not None else est
        return total

    def unresolved(self) -> list[dict[str, Any]]:
        """Attempts that may have been charged with unknown outcome."""
        out = []
        for rec in self.attempts():
            final = rec[-1]
            if final.get("event") == "reserved" or (
                final.get("event") == "ambiguous" and not final.get("acknowledged")
            ):
                out.append(rec[0])
        return out

    def acknowledge_unresolved(self) -> int:
        n = 0
        for first in self.unresolved():
            self.append(
                event="ambiguous",
                acknowledged=True,
                attempt_id=first["attempt_id"],
                asset_id=first["asset_id"],
                digest=first["digest"],
                note="owner acknowledged; counted at estimate",
            )
            n += 1
        return n

    def generated_for(self, digest: str) -> dict[str, Any] | None:
        """Latest successful generation entry for a request digest.

        The digest index is rebuilt only when the ledger has grown, so a loop over every clip
        stays linear in the ledger size instead of rescanning it per clip.
        """
        if self._generated_index is None or self._indexed_len != len(self.entries):
            index: dict[str, dict[str, Any]] = {}
            for rec in self.attempts():
                d = rec[0].get("digest")
                if d is not None and rec[-1].get("event") == "generated":
                    index[str(d)] = rec[-1]
            self._generated_index = index
            self._indexed_len = len(self.entries)
        return self._generated_index.get(digest)
