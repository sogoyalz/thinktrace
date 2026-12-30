"""Sign-in, ownership of recordings, export and deletion against a running local test API,
then bad input on the admin routes with an administrator who has given the second step.
Only for a throwaway database made by scripts/e2e-api.sh. Arguments: API, web origin, database URL."""
import collections, hashlib, io, json, random, re, subprocess, sys, tempfile, time, uuid, zipfile
import httpx, psycopg, pyotp
HOST, ORIGIN, DB = sys.argv[1:4]; V = "/api/v1"; PW = "a long practice passphrase"; U = lambda: str(uuid.uuid4())
def sql(q, *a):
    with psycopg.connect(DB, autocommit=True) as c:
        r = c.execute(q, a); return r.fetchall() if r.description else None
def token(c): c.headers["X-CSRF-Token"] = c.get(V + "/auth/csrf").json()["csrf_token"]
def client(email=None, pw=PW):
    sql("delete from rate_limits"); c = httpx.Client(base_url=HOST, headers={"Origin": ORIGIN}, timeout=30); token(c)
    if email: assert c.post(V + "/auth/login", json={"email": email, "password": pw}).status_code == 200; token(c)
    return c
def say(what, ok, got=""): print("PASS" if ok else "FAIL", what, got)
a, b = client("e2e-speaks@example.com"), client("e2e-types@example.com")
# other origin, stolen cookie after sign-out
r = a.patch(V + "/me/profile", json={"display_name": "x"}, headers={"Origin": "https://evil.example"}); say("a change from another site is refused", r.status_code == 403, r.status_code)
c = client("e2e-retry@example.com"); old = dict(c.cookies); c.post(V + "/auth/logout"); r = httpx.get(HOST + V + "/auth/me", cookies=old); say("a cookie is worth nothing after signing out", r.status_code == 401, r.status_code)
r1 = httpx.Client(base_url=HOST, headers={"Origin": ORIGIN}); token(r1)
x = r1.post(V + "/auth/login", json={"email": "nobody@example.com", "password": PW}); y = r1.post(V + "/auth/login", json={"email": "e2e-demo@example.com", "password": "wrong wrong wrong"})
strip = lambda r: {k: v for k, v in r.json()["error"].items() if k != "request_id"}
say("unknown address and wrong password answer the same", (x.status_code, strip(x)) == (y.status_code, strip(y)), x.status_code)
sql("delete from rate_limits"); codes = [r1.post(V + "/auth/login", json={"email": "e2e-demo@example.com", "password": "wrong wrong wrong"}).status_code for _ in range(7)]; say("password guessing is stopped", codes[-1] == 429, codes)
# recording
for k in ("recording",):
    v = a.get(V + "/me/consents").json(); r = a.post(V + "/me/consents", json={"kind": k, "version": "2026-12-23"}); print("consent", r.status_code, r.text[:140])
ses = a.post(V + "/sessions", json={"problem_id": "pair-sum", "mode": "practice"}).json(); rid = U()
r = a.post(V + "/recordings", json={"id": rid, "session_id": ses["id"], "mime": "audio/webm"}); print("recording", r.status_code, r.text[:140])
with tempfile.TemporaryDirectory() as d:
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=440:d=6", "-c:a", "libopus", d + "/a.webm"], check=True); sound = open(d + "/a.webm", "rb").read()
def chunk(who, i, data, digest=None): return who.put(f"{V}/recordings/{rid}/chunks/{i}", content=data, headers={"X-Chunk-SHA256": digest or hashlib.sha256(data).hexdigest(), "Content-Type": "application/octet-stream"})
half = len(sound) // 2
say("a wrong checksum is refused", chunk(a, 0, sound[:half], "0" * 64).status_code >= 400)
r = chunk(a, 0, sound[:half]); say("first piece", r.status_code < 300, r.text[:120]); say("the same piece again", chunk(a, 0, sound[:half]).status_code < 300)
fin = {"chunks": 2}
schema = json.load(open(sys.argv[4]))["components"]["schemas"]["FinalizeRequest"]; print("finalize wants", schema["required"], list(schema["properties"]))
for name, call in {"piece": lambda: chunk(b, 1, sound[half:]), "read": lambda: b.get(f"{V}/recordings/{rid}"), "listen": lambda: b.get(f"{V}/recordings/{rid}/audio"), "delete": lambda: b.delete(f"{V}/recordings/{rid}"), "transcript": lambda: b.get(f"{V}/recordings/{rid}/transcript"), "transcribe": lambda: b.post(f"{V}/recordings/{rid}/transcribe"), "list": lambda: b.get(f"{V}/sessions/{ses['id']}/recordings"), "attach": lambda: b.post(V + "/recordings", json={"id": U(), "session_id": ses["id"], "mime": "audio/webm"})}.items():
    r = call(); say(f"another learner: {name}", r.status_code in (403, 404), r.status_code)
chunk(a, 1, sound[half:]); body = {k: {"total_chunks": 2, "chunk_count": 2, "chunks": 2, "duration_ms": 6000, "sha256": hashlib.sha256(sound).hexdigest()}.get(k, None) for k in schema["required"]}
r = b.post(f"{V}/recordings/{rid}/finalize", json=body); say("another learner: finalize", r.status_code == 404, r.status_code)
r = a.post(f"{V}/recordings/{rid}/finalize", json=body); say("finalize", r.status_code < 300, r.text[:160])
for _ in range(60):
    s = a.get(f"{V}/recordings/{rid}").json()
    if s.get("status") in ("ready", "failed", "stored"): break
    time.sleep(0.5)
print("recording became", s.get("status"), s.get("duration_ms"))
u = a.get(f"{V}/recordings/{rid}/audio"); link = u.json() if u.headers.get("content-type", "").startswith("application/json") else {}; print("audio answer", u.status_code, list(link))
if link.get("url"):
    full = link["url"] if link["url"].startswith("http") else HOST + link["url"]
    say("the link plays", httpx.get(full).status_code == 200); bad = re.sub(r"(sig(?:nature)?=)..", r"\1zz", full); say("a changed link does not", httpx.get(bad).status_code in (401, 403, 404), httpx.get(bad).status_code)
# export
a.post(f"{V}/sessions/{ses['id']}/events", json={"events": [{"schema_version": 1, "event_id": U(), "seq": 1, "t_ms": 0, "type": "candidate.note", "payload": {"note_id": "notes", "text": "UNIQUE-NOTE-77", "source": "typed"}}]})
ex = a.post(V + "/me/export", json={"include_audio": True}).json()
for _ in range(60):
    r = a.get(f"{V}/me/exports/{ex['id']}")
    if r.status_code != 200 or r.json().get("status") in ("ready", "failed"): break
    time.sleep(0.5)
print("export", r.status_code, r.text[:200]); dl = r.json().get("url") or r.json().get("download_url")
if not dl:
    q = a.get(f"{V}/me/exports/{ex['id']}/download"); dl = q.json().get("url") if q.status_code == 200 else q.headers.get("location")
z = zipfile.ZipFile(io.BytesIO(httpx.get(dl if dl.startswith("http") else HOST + dl).content)); data = z.read("data.json").decode()
print("export holds", z.namelist(), len(data)); say("the note is in the copy", "UNIQUE-NOTE-77" in data); say("no hashes or keys", not re.search(r"password_hash|token_hash|argon2|storage_key|key_salt|code_hash", data)); say("other learner's link to it", b.get(f"{V}/me/exports/{ex['id']}").status_code == 404)
# deletion
uid = sql("select id from users where email='e2e-speaks@example.com'")[0][0]
r = a.request("DELETE", V + "/me", json={"password": "not the password"}); say("deletion needs the password", r.status_code in (400, 401, 403, 422), r.status_code)
sql("delete from rate_limits"); r = a.request("DELETE", V + "/me", json={"password": PW}); say("deleted", r.status_code < 300, (r.status_code, r.text[:150]))
left = {}
for t, col in sql("select table_name, column_name from information_schema.columns where table_schema='public' and data_type in ('uuid','text','character varying','jsonb')"):
    n = sql(f'select count(*) from "{t}" where "{col}"::text like %s or "{col}"::text ilike %s', f"%{uid}%", "%e2e-speaks%")[0][0]
    if n: left[f"{t}.{col}"] = n
print("rows that still name them:", left); time.sleep(4)
print("after the worker:", {k: sql('select kind, status, payload::text from jobs where payload::text like %s', f"%{uid}%") for k in left if k.startswith("jobs")})
say("the old cookie is dead", a.get(V + "/auth/me").status_code == 401); print("USER", uid)
# administrators
adm = client("e2e-admin@example.com"); r = adm.get(V + "/admin/users"); print("an administrator without the second step (asked for only outside development):", r.status_code)
st = adm.post(V + "/me/second-step/set-up", json={"password": PW}); key = next((v for v in st.json().values() if isinstance(v, str) and re.fullmatch(r"[A-Z2-7 ]{20,}", v)), None)
if key is None: key = re.search(r"secret=([A-Z2-7]+)", st.text)[1]
r = adm.post(V + "/me/second-step/turn-on", json={"code": pyotp.TOTP(key.replace(" ", "")).now()}); say("second step on", r.status_code < 300, r.status_code)
say("the same code again is refused", adm.post(V + "/me/second-step/give", json={"code": pyotp.TOTP(key.replace(" ", "")).now()}).status_code >= 400)
spec = json.load(open(sys.argv[4])); rng = random.Random(3); n = 0; codes = collections.Counter(); bad = []
ODD = [None, True, 0, -1, 2**63, 1.5, "", " ", "\u0000", "a\u0000b", "x" * 5000, [], {}, "2026-02-30", "%", "' or 1=1 --", "NaN", U()]
rel = adm.get(V + "/admin/content/releases").json(); rel = (rel if isinstance(rel, list) else rel["items"])[0]["id"]
def path(p, **o): return re.sub(r"\{(\w+)\}", lambda m: str({"release_id": rel, "module_id": "os", "problem_id": "pair-sum", "item_id": "os-process-vs-thread", "asset_id": "nope", **o}.get(m[1], U())), p)
def ref(s): return spec["components"]["schemas"][s["$ref"].split("/")[-1]] if "$ref" in s else s
for p, ms in spec["paths"].items():
    if "/admin/" not in p: continue
    for m, o in ms.items():
        tries = [dict()] + [dict(params={q["name"]: v}) for q in o.get("parameters", []) if q["in"] == "query" for v in ODD if v not in (None, [], {})]
        tries += [dict(at={q["name"]: str(httpx.QueryParams({"q": v}))[2:].replace("+", "%20") or "%20"}) for q in o.get("parameters", []) if q["in"] == "path" for v in ODD if v not in (None, [], {})]
        js = o.get("requestBody", {}).get("content", {}).get("application/json")
        if js: tries += [dict(json={k: v}) for k in ref(js["schema"])["properties"] for v in ODD]
        for t in tries:
            if n % 200 == 0: sql("delete from rate_limits")
            r = adm.request(m, path(p, **t.pop("at", {})), **t); n += 1; codes[r.status_code] += 1
            if r.status_code >= 500: bad.append((m, p, str(t)[:120], r.status_code))
print(f"admin: {n} requests, {dict(sorted(codes.items()))}"); say("no 5xx on the admin routes", not bad, bad[:10])
