"""Extra audio quality measurements the health checker does not take.

    uv run --group stt python scripts/audit/quality.py        # writes private/audit/quality.json

For every unique canonical file (private/audio), decode the whole file to 44.1 kHz 16-bit PCM and
measure: EBU R128 integrated loudness and true peak (ffmpeg ebur128), sample peak, share of
clipped samples, leading and trailing silence, speech time, longest internal pause, and the level of
the last 50 ms (a loud final frame suggests a cut-off ending). Then flag outliers against the other
clips of the same voice. Read-only: nothing is normalised or rewritten.
"""

from __future__ import annotations

import json
import math
import re
import statistics
import subprocess
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SR = 44100
FRAME = 441  # 10 ms
SILENT_DBFS = -45.0
CLIP = 32700
I_RE = re.compile(r"I:\s+(-?[\d.]+) LUFS")
TP_RE = re.compile(r"Peak:\s+(-?[\d.]+|-inf) dBFS")


def db(x: float) -> float:
    return 20 * math.log10(x) if x > 0 else -120.0


def measure(path: Path) -> dict[str, Any]:
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=False)
    x = np.frombuffer(pcm.stdout[: len(pcm.stdout) // 2 * 2], dtype="<i2").astype(np.float64)
    n = len(x)
    r: dict[str, Any] = {"decode_stderr": pcm.stderr.decode(errors="replace").strip()[:200], "samples": n}
    if n < FRAME:
        return r
    fr = x[: n // FRAME * FRAME].reshape(-1, FRAME)
    rms = np.sqrt((fr ** 2).mean(axis=1)) / 32768
    frames = 20 * np.log10(np.maximum(rms, 1e-6))
    loud = list(frames > SILENT_DBFS)
    first = next((i for i, v in enumerate(loud) if v), len(loud))
    last = len(loud) - 1 - next((i for i, v in enumerate(reversed(loud)) if v), len(loud))
    longest = cur = 0
    for v in loud[first:last + 1]:
        cur = 0 if v else cur + 1
        longest = max(longest, cur)
    peak = float(np.abs(x).max())
    samples = x
    tail = samples[-int(0.05 * SR):]
    eb = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true:framelog=quiet",
                         "-f", "null", "-"], capture_output=True, text=True, check=False).stderr
    summary = eb[eb.rfind("Summary:"):] if "Summary:" in eb else ""
    i_m, tp_m = I_RE.search(summary), TP_RE.search(summary)
    r.update({
        "duration_ms": round(n / SR * 1000),
        "integrated_lufs": float(i_m.group(1)) if i_m else None,
        "true_peak_dbfs": (None if not tp_m else (-120.0 if tp_m.group(1) == "-inf" else float(tp_m.group(1)))),
        "sample_peak_dbfs": round(db(peak / 32768), 2),
        "clipped_pct": round(100 * float((np.abs(x) >= CLIP).sum()) / n, 4),
        "leading_silence_ms": first * 10,
        "trailing_silence_ms": (len(loud) - 1 - last) * 10,
        "speech_ms": int(sum(loud)) * 10,
        "speech_ratio": round(float(sum(loud)) / max(len(loud), 1), 3),
        "longest_internal_pause_ms": longest * 10,
        "last_50ms_dbfs": round(db(float(np.sqrt((tail ** 2).mean())) / 32768), 1),
    })
    return r


def main() -> int:
    manifest = json.loads((ROOT / "content/audio/manifest.json").read_text())["assets"]
    voice_of: dict[str, str] = {}
    for a in manifest:
        if a.get("status") == "validated":
            voice_of.setdefault(a["path"], a.get("voice_id", ""))
    paths = sorted(voice_of)
    with ThreadPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(lambda p: {"path": p, "voice_id": voice_of[p]} | measure(ROOT / p), paths))
    by_voice: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        by_voice[r["voice_id"]].append(r)
    stats = {}
    for v, rs in by_voice.items():
        li = [r["integrated_lufs"] for r in rs if r.get("integrated_lufs") is not None]
        stats[v] = {"n": len(rs), "lufs_median": statistics.median(li), "lufs_stdev": round(statistics.pstdev(li), 2)}
    for r in rows:
        f = []
        st = stats[r["voice_id"]]
        if r.get("decode_stderr"):
            f.append("decode-stderr")
        if r.get("samples", 0) == 0:
            f.append("no-samples")
        else:
            if r["integrated_lufs"] is not None and abs(r["integrated_lufs"] - st["lufs_median"]) > 6:
                f.append("loudness-outlier-6lu")
            if r["true_peak_dbfs"] is not None and r["true_peak_dbfs"] > 0.0:
                f.append("true-peak-over-0dbfs")
            if r["clipped_pct"] > 0.01:
                f.append("clipping")
            if r["trailing_silence_ms"] < 20 and r["last_50ms_dbfs"] > -30:
                f.append("possible-abrupt-ending")
            if r["leading_silence_ms"] > 1500:
                f.append("long-leading-silence")
            if r["trailing_silence_ms"] > 1500:
                f.append("long-trailing-silence")
            if r["longest_internal_pause_ms"] > 2500:
                f.append("long-internal-pause")
            if r["speech_ratio"] < 0.5:
                f.append("mostly-silent")
        r["flags"] = f
    ds = [r["duration_ms"] for r in rows if r.get("duration_ms")]
    summary = {"files": len(rows), "flag_counts": {}, "voice_stats": stats,
               "duration_ms": {"total": sum(ds), "mean": round(statistics.mean(ds)), "min": min(ds), "max": max(ds),
                               "median": statistics.median(ds)},
               "integrated_lufs_range": [min(r["integrated_lufs"] for r in rows if r.get("integrated_lufs") is not None),
                                         max(r["integrated_lufs"] for r in rows if r.get("integrated_lufs") is not None)],
               "max_true_peak_dbfs": max(r["true_peak_dbfs"] for r in rows if r.get("true_peak_dbfs") is not None)}
    for r in rows:
        for f in r["flags"]:
            summary["flag_counts"][f] = summary["flag_counts"].get(f, 0) + 1
    (ROOT / "private/audit/quality.json").write_text(json.dumps({"summary": summary, "files": rows}, indent=1) + "\n")
    json.dump(summary, sys.stdout, indent=1)
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
