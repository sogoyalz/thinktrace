"""Independent oracles, written from the problem statements only, against every stored test and every
reference approach of the 30 problems (through the same judge that runs in the browser).

    uv run python docs/audit/2026-12-30/evidence/oracle_check.py
"""
import importlib.util, itertools, json, random, sys, time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location("harness", ROOT / "apps/web/src/lib/runner/harness.py")
H = importlib.util.module_from_spec(spec); sys.modules["harness"] = H; spec.loader.exec_module(H)
sys.setrecursionlimit(20000)

def lru(ops):
    out, cap, order = [], 0, []            # order: list of [key, value], oldest first
    for op in ops:
        if op[0] == "init": cap = op[1]; out.append(None)
        elif op[0] == "get":
            hit = next((e for e in order if e[0] == op[1]), None)
            if hit: order.remove(hit); order.append(hit)
            out.append(hit[1] if hit else -1)
        else:
            order = [e for e in order if e[0] != op[1]] + [[op[1], op[2]]]
            order = order[-cap:]; out.append(None)
    return out
def minstack(ops):
    st, out = [], []
    for op in ops:
        if op[0] == "push": st.append(op[1]); out.append(None)
        elif op[0] == "pop": st.pop(); out.append(None)
        elif op[0] == "top": out.append(st[-1])
        else: out.append(min(st))
    return out
def islands(g):
    cells = {(r, c) for r, row in enumerate(g) for c, v in enumerate(row) if v == 1}; n = 0
    while cells:
        n += 1; todo = [cells.pop()]
        while todo:
            r, c = todo.pop()
            for p in ((r+1, c), (r-1, c), (r, c+1), (r, c-1)):
                if p in cells: cells.remove(p); todo.append(p)
    return n
def route(grid, start, end):
    if grid[start[0]][start[1]] or grid[end[0]][end[1]]: return -1
    seen, ring, d = {tuple(start)}, {tuple(start)}, 0
    while ring:
        if tuple(end) in ring: return d
        ring = {(r+a, c+b) for r, c in ring for a, b in ((0,1),(1,0),(0,-1),(-1,0))
                if 0 <= r+a < len(grid) and 0 <= c+b < len(grid[0]) and grid[r+a][c+b] == 0} - seen
        seen |= ring; d += 1
    return -1
def merged(iv):
    out = []
    for s, e in sorted(iv):
        if out and s <= out[-1][1]: out[-1][1] = max(out[-1][1], e)
        else: out.append([s, e])
    return out
def merged_small(iv):   # coverage on half-units: closed intervals that touch share a point
    pts = {x for s, e in iv for x in range(2*s, 2*e+1)}
    out = []
    for x in sorted(pts):
        if x-1 in pts: out[-1][1] = x
        else: out.append([x, x])
    return [[a//2, b//2] for a, b in out]
def levels(t, d=0, acc=None):
    acc = [] if acc is None else acc
    if t:
        if len(acc) == d: acc.append([])
        acc[d].append(t["value"]); levels(t["left"], d+1, acc); levels(t["right"], d+1, acc)
    return acc
def ino(t): return ino(t["left"]) + [t["value"]] + ino(t["right"]) if t else []
def groups(words):
    out = []
    for w in words:
        k = Counter(w)
        for g in out:
            if g[0] == k: g[1].append(w); break
        else: out.append((k, [w]))
    return [g[1] for g in out]
def groups_fast(words):
    d = {}
    for w in words: d.setdefault(frozenset(Counter(w).items()), []).append(w)
    return list(d.values())
def coins(cs, a):
    best = {0}; n = 0; seen = {0}
    while best:
        if a in best: return n
        best = {x+c for x in best for c in cs if x+c <= a} - seen; seen |= best; n += 1
    return -1
def window(s):
    best = i = 0; seen = set()
    for j, ch in enumerate(s):
        while ch in seen: seen.discard(s[i]); i += 1
        seen.add(ch); best = max(best, j-i+1)
    return best
def delim(s):
    want = []
    for ch in s:
        if ch in "([{": want.append({"(": ")", "[": "]", "{": "}"}[ch])
        elif not want or want.pop() != ch: return False
    return not want
def adj(v):
    take = skip = 0
    for x in v: take, skip = skip + x, max(take, skip)
    return max(take, skip)
def product(nums):
    import math
    z = nums.count(0); p = math.prod(x for x in nums if x)
    return [0 if z - (x == 0) else (p if x == 0 else p // x) for x in nums]
def recent(times, window):
    import bisect
    return [i + 1 - bisect.bisect_left(times, t - window, 0, i + 1) for i, t in enumerate(times)]
def fib(n):
    a, b = 1, 1
    for _ in range(n): a, b = b, a+b
    return a
def pair(nums, target): return [0, 1] if any(target - x in s for s, x in _pre(nums)) else []
def _pre(nums):
    s = set()
    for x in nums: yield s, x; s.add(x)
def topo(n, prereqs):
    left, order = {c: {b for a, b in prereqs if a == c} for c in range(n)}, []
    if len(prereqs) > 300:                    # large: ordinary Kahn, still independent of the reference
        out = {}; deg = [0]*n
        for a, b in prereqs: out.setdefault(b, []).append(a); deg[a] += 1
        q = [c for c in range(n) if not deg[c]]
        for c in q:
            for a in out.get(c, []):
                deg[a] -= 1
                if not deg[a]: q.append(a)
        return q if len(q) == n else []
    while left:
        ready = [c for c, need in left.items() if not need]
        if not ready: return []
        for c in ready: del left[c]
        for need in left.values(): need -= set(ready)
        order += ready
    return order
def bst(root):
    v = ino(root); return all(a < b for a, b in zip(v, v[1:]))

O = {
 "all-subsets": lambda nums: [list(c) for k in range(len(nums)+1) for c in itertools.combinations(nums, k)],
 "anagram-check": lambda a, b: Counter(a) == Counter(b), "anagram-groups": lambda words: groups(words) if len(words) < 500 else groups_fast(words),
 "balanced-delimiters": delim, "course-order": topo, "cycle-check": lambda values, pos: pos >= 0 and bool(values),
 "duplicate-check": lambda nums: len(set(nums)) != len(nums), "fewest-coins": lambda coins_, amount: coins(coins_, amount),
 "island-count": islands, "level-order": levels, "longest-unique-window": window, "lru-cache": lru,
 "merge-intervals": lambda intervals: merged_small(intervals) if len(intervals) < 50 and all(e < 500 for _, e in intervals) else merged(intervals),
 "merge-sorted-lists": lambda a, b: sorted(a+b), "min-stack": minstack, "non-adjacent-sum": adj, "pair-sum": pair, "sorted-pair-sum": pair,
 "product-of-others": product, "recent-requests": recent, "reverse-list": lambda *v: v[0][::-1],
 "rotated-search": lambda nums, target: list(nums).index(target) if target in list(nums) else -1,
 "sorted-first-match": lambda nums, target: list(nums).index(target) if target in list(nums) else -1,
 "sorted-search": lambda nums, target: list(nums).index(target) if target in list(nums) else -1,
 "shortest-grid-route": route, "stair-ways": fib,
 "top-k-frequent": lambda nums, k: [v for v, _ in Counter(nums).most_common(k)],
 "tree-depth": lambda root: len(levels(root)), "tree-inorder": ino, "valid-search-tree": bst,
}
FAST_ONLY = {"lru-cache", "min-stack"}

def check(pid):
    folder = ROOT / "content/problems" / pid
    problem = json.loads((folder / "problem.json").read_text()); file = json.loads((folder / "tests.json").read_text())
    tests, mode = file["cases"], file["check"]
    ref = (folder / "reference.py").read_text(); bad = []; skipped = 0
    def oracle(inp):
        inp = {k: list(v) if isinstance(v, H.CountedList) else v for k, v in inp.items()}
        if pid == "fewest-coins": return coins(inp["coins"], inp["amount"])
        return O[pid](*inp.values())
    for t in tests:
        inp = H.build(json.loads(json.dumps(t["input"]))); exp = H.build(t["expected"])
        if pid in FAST_ONLY and len(next(iter(inp.values()))) > 20000: skipped += 1; continue
        got = oracle(inp)
        ok = (bool(got) == bool(exp)) if mode in ("valid-pair",) else H.passes(H.build(json.loads(json.dumps(t["input"]))), exp, got, "exact" if mode.startswith("linked") else mode)
        if mode == "valid-pair" and exp: ok = ok and H.valid_pair(list(inp["nums"]), inp["target"], exp)
        if not ok: bad.append(("stored test", t.get("id") or t.get("case_id"), str(got)[:80], str(exp)[:80]))
    ns = {}; exec(compile(ref, pid, "exec"), {**ns, "Node": H.Node, "__name__": "m"}, ns); g = {**ns}
    rng = random.Random(pid); cases = []
    space = {"Node": H.Node}; exec(compile(ref, pid, "exec"), space)
    for i in range(400):
        inp = space["random_input"](rng); inp = json.loads(json.dumps(inp))
        want = oracle(json.loads(json.dumps(inp)))
        if mode == "valid-pair" and want:
            want = next([i, j] for i in range(len(inp["nums"])) for j in range(i+1, len(inp["nums"])) if inp["nums"][i]+inp["nums"][j] == inp["target"])
        cases.append({"case_id": f"r{i}", "input": inp, "expected": want})
    fns = [a["function"] for a in problem["approaches"]]
    for fn in fns:
        r = json.loads(H.run(json.dumps({"code": ref, "function_name": fn, "check_mode": mode, "cases": cases, "limits": {"recursion_limit": 5000}})))
        for c in r["cases"]:
            if c["status"] != "pass": bad.append((fn, cases[int(c["case_id"][1:])]["input"], c["got"], c["expected"], c["error"] and c["error"]["message"])); break
        if r["error"]: bad.append((fn, r["error"]))
        s = json.loads(H.run(json.dumps({"code": ref, "function_name": problem["approaches"][-1]["function"], "check_mode": mode, "cases": [{"case_id": t.get("id") or t.get("case_id"), "input": t["input"], "expected": t["expected"]} for t in tests]}))) if fn == fns[-1] else None
        if s and s["status"] != "pass": bad.append(("reference vs stored", fn, s["passed"], s["total"]))
    return pid, len(tests), skipped, len(fns), bad

if __name__ == "__main__":
    t0 = time.time(); total = Counter()
    with ProcessPoolExecutor(6) as pool:
        for pid, n, sk, f, bad in pool.map(check, sorted(p.name for p in (ROOT / "content/problems").iterdir() if p.is_dir())):
            total.update(problems=1, stored=n, not_checked=sk, approaches=f, random=400*f, bad=len(bad))
            print(f"{'BAD' if bad else 'ok '} {pid:24} stored {n:3} (skipped {sk}) approaches {f}", *bad[:4], sep="\n     " if bad else " ")
    print(dict(total), f"{time.time()-t0:.0f}s")
