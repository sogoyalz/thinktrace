"""Comparing the feedback with people: review pages for reviewers, and how far they agree.

    python -m tools.evaluation page --reviewer r1 [--written]
    python -m tools.evaluation agree

The procedure, the consent and the guide are in docs/evaluation. This tool invents nothing: with
no answers from people there is no result. It uses no network.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import random
import subprocess
import sys
from collections import Counter
from collections.abc import Mapping, Sequence
from itertools import combinations
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "private" / "evaluation"
PARTS = ("assumptions", "approach", "correctness", "complexity", "testing", "communication")
CHOICES = {
    "shown": "Shown",
    "partly": "Partly",
    "wrong": "Wrong",
    "not_there": "Not there",
    "cannot_tell": "Cannot tell",
}
# What the rules say, in the reviewers' words. "conflict" ("Check this") has no such word: it asks
# the learner to look again and does not say that something is wrong. It is counted apart.
RULES = {"found": "shown", "partly": "partly", "not_observed": "not_there"}
ENOUGH = 30
ENOUGH_PEOPLE = 10
ENOUGH_PROBLEMS = 8


class SampleError(ValueError):
    """A sample or an answer file that must not be used."""


def check_sample(sample: Mapping[str, Any]) -> None:
    for key in ("id", "source", "problem_id", "statements"):
        if not sample.get(key):
            raise SampleError(f"{sample.get('id', 'a sample')}: no {key}")
    if sample["source"] not in ("learner", "written"):
        raise SampleError(f"{sample['id']}: source must be learner or written")
    consent = sample.get("consent") or {}
    if sample["source"] == "learner" and not (consent.get("version") and consent.get("date")):
        raise SampleError(f"{sample['id']}: a learner's session needs their consent (docs/evaluation/CONSENT.md)")
    if sample["source"] == "learner" and not sample.get("person"):
        raise SampleError(f"{sample['id']}: no person: give everyone a random code, such as p-07, and never a name")


def load_samples(folder: Path) -> list[dict[str, Any]]:
    samples = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(folder.glob("*.json"))]
    for sample in samples:
        check_sample(sample)
    if len({s["id"] for s in samples}) != len(samples):
        raise SampleError("two samples have the same id")
    return samples


def written_samples() -> list[dict[str, Any]]:
    """The project's own teaching interviews, to try the procedure with."""
    found = []
    for kind in ("strong", "weak", "recover"):
        for path in sorted((ROOT / "content" / "audio" / "scripts").glob(f"*-{kind}.json"))[:4]:
            group = json.loads(path.read_text(encoding="utf-8"))
            said = [t["text"] for t in group["turns"] if t["speaker"].startswith("candidate")]
            # The name would tell the reviewer what to expect.
            name = "w-" + hashlib.sha256(path.stem.encode()).hexdigest()[:8]
            if said and group.get("problem_id"):
                found.append({"id": name, "source": "written", "problem_id": group["problem_id"], "statements": said})
    return found


def samples_hash(samples: Sequence[Mapping[str, Any]]) -> str:
    """Names a set of samples, whatever their order. Answers belong to one set."""
    ordered = sorted(samples, key=lambda s: str(s["id"]))
    return hashlib.sha256(json.dumps(ordered, sort_keys=True).encode()).hexdigest()


def page(samples: Sequence[Mapping[str, Any]], reviewer: str) -> str:
    """One HTML page with every sample, in an order of this reviewer's own."""
    order = sorted(samples, key=lambda s: str(s["id"]))
    random.Random(reviewer).shuffle(order)
    blocks = []
    for number, sample in enumerate(order, 1):
        sid = html.escape(str(sample["id"]))
        problem = json.loads((ROOT / "content/problems" / sample["problem_id"] / "problem.json").read_text())
        said = "".join(f"<li>{html.escape(s)}</li>" for s in sample["statements"])
        code = f"<h3>Final code</h3><pre>{html.escape(sample['code'])}</pre>" if sample.get("code") else ""
        tests = f"<p>Tests: {html.escape(sample['tests'])}</p>" if sample.get("tests") else ""
        parts = "".join(
            f"<fieldset><legend>{part.capitalize()}</legend>"
            + "".join(
                f'<label><input type="radio" name="{sid}|{part}" value="{value}"> {label}</label>' for value, label in CHOICES.items()
            )
            + "</fieldset>"
            for part in PARTS
        )
        blocks.append(
            f"<section><h2>{number} of {len(order)}: {html.escape(problem['title'])}</h2>"
            f"<details><summary>The problem</summary><p>{html.escape(problem['statement'])}</p></details>"
            f"<h3>What was said and written</h3><ol>{said}</ol>{code}{tests}{parts}"
            f'<label>Comment<textarea name="{sid}|comment" rows="2"></textarea></label></section>'
        )
    script = PAGE_SCRIPT.replace("REVIEWER", json.dumps(reviewer)).replace("SAMPLES", json.dumps(samples_hash(samples)))
    script = script.replace("</", "<\\/")
    return (
        "<!DOCTYPE html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width'>"
        f"<title>Review by {html.escape(reviewer)}</title><style>{PAGE_STYLE}</style>"
        "<main><h1>What do you see in these explanations?</h1><p>Read docs/evaluation/ANNOTATION_GUIDE.md first. "
        "Work alone. Your choices stay in this browser until you save the file.</p>"
        f"{''.join(blocks)}<p id='left' role='status'></p><p id='trouble' role='alert'></p>"
        "<p><button type='button' id='next'>Go to the next open choice</button> "
        "<button type='button' id='save'>Save my answers</button></p>"
        "<p><label>Go on from a saved file <input type='file' id='load' accept='.json,application/json'></label></p>"
        f"</main><script>{script}</script></html>"
    )


PAGE_STYLE = (
    "body{font:17px/1.5 system-ui;margin:0;color:#1b1f24;background:#fff}main{max-width:46rem;margin:auto;padding:1rem}"
    "section{border-top:2px solid #59636e;margin-top:2rem}fieldset{border:1px solid #59636e;margin:.75rem 0}"
    "fieldset label{display:inline-block;margin-right:1rem;padding:.25rem 0}pre{overflow:auto;background:#f3f4f6;"
    "padding:.75rem}textarea{display:block;width:100%;font:inherit}button{font:inherit;padding:.6rem 1rem}"
)
PAGE_SCRIPT = """
const reviewer = REVIEWER, samples = SAMPLES, key = 'review-' + reviewer + '-' + samples.slice(0, 12);
const fields = [...document.querySelectorAll('input[type=radio],textarea')];
const groups = [...document.querySelectorAll('fieldset')];
const trouble = document.getElementById('trouble');
function fill(saved) {
  for (const f of fields) {
    if (f.type === 'radio') f.checked = saved[f.name] === f.value;
    else f.value = saved[f.name] || '';
  }
}
try {
  fill(JSON.parse(localStorage.getItem(key) || '{}'));
} catch {
  trouble.textContent = 'Your earlier choices could not be read in this browser. Load your saved file, if you have one.';
}
function read() {
  const out = {};
  for (const f of fields) if (f.type !== 'radio' ? f.value.trim() : f.checked) out[f.name] = f.value;
  return out;
}
function show() {
  const now = read();
  try {
    localStorage.setItem(key, JSON.stringify(now));
  } catch {
    trouble.textContent = 'This browser does not keep your choices. Save the file before you close the page.';
  }
  const done = groups.filter((g) => g.querySelector('input:checked')).length;
  document.getElementById('left').textContent = done + ' of ' + groups.length + ' choices made.';
}
document.getElementById('next').addEventListener('click', () => {
  const open = groups.find((g) => !g.querySelector('input:checked'));
  (open ? open.querySelector('input') : document.getElementById('save')).focus();
});
document.getElementById('load').addEventListener('change', async (event) => {
  const file = event.target.files[0];
  if (!file) return;
  try {
    const body = JSON.parse(await file.text());
    if (body.reviewer !== reviewer || body.samples !== samples) throw new Error('other');
    if (Object.keys(read()).length && !confirm('Replace the choices on this page with those in the file?')) return;
    fill(body.answers);
    trouble.textContent = '';
    show();
  } catch {
    trouble.textContent = 'This file was not loaded: it is not from this page, or cannot be read. Nothing was changed.';
  } finally {
    event.target.value = '';
  }
});
document.addEventListener('input', show);
show();
document.getElementById('save').addEventListener('click', () => {
  const body = JSON.stringify({ reviewer, samples, answers: read() }, null, 1);
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([body], { type: 'application/json' }));
  link.download = 'answers-' + reviewer + '.json';
  link.click();
});
"""


def kappa(pairs: Sequence[tuple[str, str]]) -> float | None:
    """Cohen's kappa: agreement beyond chance. None when it is not defined."""
    if not pairs:
        return None
    total = len(pairs)
    same = sum(a == b for a, b in pairs) / total
    left, right = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    chance = sum(left[c] * right[c] for c in left) / total**2
    return None if chance == 1 else (same - chance) / (1 - chance)


def _row(pairs: Sequence[tuple[str, str]]) -> dict[str, Any]:
    return {
        "pairs": len(pairs),
        "agree": round(sum(a == b for a, b in pairs) / len(pairs), 3) if pairs else None,
        "kappa": None if (k := kappa(pairs)) is None else round(k, 3),
    }


def _share(cases: Sequence[bool]) -> dict[str, int]:
    """How many of how many. Never a share alone: "0 of 0" is not a good result."""
    return {"count": sum(cases), "of": len(cases)}


def mistakes(cases: Sequence[tuple[str, str]]) -> dict[str, dict[str, int]]:
    """The rules' mistakes, each kind apart. `cases`: what all reviewers chose, what the rules said."""
    return {
        # "Signs found" or "Some signs", where people agree that it is wrong or not there.
        "misleading_praise": _share([p in ("wrong", "not_there") for p, r in cases if r in ("found", "partly")]),
        # "Not observed", where people agree that it was shown.
        "missed": _share([r == "not_observed" for p, r in cases if p == "shown"]),
        # "Check this", where people agree that it was shown.
        "unfounded_warnings": _share([p == "shown" for p, r in cases if r == "conflict"]),
    }


def agreement(
    answers: Mapping[str, Mapping[str, str]],
    rules: Mapping[str, Mapping[str, str]],
    samples: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Reviewers with each other, then the rules with the choice that every reviewer made.

    `answers`: by reviewer, "sample|part" to a choice. `rules`: by sample, part to a level."""
    if len(answers) < 2:
        raise SampleError("Agreement needs answers from at least two reviewers.")
    parts: dict[str, Any] = {}
    used: set[str] = set()
    every_case: list[tuple[str, str]] = []
    for part in PARTS:
        people: list[tuple[str, str]] = []
        cases: list[tuple[str, str]] = []
        left_out: Counter[str] = Counter(too_few_choices=0, reviewers_differ=0)
        chosen: Counter[str] = Counter()
        for sample in (str(s["id"]) for s in samples):
            given = [a[f"{sample}|{part}"] for _, a in sorted(answers.items()) if f"{sample}|{part}" in a]
            chosen.update(given)
            given = [choice for choice in given if choice != "cannot_tell"]
            people += combinations(given, 2)
            if len(given) >= 2:
                used.add(sample)
                if len(set(given)) > 1:
                    left_out["reviewers_differ"] += 1
                elif part in rules.get(sample, {}):
                    cases.append((given[0], rules[sample][part]))
            else:
                left_out["too_few_choices"] += 1
        every_case += cases
        parts[part] = {
            "reviewers": _row(people),
            "rules": _row([(person, RULES[rule]) for person, rule in cases if rule in RULES]),
            "check_this": sum(rule == "conflict" for _, rule in cases),
            "mistakes": mistakes(cases),
            "left_out": dict(left_out),
            "choices": {choice: chosen[choice] for choice in CHOICES},
        }
    seen = [s for s in samples if str(s["id"]) in used]
    learners = sum(s["source"] == "learner" for s in seen)
    persons = len({s["person"] for s in seen if s.get("person")})
    problems = len({s["problem_id"] for s in seen})
    if learners != len(used) or not used:
        standing = "procedure only: not made with learners' sessions, says nothing about the feedback"
    elif learners < ENOUGH:
        standing = f"too few sessions ({learners} of {ENOUGH}) to say anything about the feedback"
    elif persons < ENOUGH_PEOPLE or problems < ENOUGH_PROBLEMS:
        standing = (
            f"too narrow ({persons} of {ENOUGH_PEOPLE} people, {problems} of {ENOUGH_PROBLEMS} problems) "
            "to say anything about the feedback"
        )
    else:
        standing = "enough sessions; read it with docs/evaluation/README.md"
    return {
        "standing": standing,
        "reviewers": len(answers),
        "samples": len(used),
        "people": persons,
        "problems": problems,
        "mistakes": mistakes(every_case),
        "parts": parts,
    }


def rule_levels(samples: Sequence[Mapping[str, Any]]) -> tuple[str, dict[str, dict[str, str]]]:
    """The version of the rules, and what they find in each sample. From the API's own code and environment."""
    api = ROOT / "apps" / "api"
    python = api / ".venv" / "bin" / "python"
    if not python.exists():
        raise SampleError("the API's packages are not installed: run (cd apps/api && uv sync) first")
    done = subprocess.run(
        [str(python), "-m", "thinktrace_api.feedback.check_rules", "--samples"],
        input=json.dumps(list(samples)),
        capture_output=True,
        text=True,
        cwd=api,
        check=True,
    )
    found = json.loads(done.stdout)
    levels: dict[str, dict[str, str]] = found["levels"]
    return f"{found['engine']}, revision {found['rules_revision']}", levels


def load_answers(folder: Path, samples: Sequence[Mapping[str, Any]]) -> dict[str, dict[str, str]]:
    """Every reviewer's choices. A file about other samples is refused: its names could fit by chance."""
    names = {f"{s['id']}|{part}" for s in samples for part in PARTS}
    wanted = samples_hash(samples)
    found: dict[str, dict[str, str]] = {}
    for path in sorted(folder.glob("*.json")):
        try:
            body = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as error:
            raise SampleError(f"{path.name}: cannot be read") from error
        if not isinstance(body, dict) or not body.get("reviewer") or not isinstance(body.get("answers"), dict):
            raise SampleError(f"{path.name}: not a file of answers")
        if body.get("samples") != wanted:
            raise SampleError(f"{path.name}: made for other samples, or the samples were changed since")
        if body["reviewer"] in found:
            raise SampleError(f"two files from reviewer {body['reviewer']}")
        choices = {k: v for k, v in body["answers"].items() if not k.endswith("|comment")}
        if unknown := set(choices.values()) - set(CHOICES):
            raise SampleError(f"{path.name}: unknown choices {sorted(unknown)}")
        if strange := set(choices) - names:
            raise SampleError(f"{path.name}: choices for {sorted(strange)[0]}, which is not in the samples")
        found[body["reviewer"]] = choices
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["page", "agree"])
    parser.add_argument("--reviewer", default="r1")
    parser.add_argument("--written", action="store_true", help="use the project's teaching scripts, to try it out")
    parser.add_argument("--folder", type=Path, default=FOLDER)
    args = parser.parse_args(argv)
    try:
        samples = written_samples() if args.written else load_samples(args.folder / "samples")
        if not samples:
            raise SampleError(f"no samples in {args.folder / 'samples'}")
        if args.command == "page":
            args.folder.mkdir(parents=True, exist_ok=True)
            out = args.folder / f"review-{args.reviewer}.html"
            out.write_text(page(samples, args.reviewer), encoding="utf-8")
            print(f"{len(samples)} samples: {out}")
            return 0
        answers = load_answers(args.folder / "answers", samples)
        version, levels = rule_levels(samples)
        report = agreement(answers, levels, samples)
    except SampleError as error:
        print(error, file=sys.stderr)
        return 1
    files = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((args.folder / "answers").glob("*.json"))}
    print(json.dumps({"rules": version, **report, "samples_sha256": samples_hash(samples), "answers_sha256": files}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
