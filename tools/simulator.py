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

With an event may come what the website's API heard in the learner's words: a follow-up question that
takes the place of the rule's line, and questions that are answered already. The policy's `probes` say
when one may be asked and how many a stage may have. What to ask is decided in
apps/api/thinktrace_api/simulator/listen.py, not here.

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

The interviewer follows these rules, and may ask one question about the learner's own words in place of a rule's line (below). Both work by fixed rules, without a language model. It never says that an answer was right. What sets a rule off is a button that the learner presses, or something that the room sees: code, a test run, the clock, a quiet spell, or certain words in the text of a recording. The first rule for the stage counts, and else the one for any stage.

- **or** between two lines: the first one that has not been said yet in this interview. No line is said twice.
- **the problem's own question**: the next follow-up that belongs to the problem and that stage.
- **the next hint**: one step up the ladder below. A new stage starts it again.
- When nothing is left to say, the learner is told so and carries on.

## Questions about the learner's own words

After most buttons the website sends the notes and the code to its API, which also has the text of recordings, if the learner agreed to transcription. It picks at most one question (`apps/api/thinktrace_api/simulator/listen.py`), in this order:

1. about a sentence that states something known to go wrong, or that the problem does not promise. The question is a small input or a question that shows it, never the correction;
2. about words and code that do not go together, such as a map that is not in the code, or a cost that does not fit the plan;
3. about what is still open at that moment: how the plan works, why it works, the time, the memory, where a cost comes from, or an input to test. Something the learner was unsure of comes first.

A question about the input is answered from the problem's own facts, if they have the answer. After two lines about a failing test there is a third way in. A question that belongs to the problem is left out when the learner's words answer it already.

The question takes the place of the rule's line. After "I answered the question" the stage also waits for the answer, so an answer can lead to another question. A stage has at most 1, 2 or 3 of them, as the learner chose, and none comes twice, so an interview always ends. When there is nothing to ask, or no answer within a second and a half, the rule below decides alone. The step keeps which question was asked, why, and the sentence in the notes that led to it.

The reading compares words with patterns. It can miss a slip, or a reason said in an unusual way. So it only ever asks.

## How the rules run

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
    asks: str | None = None
    covered: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        heard = {"asks": self.asks, "covered": self.covered}
        plain = {"event": self.event, "say": self.say, "stage": self.stage, "hint_level": self.hint_level}
        return plain | {name: value for name, value in heard.items() if value}


@dataclass
class Session:
    problem_id: str
    stage: str
    hint_level: int = 0
    probed: int = 0
    depth: str = "standard"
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


def may_ask(line: str | None, session: Session, event: str, policy: dict[str, Any], nxt: str | None) -> bool:
    """Whether a follow-up about the learner's words may take the place of the rule's line."""
    probes = policy.get("probes")
    if not line or not probes or event not in probes["signals"] or line in session.played:
        return False
    if event in probes["uncounted"]:
        return True
    moves = nxt and nxt != session.stage and event not in probes["holds"]
    return bool(moves or session.probed < probes["max_per_stage"][session.depth])


def step(
    session: Session,
    event: str,
    policy: dict[str, Any],
    fus: list[dict[str, Any]],
    heard: dict[str, Any] | None = None,
) -> Step:
    if event not in policy["events"]:
        raise ValueError(f"unknown event {event!r}")
    rule = find_rule(policy, session.stage, event)
    nxt = rule.get("next") if rule else None
    heard = heard or {}
    asks = heard.get("ask") if may_ask(heard.get("ask"), session, event, policy, nxt) else None
    covered = [fu["id"] for fu in fus if fu["id"] in heard.get("covered", []) and fu["id"] not in session.played]
    session.played += covered
    said: list[str] = []
    if asks:
        session.played.append(asks)
        said.append(asks)
    elif rule is not None:
        for selector in rule.get("say", []):
            clip = resolve(selector, session, policy, fus)
            if clip is not None:
                session.played.append(clip)
                said.append(clip)
    if nxt and nxt != session.stage and not (asks and event in policy["probes"]["holds"]):
        session.stage = nxt
        session.hint_level = 0
        session.probed = 0
    if asks and event not in policy["probes"]["uncounted"]:
        session.probed += 1
    result = Step(event, session.stage, said, session.hint_level, rule is not None, asks, covered)
    session.steps.append(result)
    return result


def run(
    problem_id: str,
    events: list[str],
    policy: dict[str, Any] | None = None,
    heard: dict[str, dict[str, Any]] | None = None,
    depth: str = "standard",
) -> list[Step]:
    """A whole interview. `heard` has what the learner's words gave with an event, by its place from 0."""
    policy = policy or load_policy()
    fus = askable(problem_id, policy)
    session = Session(problem_id=problem_id, stage=policy["start_stage"], depth=depth)
    for at, event in enumerate(events):
        step(session, event, policy, fus, (heard or {}).get(str(at)))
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
