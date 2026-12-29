"""Single statements for people to rate, and how far they, the labels and the rules agree.

    python -m tools.review_cases page --reviewer r1 [--count 90]
    python -m tools.review_cases compare

`tools.evaluation` compares whole sessions of learners who agreed to it. This is the smaller first
step, which needs reviewers and no learners: the synthetic statements of apps/api/tests/data, whose
labels were given by whoever wrote them. Two people rate the same statements without seeing those
labels or what the rules say. docs/evaluation/STATEMENTS.md has the procedure.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import random
import sys
from collections import Counter
from collections.abc import Mapping, Sequence
from itertools import combinations
from pathlib import Path
from typing import Any

from tools.evaluation import CHOICES, FOLDER, PAGE_SCRIPT, PAGE_STYLE, ROOT, SampleError, _row, rule_levels, samples_hash

DATA = ROOT / "apps" / "api" / "tests" / "data"
SETS = ("release", "blind", "third", "fourth")
# The labels of the cases, and the levels of the rules, in the reviewers' words.
LABELS = {"found": "shown", "partly": "partly", "conflict": "wrong", "not_observed": "not_there"}
RUBRIC = {
    "approach": "Does it say what will be done and with what, clearly enough to start coding from?",
    "correctness": "Does it say why the method always gives the right answer? Naming a method is no reason.",
    "complexity": "Does it give the cost, and where that comes from? Is the reason the true one?",
    "assumptions": "Is it a question or an assumption about the input or output that matters here?",
}
# Of each label, this share of the statements. More wrong ones, because a missed mistake does the most harm.
SHARES = {"found": 0.4, "conflict": 0.45, "partly": 0.08, "not_observed": 0.07}


def cases(count: int) -> list[dict[str, Any]]:
    """A fixed choice: the same for every reviewer, spread over labels and problems."""
    every = [
        {**case, "id": f"{name}-{case['id']}"}
        for name in SETS
        for case in json.loads((DATA / f"feedback_{name}.json").read_text(encoding="utf-8"))["cases"]
        if case["part"] in RUBRIC and not case.get("code") and not case.get("submit")
    ]
    chosen: list[dict[str, Any]] = []
    for label, share in SHARES.items():
        of_label = sorted((c for c in every if c["wanted"] == label), key=lambda c: str(c["id"]))
        random.Random(f"statements-{label}").shuffle(of_label)
        used: Counter[str] = Counter()
        for _ in range(min(round(count * share), len(of_label))):
            # The problem that has had the fewest turns goes next.
            case = min(of_label, key=lambda c: used[c["problem"]])
            used[case["problem"]] += 1
            of_label.remove(case)
            chosen.append(case)
    return chosen


def as_samples(chosen: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """What the rules are given, and what an answer file belongs to. The labels are not in it."""
    return [{"id": c["id"], "source": "written", "problem_id": c["problem"], "statements": [c["words"]], "part": c["part"]} for c in chosen]


def _reference(problem: Mapping[str, Any], part: str) -> str:
    ways = [f"{a['name']}: {a['idea']}. {a['time']} time, {a['space']} space." for a in problem["approaches"]]
    lines = {
        "correctness": [problem["correctness"]],
        "assumptions": [*problem["assumptions"], *problem["constraints"]],
    }.get(part, ways)
    return "".join(f"<li>{html.escape(line)}</li>" for line in lines)


def page(samples: Sequence[Mapping[str, Any]], reviewer: str) -> str:
    order = sorted(samples, key=lambda s: str(s["id"]))
    random.Random(reviewer).shuffle(order)
    blocks = []
    for number, sample in enumerate(order, 1):
        sid, part = html.escape(str(sample["id"])), str(sample["part"])
        problem = json.loads((ROOT / "content/problems" / sample["problem_id"] / "problem.json").read_text(encoding="utf-8"))
        choices = "".join(
            f'<label><input type="radio" name="{sid}|{part}" value="{value}"> {label}</label>' for value, label in CHOICES.items()
        )
        # A name like "blind-b007" would say nothing about the label, and still invite looking it up.
        blocks.append(
            f"<section><h2>{number} of {len(order)}: {html.escape(problem['title'])}</h2>"
            f"<p>{html.escape(problem['statement'])}</p>"
            f"<details><summary>One right answer, for comparison. Others can be right too</summary>"
            f"<ul>{_reference(problem, part)}</ul></details>"
            f"<h3>The student said</h3><blockquote>{html.escape(sample['statements'][0])}</blockquote>"
            f"<fieldset><legend>{part.capitalize()}: {html.escape(RUBRIC[part])}</legend>{choices}</fieldset>"
            f"<label>Why? A few words, always when you choose “Partly” or “Wrong”"
            f'<textarea name="{sid}|comment" rows="2"></textarea></label></section>'
        )
    script = PAGE_SCRIPT.replace("REVIEWER", json.dumps(reviewer)).replace("SAMPLES", json.dumps(samples_hash(samples)))
    script = script.replace("</", "<\\/").replace("'answers-'", "'statements-'")
    return (
        "<!DOCTYPE html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width'>"
        f"<title>Statements for {html.escape(reviewer)}</title><style>{PAGE_STYLE}</style>"
        "<main><h1>Is this statement right?</h1><p>Read docs/evaluation/STATEMENTS.md first. Work alone. The statements "
        "were made up for this purpose; no student wrote them. Judge only what is said, for the one part that is "
        "asked. Your choices stay in this browser until you save the file.</p>"
        f"{''.join(blocks)}<p id='left' role='status'></p><p id='trouble' role='alert'></p>"
        "<p><button type='button' id='next'>Go to the next open choice</button> "
        "<button type='button' id='save'>Save my answers</button></p>"
        "<p><label>Go on from a saved file <input type='file' id='load' accept='.json,application/json'></label></p>"
        f"</main><script>{script}</script></html>"
    )


def load(folder: Path, samples: Sequence[Mapping[str, Any]]) -> dict[str, dict[str, str]]:
    """Each reviewer's choices by statement. Files about another selection are refused."""
    parts = {f"{s['id']}|{s['part']}": str(s["id"]) for s in samples}
    found: dict[str, dict[str, str]] = {}
    for path in sorted(folder.glob("statements-*.json")):
        body = json.loads(path.read_text(encoding="utf-8"))
        if body.get("samples") != samples_hash(samples):
            raise SampleError(f"{path.name}: made for another selection. Use the same --count for every step")
        if body["reviewer"] in found:
            raise SampleError(f"two files from reviewer {body['reviewer']}")
        chosen = {parts[key]: value for key, value in body["answers"].items() if key in parts}
        if unknown := set(chosen.values()) - set(CHOICES):
            raise SampleError(f"{path.name}: unknown choices {sorted(unknown)}")
        found[body["reviewer"]] = chosen
    return found


def compare(answers: Mapping[str, Mapping[str, str]], labels: Mapping[str, str], rules: Mapping[str, str]) -> dict[str, Any]:
    """People with each other first. Labels and rules only where every reviewer chose the same."""
    if len(answers) < 2:
        raise SampleError("There is nothing to compare: answers from at least two people are needed.")
    pairs: list[tuple[str, str]] = []
    agreed: dict[str, str] = {}
    differ: dict[str, dict[str, str]] = {}
    for case in labels:
        given = {who: a[case] for who, a in sorted(answers.items()) if a.get(case, "cannot_tell") != "cannot_tell"}
        pairs += combinations(given.values(), 2)
        if len(given) >= 2 and len(set(given.values())) == 1:
            agreed[case] = next(iter(given.values()))
        elif len(given) >= 2:
            differ[case] = given
    praised = [case for case in agreed if rules.get(case) in ("found", "partly")]
    good = [case for case, choice in agreed.items() if choice in ("shown", "partly")]
    wrong = [case for case, choice in agreed.items() if choice == "wrong"]
    return {
        "statements": len(labels),
        "people": _row(pairs),
        "people_agree_on": len(agreed),
        "labels_against_people": _row([(agreed[c], LABELS[labels[c]]) for c in agreed]),
        "rules_against_people": {
            "praise_that_people_share": [sum(c in good for c in praised), len(praised)],
            "wrong_statements_praised": [sum(c in praised for c in wrong), len(wrong)],
            "wrong_statements_asked_about": [sum(rules.get(c) == "conflict" for c in wrong), len(wrong)],
            "good_statements_warned_about": [sum(rules.get(c) == "conflict" for c in good), len(good)],
            "good_statements_not_seen": [sum(rules.get(c) in ("not_observed", "unchecked") for c in good), len(good)],
        },
        "labels_to_mend": {c: {"people": agreed[c], "label": labels[c]} for c in agreed if agreed[c] != LABELS[labels[c]]},
        "to_talk_about": differ,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["page", "compare"])
    parser.add_argument("--reviewer", default="r1")
    parser.add_argument("--count", type=int, default=90)
    parser.add_argument("--folder", type=Path, default=FOLDER)
    args = parser.parse_args(argv)
    chosen = cases(args.count)
    samples = as_samples(chosen)
    try:
        if args.command == "page":
            args.folder.mkdir(parents=True, exist_ok=True)
            out = args.folder / f"statements-{args.reviewer}.html"
            out.write_text(page(samples, args.reviewer), encoding="utf-8")
            print(f"{len(samples)} statements: {out}")
            return 0
        answers = load(args.folder / "answers", samples)
        if len(answers) < 2:
            raise SampleError("There is nothing to compare: answers from at least two people are needed.")
        version, levels = rule_levels(samples)
        rules = {str(s["id"]): levels[str(s["id"])].get(str(s["part"]), "not_observed") for s in samples}
        report = compare(answers, {str(c["id"]): str(c["wanted"]) for c in chosen}, rules)
    except SampleError as error:
        print(error, file=sys.stderr)
        return 1
    files = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((args.folder / "answers").glob("statements-*.json"))}
    print(json.dumps({"rules": version, **report, "answers_sha256": files}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
