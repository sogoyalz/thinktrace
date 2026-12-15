"""Technical health check for every generated clip in the manifest.

    uv run python -m tools.audio.health            # check all validated clips, write private/review/health.json
    uv run python -m tools.audio.health --limit 20 # quick sample

Each unique file is fully decoded with ffmpeg and measured: decode errors, duration, loudness and
silences. Results are compared with the manifest (file present, hash, duration) and with the text
(speaking rate). This proves a file plays and is plausibly the right length; it does not prove the
words are right. That still needs a listening review (tools.audio.review).

Hard failures (exit 1): missing file, hash mismatch, decode error, unreadable duration.
Warnings: duration drift, unusual speaking rate, long pauses, long leading or trailing silence,
very quiet audio, one file shared by clips with different text.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from .scripts import REPO_ROOT

MANIFEST = REPO_ROOT / "content" / "audio" / "manifest.json"
OUT = REPO_ROOT / "private" / "review" / "health.json"

SILENCE_DB = -45
SILENCE_MIN_S = 0.8
LIMITS = {
    "duration_drift_s": 0.3,
    "min_chars_per_s": 7.0,
    "max_chars_per_s": 24.0,
    "max_pause_s": 2.5,
    "max_edge_silence_s": 1.5,
    "min_mean_db": -35.0,
}
HARD = {"missing", "hash-mismatch", "decode-error", "no-duration"}

START_RE = re.compile(r"silence_start: (-?[\d.]+)")
END_RE = re.compile(r"silence_end: (-?[\d.]+)")
MEAN_RE = re.compile(r"mean_volume: (-?[\d.]+) dB")
MAX_RE = re.compile(r"max_volume: (-?[\d.]+) dB")
INFO_PREFIXES = ("[silencedetect", "[Parsed_", "[out#", "[aist#", "[ain#", "size=", "video:", "Input #", "Output #",
                 "Stream", "Duration:", "Metadata:", "encoder", "Press [q]", "  ", "Stream mapping")


@dataclass
class Measure:
    duration_s: float | None = None
    mean_db: float | None = None
    max_db: float | None = None
    silences: list[tuple[float, float]] = field(default_factory=list)
    decode_errors: list[str] = field(default_factory=list)


def parse_ffmpeg(stderr: str, duration_s: float | None) -> Measure:
    """Pull silences, loudness and error lines out of ffmpeg's silencedetect + volumedetect log."""
    m = Measure(duration_s=duration_s)
    start: float | None = None
    for line in stderr.splitlines():
        if (s := START_RE.search(line)):
            start = max(0.0, float(s.group(1)))
        elif (e := END_RE.search(line)) and start is not None:
            m.silences.append((start, float(e.group(1))))
            start = None
        elif (v := MEAN_RE.search(line)):
            m.mean_db = float(v.group(1))
        elif (v := MAX_RE.search(line)):
            m.max_db = float(v.group(1))
        elif line.strip() and not line.startswith(INFO_PREFIXES) and re.search(r"error|invalid|corrupt", line, re.I):
            m.decode_errors.append(line.strip())
    if start is not None and duration_s is not None:  # silence that runs to the end of the file
        m.silences.append((start, duration_s))
    return m


def measure(path: Path) -> Measure:
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
        capture_output=True, text=True, check=False)
    try:
        duration: float | None = float(probe.stdout.strip())
    except ValueError:
        duration = None
    run = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af",
         f"silencedetect=noise={SILENCE_DB}dB:d={SILENCE_MIN_S},volumedetect", "-f", "null", "-"],
        capture_output=True, text=True, check=False)
    m = parse_ffmpeg(run.stderr, duration)
    if run.returncode != 0:
        m.decode_errors.append(f"ffmpeg exit {run.returncode}")
    if probe.returncode != 0 and probe.stderr.strip():
        m.decode_errors.append(probe.stderr.strip().splitlines()[0])
    return m


def judge(asset: dict[str, Any], m: Measure) -> list[str]:
    """Flags for one clip, given its manifest entry and the measured file."""
    flags: list[str] = []
    if m.decode_errors:
        flags.append("decode-error")
    if not m.duration_s:
        flags.append("no-duration")
        return flags
    dur = m.duration_s
    if asset.get("duration_ms") and abs(dur - asset["duration_ms"] / 1000) > LIMITS["duration_drift_s"]:
        flags.append("duration-drift")
    edge = LIMITS["max_edge_silence_s"]
    speech = dur
    for s, e in m.silences:
        length = e - s
        if s <= 0.05:
            if length > edge:
                flags.append("long-leading-silence")
        elif e >= dur - 0.05:
            if length > edge:
                flags.append("long-trailing-silence")
        elif length > LIMITS["max_pause_s"]:
            flags.append("long-pause")
        speech -= length
    rate = len(asset.get("spoken_text", "")) / max(dur, 0.1)
    if rate < LIMITS["min_chars_per_s"]:
        flags.append("slow-for-text")
    if rate > LIMITS["max_chars_per_s"]:
        flags.append("fast-for-text")
    if speech < 0.5 * dur:
        flags.append("mostly-silent")
    if m.mean_db is not None and m.mean_db < LIMITS["min_mean_db"]:
        flags.append("quiet")
    return sorted(set(flags))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(assets: list[dict[str, Any]], root: Path = REPO_ROOT, workers: int = 8) -> list[dict[str, Any]]:
    by_path: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for a in assets:
        by_path[a["path"]].append(a)

    def one(rel: str) -> tuple[str, Measure | None, str | None]:
        p = root / rel
        if not p.is_file():
            return rel, None, None
        return rel, measure(p), sha256(p)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        measured = list(pool.map(one, sorted(by_path)))
    rows: list[dict[str, Any]] = []
    for rel, m, digest in measured:
        group = by_path[rel]
        texts = {a.get("spoken_text", "") for a in group}
        for a in group:
            if m is None:
                flags = ["missing"]
            else:
                flags = judge(a, m)
                if a.get("file_sha256") and digest != a["file_sha256"]:
                    flags.append("hash-mismatch")
                if len(texts) > 1:
                    flags.append("shared-file-different-text")
            rows.append({
                "asset_id": a["asset_id"], "path": rel, "category": a.get("category"),
                "speaker_role": a.get("speaker_role"), "chars": len(a.get("spoken_text", "")),
                "flags": sorted(set(flags)),
                "measure": None if m is None else {k: v for k, v in asdict(m).items() if k != "decode_errors"}
                | {"decode_errors": m.decode_errors[:3]},
            })
    return rows


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    counts: dict[str, int] = defaultdict(int)
    for r in rows:
        for f in r["flags"]:
            counts[f] += 1
    hard = [r["asset_id"] for r in rows if HARD & set(r["flags"])]
    return {"clips": len(rows), "files": len({r["path"] for r in rows}),
            "clean": sum(1 for r in rows if not r["flags"]), "flag_counts": dict(sorted(counts.items())),
            "hard_failures": hard, "limits": LIMITS}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--manifest", type=Path, default=MANIFEST)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--limit", type=int)
    args = ap.parse_args(argv)
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        print("ffmpeg and ffprobe are required")
        return 2
    manifest = json.loads(args.manifest.read_text())
    assets = [a for a in manifest["assets"] if a.get("status") == "validated" and a.get("path")]
    if args.limit:
        assets = assets[: args.limit]
    rows = check(assets)
    summary = summarize(rows)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps({"summary": summary, "clips": rows}, indent=1) + "\n")
    print(f"clips {summary['clips']}  files {summary['files']}  clean {summary['clean']}")
    for flag, n in summary["flag_counts"].items():
        print(f"  {flag:<30}{n:>6}")
    print(f"hard failures: {len(summary['hard_failures'])}  (details in {args.out.relative_to(REPO_ROOT)})")
    return 1 if summary["hard_failures"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
