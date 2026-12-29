"""Reviewing the words of the content: what is next, what a program can notice, and what a person decided.

    python -m tools.content_review status              # how much of each part a person has reviewed
    python -m tools.content_review checks              # what a program noticed, to look at first
    python -m tools.content_review page --reviewer ann # writes private/review/content.html
    python -m tools.content_review page --reviewer ann --starter # only the five problems to begin with
    python -m tools.content_review apply results.json  # records what was decided in the page

A check by a program is never an approval. Only `apply` records decisions, only from a page a person
worked through, and each one names the reviewer and the exact text: when the text changes, the
decision no longer counts. Listening to the recordings is recorded apart (tools.audio.review).
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
from collections import Counter
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content"
RECORD = CONTENT / "review" / "decisions.json"
STARTER = CONTENT / "review" / "starter.json"
OUT = ROOT / "private" / "review" / "content.html"

# In the order they should be reviewed.
STEPS = (
    "Problems",
    "Reference solutions",
    "Knowledge questions",
    "Strong and weak interviews",
    "Recovery interviews",
    "Communication lessons",
    "AlgoHear lessons",
    "Debugging and comparing solutions",
    "Everything else",
)
DECISIONS = ("approved", "needs_change", "rejected")
SCRIPT_STEPS = {
    "full-interview": 3, "worked-interview": 3, "weak-variant": 3,
    # A contrast interview is a flawed start and a recovery as well.
    "contrast-interview": 4, "recovery-interview": 4, "course": 5, "algohear": 6, "debugging": 7, "solution-studio": 7, "comparison": 7,
}  # fmt: skip
# file, the list in it, step
LISTS = (
    ("debugging/challenges.json", "challenges", 7),
    ("studio/comparisons.json", "comparisons", 7),
    ("behavioral/prompts.json", "prompts", 8),
    ("resume/prompts.json", "prompts", 8),
    ("system_design/topics.json", "topics", 8),
    ("code_review/reviews.json", "reviews", 8),
    ("consistency/scenarios.json", "scenarios", 8),
    ("gym/exercises.json", "exercises", 8),
    ("interruptions/drills.json", "drills", 8),
    ("pressure/scenarios.json", "scenarios", 8),
    ("coaching/feedback.json", "items", 8),
)
SOLUTION_KEYS = ("approaches", "correctness")
# Says how a file is kept, not what a learner reads.
UNREAD_KEYS = {"schema_version", "version", "review_status", "source", "integration_status", "integration"}

BIG_O = re.compile(r"O\((?:[^()]|\([^()]*\))*\)")
NOTICES = {
    "a word that is hard to be sure of": re.compile(
        r"\b(always|never|guaranteed?|impossible|every interviewer|all interviewers|fastest|the only way)\b", re.I
    ),
    "a year or version that can go out of date": re.compile(r"\b(20[12]\d|(?:Python|HTTP|TLS|SQL)[ /-]?\d[\d.]*)\b"),
    "the name of a company or another site": re.compile(
        r"\b(LeetCode|HackerRank|NeetCode|Google|Amazon|Microsoft|Netflix|Facebook|Apple)\b"
    ),
    "an unfinished note": re.compile(r"\b(TODO|TBD|FIXME|lorem ipsum|xxx)\b", re.I),
}
TWICE = re.compile(r"\b(\w{2,}) \1\b", re.I)


@dataclass(frozen=True)
class Item:
    id: str
    step: int
    title: str
    body: Any
    sounds: tuple[str, ...] = ()

    @property
    def sha(self) -> str:
        text = json.dumps(self.body, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(text.encode()).hexdigest()


def _json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _read(data: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in data.items() if key not in UNREAD_KEYS}


def items(content: Path = CONTENT) -> list[Item]:
    """Everything a learner reads or hears, in the order to review it."""
    found = [*_problems(content), *_questions(content), *_scripts(content), *_drills(content)]
    if twice := [name for name, count in Counter(i.id for i in found).items() if count > 1]:
        raise ValueError(f"the same id twice: {', '.join(twice)}")
    return sorted(found, key=lambda item: item.step)


def _problems(content: Path) -> Iterator[Item]:
    for folder in sorted((content / "problems").iterdir()):
        if not (folder / "problem.json").is_file():
            continue
        problem = _read(_json(folder / "problem.json"))
        solution = {key: problem.pop(key) for key in SOLUTION_KEYS if key in problem}
        tests = _read(_json(folder / "tests.json"))
        rubric = _read(_json(folder / "rubric.json"))
        yield Item(f"problem/{folder.name}", 0, problem["title"], {**problem, "tests": tests, "rubric": rubric})
        code = (folder / "reference.py").read_text(encoding="utf-8")
        yield Item(f"solution/{folder.name}", 1, problem["title"], {**solution, "reference_code": code})


def _questions(content: Path) -> Iterator[Item]:
    for path in sorted((content / "knowledge").glob("*.json")):
        for question in _json(path)["questions"]:
            yield Item(f"knowledge/{path.stem}/{question['id']}", 2, question["question"], question)


def _scripts(content: Path) -> Iterator[Item]:
    for path in sorted((content / "audio" / "scripts").glob("*.json")):
        group = _json(path)
        turns = [t for t in group["turns"] if not t.get("reuse")]
        yield Item(
            f"script/{group['group_id']}",
            SCRIPT_STEPS.get(group["category"], 8),
            group["title"],
            {"objective": group.get("objective"), "problem_id": group.get("problem_id"), "turns": turns},
            tuple(t["id"] for t in turns),
        )


def _drills(content: Path) -> Iterator[Item]:
    for file, name, step in LISTS:
        for entry in _json(content / file)[name]:
            folder = Path(file).parent
            body = dict(entry)
            for path in sorted((content / folder / entry["id"]).glob("*.py")):
                body[path.name] = path.read_text(encoding="utf-8")
            title = entry.get("title") or entry.get("prompt") or entry.get("line") or entry["id"]
            yield Item(f"{folder}/{entry['id']}", step, title, body)
    for exercises in _json(content / "exercises/bank.json")["sets"].values():
        for entry in exercises:
            yield Item(f"exercises/{entry['id']}", 8, entry["prompt"], entry)


def _texts(value: Any, key: str = "") -> Iterator[str]:
    """The sentences of an item, without its names, code and test data."""
    if isinstance(value, str):
        if " " in value and "code" not in key and not key.endswith(".py") and key not in ("note", "fix"):
            yield value
    elif isinstance(value, Mapping):
        for name, inner in value.items():
            if name not in ("tests", "submission", "improved", "starter_code"):
                yield from _texts(inner, name)
    elif isinstance(value, list):
        for inner in value:
            yield from _texts(inner, key)


def notices(item: Item, costs: Mapping[str, set[str]] | None = None) -> list[str]:
    """What a program noticed. A reason to look, not a fault: most of these will be right."""
    found: list[str] = []
    for text in _texts(item.body):
        for reason, pattern in NOTICES.items():
            found += [f"{reason}: “{hit.group(0)}”" for hit in pattern.finditer(text)]
        found += [f"the same word twice: “{hit.group(0)}”" for hit in TWICE.finditer(text)]
        if len(text.split()) > 90:
            found.append(f"a long passage of {len(text.split())} words: “{text[:40]}…”")
    known = (costs or {}).get(str(item.body.get("problem_id")))
    if known:
        said = {cost.replace(" ", "") for text in _texts(item.body) for cost in BIG_O.findall(text)}
        found += [f"a cost that no solution of this problem has: {cost}" for cost in sorted(said - known)]
    return list(dict.fromkeys(found))


def problem_costs(all_items: list[Item]) -> dict[str, set[str]]:
    return {
        item.id.removeprefix("solution/"): {
            cost.replace(" ", "")
            for approach in item.body["approaches"]
            for cost in BIG_O.findall(f"{approach['time']} {approach['space']}")
        }
        for item in all_items
        if item.step == 1
    }


def starter(all_items: list[Item], path: Path = STARTER) -> tuple[list[Item], dict[str, list[str]]]:
    """The problems to begin with, each with its solution and interviews, and what to look at first."""
    chosen = _json(path)["problems"]
    order = [problem["id"] for problem in chosen]
    found = [
        item
        for item in all_items
        if item.id in {f"{kind}/{name}" for kind in ("problem", "solution") for name in order}
        or (item.id.startswith("script/") and item.step in (3, 4) and item.body["problem_id"] in order)
    ]
    return found, {f"problem/{problem['id']}": problem["look_at"] for problem in chosen}


def load_record(path: Path = RECORD) -> dict[str, Any]:
    if path.is_file():
        record: dict[str, Any] = _json(path)
        return record
    return {
        "schema_version": 1,
        "note": "Decisions of people, from tools/content_review.py. What is not listed here was not reviewed.",
        "decisions": {},
    }


def state(item: Item, record: Mapping[str, Any]) -> str:
    decision = record["decisions"].get(item.id)
    if decision is None:
        return "not reviewed"
    return str(decision["decision"]) if decision["sha256"] == item.sha else "changed since"


STANDINGS = (
    "unreviewed", "automatically checked", "human review pending", "human approved", "revision required",
)  # fmt: skip


def run_by_tests(content: Path = CONTENT) -> set[str]:
    """The items whose code the tests run, with the results compared. For the rest the tests only see
    that nothing is missing, which says nothing about what a text claims."""
    demos = _json(content / "replay" / "demos.json")["demos"]
    return {f"script/{demo['group_id']}" for demo in demos} | {
        item.id for item in items(content) if item.id.split("/")[0] in ("problem", "solution", "debugging")
    }


def standing(item: Item, record: Mapping[str, Any], run: set[str], next_up: set[str]) -> str:
    """One word for where an item is. Only a person's decision about this exact text can approve it."""
    decided = state(item, record)
    if decided == "approved":
        return "human approved"
    if decided in ("needs_change", "rejected"):
        return "revision required"
    if decided == "changed since" or item.id in next_up:
        return "human review pending"
    return "automatically checked" if item.id in run else "unreviewed"


def standings(all_items: list[Item], record: Mapping[str, Any]) -> str:
    run, next_up = run_by_tests(), {item.id for item in starter(all_items)[0]}
    counts = Counter(standing(item, record, run, next_up) for item in all_items)
    return "\n".join(f"{name:24} {counts[name]:5}" for name in STANDINGS)


def apply(all_items: list[Item], exported: Mapping[str, Any], record: dict[str, Any]) -> list[str]:
    """Add the decisions of one page to the record. Returns what was refused, and why."""
    by_id = {item.id: item for item in all_items}
    reviewer = str(exported.get("reviewer") or "").strip()
    if not reviewer:
        return ["no reviewer is named, so nothing was recorded"]
    refused = []
    for entry in exported.get("decisions", []):
        name, decision, note = entry.get("id"), entry.get("decision"), str(entry.get("note") or "").strip()
        if name not in by_id:
            refused.append(f"{name}: there is no such item")
        elif decision not in DECISIONS:
            refused.append(f"{name}: {decision!r} is not a decision")
        elif entry.get("sha256") != by_id[name].sha:
            refused.append(f"{name}: the text has changed since the page was made")
        elif decision != "approved" and not note:
            refused.append(f"{name}: say what is wrong")
        else:
            record["decisions"][name] = {
                "decision": decision,
                "note": note,
                "reviewer": reviewer,
                "reviewed_at": entry.get("reviewed_at"),
                "sha256": entry["sha256"],
            }
    record["updated_at"] = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    return refused


def _show(value: Any, key: str = "") -> str:
    if isinstance(value, Mapping):
        rows = "".join(
            f"<dt>{html.escape(str(name).replace('_', ' '))}</dt><dd>{_show(inner, str(name))}</dd>"
            for name, inner in value.items()
            if inner not in (None, [], "")
        )
        return f"<dl>{rows}</dl>"
    if isinstance(value, list):
        if all(not isinstance(inner, Mapping | list) for inner in value):
            return "<ul>" + "".join(f"<li>{html.escape(str(inner))}</li>" for inner in value) + "</ul>"
        return "<ol>" + "".join(f"<li>{_show(inner, key)}</li>" for inner in value) + "</ol>"
    text = html.escape(str(value))
    return f"<pre>{text}</pre>" if "\n" in text or "code" in key else text


def sounds(content: Path = CONTENT) -> dict[str, str]:
    """clip -> where the page finds its file, for the clips that have one."""
    manifest = _json(content / "audio" / "manifest.json")
    return {a["asset_id"]: "../audio/" + Path(a["path"]).name for a in manifest["assets"] if a.get("path")}


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>ThinkTrace content review</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{font:16px/1.5 system-ui,sans-serif;margin:0;color:#1d2433;background:#f6f7f9}
header{position:sticky;top:0;background:#fff;border-bottom:1px solid #c5cbd6;padding:12px 20px;z-index:1}
h1{font-size:18px;margin:0 0 6px}h2{font-size:17px;margin:0 0 4px}
main{padding:12px 20px;max-width:900px}
article{background:#fff;border:1px solid #c5cbd6;border-radius:8px;padding:14px 16px;margin:12px 0}
article[data-state=approved]{border-left:6px solid #2e7d4f}
article[data-state=needs_change]{border-left:6px solid #a85d00}
article[data-state=rejected]{border-left:6px solid #b3261e}
dl{margin:0}dt{font-weight:600;margin-top:8px}dd{margin:0 0 0 14px}ul,ol{margin:4px 0;padding-left:22px}
pre{background:#f1f3f7;padding:8px;overflow:auto;font-size:14px}
.notices{background:#fff4e5;padding:8px 12px;border-radius:6px}.quiet{color:#4d5667;font-size:14px}
select,input,button,textarea{font:inherit}textarea{width:100%;box-sizing:border-box}
fieldset{border:0;padding:0;margin:12px 0 0}fieldset label{margin-right:16px}audio{width:100%}
</style></head><body>
<header><h1>Content review by __REVIEWER__</h1>
<label>Part <select id="step"></select></label>
<label>Show <select id="show"><option value="open">not decided</option><option value="all">all</option>
<option value="noticed">with notices</option></select></label>
<button id="export">Save decisions to a file</button>
<label>Go on from a saved file <input type="file" id="load" accept=".json,application/json"></label>
<span id="count" class="quiet" role="status"></span> <strong id="trouble" role="alert"></strong>
<div class="quiet">Read the whole item before you approve it. The notices come from a program, which cannot tell
whether something is true. Playing a clip here records nothing about the sound.</div></header>
<main id="list"></main>
<script>
const ITEMS = __ITEMS__, STEPS = __STEPS__, REVIEWER = __NAME__;
const KEY = "thinktrace-content-review-" + REVIEWER, PER_PAGE = 20;
const $ = id => document.getElementById(id);
let kept = {};
try { kept = JSON.parse(localStorage.getItem(KEY) || "{}") || {}; } catch {
  $("trouble").textContent = "Your earlier decisions could not be read in this browser. Load your saved file, if you have one.";
}
function keep(){
  try { localStorage.setItem(KEY, JSON.stringify(kept)); } catch {
    $("trouble").textContent = "This browser does not keep your decisions. Save the file before you close the page.";
  }
}
STEPS.forEach((name, i) => ITEMS.some(item => item.step === i) && $("step").add(new Option(`${i + 1}. ${name}`, i)));
const mine = item => kept[item.id]?.sha256 === item.sha256 ? kept[item.id] : null;
const decided = item => mine(item)?.decision || item.state;
const LABELS = {approved: "Approve", needs_change: "Needs a change", rejected: "Reject"};
function count(){
  const part = ITEMS.filter(i => i.step === +$("step").value);
  const bare = ITEMS.filter(i => mine(i)?.decision && mine(i).decision !== "approved" && !mine(i).note.trim()).length;
  $("count").textContent = `${part.filter(i => decided(i) in LABELS).length} of ${part.length} decided in this part`
    + (bare ? `. ${bare} still without the note that says what is wrong` : "");
}
function render(){
  const show = $("show").value;
  const rows = ITEMS.filter(i => i.step === +$("step").value && (show === "all"
    || (show === "open" ? !(decided(i) in LABELS) : i.notices.length))).slice(0, PER_PAGE);
  $("list").replaceChildren(...rows.map(item => {
    const card = document.createElement("article"); card.dataset.state = decided(item);
    card.innerHTML = `<h2>${item.title}</h2><div class="quiet">${item.id} (${item.state})</div>`
      + (item.notices.length ? `<div class="notices">Look at:<ul>${item.notices.map(n => `<li>${n}</li>`).join("")}</ul></div>` : "")
      + item.body + item.sounds.map(s => `<div class="quiet">${s[0]}</div><audio controls preload="none" src="${s[1]}"></audio>`).join("")
      + `<fieldset><legend class="quiet">Your decision</legend>` + Object.entries(LABELS).map(([value, label]) => {
        const checked = mine(item)?.decision === value ? "checked" : "";
        return `<label><input type="radio" name="${item.id}" value="${value}" ${checked}> ${label}</label>`;
      }).join("")
      + `</fieldset><label>Note (needed unless you approve)<textarea rows="2"></textarea></label>`;
    card.querySelector("textarea").value = mine(item)?.note || "";
    card.addEventListener("input", () => {
      kept[item.id] = {decision: card.querySelector("input:checked")?.value, note: card.querySelector("textarea").value,
        sha256: item.sha256, reviewed_at: new Date().toISOString()};
      keep(); card.dataset.state = decided(item); count();
    });
    return card;
  }));
  if (!rows.length) $("list").textContent = "Nothing left here.";
  count();
}
$("step").addEventListener("change", render); $("show").addEventListener("change", render);
$("export").addEventListener("click", () => {
  const decisions = Object.entries(kept).filter(([, d]) => d.decision).map(([id, d]) => ({id, ...d}));
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([JSON.stringify({schema_version: 1, reviewer: REVIEWER, decisions}, null, 1)]));
  link.download = "thinktrace-content-review.json"; link.click();
});
$("load").addEventListener("change", async event => {
  const file = event.target.files[0];
  if (!file) return;
  try {
    const saved = JSON.parse(await file.text());
    if (saved.reviewer !== REVIEWER || !Array.isArray(saved.decisions)) throw new Error("other");
    if (saved.decisions.some(d => !(d.decision in LABELS) || typeof d.id !== "string")) throw new Error("other");
    if (Object.keys(kept).length && !confirm("Replace the decisions on this page with those in the file?")) return;
    kept = Object.fromEntries(saved.decisions.map(({id, ...d}) => [id, {...d, note: String(d.note || "")}]));
    const old = ITEMS.filter(i => kept[i.id] && !mine(i)).length;
    $("trouble").textContent = old ? `${old} of them were about an older text and have to be decided again.` : "";
    keep(); render();
  } catch {
    $("trouble").textContent = "This file was not loaded: it is from another reviewer, or cannot be read. Nothing was changed.";
  } finally { event.target.value = ""; }
});
render();
</script></body></html>
"""


def page(
    all_items: list[Item],
    record: Mapping[str, Any],
    reviewer: str,
    clips: Mapping[str, str],
    look_at: Mapping[str, list[str]] | None = None,
) -> str:
    costs = problem_costs(all_items)
    rows = [
        {
            "id": html.escape(item.id, quote=True),
            "step": item.step,
            "title": html.escape(item.title),
            "state": state(item, record),
            "sha256": item.sha,
            "notices": [html.escape(n) for n in [*(look_at or {}).get(item.id, []), *notices(item, costs)]],
            "body": _show(item.body),
            "sounds": [[html.escape(clip), html.escape(clips[clip], quote=True)] for clip in item.sounds if clip in clips],
        }
        for item in all_items
    ]

    def script(value: Any) -> str:
        return json.dumps(value, ensure_ascii=False).replace("</", "<\\/")

    return (
        PAGE.replace("__REVIEWER__", html.escape(reviewer))
        .replace("__NAME__", script(reviewer))
        .replace("__STEPS__", script(STEPS))
        .replace("__ITEMS__", script(rows))
    )


def status(all_items: list[Item], record: Mapping[str, Any]) -> str:
    lines = [f"{'part':36} {'all':>5} {'approved':>9} {'to change':>10} {'changed since':>14} {'not reviewed':>13}"]
    for step, name in enumerate(STEPS):
        states = Counter(state(item, record) for item in all_items if item.step == step)
        lines.append(
            f"{step + 1}. {name:33} {states.total():5} {states['approved']:9} "
            f"{states['needs_change'] + states['rejected']:10} {states['changed since']:14} {states['not reviewed']:13}"
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("status")
    commands.add_parser("checks")
    page_command = commands.add_parser("page")
    page_command.add_argument("--reviewer", required=True)
    page_command.add_argument("--starter", action="store_true", help="only the problems in content/review/starter.json")
    commands.add_parser("apply").add_argument("results", type=Path)
    args = parser.parse_args(argv)
    all_items, record = items(), load_record()
    if args.command == "status":
        print(status(all_items, record))
        few, _ = starter(all_items)
        states = Counter(state(item, record) for item in few)
        print(f"\nTo begin with (page --starter): {states['approved']} of {len(few)} approved\n")
        print(standings(all_items, record))
    elif args.command == "checks":
        costs = problem_costs(all_items)
        noticed = [(item, found) for item in all_items if (found := notices(item, costs))]
        for item, found in noticed:
            print(f"{item.id}\n" + "\n".join(f"    {line}" for line in found))
        print(f"{len(noticed)} of {len(all_items)} items have something to look at. None is approved by this.")
    elif args.command == "page":
        OUT.parent.mkdir(parents=True, exist_ok=True)
        chosen, look_at = starter(all_items) if args.starter else (all_items, {})
        OUT.write_text(page(chosen, record, args.reviewer, sounds(), look_at), encoding="utf-8")
        print(f"wrote {OUT.relative_to(ROOT)}: {len(chosen)} items. Open it in a browser.")
    else:
        refused = apply(all_items, _json(args.results), record)
        RECORD.parent.mkdir(parents=True, exist_ok=True)
        RECORD.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print("\n".join([*(f"refused: {line}" for line in refused), status(all_items, record)]))
        return 1 if refused else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
