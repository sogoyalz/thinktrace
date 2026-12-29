"""Runs the rules on the cases in data/feedback_unseen.json and counts how they did.

    python -m tests.unseen_feedback            # the counts, and every case that differs
    python -m tests.unseen_feedback --json     # for data/feedback_unseen_results.json
    python -m tests.unseen_feedback --set dev  # another set: data/feedback_dev.json
    python -m tests.unseen_feedback --set dev --against before.json   # what moved since then

The cases and this file were committed before the rules were run on them. They measure one state of
the rules, named by `rules_hash`. After a rule changes, they are seen, and a new set is needed.

The sets: `unseen` (seen by now), `dev` (rules may be mended on it), `holdout` (run once, on
revision 8, and seen since then) and `final` (for the second round: to be run once, at its end).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from collections import Counter
from dataclasses import replace
from pathlib import Path
from typing import Any

import thinktrace_api.feedback as feedback
from thinktrace_api.feedback.check_rules import load_facts, problem_ids, record_of
from thinktrace_api.feedback.evidence import CodeVersion, Record, RunFact
from thinktrace_api.feedback.sense import Library
from thinktrace_api.feedback.session_rules import evaluate

DATA = Path(__file__).parent / "data"
UNSEEN = DATA / "feedback_unseen.json"
LEVELS = ("found", "partly", "unchecked", "conflict", "not_observed")
# The same scale as in test_feedback_cases.py: what is praise, and how much.
PRAISE = {"conflict": 0, "not_observed": 0, "partly": 1, "found": 2}


def rules_hash() -> str:
    """All files of the rules together."""
    folder = Path(feedback.__file__).parent
    digest = hashlib.sha256()
    for path in sorted(folder.glob("*.py")):
        digest.update(path.name.encode() + b"\0" + path.read_bytes())
    return digest.hexdigest()


def cases_hash(data: dict[str, Any]) -> str:
    """The cases themselves, however the file is laid out."""
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def outcome(wanted: str, got: str) -> str:
    """ "Unchecked" is never what a label asks for: it is counted apart, neither right nor wrong."""
    if got == wanted:
        return "as wanted"
    if got == "unchecked":
        return "not judged"
    if got == "conflict":
        return "unfair warning"
    return "misleading praise" if PRAISE[got] > PRAISE[wanted] else "missed"


def interval(right: int, total: int) -> list[float]:
    """Wilson's 95% interval, in percent. It covers chance in the choice of cases and nothing else."""
    z, share = 1.96, right / total
    middle = share + z * z / (2 * total)
    spread = z * math.sqrt(share * (1 - share) / total + z * z / (4 * total * total))
    scale = 1 + z * z / total
    return [round(100 * (middle - spread) / scale, 1), round(100 * (middle + spread) / scale, 1)]


def share(part: int, of: int) -> list[Any]:
    return [part, of, round(100 * part / of, 1) if of else None]


def rates(pairs: list[tuple[str, str]]) -> dict[str, list[Any]]:
    """What matters to a learner, each as [how many, of how many, percent]. A pair is what the
    label asks for, and what the rules said."""
    praise, warning = ("found", "partly"), "conflict"
    praised = [w for w, g in pairs if g in praise]
    warned = [w for w, g in pairs if g == warning]
    wrong = [g for w, g in pairs if w == warning]
    good = [g for w, g in pairs if w in praise]
    return {
        "praise that was deserved": share(sum(w in praise for w in praised), len(praised)),
        "good statements praised": share(sum(g in praise for g in good), len(good)),
        "good statements seen, praised or not": share(sum(g in (*praise, "unchecked") for g in good), len(good)),
        "good statements warned about": share(sum(g == warning for g in good), len(good)),
        "warnings that were right": share(sum(w == warning for w in warned), len(warned)),
        "wrong statements warned about": share(sum(g == warning for g in wrong), len(wrong)),
        "wrong statements praised": share(sum(g in praise for g in wrong), len(wrong)),
        "said, not checked": share(sum(g == "unchecked" for _, g in pairs), len(pairs)),
    }


def run(path: Path = UNSEEN) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    cases, codes = data["cases"], data["codes"]
    facts = {p: load_facts(p) for p in problem_ids()}
    library = Library({p: f.title for p, f in facts.items()}, {p: f.words() for p, f in facts.items()})
    levels: dict[str, str] = {}
    for case in cases:
        code = codes[case["code"]] if case["code"] else None
        runs = [RunFact("run", 1_000_000, 1, "submit", "pass", 9, 9)] if case["submit"] else []
        record: Record = replace(
            record_of(case["words"]), code=[CodeVersion(1, 0)] if code else [], runs=runs, final_code=code
        )
        found = {f.criterion_id: f.level for f in evaluate(facts[case["problem"]], record, library)}
        levels[case["id"]] = found[case["part"]]

    def count(chosen: list[dict[str, Any]]) -> dict[str, Any]:
        kinds = Counter(outcome(c["wanted"], levels[c["id"]]) for c in chosen)
        right = kinds["as wanted"]
        return {
            "cases": len(chosen),
            **{k: kinds[k] for k in ("as wanted", "misleading praise", "missed", "unfair warning", "not judged")},
            "percent as wanted": round(100 * right / len(chosen), 1),
            "interval 95": interval(right, len(chosen)),
        }

    def by(key: str) -> dict[str, Any]:
        return {v: count([c for c in cases if c[key] == v]) for v in dict.fromkeys(c[key] for c in cases)}

    wanted = Counter(c["wanted"] for c in cases)
    return {
        "engine": feedback.ENGINE,
        "revision": feedback.RULES_REVISION,
        "rules_hash": rules_hash(),
        "cases_hash": cases_hash(data),
        "all": count(cases),
        "rates": rates([(c["wanted"], levels[c["id"]]) for c in cases]),
        "rates by part": {
            part: rates([(c["wanted"], levels[c["id"]]) for c in cases if c["part"] == part])
            for part in dict.fromkeys(c["part"] for c in cases)
        },
        "always the most common level": round(100 * max(wanted.values()) / len(cases), 1),
        "by kind": by("kind"),
        "by part": by("part"),
        "wanted to got": {
            w: {g: sum(c["wanted"] == w and levels[c["id"]] == g for c in cases) for g in LEVELS} for w in LEVELS
        },
        "levels": levels,
    }


def moved(cases: list[dict[str, Any]], before: dict[str, str], after: dict[str, str]) -> list[str]:
    """Every case whose level changed, and whether that is what its label asks for."""
    lines = []
    for case in cases:
        old, new = before[case["id"]], after[case["id"]]
        if old != new:
            change = f"{outcome(case['wanted'], old)} -> {outcome(case['wanted'], new)}"
            lines.append(f"{case['id']:17} {case['part']:13} {old:12} -> {new:12} {change} | {case['words']}")
    return lines


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--set", default="unseen", choices=("unseen", "dev", "holdout", "final", "release", "blind", "third", "fourth")
    )
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--against", type=Path, help="An earlier --json of the same set.")
    chosen = parser.parse_args()
    path = DATA / f"feedback_{chosen.set}.json"
    cases = json.loads(path.read_text(encoding="utf-8"))["cases"]
    result = run(path)
    if chosen.json:
        print(json.dumps(result, indent=1))
        return
    levels = result.pop("levels")
    if chosen.against:
        before = json.loads(chosen.against.read_text(encoding="utf-8"))
        if before["cases_hash"] != result["cases_hash"]:
            raise SystemExit("These are not the same cases.")
        print("before", before["all"], "\nafter ", result["all"])
        print("\n".join(moved(cases, before["levels"], levels)))
        return
    print(json.dumps(result, indent=1))
    for case in cases:
        if (got := levels[case["id"]]) != case["wanted"]:
            print(f"{case['id']:17} {case['part']:13} {case['wanted']:12} got {got:12} | {case['words']}")


if __name__ == "__main__":
    main()
