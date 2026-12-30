"""Turns new_cases.txt into two sets in the format of apps/api/tests/unseen_feedback.py.

A third of each kind, drawn with a fixed seed, is the holdout. It is run once, after all repairs.
"""

import json
import random
import re
from pathlib import Path

HERE = Path(__file__).parent
PROBLEMS = HERE.parents[3] / "content" / "problems"
NOTE = (
    "Synthetic, machine-generated on 30 December 2026 for an audit, and labelled and committed before any rule "
    "was run on them or read. No person has checked the labels."
)


def function(problem: str, name: str) -> str:
    """The reference file up to the end of one of its functions: imports, constants, and that function."""
    text = (PROBLEMS / problem / "reference.py").read_text(encoding="utf-8")
    found = re.search(rf"^def {name}\(.*?(?=^def |^class |\Z)", text, re.S | re.M)
    assert found, (problem, name)
    return found.group(0).rstrip() + "\n"


def main() -> None:
    cases, codes = [], {}
    lines = (HERE / "new_cases.txt").read_text(encoding="utf-8").splitlines()
    for number, line in enumerate((x for x in lines if x and not x.startswith("#")), 1):
        kind, problem, part, wanted, code, words = line.split(";", 5)
        key = None if code == "-" else f"{problem}/{code}"
        if key:
            codes[key] = function(problem, code)
        cases.append(
            {"id": f"n{number:03}", "kind": kind, "problem": problem, "part": part, "wanted": wanted,
             "words": words, "submit": None, "code": key}
        )  # fmt: skip
    rng = random.Random(20261230)
    held: set[str] = set()
    for kind in dict.fromkeys(c["kind"] for c in cases):
        ids = [c["id"] for c in cases if c["kind"] == kind]
        held |= set(rng.sample(ids, round(len(ids) / 3)))
    for name, chosen in (
        ("open", [c for c in cases if c["id"] not in held]),
        ("holdout", [c for c in cases if c["id"] in held]),
    ):
        used = {c["code"] for c in chosen if c["code"]}
        data = {"schema_version": 1, "note": NOTE, "codes": {k: codes[k] for k in sorted(used)}, "cases": chosen}
        (HERE / f"cases_{name}.json").write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", "utf-8")
        print(name, len(chosen))


if __name__ == "__main__":
    main()
