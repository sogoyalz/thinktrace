"""The audio budget, for the admin page (docs/WEBSITE_BUILD_PLAN.md, section 8.2).

Read from two files in the repository when content is imported. Nothing here, or anywhere on
the website, asks the audio provider: the numbers are as old as the files.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

INVENTORY = "content/audio/expansion/inventory.json"
STATUS = "docs/audio/AUDIO_EXPANSION_STATUS.md"
_USED = re.compile(r"([\d,]+) of ([\d,]+) used")


def _number(text: str) -> int:
    return int(text.replace(",", ""))


def _current_state(text: str) -> tuple[str | None, list[dict[str, str]]]:
    """The heading and the rows of the status file's "Current state" table."""
    heading: str | None = None
    rows: list[dict[str, str]] = []
    for line in text.splitlines():
        if heading is None:
            if line.startswith("## Current state"):
                heading = line.removeprefix("## ").strip()
        elif line.startswith("## "):
            break
        elif line.startswith("|"):
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if len(cells) == 2 and cells[0] != "Item" and not set(cells[0]) <= set("-: "):
                rows.append({"item": cells[0], "value": cells[1].replace("**", "").replace("`", "")})
    return heading, rows


def read_budget(repo_root: Path) -> dict[str, Any] | None:
    """What the two files say, or None when the inventory is missing or not as expected."""
    try:
        inventory = json.loads((repo_root / INVENTORY).read_text(encoding="utf-8"))
        categories = {str(name): int(credits) for name, credits in inventory["ceilings"].items()}
        cap = int(inventory["approval"]["max_credits"])
        reserve = int(inventory["reserve_credits"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    try:
        heading, rows = _current_state((repo_root / STATUS).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        heading, rows = None, []
    used = next((m for row in rows if (m := _USED.search(row["value"]))), None)
    return {
        "cap": cap,
        "reserve": reserve,
        "used": _number(used[1]) if used else None,
        "categories": categories,
        "as_of": heading,
        "status": rows,
    }
