"""Technical health check for every generated clip in the manifest.

    uv run python -m tools.audio.health            # check all validated clips, write private/review/health.json
    uv run python -m tools.audio.health --limit 20 # quick sample

Each unique file is fully decoded with ffmpeg and measured: decode errors, duration, loudness and
silences. Results are compared with the manifest (file present, hash, duration) and with the text
(speaking rate). This proves a file plays and is plausibly the right length; it does not prove the
words are right. That still needs a listening review (tools.audio.review).

Hard failures (exit 1): missing or empty file, hash mismatch, decode error, unreadable duration,
wrong format (not mono 44.1 kHz mp3), bad file name, audio file not referenced by the manifest.
Warnings: duration drift, unusual speaking rate, long pauses, long leading or trailing silence,
very quiet audio, possible clipping, one file shared by clips with different text.

Measurements are cached by file hash in --cache (with CHECK_VERSION), so unchanged files are not
decoded again; --full ignores the cache.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from .scripts import REPO_ROOT

MANIFEST = REPO_ROOT / "content" / "audio" / "manifest.json"
OUT = REPO_ROOT / "private" / "review" / "health.json"
CACHE = REPO_ROOT / "docs" / "automation" / "AUDIO_VALIDATION_MANIFEST.json"
AUDIO_DIR = REPO_ROOT / "private" / "audio"
CHECK_VERSION = 2
FORMAT = {"codec": "mp3", "sample_rate": 44100, "channels": 1}

SILENCE_DB = -45
SILENCE_MIN_S = 0.8
LIMITS = {
    "duration_drift_s": 0.3,
    "min_chars_per_s": 7.0,
    "max_chars_per_s": 24.0,
    "max_pause_s": 2.5,
    "max_edge_silence_s": 1.5,
    "min_mean_db": -35.0,
    "clip_db": -0.1,
}
HARD = {"missing", "empty", "hash-mismatch", "decode-error", "no-duration", "wrong-format", "bad-name", "orphan-file"}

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
    codec: str | None = None
    sample_rate: int | None = None
    channels: int | None = None
    bit_rate: int | None = None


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


def probe(path: Path) -> tuple[dict[str, Any], str]:
    run = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_name,sample_rate,channels,bit_rate:format=duration", "-of", "json", str(path)],
        capture_output=True, text=True, check=False)
    try:
        return json.loads(run.stdout or "{}"), run.stderr.strip()
    except json.JSONDecodeError:
        return {}, run.stderr.strip() or "ffprobe output unreadable"


def measure(path: Path) -> Measure:
    info, probe_err = probe(path)
    try:
        duration: float | None = float(info["format"]["duration"])
    except (KeyError, TypeError, ValueError):
        duration = None
    run = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af",
         f"silencedetect=noise={SILENCE_DB}dB:d={SILENCE_MIN_S},volumedetect", "-f", "null", "-"],
        capture_output=True, text=True, check=False)
    m = parse_ffmpeg(run.stderr, duration)
    stream = (info.get("streams") or [{}])[0]
    m.codec = stream.get("codec_name")
    m.sample_rate = int(stream["sample_rate"]) if stream.get("sample_rate") else None
    m.channels = stream.get("channels")
    m.bit_rate = int(stream["bit_rate"]) if stream.get("bit_rate") else None
    if run.returncode != 0:
        m.decode_errors.append(f"ffmpeg exit {run.returncode}")
    if probe_err:
        m.decode_errors.append(probe_err.splitlines()[0])
    return m


def judge(asset: dict[str, Any], m: Measure) -> list[str]:
    """Flags for one clip, given its manifest entry and the measured file."""
    flags: list[str] = []
    if m.decode_errors:
        flags.append("decode-error")
    if m.codec is not None and (m.codec, m.sample_rate, m.channels) != tuple(FORMAT.values()):
        flags.append("wrong-format")
    if m.max_db is not None and m.max_db >= LIMITS["clip_db"]:
        flags.append("possible-clipping")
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


def name_ok(asset: dict[str, Any], digests: dict[str, str]) -> bool:
    """Files are named <owner asset id>.<first 12 of the request digest>.mp3; a reused file keeps its
    owner's name, and the owner must be a manifest clip with the same request digest."""
    m = re.fullmatch(r"private/audio/([a-z0-9-]+)\.([0-9a-f]{12})\.mp3", asset.get("path", ""))
    digest = str(asset.get("request_digest", ""))
    if m is None:
        return False
    return m.group(2) == digest[:12] and digests.get(m.group(1), "")[:12] == digest[:12]


def check(assets: list[dict[str, Any]], root: Path = REPO_ROOT, workers: int = 8,
          cache: dict[str, Any] | None = None, digests: dict[str, str] | None = None) -> list[dict[str, Any]]:
    """Measure every referenced file once (reusing cache entries by sha256) and judge every clip."""
    cache = {} if cache is None else cache
    by_path: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for a in assets:
        by_path[a["path"]].append(a)

    def one(rel: str) -> tuple[str, Measure | None, str | None, int]:
        p = root / rel
        if not p.is_file():
            return rel, None, None, -1
        size = p.stat().st_size
        digest = sha256(p)
        hit = cache.get(digest)
        if hit and hit.get("check_version") == CHECK_VERSION:
            raw = dict(hit["measure"])
            raw["silences"] = [tuple(x) for x in raw.get("silences", [])]
            return rel, Measure(**raw), digest, size
        return rel, (measure(p) if size else Measure(decode_errors=["empty file"])), digest, size

    with ThreadPoolExecutor(max_workers=workers) as pool:
        measured = list(pool.map(one, sorted(by_path)))
    rows: list[dict[str, Any]] = []
    for rel, m, digest, size in measured:
        group = by_path[rel]
        texts = {a.get("spoken_text", "") for a in group}
        if m is not None and digest is not None:
            cache[digest] = {"check_version": CHECK_VERSION, "measure": asdict(m)}
        for a in group:
            if m is None:
                flags = ["missing"]
            else:
                flags = judge(a, m)
                if size == 0:
                    flags.append("empty")
                if a.get("file_sha256") and digest != a["file_sha256"]:
                    flags.append("hash-mismatch")
                if len(texts) > 1:
                    flags.append("shared-file-different-text")
                if digests is not None and not name_ok(a, digests):
                    flags.append("bad-name")
            rows.append({
                "asset_id": a["asset_id"], "path": rel, "category": a.get("category"),
                "speaker_role": a.get("speaker_role"), "voice_id": a.get("voice_id"),
                "chars": len(a.get("spoken_text", "")), "sha256": digest,
                "flags": sorted(set(flags)),
                "transcript_check": "not-run",
                "measure": None if m is None else {k: v for k, v in asdict(m).items() if k != "decode_errors"}
                | {"decode_errors": m.decode_errors[:3]},
            })
    return rows


def orphans(referenced: set[str], audio_dir: Path = AUDIO_DIR, root: Path = REPO_ROOT) -> list[str]:
    """Audio files on disk that no manifest clip points to."""
    if not audio_dir.is_dir():
        return []
    return sorted(str(p.relative_to(root)) for p in audio_dir.iterdir()
                  if p.is_file() and p.suffix in {".mp3", ".wav"} and str(p.relative_to(root)) not in referenced)


def summarize(rows: list[dict[str, Any]], orphan_files: list[str] | None = None) -> dict[str, Any]:
    counts: dict[str, int] = defaultdict(int)
    for r in rows:
        for f in r["flags"]:
            counts[f] += 1
    orphan_files = orphan_files or []
    if orphan_files:
        counts["orphan-file"] = len(orphan_files)
    hard = [r["asset_id"] for r in rows if HARD & set(r["flags"])] + orphan_files
    seen: dict[str, float] = {}
    for r in rows:
        if r["measure"] and r["measure"].get("duration_s"):
            seen[r["path"]] = r["measure"]["duration_s"]
    return {"clips": len(rows), "files": len({r["path"] for r in rows}),
            "clean": sum(1 for r in rows if not r["flags"]),
            "needs_listening": sum(1 for r in rows if r["flags"] and not HARD & set(r["flags"])),
            "unique_audio_seconds": round(sum(seen.values()), 1),
            "flag_counts": dict(sorted(counts.items())), "hard_failures": hard,
            "orphan_files": orphan_files, "limits": LIMITS, "check_version": CHECK_VERSION}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--manifest", type=Path, default=MANIFEST)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--cache", type=Path, default=CACHE,
                    help="per-file validation manifest; also the measurement cache")
    ap.add_argument("--full", action="store_true", help="ignore cached measurements and decode every file")
    ap.add_argument("--limit", type=int)
    args = ap.parse_args(argv)
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        print("ffmpeg and ffprobe are required")
        return 2
    manifest = json.loads(args.manifest.read_text())
    all_assets = manifest["assets"]
    digests = {a["asset_id"]: a.get("request_digest", "") for a in all_assets}
    assets = [a for a in all_assets if a.get("status") == "validated" and a.get("path")]
    if args.limit:
        assets = assets[: args.limit]
    stored = json.loads(args.cache.read_text()) if args.cache.is_file() and not args.full else {}
    cache = {f["sha256"]: {"check_version": f.get("check_version"), "measure": f["measure"]}
             for f in stored.get("files", []) if f.get("sha256") and f.get("measure")}
    reused = len(cache)
    started = time.time()
    rows = check(assets, cache=cache, digests=digests)
    orphan_files = [] if args.limit else orphans({a["path"] for a in all_assets if a.get("path")})
    summary = summarize(rows, orphan_files)
    summary["checked_at_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    summary["seconds"] = round(time.time() - started, 1)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps({"summary": summary, "clips": rows}, indent=1) + "\n")
    if not args.limit:
        files: dict[str, dict[str, Any]] = {}
        for r in rows:
            f = files.setdefault(r["path"], {"path": r["path"], "sha256": r["sha256"], "check_version": CHECK_VERSION,
                                             "measure": r["measure"], "clips": {}})
            f["clips"][r["asset_id"]] = {"flags": r["flags"], "transcript_check": r["transcript_check"]}
        args.cache.parent.mkdir(parents=True, exist_ok=True)
        args.cache.write_text(json.dumps({"schema_version": 1, "summary": summary,
                                          "files": [files[k] for k in sorted(files)]}, indent=1) + "\n")
    print(f"clips {summary['clips']}  files {summary['files']}  clean {summary['clean']}  "
          f"needs listening {summary['needs_listening']}  audio {summary['unique_audio_seconds'] / 60:.1f} min  "
          f"(cache entries reused from {reused}, {summary['seconds']} s)")
    for flag, n in summary["flag_counts"].items():
        print(f"  {flag:<30}{n:>6}")
    print(f"hard failures: {len(summary['hard_failures'])}  (details in {args.out.relative_to(REPO_ROOT)})")
    return 1 if summary["hard_failures"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
