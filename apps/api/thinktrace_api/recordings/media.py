"""Checking and tidying recorded audio with ffprobe and ffmpeg.

The input comes from a learner's browser, so it is not trusted: both tools run with a fixed
list of arguments (no shell), may open local files only, read only the container the recording
claims to be, and are stopped after two minutes.

A browser writes a recording as a stream, without its length, so a player cannot show how long
it is or jump around in it. `make_playable` copies the sound, unchanged, into a file that has
both, and drops anything that is not the sound track.
"""

from __future__ import annotations

import json
import shutil
import subprocess  # noqa: S404  (fixed arguments, no shell)
from dataclasses import dataclass
from pathlib import Path

from thinktrace_api.recordings import MAX_RECORDING_MS

TIMEOUT_SECONDS = 120
FORMATS = {"audio/webm": "webm", "audio/mp4": "mp4"}
CODECS = frozenset({"opus", "vorbis", "aac"})
# The browser stops at the limit; a little over is its last chunk, and the rest is cut off.
KEPT_SECONDS = MAX_RECORDING_MS // 1000 + 30


class NotPlayable(Exception):
    """The file holds no sound that can be played."""


class ToolMissing(Exception):
    """ffmpeg or ffprobe is not installed."""


@dataclass(frozen=True)
class Probe:
    codec: str
    duration_ms: int | None


def _run(tool: str, *args: str) -> str:
    path = shutil.which(tool)
    if path is None:
        raise ToolMissing(tool)
    try:
        done = subprocess.run(  # noqa: S603
            [path, *args],
            capture_output=True,
            stdin=subprocess.DEVNULL,
            timeout=TIMEOUT_SECONDS,
            check=True,
        )
    except subprocess.SubprocessError:
        # The tool's own message can name paths; the caller needs only that it failed.
        raise NotPlayable from None
    return done.stdout.decode(errors="replace")


def probe(path: Path, mime: str) -> Probe:
    answer = _run(
        "ffprobe",
        *("-v", "error", "-protocol_whitelist", "file", "-f", FORMATS[mime]),
        *("-select_streams", "a:0", "-show_entries", "stream=codec_name:format=duration", "-of", "json"),
        str(path),
    )
    found = json.loads(answer)
    streams = found.get("streams") or []
    if not streams or streams[0].get("codec_name") not in CODECS:
        raise NotPlayable
    try:
        duration = round(float(found.get("format", {}).get("duration")) * 1000)
    except (TypeError, ValueError):
        duration = None
    return Probe(codec=str(streams[0]["codec_name"]), duration_ms=duration)


def write_samples(source: Path, target: Path, mime: str) -> None:
    """Write `source`'s sound the way the speech model reads it: 16 kHz, mono, 16-bit, no header."""
    _run(
        "ffmpeg",
        *("-nostdin", "-v", "error", "-y", "-protocol_whitelist", "file", "-f", FORMATS[mime], "-i", str(source)),
        *("-map", "0:a:0", "-t", str(KEPT_SECONDS), "-ac", "1", "-ar", "16000", "-f", "s16le", str(target)),
    )


def make_playable(source: Path, target: Path, mime: str) -> int:
    """Write `source`'s sound to `target`, with its length. Returns the length in ms."""
    probe(source, mime)
    extra = ("-movflags", "+faststart") if mime == "audio/mp4" else ()
    _run(
        "ffmpeg",
        *("-nostdin", "-v", "error", "-y", "-protocol_whitelist", "file", "-f", FORMATS[mime], "-i", str(source)),
        *("-map", "0:a:0", "-map_metadata", "-1", "-c", "copy", "-t", str(KEPT_SECONDS), *extra),
        *("-f", FORMATS[mime], str(target)),
    )
    duration = probe(target, mime).duration_ms
    if not duration:
        raise NotPlayable
    return duration
