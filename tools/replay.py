"""Reasoning Replay: builds timed demo replays of voiced interviews from existing audio only.

Each demo is one interview script (full, worked or contrast interview) whose clips are all validated in
the manifest. The timeline is built from the measured clip durations (manifest duration_ms) with a fixed
gap between turns, so every time is reproducible from the manifest. Precision is clip-level: an event is
placed at the start or end of a clip, never inside one; there is no word-level alignment.

Events, in time order:
- speech: one per turn, with the clip, speaker, transcript (the script text) and its speech-recognition
  check status from docs/automation/TRANSCRIPT_VERIFICATION.json;
- annotation: the turn's note, at the start of its clip;
- approach_change: where the candidate moves to a new approach or corrects a flawed one;
- code_snapshot: at the end of the implementation turn, the reference function for the interview's final
  approach (content/problems/<id>/reference.py);
- test_run: at the end of the test-cases turn, the problem's authored tests run against that snapshot,
  with the real results recorded when this tool runs.
Feedback links each rubric criterion of the problem to the turns that give evidence for it.

Nothing here generates audio. Run `uv run python -m tools.replay` to rewrite content/replay/demos.json;
`--check` exits 1 if the file is out of date.
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
from pathlib import Path
from typing import Any

from tools.problems import PROBLEMS, load_ref, passes

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "content" / "audio" / "scripts"
MANIFEST = ROOT / "content" / "audio" / "manifest.json"
VERIFICATION = ROOT / "docs" / "automation" / "TRANSCRIPT_VERIFICATION.json"
OUT = ROOT / "content" / "replay" / "demos.json"
GAP_MS = 600
CATEGORIES = ("full-interview", "worked-interview", "contrast-interview")

# The approach each interview ends with, read from its implementation turns (checked by hand; the
# test asserts every voiced interview has an entry, so a new one cannot be silently skipped).
FINAL_APPROACH = {
    "all-subsets-strong": "backtrack", "anagram-check-strong": "count", "anagram-groups-strong": "sorted-key",
    "balanced-delimiters-good": "stack", "balanced-delimiters-recover": "stack", "course-order-strong": "kahn",
    "cycle-check-strong": "floyd", "duplicate-check-strong": "set", "fewest-coins-strong": "dp",
    "island-count-strong": "flood", "level-order-strong": "bfs", "longest-unique-window-strong": "window",
    "lru-cache-strong": "linked", "merge-intervals-strong": "sort-sweep", "merge-sorted-lists-strong": "splice",
    "min-stack-strong": "pairs", "non-adjacent-sum-strong": "dp", "pair-sum-good": "hash",
    "pair-sum-recover": "hash", "product-of-others-strong": "prefix-suffix", "recent-requests-strong": "queue",
    "reverse-list-strong": "iterative", "rotated-search-strong": "binary", "shortest-grid-route-good": "bfs",
    "shortest-grid-route-recover": "bfs", "sorted-first-match-good": "lower-bound",
    "sorted-first-match-recover": "lower-bound", "sorted-pair-sum-strong": "two-pointers",
    "sorted-search-strong": "binary", "stair-ways-strong": "iterative", "top-k-frequent-strong": "heap",
    "tree-depth-strong": "recursive", "tree-inorder-good": "recursive", "tree-inorder-recover": "recursive",
    "valid-search-tree-strong": "bounds",
}

# Turn-note keywords -> phase. Checked in order; the first match wins. A candidate turn that matches
# nothing is a "detail": an explanation of one part of the design (sentinels, copying a path, and so on).
PHASES: list[tuple[str, tuple[str, ...]]] = [
    ("flawed", ("flawed",)),
    ("diagnosis", ("identify failure", "diagnosis")),
    ("fix", ("correction", "fix")),
    ("clarify", ("clarification", "contract", "example", "counterexample")),
    ("test", ("test cases", "tests and complexity", "recovery behavior")),
    ("complexity", ("complexity",)),
    ("baseline", ("first approach", "brute force", "naive", "baseline", "nested-loop")),
    ("alternative", ("alternative", "buckets", "recursive version", "bfs vs dfs")),
    ("approach", ("key idea", "approach", "idea", "optimization", "decomposition", "model", "setup", "framing")),
    ("implement", ("implementation", "starter code")),
    ("correctness", ("invariant", "reasoning", "length check", "base case", "recurrence", "induction",
                     "check before insert", "termination", "optimal substructure")),
]
# Extra evidence that note keywords can't see: these contrast interviews are about a complexity claim.
EXTRA_EVIDENCE = {
    "tree-inorder-recover": {"complexity": ["ti-recover-02", "ti-recover-04", "ti-recover-05"]},
}
CRITERION_PHASES = {
    "assumptions": {"clarify"},
    "approach": {"baseline", "approach", "alternative", "fix"},
    "correctness": {"correctness", "diagnosis"},
    "complexity": {"complexity"},
    "testing": {"test"},
    "communication": {"clarify", "correctness", "diagnosis", "detail"},
}


def phase_of(note: str, speaker: str) -> str:
    if not speaker.startswith("candidate"):
        return "probe"
    low = note.lower()
    for phase, keys in PHASES:
        if any(k in low for k in keys):
            return phase
    return "detail"


def function_source(pid: str, name: str) -> str:
    path = PROBLEMS / pid / "reference.py"
    src = path.read_text(encoding="utf-8")
    for node in ast.parse(src).body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            seg = ast.get_source_segment(src, node)
            assert seg is not None
            return seg
    raise KeyError(f"{pid}: no function {name}")


def eligible(manifest: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for f in sorted(SCRIPTS.glob("*.json")):
        doc = json.loads(f.read_text(encoding="utf-8"))
        if doc["category"] not in CATEGORIES:
            continue
        if all(manifest.get(t["id"], {}).get("status") == "validated" for t in doc["turns"]):
            out.append(doc)
    return out


def build_demo(doc: dict[str, Any], manifest: dict[str, dict[str, Any]], stt: dict[str, Any]) -> dict[str, Any]:
    gid, pid = doc["group_id"], doc["problem_id"]
    problem = json.loads((PROBLEMS / pid / "problem.json").read_text(encoding="utf-8"))
    tests = json.loads((PROBLEMS / pid / "tests.json").read_text(encoding="utf-8"))
    rubric = json.loads((PROBLEMS / pid / "rubric.json").read_text(encoding="utf-8"))
    approach = next(a for a in problem["approaches"] if a["id"] == FINAL_APPROACH[gid])
    events: list[dict[str, Any]] = []
    turns: list[dict[str, Any]] = []
    t = 0
    for turn in doc["turns"]:
        clip = manifest[turn["id"]]
        start, end = t, t + int(clip["duration_ms"])
        note = turn.get("note") or ""
        phase = phase_of(note, turn["speaker"])
        turns.append({"turn": turn["id"], "phase": phase, "start_ms": start, "end_ms": end})
        events.append({"t_ms": start, "type": "speech", "turn": turn["id"], "clip": turn["id"],
                       "speaker": turn["speaker"], "start_ms": start, "end_ms": end,
                       "duration_ms": int(clip["duration_ms"]), "transcript": clip["display_text"],
                       "stt_check": stt.get(turn["id"], {}).get("status", "not-checked")})
        if note:
            events.append({"t_ms": start, "type": "annotation", "turn": turn["id"], "text": note, "phase": phase})
        t = end + GAP_MS
    # approach changes: from a baseline to the next main approach, and from a flawed start to its correction
    for i, tr in enumerate(turns):
        if tr["phase"] == "baseline":
            nxt = next((x for x in turns[i + 1:] if x["phase"] == "approach"), None)
            if nxt is not None:
                events.append({"t_ms": nxt["start_ms"], "type": "approach_change", "turn": nxt["turn"],
                               "from_turn": tr["turn"], "kind": "refine"})
        elif tr["phase"] == "fix":
            flawed = next((x["turn"] for x in turns[:i] if x["phase"] in ("flawed", "approach")), None)
            events.append({"t_ms": tr["start_ms"], "type": "approach_change", "turn": tr["turn"],
                           "from_turn": flawed, "kind": "correction"})
    refines = [e for e in events if e["type"] == "approach_change" and e["kind"] == "refine"]
    for e in refines[:-1]:  # several baselines before one key idea give one change, from the last baseline
        if e["turn"] == refines[-1]["turn"]:
            events.remove(e)
    # the code is written by the last implementation (or fix) turn; without one, by the last candidate
    # turn before testing starts
    first_test = next((i for i, x in enumerate(turns) if x["phase"] == "test"), len(turns))
    impl = [tr for tr in turns[:first_test] if tr["phase"] in ("implement", "fix")] or [
        tr for tr in turns[:first_test] if tr["phase"] not in ("probe", "clarify")]
    snap_at = impl[-1]["end_ms"]
    snapshot_id = f"{gid}-final"
    events.append({"t_ms": snap_at, "type": "code_snapshot", "snapshot": snapshot_id, "turn": impl[-1]["turn"],
                   "approach": approach["id"], "function": approach["function"],
                   "code": function_source(pid, approach["function"]),
                   "basis": f"reference implementation of the {approach['name']} approach described in the interview"})
    test_turns = [tr for tr in turns if tr["phase"] == "test"]
    run_at = test_turns[-1]["end_ms"] if test_turns else turns[-1]["end_ms"]
    fn = getattr(load_ref(pid), approach["function"])
    results = [{"case": c["id"], "kind": c["kind"], "passed": passes(pid, fn, c, tests["check"])}
               for c in tests["cases"]]
    events.append({"t_ms": max(run_at, snap_at), "type": "test_run", "snapshot": snapshot_id,
                   "turn": test_turns[-1]["turn"] if test_turns else None,
                   "passed": sum(r["passed"] for r in results), "total": len(results), "results": results})
    order = {"speech": 0, "annotation": 1, "approach_change": 2, "code_snapshot": 3, "test_run": 4}
    events.sort(key=lambda e: (e["t_ms"], order[e["type"]]))
    notes = [turn.get("note") or "" for turn in doc["turns"]]
    feedback = []
    for crit in rubric["criteria"]:
        phases = CRITERION_PHASES.get(crit["id"], set())
        evidence = [tr["turn"] for tr, note in zip(turns, notes, strict=True)
                    if tr["phase"] in phases or (crit["id"] == "complexity" and "complexity" in note.lower()
                                                  and tr["phase"] != "probe")]
        evidence += [t for t in EXTRA_EVIDENCE.get(gid, {}).get(crit["id"], []) if t not in evidence]
        if crit["id"] == "testing" and any(e["type"] == "test_run" for e in events):
            evidence.append(f"test_run:{snapshot_id}")
        feedback.append({"criterion": crit["id"], "weight": crit["weight"],
                         "observed": "evidence in replay" if evidence else "no evidence in replay",
                         "evidence": evidence})
    return {"id": f"replay-{gid}", "group_id": gid, "problem_id": pid, "category": doc["category"],
            "title": doc["title"], "duration_ms": turns[-1]["end_ms"], "gap_ms": GAP_MS,
            "final_approach": approach["id"], "events": events, "feedback": feedback}


def build() -> dict[str, Any]:
    manifest = {a["asset_id"]: a for a in json.loads(MANIFEST.read_text(encoding="utf-8"))["assets"]}
    stt = json.loads(VERIFICATION.read_text(encoding="utf-8")).get("clips", {}) if VERIFICATION.exists() else {}
    demos = [build_demo(doc, manifest, stt) for doc in eligible(manifest)]
    return {
        "schema_version": 1,
        "about": ("Reasoning Replay demos built by tools/replay.py from existing, validated audio only; no clip is "
                  "generated or duplicated. Times come from measured clip durations with a fixed gap, so sync "
                  "precision is clip-level: events sit at clip boundaries, with no word-level timing. Code "
                  "snapshots are the reference implementation of the approach the interview ends with; test "
                  "results are real, recorded by running the problem's authored tests against that code. Feedback "
                  "only links each rubric criterion to the turns that address it; it does not score quality."),
        "sync": {"precision": "clip", "gap_ms": GAP_MS, "source": "content/audio/manifest.json duration_ms"},
        "demos": demos,
    }


def render(doc: dict[str, Any]) -> str:
    return json.dumps(doc, indent=1, ensure_ascii=False) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="exit 1 if content/replay/demos.json is out of date")
    args = ap.parse_args(argv)
    text = render(build())
    if args.check:
        current = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if current != text:
            print("content/replay/demos.json is out of date; run uv run python -m tools.replay", file=sys.stderr)
            return 1
        print("replay demos up to date")
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    demos = json.loads(text)["demos"]
    print(f"{len(demos)} demos, {sum(len(d['events']) for d in demos)} events")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
