"""Display notation -> speech-ready text, and the loader's use of it."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools.audio.scripts import SYMBOL_RE, ScriptError, load_groups
from tools.audio.speech import to_spoken


@pytest.mark.parametrize("display,spoken", [
    ("It runs in O(n log n) time.", "It runs in big O of n log n time."),
    ("That is O(n^2).", "That is big O of n squared."),
    ("Quadratic, O(n²).", "Quadratic, big O of n squared."),
    ("Constant: O(1).", "Constant: big O of one."),
    ("O(log n) steps", "big O of log n steps"),
    ("O(V + E) overall", "big O of V plus E overall"),
    ("O(n * m) cells", "big O of n times m cells"),
    ("O(2^n) subsets", "big O of two to the n subsets"),
    ("Return -1 if missing.", "Return minus one if missing."),
    ("while lo <= hi", "while lo less than or equal to hi"),
    ("No notation here.", "No notation here."),
])
def test_to_spoken(display: str, spoken: str) -> None:
    assert to_spoken(display) == spoken
    assert not SYMBOL_RE.search(to_spoken(display))


def write(d: Path, gid: str, turns: list[dict[str, str]], **extra: object) -> None:
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{gid}.json").write_text(json.dumps({
        "schema_version": 1, "group_id": gid, "title": gid, "priority": "P1", "sequence": 1,
        "category": "course", "review_status": "draft", "objective": "test", "integration": "test",
        "turns": turns, **extra}))


def test_auto_spoken_only_when_asked(tmp_path: Path) -> None:
    write(tmp_path, "a", [{"id": "a-1", "speaker": "instructor", "text": "It is O(n) time."}], auto_spoken=True)
    [g] = load_groups(tmp_path)
    assert g.assets[0].spoken_text == "It is big O of n time."
    assert g.assets[0].display_text == "It is O(n) time."
    write(tmp_path, "a", [{"id": "a-1", "speaker": "instructor", "text": "It is O(n) time."}])
    with pytest.raises(ScriptError, match="code notation"):
        load_groups(tmp_path)


def test_reuse_turn_is_not_an_asset_and_must_exist(tmp_path: Path) -> None:
    write(tmp_path, "a", [{"id": "a-1", "speaker": "candidate", "text": "Hello."}])
    write(tmp_path, "b", [{"id": "b-1", "speaker": "candidate", "text": "Hello.", "reuse": "a-1"},
                          {"id": "b-2", "speaker": "instructor", "text": "New line."}])
    groups = {g.group_id: g for g in load_groups(tmp_path)}
    assert [a.asset_id for a in groups["b"].assets] == ["b-2"]
    write(tmp_path, "b", [{"id": "b-1", "speaker": "candidate", "text": "Hello.", "reuse": "zzz"}])
    with pytest.raises(ScriptError, match="reuses unknown clip"):
        load_groups(tmp_path)
