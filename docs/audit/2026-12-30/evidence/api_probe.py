"""Asks every endpoint of a local test API who may use it and what it does with bad input.

    cd apps/api && uv run python ../../docs/audit/2026-12-30/evidence/api_probe.py http://127.0.0.1:8856 http://127.0.0.1:5264

Only for a throwaway database made by scripts/e2e-api.sh.
"""
import collections, itertools, json, random, re, sys, uuid
import httpx
HOST, ORIGIN = sys.argv[1:3]; V = "/api/v1"; PW = "a long practice passphrase"
rng = random.Random(7)

def client(email=None):
    c = httpx.Client(base_url=HOST, headers={"Origin": ORIGIN}, timeout=30)
    def csrf(): c.headers["X-CSRF-Token"] = c.get(V + "/auth/csrf").json()["csrf_token"]
    csrf()
    if email:
        r = c.post(V + "/auth/login", json={"email": email, "password": PW}); assert r.status_code == 200, r.text; csrf()
    return c
anon, a, b = client(), client("e2e-plans@example.com"), client("e2e-types@example.com")
spec = json.loads(sys.stdin.read())
ops = [(m.upper(), p, o) for p, ms in spec["paths"].items() for m, o in ms.items()]
U = lambda: str(uuid.uuid4())
# A learner's own things
ses = a.post(V + "/sessions", json={"problem_id": "pair-sum", "mode": "practice"}).json()
def ev(seq, typ, payload): return {"schema_version": 1, "event_id": U(), "seq": seq, "t_ms": seq * 10, "type": typ, "payload": payload}
r = a.post(f"{V}/sessions/{ses['id']}/events", json={"events": [ev(1, "session.started", {"mode": "practice", "problem_id": "pair-sum", "problem_version": ses["problem_version"] if "problem_version" in ses else 1, "language": "python"}), ev(2, "candidate.note", {"note_id": "notes", "text": "A private thought about hash maps.", "source": "typed"})]})
print("events", r.status_code, r.text[:160])
att = a.post(f"{V}/modules/os/items/os-process-vs-thread/attempts", json={"id": U(), "rating": 2, "answer_text": "private"}); att = att.json()
rec = a.post(V + "/recordings", json={"id": U(), "session_id": ses["id"], "mime": "audio/webm"}); print("recording", rec.status_code, rec.text[:200])
exp = a.post(V + "/me/export", json={"include_audio": False}); print("export", exp.status_code, exp.text[:120])
mine = {"session_id": ses["id"], "attempt_id": att.get("id"), "recording_id": rec.json().get("id", U()) if rec.status_code < 400 else U(), "export_id": exp.json().get("id", U()) if exp.status_code < 400 else U()}
fixed = {"problem_id": "pair-sum", "module_id": "os", "item_id": "os-process-vs-thread", "lesson_id": "ah-arrays", "demo_id": "x", "ref": "1", "idx": "0", "task": "a", "asset_id": "x"}
def fill(p, own=None):
    return re.sub(r"\{(\w+)\}", lambda m: str((own or {}).get(m[1]) or fixed.get(m[1]) or U()), p)
table = []; bad = collections.defaultdict(list); errors = []
def call(c, m, p, **k):
    r = c.request(m, p, follow_redirects=False, **k)
    if r.status_code >= 500 and not p.startswith("/health"): errors.append((m, p[:120], r.status_code, str(k)[:200]))
    if r.status_code >= 400:
        try: e = r.json()["error"]; assert e["code"] and e["message"]
        except Exception: bad["not the standard error"].append((m, p[:100], r.status_code, r.text[:80]))
    return r.status_code
for m, p, o in ops:
    row = [m, p]
    kw = {} if m in ("GET", "DELETE") else {"json": {}}
    row.append(call(anon, m, fill(p, mine), **kw))
    if m not in ("GET",):
        h = a.headers.pop("X-CSRF-Token"); row.append(call(a, m, fill(p, mine), **kw)); a.headers["X-CSRF-Token"] = h
        if row[-1] != 403: bad["a change without the CSRF token"].append(row[:])
    else: row.append("")
    if any(x in p for x in ("{session_id}", "{recording_id}", "{attempt_id}", "{export_id}")) and "/me/sessions/" not in p:
        body = kw
        if p.endswith("/events") and m == "POST": body = {"json": {"events": [ev(3, "candidate.note", {"note_id": "notes", "text": "from another", "source": "typed"})]}}
        if p.endswith("/chunks/{idx}"): body = {"content": b"abc", "headers": {"X-Chunk-SHA256": "0" * 64}}
        if p.endswith("/finish"): body = {"json": {"last_seq": 2}}
        s = call(b, m, fill(p, mine), **body); row.append(s)
        if s not in (404, 422): bad["another learner's id"].append(row[:])
        if s == 422: bad["(note) 422 before ownership was asked"].append(row[:])
    elif "/admin/" in p:
        s = call(b, m, fill(p, mine), **kw); row.append(s)
        if s not in (403, 404): bad["a learner on an admin page"].append(row[:])
    else: row.append("")
    table.append(row)
# still whole after another learner tried everything
print("still mine:", a.get(f"{V}/sessions/{ses['id']}").status_code, len(a.get(f"{V}/sessions/{ses['id']}/events").json().get("events", a.get(f"{V}/sessions/{ses['id']}/events").json().get("items", []))))
# Bad input, from the schema
def ref(s):
    while "$ref" in s: s = spec["components"]["schemas"][s["$ref"].split("/")[-1]]
    return s
ODD = [None, True, 0, -1, 2**63, 1.5, "", " ", "\u0000", "a\u0000b", "\U0001F600" * 40, "x" * 70000, [], {}, [None], "2026-02-30", "9999-12-31T23:59:59Z", "../../etc", "%", "' or 1=1 --", "NaN", "٣", "-0"]
def good(s, d=0):
    s = ref(s)
    for k in ("anyOf", "oneOf", "allOf"):
        if k in s: return good(s[k][0], d)
    if "const" in s: return s["const"]
    if "enum" in s: return s["enum"][0]
    t = s.get("type")
    if t == "object": return {k: good(v, d + 1) for k, v in s.get("properties", {}).items()} if d < 5 else {}
    if t == "array": return [good(s.get("items", {}), d + 1)] if d < 5 else []
    if t == "integer": return max(1, s.get("minimum", 1))
    if t == "number": return 1.0
    if t == "boolean": return False
    f = s.get("format"); return {"uuid": U(), "date": "2027-02-01", "date-time": "2027-01-01T00:00:00Z", "email": "x@example.com"}.get(f, "text")
SKIP = {("DELETE", V + "/me"), ("POST", V + "/auth/logout"), ("POST", V + "/me/sessions/sign-out"), ("DELETE", V + "/me/sessions/{session_id}"), ("DELETE", V + "/sessions/{session_id}"), ("POST", V + "/me/second-step/set-up")}
n = 0; codes = collections.Counter()
for m, p, o in ops:
    if (m, p) in SKIP or p.startswith("/health"): continue
    for prm in o.get("parameters", []):
        for v in rng.sample(ODD[6:], 7):
            if v in (None, [], {}, [None]) or len(str(v)) > 5000: continue
            if prm["in"] == "query": codes[call(a, m, fill(p, mine), params={prm["name"]: v}, **({} if m in ("GET", "DELETE") else {"json": {}}))] += 1; n += 1
            elif prm["in"] == "path":
                q = httpx.QueryParams({"q": v}); enc = str(q)[2:].replace("+", "%20") or "%20"
                codes[call(a, m, fill(p.replace("{%s}" % prm["name"], enc), mine), **({} if m in ("GET", "DELETE") else {"json": {}}))] += 1; n += 1
    body = o.get("requestBody", {}).get("content", {}).get("application/json")
    if body:
        base = good(body["schema"])
        for raw in (b"", b"{", b"[]", b"null", b'"x"', b'{"a":' + b"[" * 3000 + b"]" * 3000 + b"}", b"\xff\xfe"):
            codes[call(a, m, fill(p, mine), content=raw, headers={"Content-Type": "application/json"})] += 1; n += 1
        if isinstance(base, dict):
            for k in base:
                for v in rng.sample(ODD, 6):
                    try: codes[call(a, m, fill(p, mine), json={**base, k: v})] += 1; n += 1
                    except UnicodeEncodeError: pass
print(f"{len(ops)} operations; {n} bad requests; answers {dict(sorted(codes.items(), key=str))}")
print("5xx:", len(errors)); [print("   ", e) for e in errors[:25]]
for k, v in bad.items(): print(k, len(v)); [print("   ", x) for x in v[:12]]
if len(sys.argv) > 3: open(sys.argv[3], "w").write("| Method | Path | Signed out | Without CSRF token | Another learner |\n|---|---|---|---|---|\n" + "\n".join("| " + " | ".join(map(str, r)) + " |" for r in table) + "\n")
