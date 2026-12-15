"""Register a clip generated through the ElevenLabs MCP in the ledger. No network.

The MCP (creative_generate_speech) generates on the ElevenLabs side; this command
takes the downloaded take, checks it, stores it under private/audio/ with the same
name the API path would use, and appends ledger entries so caching, validation,
manifest and pack treat it like any other clip.

    uv run python -m tools.audio.record_mcp --asset-id sfm-recover-01 --file ~/Downloads/take1.mp3 \
        --flow-id F --node-id N --credits 37.99

--credits is the MCP-reported cost for the whole generation (all takes); omit it if unknown (stays null).
"""

from __future__ import annotations

import argparse
import math
import os
import shutil
import sys
import uuid
from pathlib import Path
from typing import Any

from .audiofile import ffprobe_duration_ms, looks_like_mp3, sha256_file
from .ledger import Ledger
from .scripts import REPO_ROOT, Asset, Group, ScriptError, canonical_digest, load_config, load_groups, request_payload

DEFAULT_LEDGER = REPO_ROOT / "private" / "ledger.jsonl"
DEFAULT_OUT = REPO_ROOT / "private" / "audio"


class RecordError(ValueError):
    pass


def find_asset(groups: list[Group], asset_id: str) -> tuple[Group, Asset]:
    for g in groups:
        for a in g.assets:
            if a.asset_id == asset_id:
                return g, a
    raise RecordError(f"unknown asset id {asset_id!r}")


def record(
    *,
    asset_id: str,
    file: Path,
    groups: list[Group],
    config: dict[str, Any],
    ledger: Ledger,
    out_dir: Path,
    flow_id: str | None = None,
    node_id: str | None = None,
    take: int = 1,
    credits: float | None = None,
    replace: bool = False,
) -> dict[str, Any]:
    group, asset = find_asset(groups, asset_id)
    if not group.approved:
        raise RecordError(f"group {group.group_id!r} is {group.review_status}, not approved")
    payload = request_payload(asset, config)
    if payload is None:
        raise RecordError("config is missing model_id or the voice for this role")
    digest = canonical_digest(payload)
    if ledger.generated_for(digest) and not replace:
        raise RecordError(f"{asset_id} already has a generated clip for this exact request (use --replace)")
    if not file.is_file():
        raise RecordError(f"no such file: {file}")
    data_head = file.read_bytes()[:16]
    if not looks_like_mp3(data_head):
        raise RecordError(f"{file.name} is not an MP3")
    duration = ffprobe_duration_ms(file)
    if duration is not None and duration <= 0:
        raise RecordError(f"{file.name} has zero duration")

    rate = config.get("credits_per_char")
    estimate = math.ceil(asset.chars * float(rate)) if isinstance(rate, (int, float)) and rate > 0 else None
    out_dir.mkdir(parents=True, exist_ok=True)
    final = out_dir / f"{asset.asset_id}.{digest[:12]}.mp3"
    tmp = final.with_suffix(".mp3.tmp")
    shutil.copyfile(file, tmp)
    with tmp.open("rb") as fh:
        os.fsync(fh.fileno())
    os.replace(tmp, final)
    try:
        rel = str(final.relative_to(REPO_ROOT))
    except ValueError:
        rel = str(final)
    open_attempt = next((rec[0] for rec in ledger.attempts()
                         if rec[-1].get("event") == "reserved" and rec[0].get("asset_id") == asset.asset_id
                         and rec[0].get("digest") == digest), None)
    if open_attempt is not None:  # reserved before the paid call (expansion gate --reserve)
        base = dict(attempt_id=open_attempt["attempt_id"], asset_id=asset.asset_id, digest=digest)
    else:
        base = dict(attempt_id=uuid.uuid4().hex, asset_id=asset.asset_id, digest=digest)
        ledger.append(event="reserved", estimated_credits=estimate, chars=asset.chars,
                      model_id=payload["model_id"], voice_id=payload["voice_id"], channel="mcp", **base)
    return ledger.append(event="generated", channel="mcp", flow_id=flow_id, node_id=node_id, take=take,
                         actual_credits=credits, path=rel, sha256=sha256_file(final), bytes=final.stat().st_size,
                         duration_ms=duration, **base)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--asset-id", required=True)
    ap.add_argument("--file", type=Path, required=True)
    ap.add_argument("--flow-id")
    ap.add_argument("--node-id")
    ap.add_argument("--take", type=int, default=1)
    ap.add_argument("--credits", type=float)
    ap.add_argument("--replace", action="store_true")
    ap.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER)
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args(argv)
    config = load_config()
    try:
        groups = load_groups(max_chars=int(config.get("max_chars_per_request", 2500)))
        entry = record(asset_id=args.asset_id, file=args.file.expanduser(), groups=groups, config=config,
                       ledger=Ledger(args.ledger), out_dir=args.out_dir, flow_id=args.flow_id, node_id=args.node_id,
                       take=args.take, credits=args.credits, replace=args.replace)
    except (ScriptError, RecordError, ValueError) as exc:
        print(f"FAIL {exc}", file=sys.stderr)
        return 1
    print(f"recorded {args.asset_id} -> {entry['path']} ({entry['duration_ms']} ms)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
