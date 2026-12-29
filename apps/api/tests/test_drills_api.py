"""Drills: one drill with what its page needs, sets, and the answers each kind takes (Step 12)."""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from tests import factories as f
from tests.conftest import client_for
from tests.content_seed import CLIP_KEY, V1, build_app, seed_content
from thinktrace_api.models import Attempt, AudioClip, ItemProgress
from thinktrace_api.viewer import Viewer

pytestmark = pytest.mark.anyio

REVIEW = {
    "submission": "def f(x):\n    return x\n",
    "findings": [{"kind": "complexity", "line": 1, "comment": "slow"}, {"kind": "readability", "comment": "name"}],
    "audio": "said",
}


@pytest.fixture
async def content(session: AsyncSession) -> None:
    r = (await seed_content(session)).release_id
    kinds = ["code_review", "consistency", "studio", "gym", "exercises", "interruptions"]
    settings: dict[str, dict[str, Any]] = {
        "code_review": {"finding_kinds": ["complexity", "readability"]},
        "gym": {"criteria": {"structure": "Opens with the answer."}},
    }
    await f.add(
        session,
        *(
            f.module(
                r, kind.replace("_", "-"), kind=kind, title=kind, position=10 + at, settings=settings.get(kind, {})
            )
            for at, kind in enumerate(kinds)
        ),
        *(
            AudioClip(
                release_id=r,
                asset_id=asset,
                group_id="course-01",
                position=7 + at,
                speaker_role="instructor",
                display_text=f"Words of {asset}",
                duration_ms=900,
                sha256=None,
                storage_key=key,
            )
            for at, (asset, key) in enumerate([("said", CLIP_KEY), ("no-file", None)])
        ),
    )

    def item(item_id: str, module: str, kind: str, body: dict[str, Any], **more: Any) -> Any:
        return f.item(r, item_id, module, kind=kind, title=item_id, body=body, **more)

    challenge = {"audio_clips": {"question": "said", "hint": "no-file", "explanation": "said"}}
    approaches = {"approaches": [{"id": "hash"}, {"id": "sort"}], "audio": "said"}
    await f.add(
        session,
        item("cr-one", "code-review", "review", REVIEW, problem_id="pair-sum"),
        item("pair-buggy", "consistency", "scenario", {"label": "inconsistent", "reveal_audio": "no-file"}),
        item("pair-fixed", "consistency", "scenario", {"label": "consistent", "reveal_audio": "gone"}, position=1),
        item("studio-pairs", "studio", "comparison", approaches),
        item("self-pair", "debugging", "challenge", challenge, position=1, problem_id="pair-sum"),
        item("gym-one", "gym", "gym_exercise", {"focus": ["structure", "precision"], "audio": "said"}),
        item("ex-one", "exercises", "exercise", {"required_concepts": ["a", "b"]}, level="easy"),
        item("ex-two", "exercises", "exercise", {"required_concepts": ["a"]}, level="hard", position=1),
        item("intr-one", "interruptions", "drill", {"audio": "said"}),
    )


@pytest.fixture
async def client(session: AsyncSession, connection: AsyncConnection, content: None) -> AsyncIterator[AsyncClient]:
    user = f.user()
    await f.add(session, user)
    async with client_for(build_app(connection, viewer=Viewer(user_id=user.id, role="learner"))) as signed_in:
        yield signed_in


@pytest.fixture
async def anonymous(connection: AsyncConnection, content: None) -> AsyncIterator[AsyncClient]:
    async with client_for(build_app(connection)) as signed_out:
        yield signed_out


async def get_json(client: AsyncClient, path: str) -> Any:
    response = await client.get(V1 + path)
    assert response.status_code == 200, response.text
    return response.json()


async def answer(client: AsyncClient, item: str, **body: Any) -> Response:
    token = (await client.get(f"{V1}/auth/csrf")).json()["csrf_token"]
    return await client.post(
        f"{V1}/modules/{item}/attempts",
        json={"id": str(uuid.uuid4()), "rating": 2, **body},
        headers={"X-CSRF-Token": token},
    )


async def test_a_drill_has_its_problem_clips_and_the_next_drill(anonymous: AsyncClient) -> None:
    drill = await get_json(anonymous, "/drills/debugging/self-pair")
    assert (drill["module_kind"], drill["module_count"], drill["check_mode"]) == ("debugging", 2, "valid-pair")
    assert drill["problem"]["title"] == "Pair Sum" and "target" in drill["problem"]["statement"]
    # Only clips that have a file.
    assert (drill["prompt_clip"], drill["hint_clip"], drill["reveal_clip"]) == ("said", None, "said")
    assert drill["reveal_text"] == "Words of said"
    assert (drill["next"], drill["progress"]) == (None, None)

    first = await get_json(anonymous, "/drills/debugging/greedy-coins")
    assert first["next"] == {"id": "self-pair", "position": 1}
    assert (first["problem"], first["check_mode"], first["prompt_clip"]) == (None, "exact", None)


async def test_a_drill_is_found_by_its_number_too(anonymous: AsyncClient) -> None:
    assert (await get_json(anonymous, "/drills/consistency/1"))["id"] == "pair-buggy"
    second = await get_json(anonymous, "/drills/consistency/2")
    assert (second["id"], second["position"], second["reveal_clip"], second["reveal_text"]) == (
        "pair-fixed",
        1,
        None,
        None,
    )
    # The words of a clip that has no file are still given.
    assert (await get_json(anonymous, "/drills/consistency/1"))["reveal_text"] == "Words of no-file"


async def test_a_drill_has_its_modules_parts(anonymous: AsyncClient) -> None:
    assert (await get_json(anonymous, "/drills/gym/gym-one"))["criteria"] == {"structure": "Opens with the answer."}
    assert (await get_json(anonymous, "/drills/code-review/cr-one"))["finding_kinds"] == ["complexity", "readability"]
    studio = await get_json(anonymous, "/drills/studio/studio-pairs")
    assert (studio["prompt_clip"], studio["reveal_clip"]) == (None, "said")


@pytest.mark.parametrize(
    "path", ["os/os-deadlock", "coaching/coach-deadlock", "gym/nothing", "gym/0", "gym/2", "gym/99999999999999999999"]
)
async def test_only_drills_are_found(anonymous: AsyncClient, path: str) -> None:
    assert (await anonymous.get(f"{V1}/drills/{path}")).status_code == 404


async def test_a_label_is_checked_when_it_is_saved(client: AsyncClient, session: AsyncSession) -> None:
    for item, choice, expected in (
        ("pair-buggy", "inconsistent", "inconsistent"),
        ("pair-fixed", "inconsistent", "consistent"),
    ):
        response = await answer(client, f"consistency/items/{item}", response={"choice": choice}, answer_text="Since")
        assert response.status_code == 201, response.text
        saved = response.json()["attempt"]
        assert saved["response"] == {"choice": choice, "findings": None, "code": None, "tests": None}
        assert saved["auto_check"] == {
            "choice": {"expected": expected, "correct": choice == expected},
            "points": None,
            "mistakes": [],
            "readable": True,
            "only_names": False,
        }
        assert saved["self_check"] == {"covered": {}, "total": 0}
        row = await session.get(Attempt, uuid.UUID(saved["id"]))
        assert row is not None and row.response == {"choice": choice}


async def test_an_approach_is_kept_but_not_marked(client: AsyncClient) -> None:
    saved = (await answer(client, "studio/items/studio-pairs", response={"choice": "sort"})).json()["attempt"]
    assert (saved["response"]["choice"], saved["auto_check"], saved["answer_mode"]) == ("sort", None, "spoken")


async def test_findings_and_code_are_kept(client: AsyncClient) -> None:
    findings = [{"kind": "complexity", "line": 2, "comment": " Slow. "}, {"kind": "readability", "comment": "Names"}]
    review = await answer(
        client, "code-review/items/cr-one", response={"findings": findings}, covered={"findings": [0]}
    )
    saved = review.json()["attempt"]
    assert saved["response"]["findings"] == [
        {"kind": "complexity", "line": 2, "comment": "Slow."},
        {"kind": "readability", "line": None, "comment": "Names"},
    ]
    assert (saved["self_check"], saved["answer_mode"]) == ({"covered": {"findings": [0]}, "total": 2}, "typed")

    code = {"code": "def f():\n    pass\n", "tests": {"passed": 2, "total": 3}}
    saved = (await answer(client, "debugging/items/self-pair", response=code)).json()["attempt"]
    assert (saved["response"]["code"], saved["response"]["tests"]) == (code["code"], code["tests"])
    path = "/modules/debugging/items/self-pair/attempts"
    assert (await get_json(client, path))["items"][0]["response"]["tests"] == {"passed": 2, "total": 3}


@pytest.mark.parametrize(
    ("item", "covered"),
    [
        ("exercises/items/ex-one", {"required_concepts": [0, 1]}),
        ("gym/items/gym-one", {"focus": [1]}),
        ("interruptions/items/intr-one", {}),
        ("pressure/items/greedy-coins", {}),
    ],
)
async def test_drills_answered_in_words_only(client: AsyncClient, item: str, covered: dict[str, Any]) -> None:
    saved = (await answer(client, item, covered=covered, answer_text="I would")).json()
    assert saved["attempt"]["self_check"]["covered"] == covered
    assert saved["attempt"]["response"] is None
    # Only an exercise here has a list that words can be compared with.
    nothing_found: dict[str, Any] = {"choice": None, "points": {"required_concepts": []}, "mistakes": []}
    nothing_found |= {"readable": True, "only_names": False}
    assert saved["attempt"]["auto_check"] == (nothing_found if "ex-one" in item else None)
    assert saved["progress"]["next_review_at"] is not None


@pytest.mark.parametrize(
    ("item", "response", "code"),
    [
        ("consistency/items/pair-buggy", None, "choice_required"),
        ("consistency/items/pair-buggy", {"choice": "maybe"}, "choice_required"),
        ("studio/items/studio-pairs", {"choice": "heap"}, "choice_required"),
        ("studio/items/studio-pairs", {"choice": "hash", "code": "x"}, "unexpected_response"),
        ("exercises/items/ex-one", {"choice": "hash"}, "unexpected_response"),
        ("os/items/os-deadlock", {"code": "x"}, "unexpected_response"),
        ("code-review/items/cr-one", {"findings": [{"kind": "taste", "comment": "x"}]}, "unknown_finding"),
        (
            "code-review/items/cr-one",
            {"findings": [{"kind": "complexity", "line": 3, "comment": "x"}]},
            "unknown_finding",
        ),
        ("code-review/items/cr-one", {"findings": [{"kind": "complexity", "comment": "  "}]}, "validation_error"),
        ("debugging/items/self-pair", {"tests": {"passed": 4, "total": 3}}, "bad_test_counts"),
        ("debugging/items/self-pair", {"code": "x" * 20_001}, "validation_error"),
        ("consistency/items/pair-buggy", {"choice": "consistent", "correct": True}, "validation_error"),
    ],
)
async def test_responses_that_do_not_fit_are_refused(
    client: AsyncClient, session: AsyncSession, item: str, response: dict[str, Any] | None, code: str
) -> None:
    refused = await answer(client, item, response=response)
    assert (refused.status_code, refused.json()["error"]["code"]) == (422, code)
    assert await session.scalar(select(func.count()).select_from(Attempt)) == 0


async def test_a_set_comes_from_one_drill_module(client: AsyncClient, anonymous: AsyncClient) -> None:
    drills = await get_json(client, "/drill-sets?module=exercises&pick=random")
    assert sorted(drills["items"], key=lambda d: d["position"]) == [
        {"id": "ex-one", "position": 0},
        {"id": "ex-two", "position": 1},
    ]
    hard = await get_json(client, "/drill-sets?module=exercises&pick=random&level=hard")
    assert [d["id"] for d in hard["items"]] == ["ex-two"]
    assert (await get_json(client, "/drill-sets?module=os&pick=random"))["items"] == []
    assert (await client.get(f"{V1}/drill-sets?pick=random")).status_code == 422
    assert (await anonymous.get(f"{V1}/drill-sets?module=gym&pick=due")).status_code == 401


async def test_a_review_set_has_the_drills_that_are_due(client: AsyncClient, session: AsyncSession) -> None:
    await answer(client, "exercises/items/ex-one")
    await answer(client, "exercises/items/ex-two")
    assert (await get_json(client, "/drill-sets?module=exercises&pick=due"))["items"] == []
    await session.execute(
        update(ItemProgress)
        .where(ItemProgress.item_id == "ex-two")
        .values(next_review_at=datetime.now(UTC) - timedelta(days=1))
    )
    due = await get_json(client, "/drill-sets?module=exercises&pick=due")
    assert due["items"] == [{"id": "ex-two", "position": 1}]
