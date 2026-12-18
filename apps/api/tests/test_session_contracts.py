"""The session event contract (packages/contracts) and the checks done before anything is
stored. These tests need no database."""

from __future__ import annotations

import hashlib
import json
from typing import Any

import pytest

from thinktrace_api.config import REPO_ROOT
from thinktrace_api.errors import AppError
from thinktrace_api.sessions.contracts import SCHEMA_PATH, contract, event_problem, load_contract
from thinktrace_api.sessions.events import check_events

FIXTURES = json.loads((REPO_ROOT / "packages" / "contracts" / "fixtures" / "session-events.json").read_text())


def _copy(value: Any) -> Any:
    return json.loads(json.dumps(value))


def _valid(event_type: str) -> dict[str, Any]:
    event: dict[str, Any] = _copy(next(e for e in FIXTURES["valid"] if e["type"] == event_type))
    return event


def _raises(events: list[Any], status: int, code: str) -> AppError:
    with pytest.raises(AppError) as caught:
        check_events(events)
    assert (caught.value.status, caught.value.code) == (status, code), caught.value.message
    return caught.value


def test_every_event_type_has_a_sample_and_its_own_definition() -> None:
    types = contract().types
    assert types == {e["type"] for e in FIXTURES["valid"]}
    assert len(types) == len(contract().schema["oneOf"])


@pytest.mark.parametrize("event", FIXTURES["valid"], ids=lambda e: e["type"])
def test_sample_events_are_valid(event: dict[str, Any]) -> None:
    assert event_problem(event) is None


@pytest.mark.parametrize("case", FIXTURES["invalid"], ids=lambda c: c["why"])
def test_broken_events_are_refused_with_a_clear_reason(case: dict[str, Any]) -> None:
    problem = event_problem(case["event"])
    assert problem is not None
    assert case["expect"] in problem


def test_reasons_never_echo_what_was_sent() -> None:
    event = _valid("code.snapshot")
    event["payload"]["reason"] = "SECRET-VALUE"
    event["payload"]["sha256"] = "SECRET-HASH"
    problem = event_problem(event)
    assert problem is not None
    assert "SECRET" not in problem


def test_the_schema_file_is_valid_json_schema() -> None:
    assert load_contract(SCHEMA_PATH).types == contract().types


def test_a_valid_batch_comes_back_in_seq_order_with_digests() -> None:
    events = list(reversed(_copy(FIXTURES["valid"])))
    checked = check_events(events)
    assert [e.seq for e in checked] == list(range(1, len(events) + 1))
    assert len({e.digest for e in checked}) == len(events)
    assert all(len(e.digest) == 64 for e in checked)


def test_the_digest_ignores_key_order() -> None:
    event = _valid("hint.revealed")
    shuffled = {key: event[key] for key in reversed(list(event))}
    assert check_events([event])[0].digest == check_events([shuffled])[0].digest


def test_an_invalid_event_names_its_place_in_the_batch() -> None:
    bad = _valid("hint.revealed")
    bad["payload"]["level"] = 0
    error = _raises([_valid("session.started"), bad], 422, "invalid_event")
    assert error.message.startswith(f"Event 2 (seq {bad['seq']}): payload.level must be at least 1")
    assert error.details == {"index": 1}


def test_the_largest_allowed_code_fits_even_when_escaping_doubles_it() -> None:
    snapshot = _valid("code.snapshot")
    source = "\\" * 65_536  # 64 KiB of backslashes: 128 KiB once escaped as JSON
    snapshot["payload"].update(source=source, sha256=hashlib.sha256(source.encode()).hexdigest())
    assert len(json.dumps(snapshot)) > 128 * 1024
    assert check_events([snapshot])[0].seq == snapshot["seq"]


def test_events_over_the_byte_limit_are_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("thinktrace_api.sessions.events.MAX_EVENT_BYTES", 2_000)
    event = _valid("candidate.note")
    event["payload"]["text"] = "x" * 3_000
    error = _raises([event], 413, "event_too_large")
    assert error.details == {"index": 0, "limit_bytes": 2_000}


def test_code_over_64_kib_in_bytes_is_413_even_under_the_character_limit() -> None:
    snapshot = _valid("code.snapshot")
    source = "é" * 40_000  # 40,000 characters, 80,000 bytes
    snapshot["payload"].update(source=source, sha256=hashlib.sha256(source.encode()).hexdigest())
    _raises([snapshot], 413, "snapshot_too_large")


def test_a_snapshot_hash_must_match_its_code() -> None:
    snapshot = _valid("code.snapshot")
    snapshot["payload"]["sha256"] = "0" * 64
    _raises([snapshot], 422, "snapshot_hash_mismatch")


@pytest.mark.parametrize("change", ["passed", "total"])
def test_run_counts_must_match_the_cases(change: str) -> None:
    run = _valid("run.completed")
    run["payload"][change] += 1
    _raises([run], 422, "inconsistent_run")


@pytest.mark.parametrize("repeat", ["seq", "event_id"])
def test_a_batch_cannot_repeat_a_seq_or_id(repeat: str) -> None:
    first, second = _valid("session.started"), _valid("hint.revealed")
    second[repeat] = first[repeat]
    _raises([first, second], 422, "duplicate_in_batch")


def test_a_non_object_event_is_refused() -> None:
    _raises([["not", "an", "event"]], 422, "invalid_event")
