"""Budget fitting, manifest, script lint, real-content validation and pack verification."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest

from tools.audio import pack, plan, validate
from tools.audio.ledger import Ledger
from tools.audio.scripts import SYMBOL_RE, ScriptError, load_config, load_groups


def mk(d: Path, gid: str, n_chars: list[int], seq: int) -> None:
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{gid}.json").write_text(json.dumps({
        "schema_version": 1, "group_id": gid, "title": gid, "priority": "P0", "sequence": seq,
        "category": "prompt-bank", "review_status": "draft",
        "turns": [{"id": f"{gid}-{i}", "speaker": "interviewer", "text": "a" * n} for i, n in enumerate(n_chars)],
    }))


def test_fit_formula_and_whole_group_skip(tmp_path: Path) -> None:
    mk(tmp_path, "big", [500, 500], 1)
    mk(tmp_path, "small", [100], 2)
    groups = load_groups(tmp_path)
    fit = plan.fit_groups(groups, rate=0.5, balance=1000, reserve_percent=20, committed=100)
    # usable = 1000 - 200 - 100 = 700 ; max chars = floor(700 / 0.5)
    assert fit.usable == 700 and fit.max_chars == 1400
    assert [g.group_id for g in fit.fitted] == ["big", "small"]
    fit = plan.fit_groups(groups, rate=1.0, balance=1000, reserve_percent=20, committed=100)
    assert [g.group_id for g in fit.skipped] == ["big"]  # 1000 > 700, skipped whole
    assert [g.group_id for g in fit.fitted] == ["small"]


@pytest.mark.parametrize("bad", [dict(rate=0), dict(reserve_percent=100)])
def test_fit_rejects_bad_inputs(tmp_path: Path, bad: dict[str, float]) -> None:
    mk(tmp_path, "g", [10], 1)
    args = dict(rate=1.0, balance=100, reserve_percent=20, committed=0) | bad
    with pytest.raises(ValueError):
        plan.fit_groups(load_groups(tmp_path), **args)


@pytest.mark.parametrize("text", ["Time is O(n).", "return -1 here", "if a == b", "use snake_case names",
                                  "rows × cols", "a * b"])
def test_symbol_lint_catches_code_notation(text: str) -> None:
    assert SYMBOL_RE.search(text)


@pytest.mark.parametrize("text", ["Time is order n.", "return minus one", "a well-known two-pointer idea",
                                  "the top-1 result"])
def test_symbol_lint_allows_plain_speech(text: str) -> None:
    assert not SYMBOL_RE.search(text)


def test_lint_rejects_unspoken_notation(tmp_path: Path) -> None:
    (tmp_path / "g.json").write_text(json.dumps({
        "schema_version": 1, "group_id": "g", "title": "g", "priority": "P0", "sequence": 1,
        "category": "drill", "review_status": "draft",
        "turns": [{"id": "g-1", "speaker": "coach", "text": "It is O(n)."}],
    }))
    with pytest.raises(ScriptError, match="code notation"):
        load_groups(tmp_path)


def test_real_scripts_validate_and_reference_real_problems() -> None:
    groups = load_groups()
    original = [g for g in groups if g.category in {"prompt-bank", "worked-interview", "contrast-interview", "drill",
                                                    "onboarding"}]
    assert len(original) == 13  # the original P0 library is preserved as the expansion grows
    assert sum(len(g.assets) for g in original) == 181
    assert validate.check_scripts(groups) == []


def test_manifest_without_verified_config_has_no_digests(tmp_path: Path) -> None:
    groups = load_groups()
    unverified = load_config() | {"model_id": None, "credits_per_char": None}
    m = plan.build_manifest(groups, unverified, Ledger(tmp_path / "none.jsonl"))
    assert m["asset_count"] == sum(len(g.assets) for g in groups) >= 181
    a = m["assets"][0]
    assert a["request_digest"] is None and a["estimated_credits"] is None and a["status"] in {"draft", "reviewed"}
    assert a["duration_ms"] is None and a["actual_credits"] is None  # unknown is null, not zero


def test_pack_without_audio_verifies(tmp_path: Path) -> None:
    files = pack.collect(Ledger(tmp_path / "none.jsonl"))
    out = tmp_path / "p.zip"
    pack.write_pack(files, out)
    assert pack.verify_pack(out) == []
    names = zipfile.ZipFile(out).namelist()
    assert "manifest.json" in names and "SHA256SUMS" in names and "transcripts/pair-sum-good.txt" in names


def test_pack_verify_detects_tampering_and_traversal(tmp_path: Path) -> None:
    files = {"a.txt": b"hello"}
    files["SHA256SUMS"] = f"{pack._sha(b'hello')}  a.txt\n".encode()
    out = tmp_path / "p.zip"
    files["a.txt"] = b"changed"
    pack.write_pack(files, out)
    assert any("checksum mismatch" in p for p in pack.verify_pack(out))
    bad = tmp_path / "bad.zip"
    with zipfile.ZipFile(bad, "w") as zf:
        zf.writestr("../escape.txt", b"x")
        zf.writestr("SHA256SUMS", b"")
    assert any("unsafe path" in p for p in pack.verify_pack(bad))


def test_pack_verify_detects_secret(tmp_path: Path) -> None:
    data = b"xi-api-key: abc"
    files = {"x.txt": data, "SHA256SUMS": f"{pack._sha(data)}  x.txt\n".encode()}
    out = tmp_path / "p.zip"
    pack.write_pack(files, out)
    assert any("possible secret" in p for p in pack.verify_pack(out))
