"""Expansion inventory, dry-run report and the pre-generation gate (no network)."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest

from tools.audio import expansion
from tools.audio.ledger import Ledger
from tools.audio.scripts import ScriptError, canonical_digest, load_config, load_groups, request_payload

MANIFEST = Path(__file__).resolve().parents[1] / "content" / "audio" / "manifest.json"


def inv_base(approved: bool = True) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "verified": {"date": "2026-12-14", "balance_credits": 1000, "rate_per_char_per_take": 0.5,
                     "model_id": "eleven_v4"},
        "takes_per_clip": 1,
        "approval": {"approved": approved, "max_credits": 900 if approved else None},
        "ceilings": {"course": 300, "exercise": 300},
        "reserve_credits": 100,
        "groups": [
            {"group_id": "c1", "category": "course", "priority": "P1", "target_chars": 400, "target_clips": 2},
            {"group_id": "e1", "category": "exercise", "priority": "P1", "target_chars": 200, "target_clips": 2},
        ],
    }


def write_group(d: Path, gid: str, category: str, sizes: list[int], status: str = "approved") -> None:
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{gid}.json").write_text(json.dumps({
        "schema_version": 1, "group_id": gid, "title": gid, "priority": "P1", "sequence": 1,
        "category": category, "review_status": status, "objective": "test", "integration": "test",
        "turns": [{"id": f"{gid}-{i}", "speaker": "narrator", "text": (f"{gid}x{i} " * n)[:n]}
                  for i, n in enumerate(sizes)],
    }))


def mark_generated(ledger: Ledger, groups: list[Any], aid: str, credits: float) -> None:
    asset = next(a for g in groups for a in g.assets if a.asset_id == aid)
    payload = request_payload(asset, load_config())
    assert payload is not None
    digest = canonical_digest(payload)
    ledger.append(event="reserved", attempt_id=f"x-{aid}-{len(ledger.entries)}", asset_id=aid, digest=digest,
                  estimated_credits=credits)
    ledger.append(event="generated", attempt_id=f"x-{aid}-{len(ledger.entries) - 1}", asset_id=aid,
                  digest=digest, actual_credits=credits)


def test_repo_inventory_is_valid_and_fits_its_ceilings() -> None:
    """Each category fits its ceiling: recorded clips at what they actually cost (the committed manifest's credits
    for the file each asset generated itself; reused audio costs nothing more), unrecorded clips at the plan rate.
    Owner decision 2026-12-18: fully recorded categories are judged by actual cost, not by the estimate."""
    inv = expansion.load_inventory()
    groups = {g.group_id: g for g in load_groups()}
    manifest = {a["asset_id"]: a for a in json.loads(MANIFEST.read_text(encoding="utf-8"))["assets"]}
    cost: dict[str, float] = {cat: 0.0 for cat in inv["ceilings"]}
    for item in inv["groups"]:
        script = groups.get(item["group_id"])
        if script is None:
            cost[item["category"]] += expansion.credits_for(int(item["target_chars"]), inv)
            continue
        for a in script.assets:
            m = manifest.get(a.asset_id)
            if m is None:
                cost[item["category"]] += expansion.credits_for(a.chars, inv)
            elif Path(m["path"]).name.split(".")[0] == a.asset_id:
                cost[item["category"]] += float(m.get("actual_credits") or 0)
    for cat, spent in cost.items():
        assert spent <= inv["ceilings"][cat], cat
    assert sum(inv["ceilings"].values()) + inv["reserve_credits"] <= inv["verified"]["balance_credits"]
    ids = [g["group_id"] for g in inv["groups"]]
    assert len(ids) == len(set(ids))


def test_validate_catches_bad_inventory() -> None:
    inv = inv_base()
    inv["groups"].append(dict(inv["groups"][0]))
    inv["groups"].append({"group_id": "z", "category": "music", "priority": "P9", "target_chars": 0})
    inv["ceilings"]["course"] = 5000
    inv["approval"] = {"approved": True, "max_credits": None}
    errs = "\n".join(expansion.validate_inventory(inv))
    for needle in ["duplicate group_id", "has no ceiling", "P0-P3", "target_chars", "exceed verified balance",
                   "needs approval.max_credits"]:
        assert needle in errs


def test_report_uses_real_chars_when_written(tmp_path: Path) -> None:
    write_group(tmp_path, "c1", "course", [100, 50])
    groups = load_groups(tmp_path)
    rows = {r.category: r for r in expansion.category_rows(inv_base(), groups, Ledger(tmp_path / "l.jsonl"))}
    assert rows["course"].chars == 150 and rows["course"].planned_credits == 75
    assert rows["exercise"].chars == 200  # target, not written yet
    text = "\n".join(expansion.report(inv_base(), groups, Ledger(tmp_path / "l.jsonl"), balance=1000))
    assert "fits" in text and "approved by" in text


def test_report_compares_only_what_is_left_with_the_balance(tmp_path: Path) -> None:
    write_group(tmp_path, "c1", "course", [100, 50])
    groups = load_groups(tmp_path)
    ids = [a.asset_id for g in groups for a in g.assets]
    ledger = Ledger(tmp_path / "l.jsonl")
    full = {r.category: r for r in expansion.category_rows(inv_base(), groups, ledger)}
    assert full["course"].remaining_credits == 75
    part = {r.category: r for r in expansion.category_rows(inv_base(), groups, ledger, generated={ids[0]})}
    assert part["course"].remaining_credits == 25  # only the 50-char clip is left
    assert part["exercise"].remaining_credits == part["exercise"].planned_credits  # not written: all left
    text = "\n".join(expansion.report(inv_base(), groups, ledger, balance=1000, generated=set(ids)))
    assert "not generated yet:" in text and "still to generate" in text


def test_report_holds_back_only_the_unspent_reserve(tmp_path: Path) -> None:
    write_group(tmp_path, "c1", "course", [100, 50])
    groups = load_groups(tmp_path)
    ledger = Ledger(tmp_path / "l.jsonl")
    mark_generated(ledger, groups, "c1-0", 50)
    mark_generated(ledger, groups, "c1-0", 30)  # a retake: 30 of the 100-credit reserve is spent
    text = "\n".join(expansion.report(inv_base(), groups, ledger, balance=195, generated={"c1-0"}))
    assert "100 credits (30 spent by the ledger, 70 unspent)" in text
    assert "still to generate 125 + unspent reserve 70 = 195 -> fits"  # 25 left in c1, 100 in unwritten e1 in text


def test_takes_double_the_cost() -> None:
    inv = inv_base()
    assert expansion.credits_for(100, inv) == 50
    inv["takes_per_clip"] = 2
    assert expansion.credits_for(100, inv) == 100


def test_gate_blocks_without_owner_approval(tmp_path: Path) -> None:
    write_group(tmp_path, "c1", "course", [100])
    groups = load_groups(tmp_path)
    problems, _ = expansion.gate(inv_base(approved=False), groups, Ledger(tmp_path / "l.jsonl"), load_config(),
                                 ["c1-0"], balance=1000)
    assert any("not approved the expansion budget" in p for p in problems)


def test_gate_ok_and_cost(tmp_path: Path) -> None:
    write_group(tmp_path, "c1", "course", [100, 200])
    groups = load_groups(tmp_path)
    problems, cost = expansion.gate(inv_base(), groups, Ledger(tmp_path / "l.jsonl"), load_config(),
                                    ["c1-0", "c1-1"], balance=1000)
    assert problems == [] and cost == 150


def test_gate_blocks_draft_unknown_duplicate_and_low_balance(tmp_path: Path) -> None:
    write_group(tmp_path, "c1", "course", [100], status="draft")
    groups = load_groups(tmp_path)
    problems, _ = expansion.gate(inv_base(), groups, Ledger(tmp_path / "l.jsonl"), load_config(),
                                 ["c1-0", "c1-0", "nope"], balance=10)
    text = "\n".join(problems)
    assert "not approved" in text and "listed twice" in text and "not part of" in text and "account has" in text


def test_gate_enforces_category_ceiling_with_ledger_spend(tmp_path: Path) -> None:
    write_group(tmp_path, "c1", "course", [400, 200])
    groups = load_groups(tmp_path)
    ledger = Ledger(tmp_path / "l.jsonl")
    mark_generated(ledger, groups, "c1-0", 200)
    problems, _ = expansion.gate(inv_base(), groups, ledger, load_config(), ["c1-1"], balance=1000)
    assert problems == []  # 200 spent + 100 new = 300, exactly the ceiling
    inv = inv_base()
    inv["ceilings"]["course"] = 299
    inv["verified"]["balance_credits"] = 2000
    problems, _ = expansion.gate(inv, groups, ledger, load_config(), ["c1-1"], balance=1000)
    assert any("ceiling 299" in p for p in problems)


def test_gate_prevents_duplicates_and_charges_retakes_to_reserve(tmp_path: Path) -> None:
    write_group(tmp_path, "c1", "course", [100])
    groups = load_groups(tmp_path)
    ledger = Ledger(tmp_path / "l.jsonl")
    mark_generated(ledger, groups, "c1-0", 50)
    problems, _ = expansion.gate(inv_base(), groups, ledger, load_config(), ["c1-0"], balance=1000)
    assert any("already generated" in p for p in problems)
    problems, cost = expansion.gate(inv_base(), groups, ledger, load_config(), ["c1-0"], balance=1000, retake=True)
    assert problems == [] and cost == 50
    mark_generated(ledger, groups, "c1-0", 60)  # first retake used 60 of the 100 reserve
    problems, _ = expansion.gate(inv_base(), groups, ledger, load_config(), ["c1-0"], balance=1000, retake=True)
    assert any("pass the reserve" in p for p in problems)


def test_gate_retake_needs_an_earlier_take(tmp_path: Path) -> None:
    write_group(tmp_path, "c1", "course", [100])
    groups = load_groups(tmp_path)
    problems, _ = expansion.gate(inv_base(), groups, Ledger(tmp_path / "l.jsonl"), load_config(), ["c1-0"],
                                 balance=1000, retake=True)
    assert any("no earlier take" in p for p in problems)


def test_gate_enforces_total_cap(tmp_path: Path) -> None:
    write_group(tmp_path, "c1", "course", [100])
    groups = load_groups(tmp_path)
    inv = copy.deepcopy(inv_base())
    inv["approval"]["max_credits"] = 40
    problems, _ = expansion.gate(inv, groups, Ledger(tmp_path / "l.jsonl"), load_config(), ["c1-0"], balance=1000)
    assert any("approved cap" in p for p in problems)


def test_gate_blocks_on_unresolved_attempt(tmp_path: Path) -> None:
    write_group(tmp_path, "c1", "course", [100])
    groups = load_groups(tmp_path)
    ledger = Ledger(tmp_path / "l.jsonl")
    ledger.append(event="reserved", attempt_id="a1", asset_id="c1-0", digest="d", estimated_credits=50)
    problems, _ = expansion.gate(inv_base(), groups, ledger, load_config(), ["c1-0"], balance=1000)
    assert any("unresolved" in p for p in problems)


def test_reserve_then_record_completes_the_same_attempt(tmp_path: Path, monkeypatch: Any) -> None:
    from tools.audio import record_mcp
    from tools.audio.record_mcp import record
    monkeypatch.setattr(record_mcp, "ffprobe_duration_ms", lambda _p: 1500)
    write_group(tmp_path, "c1", "course", [100])
    groups = load_groups(tmp_path)
    ledger = Ledger(tmp_path / "l.jsonl")
    expansion.reserve(inv_base(), groups, ledger, load_config(), ["c1-0"], batch="b1")
    assert len(ledger.unresolved()) == 1
    problems, _ = expansion.gate(inv_base(), groups, ledger, load_config(), ["c1-0"], balance=1000)
    assert any("unresolved" in p for p in problems)  # in-flight work blocks the next batch
    mp3 = tmp_path / "t.mp3"
    mp3.write_bytes(b"ID3" + b"\x00" * 64)
    record(asset_id="c1-0", file=mp3, groups=groups, config=load_config(), ledger=ledger,
           out_dir=tmp_path / "out", credits=49.5)
    assert ledger.unresolved() == []
    assert len(ledger.attempts()) == 1 and ledger.attempts()[0][-1]["event"] == "generated"
    assert ledger.spent() == 49.5


def test_release_not_sent_costs_nothing_failed_counts(tmp_path: Path) -> None:
    write_group(tmp_path, "c1", "course", [100, 100])
    groups = load_groups(tmp_path)
    ledger = Ledger(tmp_path / "l.jsonl")
    expansion.reserve(inv_base(), groups, ledger, load_config(), ["c1-0", "c1-1"], batch="b1")
    assert expansion.release(ledger, ["c1-0"], "not-sent") == ["c1-0"]
    assert expansion.release(ledger, ["c1-1"], "timeout") == ["c1-1"]
    assert ledger.unresolved() == []
    assert ledger.spent() == 50  # only the failed one, at its estimate


def test_next_batch_is_ordered_gated_and_skips_done(tmp_path: Path) -> None:
    write_group(tmp_path, "c1", "course", [100, 100, 100])
    write_group(tmp_path, "e1", "exercise", [100])
    groups = load_groups(tmp_path)
    ledger = Ledger(tmp_path / "l.jsonl")
    mark_generated(ledger, groups, "c1-0", 50)
    items = expansion.next_batch(inv_base(), groups, ledger, load_config(), balance=1000, max_clips=10)
    assert [i["asset_id"] for i in items] == ["c1-1", "c1-2", "e1-0"]
    assert all(i["generations_count"] == 1 and len(i["prompt"]) == 100 for i in items)
    inv = inv_base()
    inv["ceilings"]["course"] = 120
    inv["verified"]["balance_credits"] = 2000
    items = expansion.next_batch(inv, groups, ledger, load_config(), balance=1000, max_clips=10)
    assert [i["asset_id"] for i in items] == ["c1-1"]  # stops at the ceiling, keeps order
    assert expansion.next_batch(inv_base(approved=False), groups, ledger, load_config(), 1000, 10) == []


def test_ceilings_and_reserve_fit_the_approved_cap() -> None:
    inv = inv_base()
    inv["approval"] = {"approved": True, "max_credits": 650}
    assert "exceed the approved cap" in "\n".join(expansion.validate_inventory(inv))
    real = expansion.load_inventory()
    assert sum(real["ceilings"].values()) + real["reserve_credits"] <= real["approval"]["max_credits"]
    # The cap is applied to live credits used this billing period, so it is bounded by the account's
    # prepaid credit limit (no overage), not by the remaining balance recorded when the plan began.
    assert real["approval"]["max_credits"] <= real["verified"]["account_credit_limit"]


def test_expansion_scripts_need_objective_and_integration(tmp_path: Path) -> None:
    (tmp_path / "e1.json").write_text(json.dumps({
        "schema_version": 1, "group_id": "e1", "title": "e1", "priority": "P1", "sequence": 1,
        "category": "course", "review_status": "draft", "turns": [{"id": "e1-0", "speaker": "narrator", "text": "hi"}]}))
    with pytest.raises(ScriptError, match="objective"):
        load_groups(tmp_path)


def test_voice_pending_review_is_blocked_outside_the_sample(tmp_path: Path) -> None:
    inv = inv_base()
    inv["ceilings"]["voice-sample"] = 300
    inv["groups"].append({"group_id": "vs", "category": "voice-sample", "priority": "P0", "target_chars": 10})
    write_group(tmp_path, "c1", "course", [20])
    write_group(tmp_path, "vs", "voice-sample", [20])
    groups = load_groups(tmp_path)
    config = load_config()
    config["voices"]["narrator"] = {"voice_id": "x", "listening_review": "pending"}
    ledger = Ledger(tmp_path / "l.jsonl")
    blocked, _ = expansion.gate(inv, groups, ledger, config, ["c1-0"], balance=1000)
    assert any("listening review" in p for p in blocked)
    ok, _ = expansion.gate(inv, groups, ledger, config, ["vs-0"], balance=1000)
    assert not ok, ok
