"""Load test for the routes that only read (docs/WEBSITE_BUILD_PLAN.md, section 9): 95 of 100
answers within 200 ms on every route, while 20 learners use the site.

`bash scripts/perf.sh api` starts a fresh API and runs it. One learner is signed in, because
sign-ins are limited, and gets some work first, so that the dashboard has something to count.
"""

from __future__ import annotations

import os
import uuid
from typing import Any

import httpx
from locust import FastHttpUser, between, events, task

P95_BUDGET_MS = 200
# A route needs enough answers for "95 of 100" to mean something.
LEAST_ANSWERS = 60
V1 = "/api/v1"
ORIGIN = "http://127.0.0.1:5174"
EMAIL = "e2e-leaver@example.com"
# The password of the throwaway database's accounts (scripts/e2e-api.sh).
PASSWORD = os.environ.get("LOAD_PASSWORD", "a long practice passphrase")

ids: dict[str, list[str]] = {}
signed_in: dict[str, str] = {}


def _prepare(host: str) -> None:
    with httpx.Client(base_url=host, headers={"Origin": ORIGIN}, timeout=30) as http:

        def get(path: str, **params: Any) -> Any:
            answer = http.get(V1 + path, params=params)
            answer.raise_for_status()
            return answer.json()

        def post(path: str, body: object) -> Any:
            answer = http.post(V1 + path, json=body)
            answer.raise_for_status()
            return answer.json()

        http.headers["X-CSRF-Token"] = get("/auth/csrf")["csrf_token"]
        post("/auth/login", {"email": EMAIL, "password": PASSWORD})
        # Signing in changes the token.
        http.headers["X-CSRF-Token"] = get("/auth/csrf")["csrf_token"]

        ids["problem"] = [item["id"] for item in get("/problems", page_size=50)["items"]]
        ids["lesson"] = [item["id"] for item in get("/lessons")][:40]
        # A problem's tests are given only to its open session.
        practice = post("/sessions", {"problem_id": ids["problem"][0], "mode": "practice"})
        ids["judge"] = [f"{ids['problem'][0]}/judge-bundle?session_id={practice['id']}"]
        ids["module"] = ["os", "concurrency", "databases", "networking", "oop", "testing"]
        ids["question"] = []
        for module in ids["module"]:
            for item in get(f"/modules/{module}/items", page_size=40)["items"]:
                ids["question"].append(item["id"])
                attempt = {"id": str(uuid.uuid4()), "rating": 2, "answer_text": "It keeps each value once."}
                post(f"/modules/{module}/items/{item['id']}/attempts", attempt)
        signed_in["Cookie"] = "; ".join(f"{name}={value}" for name, value in http.cookies.items())


@events.test_start.add_listener
def prepare(environment: Any, **_: Any) -> None:
    # Locust carries on after an error here, so stop it: the numbers would mean nothing.
    try:
        _prepare(environment.host)
    except Exception as error:
        print(f"The test could not be prepared: {error}")
        os._exit(1)


class Learner(FastHttpUser):
    """Opens something about once a second, which is far quicker than anyone reads. The gaps
    differ, because learners do not all click at the same moment."""

    wait_time = between(0.5, 1.5)
    turn = 0

    def _get(self, path: str, name: str | None = None) -> None:
        self.client.get(V1 + path, name=name or path.split("?", 1)[0], headers=signed_in)

    def _one(self, kind: str) -> str:
        self.turn += 1
        return ids[kind][(self.turn * 7 + id(self) // 64) % len(ids[kind])]

    @task
    def problems(self) -> None:
        self._get("/problems")

    @task
    def problem(self) -> None:
        self._get(f"/problems/{self._one('problem')}", "/problems/{id}")

    @task
    def judge_bundle(self) -> None:
        self._get(f"/problems/{self._one('judge')}", "/problems/{id}/judge-bundle")

    @task
    def lessons(self) -> None:
        self._get("/lessons")

    @task
    def lesson(self) -> None:
        self._get(f"/lessons/{self._one('lesson')}", "/lessons/{id}")

    @task
    def modules(self) -> None:
        self._get("/modules")

    @task
    def questions(self) -> None:
        self._get(f"/modules/{self._one('module')}/items?page=2", "/modules/{id}/items")

    @task
    def question(self) -> None:
        self._get(f"/questions/{self._one('question')}", "/questions/{id}")

    @task
    def search(self) -> None:
        self._get("/search?q=lock")

    @task
    def me(self) -> None:
        self._get("/auth/me")

    @task
    def dashboard(self) -> None:
        for part in ("summary", "activity", "skills", "review-queue", "recommendations"):
            self._get(f"/dashboard/{part}")

    @task
    def history(self) -> None:
        self._get("/sessions")


@events.quitting.add_listener
def judge(environment: Any, **_: Any) -> None:
    problems = [f"{error.name}: {error.error}" for error in environment.stats.errors.values()]
    if not environment.stats.entries:
        problems.append("nothing was measured")
    for (name, _method), entry in sorted(environment.stats.entries.items()):
        p95 = entry.get_response_time_percentile(0.95) or 0
        if entry.num_requests < LEAST_ANSWERS:
            problems.append(f"{name}: only {entry.num_requests} answers, too few to judge")
        elif p95 > P95_BUDGET_MS:
            problems.append(f"{name}: 95 of 100 answers within {p95:.0f} ms, over {P95_BUDGET_MS} ms")
    print("\n".join(["Over the limits:", *problems] if problems else ["Every route is within its limit."]))
    environment.process_exit_code = 1 if problems else 0
