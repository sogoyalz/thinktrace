"""Which versions of the terms and notices can be agreed to (packages/contracts/legal-versions.json).

A consent is a record of what somebody agreed to, so it must name a text that was really shown:
without this check, any made-up version could be stored. Consents given earlier stay as they are.
"""

from __future__ import annotations

import json
from functools import lru_cache

from thinktrace_api.config import REPO_ROOT
from thinktrace_api.errors import AppError

VERSIONS_PATH = REPO_ROOT / "packages" / "contracts" / "legal-versions.json"
# The privacy notice is agreed to together with the terms, and has their version.
SAME_TEXT = {"privacy": "terms"}


@lru_cache(maxsize=1)
def accepted_versions() -> dict[str, frozenset[str]]:
    data = json.loads(VERSIONS_PATH.read_text(encoding="utf-8"))
    accepted = {kind: frozenset(data[kind]["accepted"]) for kind in ("terms", "recording", "transcription")}
    for kind, versions in accepted.items():
        if data[kind]["current"] not in versions:
            raise ValueError(f"{VERSIONS_PATH.name}: the current version of {kind!r} is not accepted")
    return accepted


def check_version(kind: str, version: str) -> None:
    """Refuse consent to a version that is not in force."""
    if version not in accepted_versions()[SAME_TEXT.get(kind, kind)]:
        raise AppError(
            422,
            "unknown_version",
            "This text has changed since you opened the page. Reload the page, then read it again.",
        )
