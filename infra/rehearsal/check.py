"""What scripts/rehearse.sh asks of the running site, from outside, as a browser would.

Uses only Python's own library. With --headers it turns the site's _headers file into rules for
the rehearsal's web server instead. With --sound, --silent, --back or --frozen it asks only what those steps need.
"""

from __future__ import annotations

import http.cookiejar
import json
import re
import ssl
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path
from typing import Any

SITE = "https://thinktrace.localhost:8443"
API = "https://api.thinktrace.localhost:8443"
FILES = "https://files.thinktrace.localhost:8443"
LEGAL = Path(__file__).parents[2] / "packages" / "contracts" / "legal-versions.json"
PASSWORD = "a long practice passphrase"

Answer = tuple[int, dict[str, str], bytes]


def header_rules(text: str) -> str:
    """Cloudflare's _headers as Caddy's `header` lines, in the same order."""
    rules, where = [], ""
    for line in text.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        if not line.startswith(" "):
            where = line.strip()
        elif not line.strip().startswith("! "):  # Caddy's later rule replaces the earlier one
            name, value = line.strip().split(": ", 1)
            rules.append(f"header {where} {name} `{value}`")
    return "\n".join(rules) + "\n"


class Visitor:
    def __init__(self, ca: Path) -> None:
        self.cookies = http.cookiejar.CookieJar()
        context = ssl.create_default_context(cafile=str(ca))
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPSHandler(context=context), urllib.request.HTTPCookieProcessor(self.cookies)
        )
        self.token = ""

    def ask(self, url: str, body: Any = None, method: str | None = None, **headers: str) -> Answer:
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(url, data=data, method=method)
        for name, value in headers.items():
            request.add_header(name.replace("_", "-"), value)
        if body is not None:
            request.add_header("Content-Type", "application/json")
            request.add_header("Origin", SITE)
            request.add_header("X-CSRF-Token", self.token)
        try:
            with self.opener.open(request, timeout=45) as answer:
                return answer.status, {k.lower(): v for k, v in answer.headers.items()}, answer.read()
        except urllib.error.HTTPError as error:
            return error.code, {k.lower(): v for k, v in error.headers.items()}, error.read()

    def get_token(self) -> None:
        self.token = json.loads(self.ask(f"{API}/api/v1/auth/csrf")[2])["csrf_token"]


failures = 0


def check(what: str, passed: bool, seen: object = "") -> None:
    global failures
    failures += not passed
    print(f"  {'ok  ' if passed else 'FAIL'}  {what}" + ("" if passed else f"  (saw: {seen!r})"))


def check_site(visitor: Visitor, site: Path) -> None:
    status, headers, page = visitor.ask(f"{SITE}/")
    policy = headers.get("content-security-policy", "")
    check("the home page opens", status == 200 and b'id="root"' in page, status)
    check("its policy names this API and this bucket", API in policy and FILES in policy, policy)
    check("it must be opened over https", "strict-transport-security" in headers, headers)
    check("search engines are asked to stay away", "noindex" in headers.get("x-robots-tag", ""), headers)
    check("a page is not kept by browsers", "immutable" not in headers.get("cache-control", ""), headers)
    check("an address inside the site opens the app", visitor.ask(f"{SITE}/practice")[2] == page)
    script = next((site / "assets").glob("*.js")).name
    status, headers, _ = visitor.ask(f"{SITE}/assets/{script}")
    check("a script is kept by browsers", status == 200 and "immutable" in headers.get("cache-control", ""), headers)
    worker = next((site / "workers").glob("*.js")).name
    policy = visitor.ask(f"{SITE}/workers/{worker}")[1].get("content-security-policy", "")
    check("learners' code cannot reach the API", "wasm-unsafe-eval" in policy and API not in policy, policy)
    check("a missing script is not answered with a page", visitor.ask(f"{SITE}/assets/gone.js")[0] == 404)
    check("robots.txt is there", visitor.ask(f"{SITE}/robots.txt")[2].startswith(b"#"))


def interview(visitor: Visitor, finish: bool) -> str:
    """A mock interview with a question about the learner's own words, left open or handed in."""
    what = "handed in" if finish else "left open"
    chosen = {"answer_mode": "both", "follow_ups": "deep"}
    started = {"problem_id": "pair-sum", "mode": "simulator", "settings": chosen}
    status, _, body = visitor.ask(f"{API}/api/v1/sessions", started)
    check(f"a mock interview can be started ({what})", status == 201, (status, body))
    if status != 201:
        return ""
    session = str(json.loads(body)["id"])
    said = "I store each number first and then look for its partner."
    about = {"id": "probe-pair-sum-store-first", "why": "second_look", "about": said}
    step = {"signal": "answers", "stage": "approach", "hint_level": 0, "say": [about["id"]], "basis": "notes"}
    happened: list[tuple[str, dict[str, Any]]] = [
        ("session.started", {"mode": "simulator", "problem_id": "pair-sum", "problem_version": 1, "language": "python"}),
        ("candidate.note", {"note_id": "notes", "text": said, "source": "typed"}),
        ("simulator.step", {**step, "follow_up": about, "covered": ["fu-pair-sum-4"]}),
    ]
    events = [
        {"schema_version": 1, "event_id": str(uuid.uuid4()), "seq": n, "t_ms": n * 1000, "type": kind, "payload": what}
        for n, (kind, what) in enumerate(happened, start=1)
    ]
    status, _, body = visitor.ask(f"{API}/api/v1/sessions/{session}/events", {"events": events})
    check("what happens in it is saved", status == 200, (status, body))
    if finish:
        status, _, body = visitor.ask(f"{API}/api/v1/sessions/{session}/finish", {"last_seq": len(events)})
        check("it can be handed in", status == 200, (status, body))
        visitor.ask(f"{API}/api/v1/sessions/{session}/evaluate", {})
        review: dict[str, Any] = {}
        for _ in range(60):
            review = json.loads(visitor.ask(f"{API}/api/v1/sessions/{session}/review")[2])
            if review.get("status") == "ready":
                break
            time.sleep(0.5)
        check("and its feedback is made", review.get("status") == "ready", review)
    return session


def check_api(visitor: Visitor, mail: Path) -> None:
    status, _, body = visitor.ask(f"{API}/health")
    check("/health answers for an uptime check", status == 200 and json.loads(body)["database"] == "ok", body)
    status, _, body = visitor.ask(f"{API}/health/ready")
    check("/health/ready finds the tables, the content and the bucket", status == 200, body)
    modules = visitor.ask(f"{API}/api/v1/modules")
    check("the content is there", modules[0] == 200, modules[0])

    visitor.get_token()
    email = f"rehearsal-{int(time.time())}@example.com"
    terms = json.loads(LEGAL.read_text())["terms"]["current"]
    (mail.parent / "learner").write_text(email)  # for --back
    status, _, body = visitor.ask(
        f"{API}/api/v1/auth/register",
        {"email": email, "password": PASSWORD, "display_name": "Rehearsal", "terms_version": terms},
    )
    check("a learner can sign up", status in {200, 201}, (status, body))
    secure = [c for c in visitor.cookies if c.name.startswith("__Host-") and c.secure]
    check("the sign-in cookies need https", len(secure) == 2, [c.name for c in visitor.cookies])
    check("and the learner stays signed in", visitor.ask(f"{API}/api/v1/auth/me")[0] == 200)
    # With what the newest version can store, so that going back has something hard to read.
    visitor.get_token()
    kept = [interview(visitor, finish) for finish in (False, True)]
    (mail.parent / "sessions").write_text("\n".join(kept))  # for --back

    link = None
    for _ in range(40):
        for message in mail.glob("*.eml"):
            text = message.read_text()
            if email in text:
                link = re.search(r"(https://\S+)/verify#token=([\w-]+)", text.replace("=\n", "").replace("=3D", "="))
        if link:
            break
        time.sleep(0.25)
    check("the e-mail arrives, with a link to this site", link is not None and link[1] == SITE, link)

    # The worker: it makes the copy, puts it in the bucket, and the learner downloads it.
    visitor.get_token()
    status, _, body = visitor.ask(f"{API}/api/v1/me/export", {"include_audio": False})
    check("a job can be queued", status in {200, 201, 202}, (status, body))
    made: dict[str, Any] = json.loads(body) if status < 300 else {}
    for _ in range(60):
        if made.get("status") != "ready":
            time.sleep(0.5)
            listed = json.loads(visitor.ask(f"{API}/api/v1/me/exports")[2])
            items = listed if isinstance(listed, list) else next(v for v in listed.values() if isinstance(v, list))
            made = next((item for item in items if item["id"] == made.get("id")), made)
    check("the worker does it", made.get("status") == "ready", made)
    status, _, body = visitor.ask(f"{API}/api/v1/me/exports/{made.get('id')}/download")
    check("the learner gets the file from the bucket", status == 200 and body[:2] == b"PK", (status, body[:200]))


def check_limits(ca: Path) -> None:
    """A visitor who makes up addresses is still one visitor, so the limit on guesses holds."""
    visitor = Visitor(ca)
    visitor.get_token()
    answers = [
        visitor.ask(
            f"{API}/api/v1/auth/login",
            {"email": f"nobody{n}@example.com", "password": "wrong password"},
            X_Forwarded_For=f"203.0.113.{n}",
        )[0]
        for n in range(1, 8)
    ]
    check("made-up addresses do not get around the sign-in limit", answers[0] == 401 and answers[-1] == 429, answers)


def check_sound(visitor: Visitor, clip: str, wanted: bool) -> None:
    """What a visitor who is not signed in gets, and not what the settings say."""
    flags = json.loads(visitor.ask(f"{API}/health")[2])["flags"]
    check(f"/health says that public sound is {'on' if wanted else 'off'}", flags["audio_public"] is wanted, flags)
    status, headers, body = visitor.ask(f"{API}/api/v1/audio/{clip}")
    if wanted:
        # The clips are not in this bucket. Being sent there is what counts.
        check("a visitor is sent to the clip", status != 403, (status, headers))
    else:
        check("a visitor gets no clip", status == 403 and b"audio_unavailable" in body, (status, body[:200]))
        check("the words are still there", visitor.ask(f"{API}/api/v1/lessons")[0] == 200)


def check_back(visitor: Visitor, folder: Path) -> None:
    """Somebody who came in with the newer version, on the older one."""
    login = {"email": (folder / "learner").read_text(), "password": PASSWORD}
    for _ in range(8):
        visitor.get_token()
        status, headers, body = visitor.ask(f"{API}/api/v1/auth/login", login)
        if status != 429:  # the check of the sign-in limit was just before
            break
        time.sleep(int(headers.get("retry-after", "10")) + 1)
    check("a learner of the newer version signs in", status == 200, (status, body))
    paths = ["auth/me", "sessions", "me/exports", "problems", "modules", "dashboard/summary"]
    for session in (folder / "sessions").read_text().split():
        paths += [f"sessions/{session}{part}" for part in ("", "/events", "/interview", "/review")]
    for path in paths:
        answer = visitor.ask(f"{API}/api/v1/{path}")
        check(f"/{path} answers", answer[0] == 200, answer[0])


def check_frozen(visitor: Visitor) -> None:
    """The database is frozen: it keeps its connections and answers nothing."""
    for path in ("health", "health/ready", "health/worker"):
        started = time.monotonic()
        status = visitor.ask(f"{API}/{path}")[0]
        took = time.monotonic() - started
        check(f"/{path} says so within 4 seconds", status == 503 and took < 4, (status, round(took, 1)))
    started = time.monotonic()
    try:
        status, _, body = visitor.ask(f"{API}/api/v1/problems")
    except TimeoutError:
        status, body = 0, b"nothing"
    took = round(time.monotonic() - started)
    check(f"a learner gets an error after {took} s, not a page that loads for ever", status == 503, (status, body))


def main() -> None:
    folder = Path(sys.argv[-1])
    if sys.argv[1] == "--headers":
        print(header_rules((folder / "site" / "_headers").read_text()), end="")
        return
    ca = folder / "certs" / "ca.pem"
    visitor = Visitor(ca)
    if sys.argv[1] in ("--sound", "--silent", "--back", "--frozen"):
        if sys.argv[1] == "--back":
            check_back(visitor, folder)
        elif sys.argv[1] == "--frozen":
            check_frozen(visitor)
        else:
            check_sound(visitor, sys.argv[2], sys.argv[1] == "--sound")
        if failures:
            sys.exit(f"{failures} check(s) failed.")
        return
    print("The website")
    check_site(visitor, folder / "site")
    print("The API and the worker")
    check_api(visitor, folder / "mail")
    check_limits(ca)
    if failures:
        sys.exit(f"{failures} check(s) failed.")


if __name__ == "__main__":
    main()
