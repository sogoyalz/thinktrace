"""Budget report and manifest export for the audio inventory. Never touches the network.

    uv run python -m tools.audio.plan                                   # inventory at planning rates
    uv run python -m tools.audio.plan --balance 30000 --reserve-percent 20
    uv run python -m tools.audio.plan --write-manifest                  # refresh content/audio/manifest.json

Usable credits = balance - reserve - already committed. Whole lesson groups are
fitted in priority order, so a budget never leaves half an interview.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .ledger import Ledger
from .scripts import (
    REPO_ROOT,
    Group,
    ScriptError,
    canonical_digest,
    execution_blockers,
    load_config,
    load_groups,
    request_payload,
    voice_for,
)

MANIFEST_PATH = REPO_ROOT / "content" / "audio" / "manifest.json"
DEFAULT_LEDGER = REPO_ROOT / "private" / "ledger.jsonl"
CHECKS_PATH = REPO_ROOT / "private" / "asset_checks.json"


def credits(chars: int, rate: float) -> int:
    return math.ceil(chars * rate)


@dataclass
class Fit:
    rate: float
    usable: float
    max_chars: int
    fitted: list[Group]
    skipped: list[Group]

    @property
    def fitted_credits(self) -> int:
        return sum(credits(a.chars, self.rate) for g in self.fitted for a in g.assets)


def fit_groups(groups: list[Group], rate: float, balance: float, reserve_percent: float, committed: float) -> Fit:
    """Greedy fit in priority/sequence order. A group that doesn't fit is skipped whole;
    later, smaller groups may still fit (e.g. prompts after a long lesson)."""
    if rate <= 0:
        raise ValueError("rate must be positive")
    if not 0 <= reserve_percent < 100:
        raise ValueError("reserve percent must be in [0, 100)")
    usable = balance - balance * reserve_percent / 100 - committed
    max_chars = max(0, math.floor(usable / rate))
    left = usable
    fitted: list[Group] = []
    skipped: list[Group] = []
    for g in groups:
        cost = sum(credits(a.chars, rate) for a in g.assets)
        if cost <= left:
            fitted.append(g)
            left -= cost
        else:
            skipped.append(g)
    return Fit(rate, usable, max_chars, fitted, skipped)


def rates_for(config: dict[str, Any], override: float | None) -> tuple[list[float], bool]:
    """(rates to report, verified?)."""
    if override:
        return [override], False
    verified = config.get("credits_per_char")
    if isinstance(verified, (int, float)) and verified > 0:
        return [float(verified)], True
    return [float(r) for r in (config.get("planning_rates") or [1.0])], False


def build_manifest(
    groups: list[Group], config: dict[str, Any], ledger: Ledger, checks: dict[str, Any] | None = None
) -> dict[str, Any]:
    checks = checks or {}
    rate = config.get("credits_per_char")
    assets = []
    for g in groups:
        for a in g.assets:
            payload = request_payload(a, config)
            digest = canonical_digest(payload) if payload else None
            hit = ledger.generated_for(digest) if digest else None
            check = checks.get(a.asset_id) if hit else None
            if check and check.get("digest") != digest:
                check = None
            assets.append({
                "schema_version": 1,
                "asset_id": a.asset_id,
                "priority": a.priority,
                "category": a.category,
                "lesson_id": g.group_id,
                "problem_id": g.problem_id,
                "order": a.order,
                "speaker_role": a.speaker_role,
                "display_text": a.display_text,
                "spoken_text": a.spoken_text,
                "note": a.note,
                "chars": a.chars,
                "code_snapshot_id": None,
                "voice_id": voice_for(config, a.speaker_role),
                "model_id": config.get("model_id"),
                "output_format": config.get("output_format"),
                "voice_settings": config.get("voice_settings") or {},
                "request_digest": digest,
                "path": hit.get("path") if hit else None,
                "file_sha256": hit.get("sha256") if hit else None,
                "duration_ms": check.get("duration_ms") if check else None,
                "estimated_credits": credits(a.chars, float(rate)) if isinstance(rate, (int, float)) and rate > 0
                else None,
                "actual_credits": hit.get("actual_credits") if hit else None,
                "status": ("validated" if check and check.get("ok") else "generated") if hit else ("reviewed" if g.approved else "draft"),
                "review_status": g.review_status,
                "generated_at_utc": hit.get("ts") if hit else None,
                "rights_status": "verify-before-redistribution",
            })
    return {"schema_version": 1, "generated_by": "tools/audio/plan.py", "asset_count": len(assets),
            "assets": assets}


def write_manifest(manifest: dict[str, Any], path: Path = MANIFEST_PATH) -> None:
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def report(groups: list[Group], config: dict[str, Any], args: argparse.Namespace, ledger: Ledger,
           out: Callable[[str], None] = print) -> None:
    rates, verified = rates_for(config, args.rate)
    out("ThinkTrace audio plan (dry run: no network, nothing billed)")
    out(f"rates: {', '.join(str(r) for r in rates)} credits/char "
        + ("(verified in config)" if verified else "(UNVERIFIED planning rates)"))
    head = f"{'group':<34}{'pri':<5}{'review':<10}{'clips':>6}{'chars':>8}" + "".join(f"{'@' + str(r):>9}" for r in rates)
    out(head)
    out("-" * len(head))
    totals: dict[str, list[int]] = {}
    for g in groups:
        out(f"{g.group_id:<34}{g.priority:<5}{g.review_status:<10}{len(g.assets):>6}{g.chars:>8}"
            + "".join(f"{sum(credits(a.chars, r) for a in g.assets):>9}" for r in rates))
        t = totals.setdefault(g.priority, [0, 0] + [0] * len(rates))
        t[0] += len(g.assets)
        t[1] += g.chars
        for i, r in enumerate(rates):
            t[2 + i] += sum(credits(a.chars, r) for a in g.assets)
    out("-" * len(head))
    grand = [sum(col) for col in zip(*totals.values(), strict=True)] if totals else [0, 0] + [0] * len(rates)
    for pri, t in sorted(totals.items()):
        out(f"{pri + ' subtotal':<49}{t[0]:>6}{t[1]:>8}" + "".join(f"{c:>9}" for c in t[2:]))
    out(f"{'TOTAL':<49}{grand[0]:>6}{grand[1]:>8}" + "".join(f"{c:>9}" for c in grand[2:]))
    out("credits are rounded up per clip (conservative)")
    words = sum(len(a.spoken_text.split()) for g in groups for a in g.assets)
    out(f"approx audio: {words} words ~ {words / 150:.0f} min at 150 wpm (estimate, not measured)")
    spent = ledger.spent()
    out(f"ledger: {spent:.0f} credits recorded as spent/possibly spent; unresolved attempts: {len(ledger.unresolved())}")

    if args.balance is not None:
        out("")
        out(f"budget: balance {args.balance:.0f}, reserve {args.reserve_percent:.0f}%, "
            f"committed {args.committed + spent:.0f} (incl. ledger)")
        for r in rates:
            fit = fit_groups(groups, r, args.balance, args.reserve_percent, args.committed + spent)
            out(f"  at {r} cr/char: usable {fit.usable:.0f} cr = max {fit.max_chars} chars; "
                f"fits {len(fit.fitted)}/{len(groups)} groups, {fit.fitted_credits} cr")
            for g in fit.skipped:
                out(f"    skipped whole group: {g.group_id} ({g.chars} chars)")
        out("  suggested cap = the 'fits ... cr' figure at the verified rate. You choose the real cap.")

    blockers = execution_blockers(config, groups)
    unapproved = [g.group_id for g in groups if not g.approved]
    out("")
    out("before any paid run:")
    for b in blockers:
        out(f"  - {b}")
    if unapproved:
        out(f"  - {len(unapproved)} group(s) not approved: {', '.join(unapproved)}")
    if not blockers and not unapproved:
        out("  - none from config/scripts; you still need to approve a --max-credits cap")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--balance", type=float, help="remaining credits, as read from the ElevenLabs account")
    ap.add_argument("--reserve-percent", type=float, default=20.0)
    ap.add_argument("--committed", type=float, default=0.0, help="credits already promised elsewhere")
    ap.add_argument("--rate", type=float, help="override credits/char for this report only")
    ap.add_argument("--priority", choices=["P0", "P1", "P2"])
    ap.add_argument("--write-manifest", action="store_true", help=f"write {MANIFEST_PATH.relative_to(REPO_ROOT)}")
    ap.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER)
    args = ap.parse_args(argv)
    if args.balance is not None and args.balance < 0:
        ap.error("--balance must be >= 0")
    config = load_config()
    try:
        groups = load_groups(max_chars=int(config.get("max_chars_per_request", 2500)))
    except ScriptError as exc:
        print(f"script validation failed:\n{exc}", file=sys.stderr)
        return 2
    if args.priority:
        groups = [g for g in groups if g.priority == args.priority]
    ledger = Ledger(args.ledger)
    report(groups, config, args, ledger)
    if args.write_manifest:
        checks = json.loads(CHECKS_PATH.read_text(encoding="utf-8")) if CHECKS_PATH.is_file() else {}
        write_manifest(build_manifest(groups, config, ledger, checks))
        print(f"\nwrote {MANIFEST_PATH.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
