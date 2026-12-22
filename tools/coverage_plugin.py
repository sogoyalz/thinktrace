"""Which lines and branches the Python tests reach, with nothing installed.

It uses sys.monitoring, which Python has had since 3.12. As a pytest plugin it records; run as a
program it adds the records of several runs together and reports.

    cd apps/api
    PYTHONPATH=../../tools COVER=thinktrace_api COVER_OUT=/tmp/cover.json uv run pytest -p coverage_plugin
    uv run python ../../tools/coverage_plugin.py thinktrace_api /tmp/cover.json [--below 80]

A line counts when Python has code for it. A branch is one of the two ways out of a condition or
a loop, also those that `and`, `or` and `assert` make, so the branch figure is stricter than that of the
usual tools. Reached does not mean checked: a test may run a line and look at nothing.
"""

from __future__ import annotations

import argparse
import dis
import json
import os
import sys
from collections import defaultdict
from collections.abc import Iterator
from pathlib import Path
from types import CodeType
from typing import Any

lines: dict[str, set[int]] = defaultdict(set)
branches: dict[str, set[tuple[int, str, int, int]]] = defaultdict(set)
seen: dict[tuple[CodeType, int], set[int]] = defaultdict(set)


def _start(root: str) -> None:
    mon = sys.monitoring

    def on_line(code: CodeType, line: int) -> Any:
        if code.co_filename.startswith(root):
            lines[code.co_filename].add(line)
        return mon.DISABLE

    def on_branch(code: CodeType, at: int, to: int) -> Any:
        if not code.co_filename.startswith(root):
            return mon.DISABLE
        branches[code.co_filename].add((code.co_firstlineno, code.co_qualname, at, to))
        ways = seen[(code, at)]
        ways.add(to)
        return mon.DISABLE if len(ways) == 2 else None

    mon.use_tool_id(mon.COVERAGE_ID, "thinktrace")
    mon.register_callback(mon.COVERAGE_ID, mon.events.LINE, on_line)
    mon.register_callback(mon.COVERAGE_ID, mon.events.BRANCH, on_branch)
    mon.set_events(mon.COVERAGE_ID, mon.events.LINE | mon.events.BRANCH)


def pytest_unconfigure() -> None:
    if out := os.environ.get("COVER_OUT"):
        sys.monitoring.set_events(sys.monitoring.COVERAGE_ID, 0)
        found = {f: {"lines": sorted(lines[f]), "branches": sorted(branches[f])} for f in lines}
        Path(out).write_text(json.dumps(found), encoding="utf-8")


def _codes(code: CodeType) -> Iterator[CodeType]:
    yield code
    for const in code.co_consts:
        if isinstance(const, CodeType):
            yield from _codes(const)


def possible(path: Path) -> tuple[set[int], dict[tuple[int, str, int], int]]:
    """Every line with code, and every place that branches with its line."""
    all_lines: set[int] = set()
    places: dict[tuple[int, str, int], int] = {}
    for code in _codes(compile(path.read_text(encoding="utf-8"), str(path), "exec")):
        all_lines |= {line for _, _, line in code.co_lines() if line}
        line = code.co_firstlineno
        for step in dis.get_instructions(code):
            line = (step.positions.lineno if step.positions else None) or line
            if step.opname.startswith("POP_JUMP_IF") or step.opname == "FOR_ITER":
                places[(code.co_firstlineno, code.co_qualname, step.offset)] = line
    return all_lines, places


def report(root: Path, records: list[Path], below: float) -> int:
    got_lines: dict[str, set[int]] = defaultdict(set)
    got_ways: dict[str, set[tuple[int, str, int, int]]] = defaultdict(set)
    for record in records:
        for file, found in json.loads(record.read_text(encoding="utf-8")).items():
            got_lines[file] |= set(found["lines"])
            got_ways[file] |= {(a, b, c, d) for a, b, c, d in found["branches"]}
    rows = []
    total = [0, 0, 0, 0]
    for path in sorted(root.resolve().rglob("*.py")):
        all_lines, places = possible(path)
        reached = all_lines & got_lines[str(path)]
        ways = {way for way in got_ways[str(path)] if way[:3] in places}
        numbers = (len(reached), len(all_lines), len(ways), 2 * len(places))
        total = [a + b for a, b in zip(total, numbers, strict=True)]
        rows.append((path.relative_to(root.resolve()), numbers, sorted(all_lines - reached)))
    share = [100 * total[0] / max(total[1], 1), 100 * total[2] / max(total[3], 1)]
    print(f"{'file':52} {'lines':>7} {'branches':>9}  lines not reached")
    for file, (hit, of, taken, ways_of), missed in sorted(rows, key=lambda r: r[1][0] / max(r[1][1], 1)):
        percent = 100 * hit / max(of, 1)
        if percent < below:
            shown = ", ".join(map(str, missed[:12])) + (" ..." if len(missed) > 12 else "")
            print(f"{file!s:52} {percent:6.1f}% {100 * taken / max(ways_of, 1):8.1f}%  {shown}")
    print(f"{'all ' + str(len(rows)) + ' files':52} {share[0]:6.1f}% {share[1]:8.1f}%  {total}")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("root", type=Path)
    parser.add_argument("records", type=Path, nargs="+")
    parser.add_argument("--below", type=float, default=100, help="list only files under this share of lines")
    args = parser.parse_args()
    raise SystemExit(report(args.root, args.records, args.below))
elif "COVER" in os.environ:
    _start(str(Path(os.environ["COVER"]).resolve()) + os.sep)
