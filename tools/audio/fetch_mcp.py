"""Download a batch of MCP takes and register take 1 of each in the ledger.

    uv run python -m tools.audio.fetch_mcp --flow-id F --batch private/incoming/batch-01.json

Batch file: [{"asset_id": "...", "node_id": "...", "credits": 76, "urls": ["https://...take1", "https://...take2"]}]
Only https URLs on elevenlabsusercontent.com are fetched. Assets already registered for the
current request digest are skipped, so a batch can be re-run safely.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from .ledger import Ledger
from .record_mcp import DEFAULT_LEDGER, DEFAULT_OUT, RecordError, find_asset, record
from .scripts import REPO_ROOT, canonical_digest, load_config, load_groups, request_payload

ALLOWED_HOST = "elevenlabsusercontent.com"
MAX_BYTES = 20_000_000
INCOMING = REPO_ROOT / "private" / "incoming"


def check_url(url: str) -> None:
    u = urllib.parse.urlparse(url)
    if u.scheme != "https" or u.hostname != ALLOWED_HOST:
        raise RecordError(f"refusing to download from {u.scheme}://{u.hostname}")


def download(url: str, dest: Path, timeout: float = 60.0) -> None:
    check_url(url)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=timeout) as resp:  # noqa: S310 (scheme/host checked)
        data = resp.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise RecordError(f"{dest.name}: download exceeds {MAX_BYTES} bytes")
    tmp = dest.with_suffix(".tmp")
    tmp.write_bytes(data)
    tmp.replace(dest)


def run_batch(items: list[dict[str, Any]], flow_id: str, ledger_path: Path, out_dir: Path,
              incoming: Path = INCOMING, fetch: Any = download) -> list[str]:
    config = load_config()
    groups = load_groups(max_chars=int(config.get("max_chars_per_request", 2500)))
    problems: list[str] = []
    for item in items:
        aid = item["asset_id"]
        try:
            _, asset = find_asset(groups, aid)
            payload = request_payload(asset, config)
            ledger = Ledger(ledger_path)
            if payload and ledger.generated_for(canonical_digest(payload)):
                print(f"skip {aid}: already registered")
                continue
            takes = []
            for n, url in enumerate(item["urls"], 1):
                dest = incoming / aid / f"take{n}.mp3"
                fetch(url, dest)
                takes.append(dest)
            entry = record(asset_id=aid, file=takes[0], groups=groups, config=config, ledger=ledger,
                           out_dir=out_dir, flow_id=flow_id, node_id=item.get("node_id"), take=1,
                           credits=item.get("credits"))
            print(f"ok {aid} ({entry['duration_ms']} ms, {len(takes)} takes)")
        except (RecordError, OSError, ValueError, KeyError) as exc:
            problems.append(f"{aid}: {exc}")
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--flow-id", required=True)
    ap.add_argument("--batch", type=Path, required=True)
    ap.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER)
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args(argv)
    problems = run_batch(json.loads(args.batch.read_text()), args.flow_id, args.ledger, args.out_dir)
    for p in problems:
        print(f"FAIL {p}", file=sys.stderr)
    print(f"ledger spent: {Ledger(args.ledger).spent():.0f} credits")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
