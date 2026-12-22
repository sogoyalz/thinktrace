"""The interview simulator through the API: the script, recording an interview, carrying on
after a reload, and the replay check when it finishes. The rules are the real ones; the
problem is the seeded pair-sum with the real one's follow-ups."""

from __future__ import annotations

import json
import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from tests import factories as f
from tests.conftest import client_for
from tests.content_seed import CLIP_KEY, CLIP_SHA, Seeded, build_app, seed_content
from tests.test_feedback_api import work
from tests.test_sessions_api import Learner, event, hint, started
from thinktrace_api.config import REPO_ROOT
from thinktrace_api.models import AudioClip, AudioGroup, Problem, Rubric, SimulatorPolicy, UserSettings
from thinktrace_api.viewer import Viewer

pytestmark = pytest.mark.anyio

SIMULATOR = REPO_ROOT / "content" / "simulator"
POLICY: dict[str, Any] = json.loads((SIMULATOR / "policy.json").read_text())
FIXTURE: dict[str, Any] = next(
    x
    for x in json.loads((SIMULATOR / "fixtures.json").read_text())["fixtures"]
    if x["problem_id"] == "pair-sum" and "finishes" in x["events"]
)
RUSHED: dict[str, Any] = next(
    x for x in json.loads((SIMULATOR / "fixtures.json").read_text())["fixtures"] if x["id"] == "pair-sum-early-pass"
)
PAIR_SUM = json.loads((REPO_ROOT / "content" / "problems" / "pair-sum" / "problem.json").read_text())


@pytest.fixture
async def content(session: AsyncSession) -> Seeded:
    seeded = await seed_content(session)
    rel = seeded.release_id
    problem = await session.get_one(Problem, (rel, "pair-sum"))
    problem.follow_ups = PAIR_SUM["follow_ups"]
    problem.approaches = PAIR_SUM["approaches"]
    await f.add(
        session,
        SimulatorPolicy(release_id=rel, id="default", body=POLICY),
        AudioGroup(
            release_id=rel,
            group_id="bank",
            title="Bank",
            category="interviewer",
            sequence=2,
            objective="Lines",
            disclosure=None,
            review_status="draft",
        ),
    )
    for position, (clip, sha, key) in enumerate(
        [("ivb-open-01", CLIP_SHA, CLIP_KEY), ("fu-pair-sum-1", None, None), ("sim-hint-direct", None, None)]
    ):
        await f.add(
            session,
            AudioClip(
                release_id=rel,
                asset_id=clip,
                group_id="bank",
                position=position,
                speaker_role="interviewer",
                display_text=f"Words of {clip}",
                duration_ms=None,
                sha256=sha,
                storage_key=key,
            ),
        )
    return seeded


async def _learner(connection: AsyncConnection, session: AsyncSession) -> tuple[AsyncClient, Learner]:
    user = f.user()
    await f.add(session, user)
    await f.add(session, UserSettings(user_id=user.id))
    client = client_for(build_app(connection, viewer=Viewer(user_id=user.id, email=user.email, role="learner")))
    return client, Learner(client, user)


@pytest.fixture
async def ada(connection: AsyncConnection, session: AsyncSession, content: Seeded) -> AsyncIterator[Learner]:
    client, learner = await _learner(connection, session)
    async with client:
        yield learner


def step_events(fixture: dict[str, Any], first_seq: int = 2) -> list[dict[str, Any]]:
    return [
        event(
            first_seq + i,
            "simulator.step",
            {"signal": s["event"], "say": s["say"], "stage": s["stage"], "hint_level": s["hint_level"]},
        )
        for i, s in enumerate(fixture["expected"])
    ]


async def test_what_stood_behind_each_step_is_kept(ada: Learner) -> None:
    steps = step_events(FIXTURE)
    bases = ["button", "notes", "recording", "room"]
    # The steps after these eight are from a browser that does not send it yet.
    for i, step in enumerate(steps[:8]):
        step["payload"]["basis"] = bases[i % 4]
    sid = (await ada.start(mode="simulator"))["id"]
    await ada.post_events(sid, [started(mode="simulator"), *steps])
    resumed = (await ada.get(f"/sessions/{sid}"))["resume"]["interview_steps"]
    assert [s["basis"] for s in resumed[:9]] == [*bases, *bases, None]
    # It has no part in the rules.
    response = await ada.send("POST", f"/sessions/{sid}/finish", {"last_seq": len(steps) + 1})
    assert response.json()["result_summary"]["interview"]["follows_rules"] is True


async def test_the_script_has_the_rules_the_lines_and_the_key_idea(ada: Learner) -> None:
    sid = (await ada.start(mode="simulator", timer_minutes=40))["id"]
    body = await ada.get(f"/sessions/{sid}/interview")
    assert body["policy"]["start_stage"] == "opening"
    assert body["policy"]["stages"] == POLICY["stages"]
    assert set(body["policy"]["signals"]) == set(POLICY["events"])
    assert body["policy"]["hint_ladder"] == [
        "ivb-support-02",
        "hint-{problem}-1",
        "hint-{problem}-2",
        "sim-hint-direct",
    ]
    assert len(body["policy"]["rules"]) == len(POLICY["rules"])
    assert "why" not in body["policy"]["rules"][0]
    assert [x["id"] for x in body["problem"]["follow_ups"]] == [x["id"] for x in PAIR_SUM["follow_ups"]]
    assert "trigger" not in body["problem"]["follow_ups"][0]
    assert {line["id"]: line["has_audio"] for line in body["lines"]} == {
        "ivb-open-01": True,
        "fu-pair-sum-1": False,
        "sim-hint-direct": False,
    }
    assert body["lines"][0]["text"].startswith("Words of ")
    assert body["key_idea"]["name"] == "One pass with a complement map"


async def test_the_key_idea_is_the_recommended_approach(ada: Learner, session: AsyncSession, content: Seeded) -> None:
    rel = content.release_id
    await f.add(session, f.module(rel, "studio", kind="studio", title="Studio", position=9))
    await f.add(
        session,
        f.item(rel, "studio-pair-sum", "studio", problem_id="pair-sum", body={"default_approach": "brute"}),
    )
    sid = (await ada.start(mode="simulator"))["id"]
    body = await ada.get(f"/sessions/{sid}/interview")
    assert body["key_idea"]["name"] == "Check every pair"


async def test_an_interview_is_recorded_resumed_and_checked_when_it_ends(ada: Learner) -> None:
    sid = (await ada.start(mode="simulator"))["id"]
    steps = step_events(FIXTURE)
    await ada.post_events(sid, [started(mode="simulator"), *steps[:4]])
    resumed = (await ada.get(f"/sessions/{sid}"))["resume"]["interview_steps"]
    assert [(s["seq"], s["signal"]) for s in resumed] == list(enumerate(FIXTURE["events"][:4], start=2))
    assert resumed[0]["say"] == FIXTURE["expected"][0]["say"]

    playback = str(uuid.uuid4())
    last = len(steps) + 2
    await ada.post_events(
        sid,
        [
            *steps[4:],
            event(
                last,
                "interviewer.prompt.started",
                {
                    "playback_id": playback,
                    "prompt_id": "ivb-open-01",
                    "text": "Hi",
                    "clip_id": None,
                    "reason": "start",
                },
            ),
            event(
                last + 1,
                "interviewer.prompt.ended",
                {"playback_id": playback, "prompt_id": "ivb-open-01", "outcome": "shown"},
            ),
        ],
    )
    response = await ada.send("POST", f"/sessions/{sid}/finish", {"last_seq": last + 1})
    assert response.status_code == 200, response.text
    assert response.json()["result_summary"]["interview"] == {
        "stage": "done",
        "steps": len(steps),
        "prompts": 1,
        "follows_rules": True,
        "first_wrong_seq": None,
    }


async def test_steps_that_break_the_rules_are_kept_and_reported(ada: Learner) -> None:
    sid = (await ada.start(mode="simulator"))["id"]
    steps = step_events(FIXTURE)
    steps[2]["payload"]["say"] = ["ivb-conclude-14"]
    await ada.post_events(sid, [started(mode="simulator"), *steps])
    response = await ada.send("POST", f"/sessions/{sid}/finish", {"last_seq": len(steps) + 1})
    assert response.status_code == 200, response.text
    interview = response.json()["result_summary"]["interview"]
    assert (interview["follows_rules"], interview["first_wrong_seq"]) == (False, 4)


async def test_ending_before_the_interview_starts(ada: Learner) -> None:
    sid = (await ada.start(mode="simulator"))["id"]
    await ada.post_events(sid, [started(mode="simulator")])
    response = await ada.send("POST", f"/sessions/{sid}/finish", {"last_seq": 1})
    interview = response.json()["result_summary"]["interview"]
    assert (interview["stage"], interview["steps"], interview["follows_rules"]) == ("opening", 0, True)


async def test_only_interviews_have_a_script_and_steps(ada: Learner) -> None:
    sid = (await ada.start())["id"]
    body = await ada.get(f"/sessions/{sid}/interview", status=409)
    assert body["error"]["code"] == "not_an_interview"
    refused = await ada.post_events(sid, [started(), step_events(FIXTURE)[0]], status=422)
    assert refused["error"]["code"] == "session_mismatch"


async def test_an_interview_is_private_to_its_learner(
    ada: Learner, connection: AsyncConnection, session: AsyncSession
) -> None:
    sid = (await ada.start(mode="simulator"))["id"]
    client, other = await _learner(connection, session)
    async with client:
        body = await other.get(f"/sessions/{sid}/interview", status=404)
        assert body["error"]["code"] == "session_not_found"


async def test_the_feedback_mentions_the_hints_and_code_before_an_approach(
    ada: Learner, connection: AsyncConnection, session: AsyncSession, content: Seeded
) -> None:
    rubric = await session.get_one(Rubric, (content.release_id, "pair-sum"))
    rubric.criteria = [{"id": "approach", "name": "Approach", "expected_facts": ["one pass with a map"]}]
    await session.flush()
    sid = (await ada.start(mode="simulator", timer_minutes=40))["id"]
    steps = step_events({"expected": RUSHED["expected"][:2]})
    assert steps[1]["payload"]["signal"] == "rushes_to_code"
    # A hint that is shown again is still one hint.
    hints = [hint(4, "hint-pair-sum-1", 2), hint(5, "hint-pair-sum-1", 2), hint(6, "sim-hint-direct", 4)]
    events = [started(mode="simulator"), *steps, *hints]
    await ada.post_events(sid, events)
    response = await ada.send("POST", f"/sessions/{sid}/finish", {"last_seq": len(events)})
    assert response.status_code == 200, response.text
    await work(connection)
    review = await ada.get(f"/sessions/{sid}/review")
    approach = next(f for f in review["findings"] if f["criterion_id"] == "approach")
    assert "before I saw an approach" in approach["explanation"]
    assert "You used 2 hints" in approach["explanation"] and "key idea" in approach["explanation"]
    assert approach["level"] == "not_observed"
