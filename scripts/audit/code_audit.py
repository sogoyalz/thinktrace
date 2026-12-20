"""Independent execution audit of every problem pack and debugging challenge.

    uv run python scripts/audit/code_audit.py      # writes private/audit/code_audit.json

Each pack and each challenge runs in its own Python subprocess with a wall-clock timeout, a CPU
limit and a memory limit, separate from the pytest process. For packs: every documented approach
runs on every authored case, then all approaches are compared on 1,000 fresh random inputs with a
seed different from the test suite's. For challenges: the buggy code must fail the reveal case with
the recorded behaviour, pass another case, and the fixed code must pass every case.
Random agreement is evidence, not proof of correctness for every input.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

PACK_CHILD = r'''
import json, random, resource, sys
resource.setrlimit(resource.RLIMIT_CPU, (60, 60))
try:
    resource.setrlimit(resource.RLIMIT_AS, (2 << 30, 2 << 30))
except (ValueError, OSError):
    pass  # macOS does not allow lowering RLIMIT_AS; the CPU limit and timeout still apply
sys.path.insert(0, ROOT)
from tools.problems import answer, cases_for, load_ref, passes, normalize, PROBLEMS
pid = PID
problem = json.loads((PROBLEMS / pid / "problem.json").read_text())
tests = json.loads((PROBLEMS / pid / "tests.json").read_text())
ref = load_ref(pid)
out = {"pid": pid, "approaches": [], "cases": len(tests["cases"]), "random": None, "failures": []}
for a in problem["approaches"]:
    fn = getattr(ref, a["function"])
    ok = 0
    for c in cases_for(a, tests):
        try:
            r = passes(pid, fn, c, tests["check"])
        except Exception as e:
            r = False
            out["failures"].append([a["id"], c["id"], repr(e)[:120]])
        if r: ok += 1
        elif not any(f[1] == c["id"] and f[0] == a["id"] for f in out["failures"]):
            out["failures"].append([a["id"], c["id"], "wrong answer"])
    out["approaches"].append({"id": a["id"], "time": a.get("time"), "space": a.get("space"), "passed": ok})
if hasattr(ref, "random_input") and len(problem["approaches"]) > 1:
    rng = random.Random("independent-audit-" + pid)
    fns = [getattr(ref, a["function"]) for a in problem["approaches"]]
    bad = 0
    for _ in range(1000):
        inp = ref.random_input(rng)
        outs = [normalize(answer(f, inp, tests["check"]), tests["check"]) for f in fns]
        if any(o != outs[0] for o in outs):
            bad += 1
            if bad <= 2: out["failures"].append(["random-disagreement", json.dumps(inp)[:200], str(outs)[:200]])
    out["random"] = {"inputs": 1000, "disagreements": bad}
print(json.dumps(out))
'''

DBG_CHILD = r'''
import copy, inspect, json, resource, signal, sys
sys.path.insert(0, ROOT)
from tools.problems import Node, answer
resource.setrlimit(resource.RLIMIT_CPU, (30, 30))
try:
    resource.setrlimit(resource.RLIMIT_AS, (1 << 30, 1 << 30))
except (ValueError, OSError):
    pass
c = json.loads(sys.stdin.read())
def to_tree(v):
    if v is None: return None
    val, l, r = v
    return {"value": val, "left": to_tree(l), "right": to_tree(r)}
def load(which):
    ns = {"__name__": "x", "Node": Node}
    path = DIR + "/" + c["id"] + "/" + which + ".py"
    exec(compile(open(path).read(), path, "exec"), ns)
    return ns[c["function"]]
class TL(Exception): pass
def h(s, f): raise TL()
signal.signal(signal.SIGALRM, h)
def call(fn, args):
    if c["input_format"] == "linked-cycle": return answer(fn, {"values": args[0], "pos": args[1]}, "linked-cycle")
    if c["input_format"] == "linked-list":
        return answer(fn, dict(zip(inspect.signature(fn).parameters, args)), "linked-list")
    return fn(*args)
def run(fn, case):
    args = copy.deepcopy(case["args"])
    if c["input_format"] == "tree": args[0] = to_tree(args[0])
    signal.setitimer(signal.ITIMER_REAL, 2.0)
    try:
        got = call(fn, args)
        return {"kind": "returns", "value": json.loads(json.dumps(got))}
    except TL:
        return {"kind": "timeout"}
    except Exception as e:
        return {"kind": "raises", "error": type(e).__name__}
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
res = {"id": c["id"]}
for which in ("buggy", "fixed"):
    fn = load(which)
    res[which] = [run(fn, case) for case in c["cases"]]
print(json.dumps(res))
'''


def main() -> int:
    packs = sorted(p.name for p in (ROOT / "content/problems").iterdir() if (p / "problem.json").is_file())
    pack_rows = []
    for pid in packs:
        code = PACK_CHILD.replace("ROOT", repr(str(ROOT))).replace("PID", repr(pid))
        r = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, timeout=120, check=False)
        try:
            pack_rows.append(json.loads(r.stdout.strip().splitlines()[-1]))
        except (IndexError, json.JSONDecodeError):
            pack_rows.append({"pid": pid, "error": (r.stderr or r.stdout)[-300:]})
    doc = json.loads((ROOT / "content/debugging/challenges.json").read_text())
    dbg_rows = []
    for c in doc["challenges"]:
        code = DBG_CHILD.replace("DIR", repr(str(ROOT / "content/debugging"))).replace("ROOT", repr(str(ROOT)))
        r = subprocess.run([sys.executable, "-I", "-c", code], input=json.dumps(c), capture_output=True, text=True,
                           timeout=60, check=False)
        try:
            res = json.loads(r.stdout.strip().splitlines()[-1])
        except (IndexError, json.JSONDecodeError):
            dbg_rows.append({"id": c["id"], "error": (r.stderr or r.stdout)[-300:]})
            continue
        exp = [case["expected"] for case in c["cases"]]
        rv = c["reveal_case"]
        bug = res["buggy"]
        fixed_ok = all(o == {"kind": "returns", "value": e} for o, e in zip(res["fixed"], exp, strict=True))
        reveal_fails = bug[rv] != {"kind": "returns", "value": exp[rv]}
        passes_other = any(o == {"kind": "returns", "value": e} for i, (o, e) in enumerate(zip(bug, exp, strict=True)) if i != rv)
        recorded = c["actual_behaviour"]
        observed = bug[rv]
        if recorded["kind"] == "returns":
            matches = observed == {"kind": "returns", "value": recorded["value"]}
        elif recorded["kind"] == "raises":
            matches = observed.get("kind") == "raises" and observed.get("error") == recorded.get("error", observed.get("error"))
        else:
            matches = observed.get("kind") == recorded["kind"]
        dbg_rows.append({"id": c["id"], "set": c["set"], "fixed_passes_all": fixed_ok, "buggy_fails_reveal": reveal_fails,
                         "buggy_passes_another": passes_other, "observed_on_reveal": observed,
                         "recorded_behaviour": recorded, "recorded_matches_observed": matches,
                         "ok": fixed_ok and reveal_fails and passes_other and matches})
    summary = {
        "packs": len(pack_rows),
        "pack_errors": [r["pid"] for r in pack_rows if "error" in r],
        "packs_with_failures": [r["pid"] for r in pack_rows if r.get("failures")],
        "packs_with_random_check": sum(1 for r in pack_rows if r.get("random")),
        "packs_without_random_check": [r["pid"] for r in pack_rows if "error" not in r and not r.get("random")],
        "approaches_checked": sum(len(r.get("approaches", [])) for r in pack_rows),
        "authored_case_runs": sum(r.get("cases", 0) * len(r.get("approaches", [])) for r in pack_rows),
        "challenges": len(dbg_rows),
        "challenges_ok": sum(1 for r in dbg_rows if r.get("ok")),
        "challenges_not_ok": [r["id"] for r in dbg_rows if not r.get("ok")],
    }
    (ROOT / "private/audit/code_audit.json").write_text(json.dumps({"summary": summary, "packs": pack_rows,
                                                                   "challenges": dbg_rows}, indent=1) + "\n")
    json.dump(summary, sys.stdout, indent=1)
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
