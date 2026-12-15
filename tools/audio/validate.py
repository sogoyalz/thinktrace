"""Validate authored scripts and, optionally, generated audio files. No network.

    uv run python -m tools.audio.validate --scripts-only
    uv run python -m tools.audio.validate --assets            # checks files in the ledger
    uv run python -m tools.audio.validate --assets --full     # probe every file again

--assets writes private/asset_checks.json (durations, checksums) for the manifest.
Automated checks cannot confirm pronunciation or meaning: listen to every P0 clip.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .audiofile import ffprobe_duration_ms, looks_like_mp3, sha256_file
from .ledger import Ledger
from .scripts import (
    REPO_ROOT,
    Group,
    ScriptError,
    canonical_digest,
    load_config,
    load_groups,
    request_payload,
)

PROBLEMS_DIR = REPO_ROOT / "content" / "problems"
DEFAULT_LEDGER = REPO_ROOT / "private" / "ledger.jsonl"
CHECKS_PATH = REPO_ROOT / "private" / "asset_checks.json"
# Plausible speech pace window, ms per word. Outside it the clip is flagged, not rejected.
MS_PER_WORD = (150, 1000)


def check_scripts(groups: list[Group], problems_dir: Path = PROBLEMS_DIR) -> list[str]:
    """Cross-reference checks beyond per-file schema validation."""
    errors = []
    for g in groups:
        if g.problem_id is not None and not (problems_dir / g.problem_id / "problem.json").is_file():
            errors.append(f"{g.group_id}: problem_id {g.problem_id!r} has no content/problems/{g.problem_id}/problem.json")
        if g.category in {"worked-interview", "contrast-interview"} and g.problem_id is None:
            errors.append(f"{g.group_id}: interview groups need a problem_id")
        roles = {a.speaker_role for a in g.assets}
        if g.category in {"worked-interview", "contrast-interview"} and roles != {"interviewer", "candidate"}:
            errors.append(f"{g.group_id}: interview needs interviewer and candidate turns, has {sorted(roles)}")
    return errors


def check_assets(groups: list[Group], config: dict[str, Any], ledger: Ledger,
                 previous: dict[str, Any] | None = None) -> tuple[dict[str, Any], list[str]]:
    """Verify every generated file for the current request digests.

    previous: an earlier asset_checks.json. Its ffprobe duration is reused when the file's
    sha256 is unchanged, so only new or changed files are probed again. Existence, checksum
    and header checks always run.
    """
    known: dict[str, int] = {}
    for prev in (previous or {}).values():
        if isinstance(prev, dict) and prev.get("sha256") and isinstance(prev.get("duration_ms"), int):
            known[prev["sha256"]] = prev["duration_ms"]
    checks: dict[str, Any] = {}
    problems: list[str] = []
    have_ffprobe = True
    for g in groups:
        for a in g.assets:
            payload = request_payload(a, config)
            if payload is None:
                continue
            digest = canonical_digest(payload)
            hit = ledger.generated_for(digest)
            if not hit:
                continue
            path = REPO_ROOT / hit["path"]
            rec: dict[str, Any] = {"digest": digest, "path": hit["path"], "ok": False, "flags": []}
            checks[a.asset_id] = rec
            if not path.is_file():
                problems.append(f"{a.asset_id}: file missing: {hit['path']}")
                continue
            sha = sha256_file(path)
            rec["sha256"] = sha
            if sha != hit.get("sha256"):
                problems.append(f"{a.asset_id}: checksum differs from ledger")
                continue
            if not looks_like_mp3(path.read_bytes()[:4]):
                problems.append(f"{a.asset_id}: not an MP3 header")
                continue
            duration: int | None
            if sha in known:
                duration = known[sha]
            else:
                try:
                    duration = ffprobe_duration_ms(path)
                except (ValueError, OSError) as exc:
                    problems.append(f"{a.asset_id}: {exc}")
                    continue
            if duration is None:
                have_ffprobe = False
            else:
                rec["duration_ms"] = duration
                if duration <= 0:
                    problems.append(f"{a.asset_id}: zero duration")
                    continue
                per_word = duration / max(1, len(a.spoken_text.split()))
                if not MS_PER_WORD[0] <= per_word <= MS_PER_WORD[1]:
                    rec["flags"].append(f"unusual pace {per_word:.0f} ms/word; listen to it")
            rec["ok"] = True
    if not have_ffprobe:
        problems.append("ffprobe not found: durations unchecked (install ffmpeg)")
    return checks, problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--scripts-only", action="store_true")
    mode.add_argument("--assets", action="store_true")
    ap.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER)
    ap.add_argument("--full", action="store_true",
                    help="with --assets: probe every file again instead of reusing durations by sha256")
    args = ap.parse_args(argv)
    config = load_config()
    try:
        groups = load_groups(max_chars=int(config.get("max_chars_per_request", 2500)))
    except ScriptError as exc:
        print(f"FAIL script validation:\n{exc}", file=sys.stderr)
        return 1
    errors = check_scripts(groups)
    for e in errors:
        print(f"FAIL {e}", file=sys.stderr)
    n = sum(len(g.assets) for g in groups)
    print(f"scripts: {len(groups)} groups, {n} clips, {sum(g.chars for g in groups)} spoken chars, "
          f"{sum(g.approved for g in groups)} approved")
    if errors:
        return 1
    if args.assets:
        previous: dict[str, Any] = {}
        if CHECKS_PATH.is_file() and not args.full:
            try:
                previous = json.loads(CHECKS_PATH.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                previous = {}
        checks, problems = check_assets(groups, config, Ledger(args.ledger), previous)
        CHECKS_PATH.parent.mkdir(parents=True, exist_ok=True)
        CHECKS_PATH.write_text(json.dumps(checks, indent=2) + "\n", encoding="utf-8")
        ok = sum(1 for c in checks.values() if c["ok"])
        print(f"assets: {ok}/{len(checks)} generated files pass; {n - len(checks)} clips not generated")
        for c_id, c in checks.items():
            for f in c["flags"]:
                print(f"  flag {c_id}: {f}")
        for p in problems:
            print(f"FAIL {p}", file=sys.stderr)
        return 1 if problems else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
