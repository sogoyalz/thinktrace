"""Small, dependency-free audio file checks."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def looks_like_mp3(data: bytes) -> bool:
    if data[:3] == b"ID3":
        return True
    return len(data) >= 2 and data[0] == 0xFF and (data[1] & 0xE0) == 0xE0


def ffprobe_duration_ms(path: Path, timeout_s: float = 20.0) -> int | None:
    """Duration via ffprobe with fixed argv and no shell. None if ffprobe is unavailable."""
    exe = shutil.which("ffprobe")
    if not exe:
        return None
    proc = subprocess.run(
        [exe, "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)],
        capture_output=True,
        timeout=timeout_s,
        check=False,
    )
    if proc.returncode != 0:
        raise ValueError(f"ffprobe could not decode {path.name}")
    duration = json.loads(proc.stdout or b"{}").get("format", {}).get("duration")
    if duration is None:
        raise ValueError(f"ffprobe reported no duration for {path.name}")
    return round(float(duration) * 1000)
