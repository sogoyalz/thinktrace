"""Audio expansion (Phase 2A-2I): inventory, dry-run budget report and the pre-generation gate.

No network. The balance comes from the ElevenLabs account (MCP account_get_usage) and is passed in.

    uv run python -m tools.audio.expansion report --balance 110469
    uv run python -m tools.audio.expansion gate --balance 110469 course-01-01 course-01-02

`gate` is the hard credit limit for the MCP channel: run it before every generation batch and
generate only when it prints "ok". It checks the owner's approval, per-category ceilings, the
total approved cap, the reserve for retakes, the live balance and duplicate prevention.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .ledger import CHARGEABLE, Ledger
from .record_mcp import DEFAULT_LEDGER
from .scripts import REPO_ROOT, Group, canonical_digest, load_config, load_groups, request_payload

INVENTORY_PATH = REPO_ROOT / "content" / "audio" / "expansion" / "inventory.json"
PRIORITIES = {"P0", "P1", "P2", "P3"}
CHARS_PER_MINUTE = 900  # ~150 words/min at ~6 chars/word; an estimate, not a measured duration


class InventoryError(ValueError):
    pass


def load_inventory(path: Path = INVENTORY_PATH) -> dict[str, Any]:
    inv: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    errors = validate_inventory(inv)
    if errors:
        raise InventoryError("\n".join(errors))
    return inv


def validate_inventory(inv: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    ceilings: dict[str, Any] = inv.get("ceilings") or {}
    rate = inv.get("verified", {}).get("rate_per_char_per_take")
    takes = inv.get("takes_per_clip")
    if not isinstance(rate, (int, float)) or rate <= 0:
        errors.append("verified.rate_per_char_per_take must be a positive number")
    if not isinstance(takes, int) or not 1 <= takes <= 4:
        errors.append("takes_per_clip must be an integer from 1 to 4")
    for cat, cap in ceilings.items():
        if not isinstance(cap, (int, float)) or cap <= 0:
            errors.append(f"ceiling for {cat!r} must be positive")
    reserve = inv.get("reserve_credits", 0)
    balance = inv.get("verified", {}).get("balance_credits")
    if isinstance(balance, (int, float)) and sum(ceilings.values()) + reserve > balance:
        errors.append(f"ceilings {sum(ceilings.values())} + reserve {reserve} exceed verified balance {balance}")
    seen: set[str] = set()
    for g in inv.get("groups", []):
        gid = g.get("group_id")
        if gid in seen:
            errors.append(f"duplicate group_id {gid!r}")
        seen.add(gid)
        if g.get("category") not in ceilings:
            errors.append(f"{gid}: category {g.get('category')!r} has no ceiling")
        if g.get("priority") not in PRIORITIES:
            errors.append(f"{gid}: priority must be P0-P3")
        if not (isinstance(g.get("target_chars"), int) and g["target_chars"] > 0):
            errors.append(f"{gid}: target_chars must be a positive integer")
    approval = inv.get("approval") or {}
    if approval.get("approved") and not isinstance(approval.get("max_credits"), (int, float)):
        errors.append("approval.approved needs approval.max_credits")
    cap = approval.get("max_credits")
    if isinstance(cap, (int, float)) and sum(ceilings.values()) + reserve > cap:
        errors.append(f"ceilings {sum(ceilings.values())} + reserve {reserve} exceed the approved cap {cap}")
    return errors


def credits_for(chars: int, inv: dict[str, Any]) -> float:
    return float(chars * inv["verified"]["rate_per_char_per_take"] * inv["takes_per_clip"])


def _attempt_cost(rec: list[dict[str, Any]]) -> float:
    final = rec[-1]
    est = float(rec[0].get("estimated_credits") or 0)
    if final.get("event") == "reserved":
        return est
    if final.get("event") in CHARGEABLE:
        actual = final.get("actual_credits")
        return float(actual) if actual is not None else est
    return 0.0


@dataclass
class AssetSpend:
    first: float = 0.0  # cost of the first charged attempt
    retakes: float = 0.0  # every later charged attempt


def spend_by_asset(ledger: Ledger) -> dict[str, AssetSpend]:
    out: dict[str, AssetSpend] = {}
    for rec in ledger.attempts():
        cost = _attempt_cost(rec)
        if cost <= 0:
            continue
        s = out.setdefault(str(rec[0].get("asset_id")), AssetSpend())
        if s.first == 0.0:
            s.first = cost
        else:
            s.retakes += cost
    return out


@dataclass
class CategoryRow:
    category: str
    ceiling: float
    groups: int = 0
    written: int = 0
    approved: int = 0
    clips: int = 0
    chars: int = 0
    planned_credits: float = 0.0
    spent: float = 0.0
    remaining_credits: float = 0.0  # planned credits of clips not generated yet


def category_rows(inv: dict[str, Any], groups: list[Group], ledger: Ledger,
                  generated: set[str] | None = None) -> list[CategoryRow]:
    """Planned size per category: real script chars where written, the inventory target otherwise.

    generated: asset ids whose audio already exists (reused clips included). Without it, an asset
    counts as generated when the ledger has spend under its own id."""
    written = {g.group_id: g for g in groups}
    spend = spend_by_asset(ledger)
    done = generated if generated is not None else set(spend)
    rows = {cat: CategoryRow(cat, float(cap)) for cat, cap in inv["ceilings"].items()}
    for item in inv["groups"]:
        row = rows[item["category"]]
        row.groups += 1
        script = written.get(item["group_id"])
        if script is not None:
            row.written += 1
            row.approved += int(script.approved)
            row.clips += len(script.assets)
            row.chars += script.chars
            row.spent += sum(spend[a.asset_id].first for a in script.assets if a.asset_id in spend)
            row.remaining_credits += credits_for(sum(a.chars for a in script.assets if a.asset_id not in done), inv)
        else:
            row.clips += int(item.get("target_clips", 0))
            row.chars += int(item["target_chars"])
            row.remaining_credits += credits_for(int(item["target_chars"]), inv)
    for row in rows.values():
        row.planned_credits = credits_for(row.chars, inv)
    return list(rows.values())


def expansion_assets(inv: dict[str, Any], groups: list[Group]) -> dict[str, tuple[Group, str]]:
    """asset_id -> (its group, its inventory category), for expansion groups that have scripts."""
    cats = {g["group_id"]: g["category"] for g in inv["groups"]}
    return {a.asset_id: (g, cats[g.group_id]) for g in groups if g.group_id in cats for a in g.assets}


def gate(inv: dict[str, Any], groups: list[Group], ledger: Ledger, config: dict[str, Any],
         asset_ids: list[str], balance: float, retake: bool = False) -> tuple[list[str], float]:
    """Problems that block generating these assets now (empty = ok), and the batch cost."""
    problems: list[str] = []
    approval = inv.get("approval") or {}
    if not approval.get("approved"):
        problems.append("the owner has not approved the expansion budget (inventory approval.approved)")
    if ledger.unresolved():
        problems.append(f"{len(ledger.unresolved())} unresolved ledger attempt(s): reconcile first")
    known = expansion_assets(inv, groups)
    spend = spend_by_asset(ledger)
    batch_by_cat: dict[str, float] = {}
    batch = 0.0
    retake_batch = 0.0
    if len(set(asset_ids)) != len(asset_ids):
        problems.append("an asset id is listed twice")
    for aid in asset_ids:
        if aid not in known:
            problems.append(f"{aid}: not part of a written expansion group")
            continue
        group, cat = known[aid]
        asset = next(a for a in group.assets if a.asset_id == aid)
        if not group.approved:
            problems.append(f"{aid}: group {group.group_id} is not approved")
        payload = request_payload(asset, config)
        if payload is None:
            problems.append(f"{aid}: no approved voice for role {asset.speaker_role!r}")
            continue
        voice_entry = (config.get("voices") or {}).get(asset.speaker_role) or {}
        if voice_entry.get("listening_review") == "pending" and cat != "voice-sample":
            problems.append(f"{aid}: voice for {asset.speaker_role!r} awaits the owner's listening review")
        cost = credits_for(asset.chars, inv)
        done = ledger.generated_for(canonical_digest(payload)) is not None
        if done and not retake:
            problems.append(f"{aid}: already generated for this exact text and voice (use --retake on purpose)")
        if retake:
            if not done:
                problems.append(f"{aid}: --retake given but there is no earlier take")
            retake_batch += cost
        else:
            batch_by_cat[cat] = batch_by_cat.get(cat, 0.0) + cost
        batch += cost
    for cat, add in sorted(batch_by_cat.items()):
        used = sum(spend[a].first for a, (_, c) in known.items() if c == cat and a in spend)
        cap = float(inv["ceilings"][cat])
        if used + add > cap:
            problems.append(f"category {cat}: {used:.0f} spent + {add:.0f} would pass its ceiling {cap:.0f}")
    retakes_used = sum(s.retakes for a, s in spend.items() if a in known)
    if retake_batch and retakes_used + retake_batch > float(inv.get("reserve_credits", 0)):
        problems.append(f"retakes: {retakes_used:.0f} spent + {retake_batch:.0f} would pass the reserve "
                        f"{inv.get('reserve_credits', 0)}")
    cap_total = approval.get("max_credits")
    total_used = sum(s.first + s.retakes for a, s in spend.items() if a in known)
    if isinstance(cap_total, (int, float)) and total_used + batch > cap_total:
        problems.append(f"approved cap: {total_used:.0f} spent + {batch:.0f} would pass {cap_total:.0f}")
    if batch > balance:
        problems.append(f"batch needs {batch:.0f} credits but the account has {balance:.0f}")
    return problems, batch


def reserve(inv: dict[str, Any], groups: list[Group], ledger: Ledger, config: dict[str, Any],
            asset_ids: list[str], batch: str) -> None:
    """Write a 'reserved' entry per asset BEFORE the paid call, so an interruption leaves a trace."""
    known = expansion_assets(inv, groups)
    for aid in asset_ids:
        group, _ = known[aid]
        asset = next(a for a in group.assets if a.asset_id == aid)
        payload = request_payload(asset, config)
        assert payload is not None
        ledger.append(event="reserved", attempt_id=uuid.uuid4().hex, asset_id=aid,
                      digest=canonical_digest(payload), estimated_credits=credits_for(asset.chars, inv),
                      chars=asset.chars, model_id=payload["model_id"], voice_id=payload["voice_id"],
                      channel="mcp", batch=batch, takes=inv["takes_per_clip"])


def release(ledger: Ledger, asset_ids: list[str], reason: str) -> list[str]:
    """Close open reservations. 'cancelled' = the paid call was never made (costs nothing);
    'failed' = the call was made and failed (counted at its estimate, conservatively)."""
    event = "cancelled" if reason == "not-sent" else "failed"
    done = []
    for rec in ledger.attempts():
        first = rec[0]
        if rec[-1].get("event") == "reserved" and first.get("asset_id") in asset_ids:
            ledger.append(event=event, attempt_id=first["attempt_id"], asset_id=first["asset_id"],
                          digest=first["digest"], reason=reason)
            done.append(str(first["asset_id"]))
    return done


def next_batch(inv: dict[str, Any], groups: list[Group], ledger: Ledger, config: dict[str, Any],
               balance: float, max_clips: int, category: str | None = None) -> list[dict[str, Any]]:
    """The next clips to generate, in inventory order (P1 before P2), that pass the gate together."""
    order = {g["group_id"]: (g["priority"], i) for i, g in enumerate(inv["groups"])
             if category is None or g["category"] == category}
    todo = []
    for g in sorted((g for g in groups if g.group_id in order and g.approved), key=lambda g: order[g.group_id]):
        for a in g.assets:
            payload = request_payload(a, config)
            if payload and ledger.generated_for(canonical_digest(payload)) is None:
                todo.append((a, payload))
    picked: list[dict[str, Any]] = []
    for a, payload in todo:
        if len(picked) >= max_clips:
            break
        trial = [p["asset_id"] for p in picked] + [a.asset_id]
        problems, _ = gate(inv, groups, ledger, config, trial, balance)
        if problems:
            break  # keep strict order: never skip ahead past something that does not fit
        picked.append({"asset_id": a.asset_id, "model_id": payload["model_id"], "voice_id": payload["voice_id"],
                       "generations_count": inv["takes_per_clip"], "chars": a.chars,
                       "credits": credits_for(a.chars, inv), "prompt": a.spoken_text})
    return picked


def generated_assets(groups: list[Group], ledger: Ledger, config: dict[str, Any]) -> set[str]:
    """Asset ids whose exact request already has a generated file, including content-addressed reuse."""
    out = set()
    for g in groups:
        for a in g.assets:
            payload = request_payload(a, config)
            if payload and ledger.generated_for(canonical_digest(payload)) is not None:
                out.add(a.asset_id)
    return out


def report(inv: dict[str, Any], groups: list[Group], ledger: Ledger, balance: float | None,
           generated: set[str] | None = None) -> list[str]:
    rows = category_rows(inv, groups, ledger, generated)
    takes = inv["takes_per_clip"]
    rate = inv["verified"]["rate_per_char_per_take"]
    lines = [f"rate {rate} credits/char/take x {takes} take(s) = {rate * takes} credits/char "
             f"(verified {inv['verified']['date']}, model {inv['verified']['model_id']})",
             f"{'category':<20}{'groups':>7}{'written':>8}{'approved':>9}{'clips':>7}{'chars':>9}"
             f"{'credits':>9}{'ceiling':>9}{'spent':>8}  fits"]
    over = []
    for r in rows:
        fits = r.spent + r.remaining_credits <= r.ceiling  # recorded clips at what they cost, the rest at plan
        if not fits:
            over.append(r.category)
        lines.append(f"{r.category:<20}{r.groups:>7}{r.written:>8}{r.approved:>9}{r.clips:>7}{r.chars:>9}"
                     f"{r.planned_credits:>9.0f}{r.ceiling:>9.0f}{r.spent:>8.0f}  {'yes' if fits else 'NO'}")
    clips = sum(r.clips for r in rows)
    chars = sum(r.chars for r in rows)
    planned = sum(r.planned_credits for r in rows)
    ceilings = sum(r.ceiling for r in rows)
    lines.append(f"{'total':<20}{sum(r.groups for r in rows):>7}{sum(r.written for r in rows):>8}"
                 f"{sum(r.approved for r in rows):>9}{clips:>7}{chars:>9}{planned:>9.0f}{ceilings:>9.0f}"
                 f"{sum(r.spent for r in rows):>8.0f}")
    reserve = float(inv.get("reserve_credits", 0))
    known = expansion_assets(inv, groups)
    retakes_used = sum(s.retakes for a, s in spend_by_asset(ledger).items() if a in known)
    unspent = max(reserve - retakes_used, 0.0)  # spent retakes are already gone from the live balance
    lines.append(f"reserve for retakes and fixes: {reserve:.0f} credits ({retakes_used:.0f} spent by the ledger, "
                 f"{unspent:.0f} unspent)")
    lines.append(f"audio estimate: ~{chars / CHARS_PER_MINUTE / 60:.1f} hours ({chars / CHARS_PER_MINUTE:.0f} min); "
                 f"MCP calls: {clips} generations + {math.ceil(clips / 4)} download lookups")
    remaining = sum(r.remaining_credits for r in rows)
    lines.append(f"not generated yet: {remaining:.0f} credits of the plan")
    if balance is not None:
        need = remaining + unspent
        verdict = "fits" if need <= balance else f"SHORT by {need - balance:.0f}"
        lines.append(f"balance {balance:.0f}: still to generate {remaining:.0f} + unspent reserve {unspent:.0f} = "
                     f"{need:.0f} -> {verdict}; left unspent after plan and reserve: {max(balance - need, 0):.0f}")
    if over:
        lines.append("over ceiling: " + ", ".join(over))
    approval = inv.get("approval") or {}
    lines.append("approval: " + (f"approved by {approval.get('approved_by')} on {approval.get('date')}, "
                                 f"cap {approval.get('max_credits')}" if approval.get("approved")
                                 else "NOT approved: no paid generation"))
    return lines


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    rp = sub.add_parser("report", help="dry run: planned size and cost per category")
    rp.add_argument("--balance", type=float, help="remaining credits read from the account")
    gp = sub.add_parser("gate", help="check one generation batch against every limit")
    gp.add_argument("--balance", type=float, required=True, help="remaining credits read from the account just now")
    gp.add_argument("--retake", action="store_true", help="the assets were generated before; charge the reserve")
    gp.add_argument("--reserve", action="store_true", help="if ok, write reservations before the paid calls")
    gp.add_argument("asset_ids", nargs="+")
    np_ = sub.add_parser("next", help="the next clips to generate, gated, as JSON lines")
    np_.add_argument("--balance", type=float, required=True)
    np_.add_argument("--max-clips", type=int, default=12)
    np_.add_argument("--category")
    rl = sub.add_parser("release", help="close open reservations")
    rl.add_argument("--reason", required=True, help="'not-sent' if the call never happened, else what failed")
    rl.add_argument("asset_ids", nargs="+")
    for p in (rp, gp, np_, rl):
        p.add_argument("--inventory", type=Path, default=INVENTORY_PATH)
        p.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER)
    args = ap.parse_args(argv)
    try:
        inv = load_inventory(args.inventory)
    except InventoryError as exc:
        print(f"inventory invalid:\n{exc}", file=sys.stderr)
        return 2
    groups = load_groups()
    ledger = Ledger(args.ledger)
    config = load_config()
    if args.cmd == "report":
        print("\n".join(report(inv, groups, ledger, args.balance, generated_assets(groups, ledger, config))))
        return 0
    if args.cmd == "next":
        for item in next_batch(inv, groups, ledger, config, args.balance, args.max_clips, args.category):
            print(json.dumps(item, ensure_ascii=False))
        return 0
    if args.cmd == "release":
        done = release(ledger, args.asset_ids, args.reason)
        print(f"released {len(done)}: {' '.join(done)}")
        return 0 if done else 1
    problems, cost = gate(inv, groups, ledger, config, args.asset_ids, args.balance, args.retake)
    if problems:
        print("BLOCKED:\n  " + "\n  ".join(problems))
        return 1
    if args.reserve:
        reserve(inv, groups, ledger, config, args.asset_ids, batch=uuid.uuid4().hex[:8])
    print(f"ok: {len(args.asset_ids)} clip(s), {cost:.0f} credits at "
          f"generations_count={inv['takes_per_clip']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
