"""Branching interview simulator: picks the interviewer's next clip from the existing bank.

The policy (content/simulator/policy.json) maps (stage, event) to what the interviewer says and the next
stage. Events are observable things the app can detect or the learner can signal, such as
"asks_for_hint", "code_done" or "test_fails". They are never guesses about how the learner feels.

What the interviewer says is a list of selectors, tried in order:
- "ivb-test-01": play that clip;
- "fu:<stage>": the problem's first unplayed follow-up for that stage (from its problem.json);
- "hint:next": the next hint level (1 to 4), from the policy's hint ladder;
- "a|b|c": the first of the alternatives that resolves to an unplayed clip.
A clip is never played twice in one session. The hint level resets when the stage changes.

This is a pure, deterministic reference model for the app. It uses no network and no randomness:
the same problem and events always give the same clips. Run it with
`uv run python -m tools.simulator <problem_id> <event> ...`. With `--table` it writes every rule
as one readable table to docs/INTERVIEWER.md.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "content" / "simulator" / "policy.json"
PROBLEMS = ROOT / "content" / "problems"
MANIFEST = ROOT / "content" / "audio" / "manifest.json"
TABLE = ROOT / "docs" / "INTERVIEWER.md"

TABLE_INTRO = """# What the interviewer does, rule by rule

Written by `uv run python -m tools.simulator --table` from `content/simulator/policy.json`. Do not change it by hand.

The interviewer follows these rules and nothing else. It does not understand speech, and it never says that an answer was right. What sets a rule off is a button that the learner presses, or something that the room sees: code, a test run, the clock, a quiet spell, or certain words in the text of a recording. The first rule for the stage counts, and else the one for any stage.

- **or** between two lines: the first one that has not been said yet in this interview. No line is said twice.
- **the problem's own question**: the next follow-up that belongs to the problem and that stage.
- **the next hint**: one step up the ladder below. A new stage starts it again.
- When nothing is left to say, the learner is told so and carries on.

Three programs run these rules: this repository's reference (`tools/simulator.py`), the website (`apps/web/src/features/simulator/engine.ts`) and the API (`apps/api/thinktrace_api/simulator/engine.py`). All three are tested against the same interviews in `content/simulator/fixtures.json`. A session keeps the rules of the content release that it began with.

What stood behind each step is kept with it as `basis`: `room`, `notes`, `recording` or `button`. A recording shows that the microphone was on, not that the answer was right. With only a button, the website offers one short question to answer in the notes, once in each stage. It may be left, and changes none of this.
"""  # noqa: E501


@dataclass
class Step:
    event: str
    stage: str
    say: list[str]
    hint_level: int
    matched: bool

    def as_dict(self) -> dict[str, Any]:
        return {"event": self.event, "say": self.say, "stage": self.stage, "hint_level": self.hint_level}


@dataclass
class Session:
    problem_id: str
    stage: str
    hint_level: int = 0
    played: list[str] = field(default_factory=list)
    steps: list[Step] = field(default_factory=list)


def load_policy(path: Path = POLICY) -> dict[str, Any]:
    policy: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return policy


def follow_ups(problem_id: str) -> list[dict[str, Any]]:
    problem = json.loads((PROBLEMS / problem_id / "problem.json").read_text(encoding="utf-8"))
    fus: list[dict[str, Any]] = problem["follow_ups"]
    return fus


def askable(problem_id: str, policy: dict[str, Any]) -> list[dict[str, Any]]:
    """The follow-ups an interview may use: not those that say the learner's method works."""
    return [fu for fu in follow_ups(problem_id) if fu["id"] not in policy.get("leave_out", [])]


def find_rule(policy: dict[str, Any], stage: str, event: str) -> dict[str, Any] | None:
    """The first rule for this exact stage, else the first wildcard rule."""
    for wanted in (stage, "*"):
        for rule in policy["rules"]:
            if rule["stage"] == wanted and rule["event"] == event:
                return dict(rule)
    return None


def resolve(selector: str, session: Session, policy: dict[str, Any], fus: list[dict[str, Any]]) -> str | None:
    for option in selector.split("|"):
        if option.startswith("fu:"):
            stage = option[3:]
            for fu in fus:
                if fu["stage"] == stage and fu["id"] not in session.played:
                    return str(fu["id"])
        elif option == "hint:next":
            if session.hint_level >= policy["max_hint_level"]:
                continue
            level = session.hint_level + 1
            rung = policy["hint_ladder"][str(level)]
            clip = rung["clip"].replace("{problem}", session.problem_id)
            if clip not in session.played:
                session.hint_level = level
                return str(clip)
        elif option not in session.played:
            return option
    return None


def step(session: Session, event: str, policy: dict[str, Any], fus: list[dict[str, Any]]) -> Step:
    if event not in policy["events"]:
        raise ValueError(f"unknown event {event!r}")
    rule = find_rule(policy, session.stage, event)
    said: list[str] = []
    if rule is not None:
        for selector in rule.get("say", []):
            clip = resolve(selector, session, policy, fus)
            if clip is not None:
                session.played.append(clip)
                said.append(clip)
        nxt = rule.get("next")
        if nxt and nxt != session.stage:
            session.stage = nxt
            session.hint_level = 0
    result = Step(event, session.stage, said, session.hint_level, rule is not None)
    session.steps.append(result)
    return result


def run(problem_id: str, events: list[str], policy: dict[str, Any] | None = None) -> list[Step]:
    policy = policy or load_policy()
    fus = askable(problem_id, policy)
    session = Session(problem_id=problem_id, stage=policy["start_stage"])
    for event in events:
        step(session, event, policy, fus)
    return session.steps


def table() -> str:
    """Every rule with the words that are said, as Markdown."""
    policy = load_policy()
    assets = json.loads(MANIFEST.read_text(encoding="utf-8"))["assets"]
    words = {asset["asset_id"]: asset["display_text"] for asset in assets}

    def say(option: str) -> str:
        if option.startswith("fu:"):
            return f"the problem's own question about {option[3:]}"
        return "the next hint" if option == "hint:next" else f"“{words[option]}”"

    rows = [TABLE_INTRO, "## The rules\n", "| Stage | When | The interviewer says | Next stage | Why |", "|" + "---|" * 5]
    for rule in policy["rules"]:
        lines = "<br>".join(" **or** ".join(map(say, selector.split("|"))) for selector in rule["say"])
        stage = "any" if rule["stage"] == "*" else rule["stage"]
        when = policy["events"][rule["event"]]
        rows.append(f"| {stage} | {when} | {lines} | {rule['next'] or 'the same'} | {rule['why']} |")
    rows += ["\n## The hints\n", "| Step | What it is |", "|---|---|"]
    rows += [f"| {level} | {rung['kind']} |" for level, rung in policy["hint_ladder"].items()]
    return "\n".join(rows) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("problem_id", nargs="?")
    ap.add_argument("events", nargs="*")
    ap.add_argument("--table", action="store_true", help="write docs/INTERVIEWER.md")
    args = ap.parse_args(argv)
    if args.table:
        TABLE.write_text(table(), encoding="utf-8")
        return 0
    if not args.problem_id or not args.events:
        ap.error("give a problem and at least one event, or --table")
    for s in run(args.problem_id, args.events):
        print(f"{s.event:<28} -> {s.stage:<15} hint {s.hint_level}  {' '.join(s.say) or '(no clip)'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
