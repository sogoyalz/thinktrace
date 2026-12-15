"""Audio inventory audit: reconcile every audio file on disk with the manifest and the ledger.

    uv run python scripts/audit/inventory.py          # writes private/audit/inventory.json

Read-only. It scans the repository and private/ (except private/backups, checked separately),
hashes every audio file, and reconciles files, manifest entries and ledger events.
"""

from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
AUDIO_EXT = {".mp3", ".wav", ".m4a", ".ogg", ".flac", ".aac", ".part", ".tmp", ".download"}
SKIP = {"node_modules", ".git", ".venv", "backups"}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def scan() -> list[dict[str, Any]]:
    out = []
    for p in ROOT.rglob("*"):
        if any(part in SKIP for part in p.relative_to(ROOT).parts):
            continue
        if p.is_file() and p.suffix.lower() in AUDIO_EXT:
            rel = str(p.relative_to(ROOT))
            parts = rel.split("/")
            area = "/".join(parts[:2]) if parts[0] == "private" else parts[0]
            out.append({"path": rel, "area": area, "bytes": p.stat().st_size, "sha256": sha(p) if p.stat().st_size else None})
    return out


def main() -> int:
    manifest = json.loads((ROOT / "content/audio/manifest.json").read_text())["assets"]
    ledger = [json.loads(line) for line in (ROOT / "private/ledger.jsonl").read_text().splitlines() if line.strip()]
    files = scan()
    by_path = {f["path"]: f for f in files}
    by_sha: dict[str, list[str]] = defaultdict(list)
    for f in files:
        if f["sha256"]:
            by_sha[f["sha256"]].append(f["path"])

    canonical = [f for f in files if f["area"] == "private/audio"]
    canon_sha: dict[str, list[str]] = defaultdict(list)
    for f in canonical:
        canon_sha[f["sha256"]].append(f["path"])

    validated = [a for a in manifest if a.get("status") == "validated"]
    queued = [a for a in manifest if a.get("status") != "validated"]
    referenced = {a["path"] for a in validated if a.get("path")}
    path_users: dict[str, list[str]] = defaultdict(list)
    for a in validated:
        path_users[a["path"]].append(a["asset_id"])

    problems: dict[str, list[Any]] = defaultdict(list)
    for a in validated:
        f = by_path.get(a.get("path", ""))
        if f is None:
            problems["validated_but_file_missing"].append(a["asset_id"])
        elif f["sha256"] != a.get("file_sha256"):
            problems["manifest_sha_mismatch"].append(a["asset_id"])
    for a in queued:
        if a.get("path") and a["path"] in by_path:
            problems["queued_but_file_exists"].append(a["asset_id"])
    orphans = sorted(f["path"] for f in canonical if f["path"] not in referenced)
    problems["orphan_files_in_private_audio"] = orphans
    problems["identical_bytes_different_files_in_private_audio"] = sorted(
        [paths for paths in canon_sha.values() if len(paths) > 1])
    problems["empty_files"] = sorted(f["path"] for f in files if not f["bytes"])
    problems["partial_or_temp_files"] = sorted(
        f["path"] for f in files if Path(f["path"]).suffix.lower() in {".part", ".tmp", ".download"})

    # staging copies under private/incoming: do they all match a canonical file?
    staging = [f for f in files if f["area"].startswith("private/incoming")]
    stage_no_canon = sorted(f["path"] for f in staging if f["sha256"] not in canon_sha)
    problems["staging_copy_without_canonical_file"] = stage_no_canon

    # ledger reconciliation
    ev = Counter(e["event"] for e in ledger)
    gen = [e for e in ledger if e["event"] == "generated"]
    gen_by_asset: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for e in gen:
        gen_by_asset[e["asset_id"]].append(e)
    multi = {k: len(v) for k, v in gen_by_asset.items() if len(v) > 1}
    attempts: dict[str, list[str]] = defaultdict(list)
    for e in ledger:
        attempts[e["attempt_id"]].append(e["event"])
    open_res = [k for k, v in attempts.items() if "reserved" in v and not ({"generated", "cancelled", "failed"} & set(v))]
    gen_paths = {e.get("path") for e in gen}
    owners = {a["asset_id"] for a in validated if a["path"].split("/")[-1].split(".")[0] == a["asset_id"]}
    problems["validated_owner_without_generated_event"] = sorted(
        a for a in owners if a not in gen_by_asset)
    problems["generated_event_file_not_on_disk"] = sorted(
        e["asset_id"] for e in gen if e.get("path") and e["path"] not in by_path)
    problems["generated_event_sha_differs_from_disk"] = sorted(
        e["asset_id"] for e in gen if e.get("path") in by_path and e.get("sha256") and by_path[e["path"]]["sha256"] != e["sha256"])
    problems["canonical_file_without_generated_event"] = sorted(f["path"] for f in canonical if f["path"] not in gen_paths)

    credits_generated = sum(float(e.get("actual_credits") or 0) for e in gen)
    credits_multi_take = sum(float(e.get("actual_credits") or 0) for k in multi for e in gen_by_asset[k][1:])

    summary = {
        "audio_files_scanned_excluding_backups": len(files),
        "by_area": dict(Counter(f["area"] for f in files)),
        "unique_audio_byte_contents": len(by_sha),
        "canonical_files_private_audio": len(canonical),
        "canonical_unique_contents": len(canon_sha),
        "manifest_assets": len(manifest),
        "manifest_validated": len(validated),
        "manifest_queued": len(queued),
        "manifest_status_counts": dict(Counter(a.get("status") for a in manifest)),
        "distinct_files_referenced": len(referenced),
        "files_shared_by_several_clips": sum(1 for v in path_users.values() if len(v) > 1),
        "clips_reusing_another_clips_file": sum(len(v) - 1 for v in path_users.values() if len(v) > 1),
        "ledger_events": dict(ev),
        "ledger_generated_events": len(gen),
        "ledger_assets_with_more_than_one_generated_event": multi,
        "ledger_credits_on_generated_events": credits_generated,
        "ledger_credits_on_extra_takes": credits_multi_take,
        "ledger_open_reservations": open_res,
        "problem_counts": {k: len(v) for k, v in problems.items()},
    }
    out = {"summary": summary, "problems": problems, "files": files,
           "shared_files": {p: u for p, u in path_users.items() if len(u) > 1}}
    dest = ROOT / "private/audit/inventory.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=1) + "\n")
    json.dump(summary, sys.stdout, indent=1)
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
