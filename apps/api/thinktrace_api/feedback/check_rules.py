"""How the feedback rules treat words whose worth is known beforehand.

    python -m thinktrace_api.feedback.check_rules            # a table
    python -m thinktrace_api.feedback.check_rules --json

It uses the interview scripts in content/audio/scripts (written for teaching, by no real
learner) and spoils them in ways that keep the words but lose the meaning. It measures how
often the rules are fooled. It does not measure whether feedback is right or helps anybody:
only people can judge that (docs/evaluation/README.md).
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from collections import defaultdict
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from typing import Any

from thinktrace_api.config import REPO_ROOT
from thinktrace_api.feedback import ENGINE, RULES_REVISION
from thinktrace_api.feedback.answer_rules import check_answer
from thinktrace_api.feedback.evidence import TRANSCRIPT, Record, Statement
from thinktrace_api.feedback.matching import sentences
from thinktrace_api.feedback.sense import Library
from thinktrace_api.feedback.session_rules import Approach, Criterion, ProblemFacts, evaluate
from thinktrace_api.feedback.telling_cases import known_mistakes

CONTENT = REPO_ROOT / "content"
SCRIPTS = CONTENT / "audio" / "scripts"
SEED = 20261222
NONSENSE = (
    "Because every banana always must sing, since the moon is only cheese, I will change my approach. I assume the "
    "guest is purple and confirm it, because that way nothing matters. The cloud always wins, so any spoon is enough."
)


def read_content(path: str) -> Any:
    return json.loads((CONTENT / path).read_text(encoding="utf-8"))


def load_facts(problem_id: str) -> ProblemFacts:
    problem = read_content(f"problems/{problem_id}/problem.json")
    rubric = read_content(f"problems/{problem_id}/rubric.json")
    return ProblemFacts(
        criteria=[Criterion(c["id"], c["name"], c["expected_facts"]) for c in rubric["criteria"]],
        approaches=[Approach(a["name"], a["idea"], a["time"], a["space"]) for a in problem["approaches"]],
        assumptions=problem["assumptions"],
        edge_cases=problem["edge_cases"],
        correctness=problem["correctness"],
        common_mistakes=known_mistakes(problem_id, problem["common_mistakes"]),
        id=problem_id,
        title=problem["title"],
        statement=problem.get("statement", ""),
    )


def problem_ids() -> list[str]:
    return sorted(path.parent.name for path in (CONTENT / "problems").glob("*/problem.json"))


def script_words(problem_id: str, kind: str) -> str | None:
    """What the candidate says in a problem's strong, weak or recovery interview."""
    path = SCRIPTS / f"{problem_id}-{kind}.json"
    if not path.exists():
        return None
    turns = json.loads(path.read_text(encoding="utf-8"))["turns"]
    return " ".join(t["text"] for t in turns if t["speaker"].startswith("candidate"))


def record_of(text: str) -> Record:
    said = [Statement(s, 5_000 * at, TRANSCRIPT, str(at)) for at, s in enumerate(sentences(text))]
    return Record(said, [], [])


def shuffled(text: str, rnd: random.Random) -> str:
    """The same words in any order, cut into sentences of twelve."""
    words = [word.strip(".?!") for word in text.split()]
    rnd.shuffle(words)
    return " ".join(" ".join(words[at : at + 12]) + "." for at in range(0, len(words), 12))


def shuffled_inside(text: str, rnd: random.Random) -> str:
    """Every sentence keeps its own words, in any order."""
    return " ".join(" ".join(rnd.sample(s.split(), len(s.split()))) for s in sentences(text))


def denied(text: str) -> str:
    return " ".join(f"It is not true that {s[:1].lower()}{s[1:]}" for s in sentences(text) if not s.endswith("?"))


def sessions() -> dict[str, dict[str, Any]]:
    """For each kind of input, how often each criterion had each level."""
    rnd = random.Random(SEED)  # noqa: S311 - the same spoiled words every time
    facts = {p: load_facts(p) for p in problem_ids()}
    library = Library({p: f.title for p, f in facts.items()}, {p: f.words() for p, f in facts.items()})
    ids = list(facts)
    inputs: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for at, problem_id in enumerate(ids):
        for kind in ("strong", "recover", "weak"):
            text = script_words(problem_id, kind)
            if text is not None:
                inputs[kind].append((problem_id, text))
                if kind != "weak":
                    inputs[f"{kind}, words shuffled"].append((problem_id, shuffled(text, rnd)))
                    inputs[f"{kind}, shuffled in each sentence"].append((problem_id, shuffled_inside(text, rnd)))
                    inputs[f"{kind}, every sentence denied"].append((problem_id, denied(text)))
                    inputs[f"{kind}, told about another problem"].append((ids[(at + 11) % len(ids)], text))
        inputs["nonsense with reason words"].append((problem_id, NONSENSE))
    result = {}
    for kind, cases in inputs.items():
        levels: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        for problem_id, text in cases:
            for finding in evaluate(facts[problem_id], record_of(text), library):
                levels[finding.criterion_id][finding.level] += 1
        total = sum(sum(counts.values()) for counts in levels.values())
        found = sum(counts["found"] for counts in levels.values())
        unchecked = sum(counts["unchecked"] for counts in levels.values())
        result[kind] = {
            "cases": len(cases),
            "found_share": round(found / total, 3) if total else 0.0,
            # With what was noticed and quoted, and not praised.
            "seen_share": round((found + unchecked) / total, 3) if total else 0.0,
            "levels": {criterion: dict(counts) for criterion, counts in levels.items()},
        }
    return result


def answers() -> dict[str, dict[str, Any]]:
    """The same for the knowledge questions: how many of a question's points were matched."""
    rnd = random.Random(SEED)  # noqa: S311 - the same spoiled words every time
    questions = [
        q
        for path in sorted((CONTENT / "knowledge").glob("*.json"))
        for q in read_content(f"knowledge/{path.name}")["questions"]
    ]

    def points(question: Mapping[str, Any]) -> str:
        return " ".join(point.rstrip(".") + "." for point in question["key_points"])

    def words(question: Mapping[str, Any]) -> str:
        bag = sorted(set(points(question).replace(".", "").replace(",", "").split()))
        rnd.shuffle(bag)
        return " ".join(bag) + "."

    kinds: dict[str, Callable[[int], str]] = {
        "its own key points": lambda at: points(questions[at]),
        "key points, words shuffled": lambda at: shuffled(points(questions[at]), rnd),
        "key points, as a bag of words": lambda at: words(questions[at]),
        "key points, each denied": lambda at: denied(points(questions[at])),
        "another question's key points": lambda at: points(questions[(at + 7) % len(questions)]),
        "the question said back": lambda at: str(questions[at]["question"]),
        "does not know": lambda at: "I am not sure about this one, I would have to look it up.",
    }
    result = {}
    for kind, answer in kinds.items():
        matched = of = every = 0
        for at, question in enumerate(questions):
            check = check_answer("question", question, answer(at), None)
            if check is None:
                continue
            found, size = len(check.points["key_points"]), check.sizes["key_points"]
            matched, of, every = matched + found, of + size, every + (found == size)
        result[kind] = {
            "cases": len(questions),
            "points_matched": round(matched / of, 3),
            "answers_with_every_point": every,
        }
    return result


def levels_of(samples: Sequence[Mapping[str, Any]]) -> dict[str, dict[str, str]]:
    """What the rules find in the samples of tools/evaluation.py, each part's level by sample."""
    facts = {p: load_facts(p) for p in problem_ids()}
    library = Library({p: f.title for p, f in facts.items()}, {p: f.words() for p, f in facts.items()})
    found = {}
    for sample in samples:
        record = replace(record_of(" ".join(sample["statements"])), final_code=sample.get("code"))
        findings = evaluate(facts[sample["problem_id"]], record, library)
        found[str(sample["id"])] = {f.criterion_id: str(f.level) for f in findings}
    return found


def measure() -> dict[str, Any]:
    return {"engine": ENGINE, "rules_revision": RULES_REVISION, "sessions": sessions(), "answers": answers()}


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--json", action="store_true", help="print the numbers as JSON")
    parser.add_argument("--samples", action="store_true", help="read samples as JSON and print what the rules find")
    args = parser.parse_args(argv)
    if args.samples:
        found = levels_of(json.load(sys.stdin))
        print(json.dumps({"engine": ENGINE, "rules_revision": RULES_REVISION, "levels": found}))
        return
    result = measure()
    if args.json:
        print(json.dumps(result, indent=1))
        return
    print(f"{ENGINE}, revision {RULES_REVISION}\n\nPractice sessions: share of the parts with signs found")
    for kind, row in result["sessions"].items():
        shares = f"{row['found_share']:6.1%} found  {row['seen_share']:6.1%} found or noticed"
        print(f"  {kind:42} {row['cases']:4} cases  {shares}")
    print("\nKnowledge questions: share of the key points matched, and answers with every point")
    for kind, row in result["answers"].items():
        print(f"  {kind:42} {row['cases']:4} cases  {row['points_matched']:6.1%}  {row['answers_with_every_point']:4}")


if __name__ == "__main__":
    main()
