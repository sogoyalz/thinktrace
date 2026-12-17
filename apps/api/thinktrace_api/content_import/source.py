"""Reading content files: path safety, JSON parsing, error collection and the content hash."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

M = TypeVar("M", bound=BaseModel)


class ContentError(Exception):
    """One or more content files are missing or invalid. `problems` lists every one found."""

    def __init__(self, problems: list[str]) -> None:
        self.problems = problems
        shown = "\n".join(f"  - {problem}" for problem in problems[:50])
        more = f"\n  ... and {len(problems) - 50} more" if len(problems) > 50 else ""
        super().__init__(f"{len(problems)} content problem(s):\n{shown}{more}")


class ContentSource:
    """Reads files under a repo root, remembers each file's digest for the content hash, and
    collects problems instead of stopping at the first one."""

    def __init__(self, repo_root: Path) -> None:
        self.root = repo_root.resolve()
        self.problems: list[str] = []
        self._digests: dict[str, str] = {}

    def problem(self, where: str, message: str) -> None:
        self.problems.append(f"{where}: {message}")

    def path(self, relative: str) -> Path:
        path = (self.root / relative).resolve()
        if not path.is_relative_to(self.root / "content") and not path.is_relative_to(self.root / "docs"):
            raise ContentError([f"{relative}: outside content/ and docs/"])
        return path

    def read_bytes(self, relative: str) -> bytes | None:
        path = self.path(relative)
        try:
            data = path.read_bytes()
        except FileNotFoundError:
            self.problem(relative, "file not found")
            return None
        self._digests[relative] = hashlib.sha256(data).hexdigest()
        return data

    def read_text(self, relative: str) -> str | None:
        data = self.read_bytes(relative)
        if data is None:
            return None
        try:
            return data.decode("utf-8")
        except UnicodeDecodeError:
            self.problem(relative, "not UTF-8 text")
            return None

    def read_json(self, relative: str) -> Any:
        text = self.read_text(relative)
        if text is None:
            return None
        try:
            return json.loads(text)
        except json.JSONDecodeError as error:
            self.problem(relative, f"invalid JSON at line {error.lineno}, column {error.colno}: {error.msg}")
            return None

    def load(self, relative: str, model: type[M]) -> tuple[M, Any] | None:
        """Read a JSON file and validate it against `model`. Returns the model and the raw
        data (kept as the stored `body`), or None after recording what is wrong."""
        raw = self.read_json(relative)
        if raw is None:
            return None
        try:
            return model.model_validate(raw), raw
        except ValidationError as error:
            for issue in error.errors():
                self.problem(relative, f"{_describe(issue['loc'], raw)}: {issue['msg']}")
            return None

    def content_hash(self) -> str:
        """A digest of every file read, by path and content, in a stable order."""
        digest = hashlib.sha256()
        for relative in sorted(self._digests):
            digest.update(relative.encode())
            digest.update(b"\0")
            digest.update(self._digests[relative].encode())
            digest.update(b"\n")
        return digest.hexdigest()

    @property
    def files_read(self) -> int:
        return len(self._digests)

    @property
    def paths_read(self) -> list[str]:
        return sorted(self._digests)

    def raise_if_problems(self) -> None:
        if self.problems:
            raise ContentError(self.problems)


_ID_KEYS = ("id", "group_id", "asset_id", "case_id")


def _describe(loc: tuple[int | str, ...], raw: Any) -> str:
    """A readable location such as `questions[3 net-tcp-vs-udp].key_points`."""
    parts: list[str] = []
    node = raw
    for step in loc:
        if isinstance(step, int):
            label = str(step)
            node = node[step] if isinstance(node, list) and 0 <= step < len(node) else None
            if isinstance(node, dict):
                name = next((node[key] for key in _ID_KEYS if isinstance(node.get(key), str)), None)
                label = f"{step} {name}" if name else label
            parts[-1:] = [f"{parts[-1] if parts else ''}[{label}]"]
        else:
            parts.append(step)
            node = node.get(step) if isinstance(node, dict) else None
    return ".".join(parts) or "(file)"
