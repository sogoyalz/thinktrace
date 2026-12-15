"""Generator safety tests. Every test uses a fake transport: no network, no spend."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tools.audio import generate as gen
from tools.audio.ledger import Ledger
from tools.audio.scripts import Group, load_groups

KEY = "sk_test_fake_key_never_real_0000000000"
MP3 = b"ID3" + b"\x00" * 2048


def write_group(d: Path, gid: str, texts: list[str], *, approved: bool = True, priority: str = "P0",
                seq: int = 10, partial: bool = False) -> None:
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{gid}.json").write_text(json.dumps({
        "schema_version": 1, "group_id": gid, "title": gid, "priority": priority, "sequence": seq,
        "category": "prompt-bank", "allow_partial": partial,
        "review_status": "approved" if approved else "draft",
        "turns": [{"id": f"{gid}-{i:02d}", "speaker": "interviewer", "text": t} for i, t in enumerate(texts)],
    }))


def config(rate: float = 1.0) -> dict[str, Any]:
    return {
        "api_base": "https://api.invalid", "model_id": "test_model", "credits_per_char": rate,
        "planning_rates": [1.0], "output_format": "mp3_44100_128", "voice_settings": {},
        "max_chars_per_request": 2500, "request_timeout_s": 5, "max_response_bytes": 100_000,
        "voices": {"interviewer": {"voice_id": "voice_i"}, "candidate": {"voice_id": "voice_c"}},
    }


class FakeAPI:
    """Scripted responses; records every call."""

    def __init__(self, responses: list[Any] | None = None):
        self.responses = list(responses or [])
        self.calls: list[tuple[str, dict[str, str], bytes]] = []

    def __call__(self, url: str, headers: dict[str, str], body: bytes, timeout: float, max_bytes: int) -> gen.Response:
        self.calls.append((url, headers, body))
        r = self.responses.pop(0) if self.responses else ok()
        if isinstance(r, Exception):
            raise r
        return r


def ok(cost: int | None = None) -> gen.Response:
    h = {"content-type": "audio/mpeg", "request-id": "req-1"}
    if cost is not None:
        h["character-cost"] = str(cost)
    return gen.Response(200, h, MP3)


@pytest.fixture
def env(tmp_path: Path) -> dict[str, Any]:
    return {"scripts": tmp_path / "scripts", "ledger": tmp_path / "ledger.jsonl", "out": tmp_path / "audio"}


def run(env: dict[str, Any], groups: list[Group], api: FakeAPI, *, execute: bool = True, cap: float | None = 1000,
        key: str | None = KEY, cfg: dict[str, Any] | None = None, **kw: Any) -> tuple[int, list[str]]:
    lines: list[str] = []
    code = gen.run(groups, cfg or config(), ledger=Ledger(env["ledger"]), out_dir=env["out"], max_credits=cap,
                   execute=execute, api_key=key, transport=api, sleep=lambda s: lines.append(f"slept {s}"),
                   out=lines.append, **kw)
    return code, lines


def test_dry_run_makes_no_calls(env: dict[str, Any]) -> None:
    write_group(env["scripts"], "g", ["Hello there.", "Second prompt."])
    api = FakeAPI()
    code, lines = run(env, load_groups(env["scripts"]), api, execute=False, cap=None, key=None)
    assert code == gen.EXIT_OK and api.calls == []
    assert any("would generate" in line for line in lines)
    assert not env["ledger"].exists()


@pytest.mark.parametrize("change", ["no_cap", "no_key", "unapproved", "no_model", "no_rate", "no_voice"])
def test_execute_blocked_without_prerequisites(env: dict[str, Any], change: str) -> None:
    write_group(env["scripts"], "g", ["Hello there."], approved=change != "unapproved")
    cfg = config()
    if change == "no_model":
        cfg["model_id"] = None
    if change == "no_rate":
        cfg["credits_per_char"] = None
    if change == "no_voice":
        cfg["voices"]["interviewer"]["voice_id"] = None
    api = FakeAPI()
    code, lines = run(env, load_groups(env["scripts"]), api, cfg=cfg,
                      cap=None if change == "no_cap" else 100, key=None if change == "no_key" else KEY)
    assert code == gen.EXIT_BLOCKED and api.calls == []
    assert lines[0].startswith("BLOCKED")


def test_success_then_cache_hit(env: dict[str, Any]) -> None:
    write_group(env["scripts"], "g", ["Hello there.", "Second prompt."])
    groups = load_groups(env["scripts"])
    api = FakeAPI([ok(12), ok(14)])
    assert run(env, groups, api)[0] == gen.EXIT_OK
    assert len(api.calls) == 2
    assert len(list(env["out"].glob("*.mp3"))) == 2
    api2 = FakeAPI()
    code, lines = run(env, groups, api2)
    assert code == gen.EXIT_OK and api2.calls == []
    assert any("cached (no request needed): 2" in line for line in lines)
    # actual cost from header replaces the estimate
    assert Ledger(env["ledger"]).spent() == 26


def test_changed_text_or_voice_is_a_new_request(env: dict[str, Any]) -> None:
    write_group(env["scripts"], "g", ["Hello there."])
    run(env, load_groups(env["scripts"]), FakeAPI())
    write_group(env["scripts"], "g", ["Hello there!"])
    api = FakeAPI()
    run(env, load_groups(env["scripts"]), api)
    assert len(api.calls) == 1
    cfg = config()
    cfg["voices"]["interviewer"]["voice_id"] = "voice_other"
    api = FakeAPI()
    run(env, load_groups(env["scripts"]), api, cfg=cfg)
    assert len(api.calls) == 1


def test_corrupted_file_is_not_a_cache_hit(env: dict[str, Any]) -> None:
    write_group(env["scripts"], "g", ["Hello there."])
    groups = load_groups(env["scripts"])
    run(env, groups, FakeAPI())
    f = next(env["out"].glob("*.mp3"))
    f.write_bytes(MP3 + b"tampered")
    api = FakeAPI()
    run(env, groups, api)
    assert len(api.calls) == 1


def test_cap_is_cumulative_across_runs(env: dict[str, Any]) -> None:
    write_group(env["scripts"], "a", ["x" * 40], seq=1)
    write_group(env["scripts"], "b", ["y" * 40], seq=2)
    groups = load_groups(env["scripts"])
    api = FakeAPI()
    run(env, groups[:1], api, cap=60)
    assert len(api.calls) == 1
    api2 = FakeAPI()  # 40 already spent; 40 more would exceed 60
    code, lines = run(env, groups, api2, cap=60)
    assert api2.calls == []
    assert any("skipped b" in line for line in lines)


def test_group_that_does_not_fit_is_skipped_whole(env: dict[str, Any]) -> None:
    write_group(env["scripts"], "lesson", ["a" * 30, "b" * 30, "c" * 30])
    api = FakeAPI()
    code, lines = run(env, load_groups(env["scripts"]), api, cap=70)
    assert api.calls == []
    assert any("skipped lesson" in line for line in lines)


def test_rate_limit_honours_retry_after_then_succeeds(env: dict[str, Any]) -> None:
    write_group(env["scripts"], "g", ["Hello there."])
    api = FakeAPI([gen.Response(429, {"retry-after": "3"}, b""), ok()])
    code, lines = run(env, load_groups(env["scripts"]), api)
    assert code == gen.EXIT_OK and len(api.calls) == 2
    assert "slept 3.0" in lines


def test_rate_limit_gives_up_after_bounded_retries(env: dict[str, Any]) -> None:
    write_group(env["scripts"], "g", ["Hello there."])
    api = FakeAPI([gen.Response(429, {}, b"")] * 5)
    code, _ = run(env, load_groups(env["scripts"]), api)
    assert code == gen.EXIT_STOPPED
    assert len(api.calls) == gen.MAX_RATE_LIMIT_RETRIES + 1


def test_timeout_after_send_is_ambiguous_and_blocks_next_run(env: dict[str, Any]) -> None:
    write_group(env["scripts"], "g", ["Hello there.", "Second prompt."])
    groups = load_groups(env["scripts"])
    api = FakeAPI([gen.TransportError("timeout", maybe_sent=True)])
    code, lines = run(env, groups, api)
    assert code == gen.EXIT_STOPPED and len(api.calls) == 1  # no automatic resend
    assert Ledger(env["ledger"]).spent() == len("Hello there.")  # counted conservatively
    api2 = FakeAPI()
    code, lines = run(env, groups, api2)
    assert code == gen.EXIT_BLOCKED and api2.calls == []
    code, _ = run(env, groups, FakeAPI(), acknowledge_ambiguous=True)
    assert code == gen.EXIT_OK


def test_connection_refused_is_not_charged(env: dict[str, Any]) -> None:
    write_group(env["scripts"], "g", ["Hello there."])
    api = FakeAPI([gen.TransportError("refused", maybe_sent=False)])
    code, _ = run(env, load_groups(env["scripts"]), api)
    assert code == gen.EXIT_STOPPED
    assert Ledger(env["ledger"]).spent() == 0


@pytest.mark.parametrize("resp", [
    gen.Response(200, {"content-type": "application/json"}, b'{"detail":"x"}'),
    gen.Response(200, {"content-type": "audio/mpeg"}, b"ID3"),  # truncated
    gen.Response(200, {"content-type": "audio/mpeg"}, b"\x00" * 4096),  # not mp3
])
def test_invalid_audio_is_rejected_and_not_saved(env: dict[str, Any], resp: gen.Response) -> None:
    write_group(env["scripts"], "g", ["Hello there."])
    code, _ = run(env, load_groups(env["scripts"]), FakeAPI([resp]))
    assert code == gen.EXIT_STOPPED
    assert not env["out"].exists() or not list(env["out"].glob("*.mp3"))


def test_auth_failure_stops_and_never_logs_key(env: dict[str, Any], capsys: pytest.CaptureFixture[str]) -> None:
    write_group(env["scripts"], "g", ["Hello there.", "Second."])
    api = FakeAPI([gen.Response(401, {}, b'{"detail":"invalid api key"}')])
    code, lines = run(env, load_groups(env["scripts"]), api)
    assert code == gen.EXIT_STOPPED and len(api.calls) == 1
    assert api.calls[0][1]["xi-api-key"] == KEY
    assert KEY not in env["ledger"].read_text()
    assert all(KEY not in line for line in lines)
    assert KEY not in api.calls[0][0] and KEY.encode() not in api.calls[0][2]


def test_crash_between_reserve_and_result_blocks_resume(env: dict[str, Any]) -> None:
    write_group(env["scripts"], "g", ["Hello there."])
    led = Ledger(env["ledger"])
    led.append(event="reserved", attempt_id="a1", asset_id="g-00", digest="d", estimated_credits=12)
    code, lines = run(env, load_groups(env["scripts"]), FakeAPI())
    assert code == gen.EXIT_BLOCKED
    assert Ledger(env["ledger"]).spent() == 12


def test_corrupt_ledger_line_refuses_to_load(env: dict[str, Any]) -> None:
    env["ledger"].write_text('{"event":"reserved"}\nnot json\n')
    with pytest.raises(ValueError):
        Ledger(env["ledger"])
