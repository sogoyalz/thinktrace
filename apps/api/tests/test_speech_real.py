"""Speech to text with the real model, in the conditions a learner may record in.

Only with REQUIRE_SPEECH=1 (`pnpm test:speech`), because it needs the model and takes a while. Then
anything missing is a failure and not a skipped test. The computer's own voice speaks; a person in
a room is heard differently, and no test here says how well.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest

from tests.conftest import make_settings
from thinktrace_api.recordings.media import make_playable, write_samples
from thinktrace_api.speech.engine import Passage, Whisper

pytestmark = pytest.mark.skipif(
    os.environ.get("REQUIRE_SPEECH") != "1", reason="with the real model only: pnpm test:speech"
)

WEBM = "audio/webm"
FIRST = "I keep each value in a hash map, so the lookup takes constant time."
SECOND = "Then I would test an empty list and a list with duplicates."

type Listen = Callable[..., tuple[int, list[Passage]]]


def ffmpeg(*options: str) -> None:
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *options], check=True)  # noqa: S603, S607


def say(words: str, target: Path, speed: int = 175) -> None:
    if shutil.which("say"):
        subprocess.run(  # noqa: S603
            ["say", "-r", str(speed), "-o", str(target), "--data-format=LEI16@16000", words],  # noqa: S607
            check=True,
        )
    elif shutil.which("espeak-ng"):
        subprocess.run(["espeak-ng", "-v", "en-us", "-s", str(speed), "-w", str(target), words], check=True)  # noqa: S603, S607
    else:
        pytest.fail("This computer has no voice: install espeak-ng (macOS has `say`).")


@pytest.fixture(scope="module")
def whisper() -> Whisper:
    model = Whisper(make_settings(speech_model=os.environ.get("SPEECH_MODEL") or "small.en"))
    if not model.ready():
        pytest.fail("The speech model is not installed: see docs/DEVELOPMENT.md.")
    return model


@pytest.fixture
def listen(whisper: Whisper, tmp_path: Path) -> Listen:
    """From a sound, by the way a recording takes: WebM from the browser, prepared, read as text."""

    def run(*inputs: str, sound: str = "anull") -> tuple[int, list[Passage]]:
        sent, kept, samples = (tmp_path / name for name in ("sent.webm", "kept.webm", "samples.raw"))
        ffmpeg(*inputs, "-filter_complex", sound, "-ac", "1", "-c:a", "libopus", "-b:a", "48k", str(sent))
        length = make_playable(sent, kept, WEBM)
        write_samples(kept, samples, WEBM)
        return length, whisper.transcribe(samples, lambda: False)

    return run


def text(passages: list[Passage]) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", " ".join(p.text for p in passages).lower())).replace("hashmap", "hash map")


@pytest.mark.parametrize(
    ("condition", "speed", "sound"),
    [
        ("ordinary", 175, "anull"),
        ("quiet, 35 dB down", 175, "volume=-35dB"),
        ("slow", 120, "anull"),
        ("fast", 260, "anull"),
        ("too loud, cut off at the top", 175, "volume=20dB"),
    ],
)
def test_the_words_the_feedback_needs_are_heard(
    listen: Listen, tmp_path: Path, condition: str, speed: int, sound: str
) -> None:
    voice = tmp_path / "voice.wav"
    say(f"{FIRST} {SECOND}", voice, speed)
    _, passages = listen("-i", str(voice), sound=sound)
    heard = text(passages)
    missing = [words for words in ("hash map", "constant time", "empty list", "duplicates") if words not in heard]
    assert not missing, f"{condition}: heard {heard!r}"


def test_words_in_the_noise_of_a_room(listen: Listen, tmp_path: Path) -> None:
    voice = tmp_path / "voice.wav"
    say(f"{FIRST} {SECOND}", voice)
    noise = ("-f", "lavfi", "-i", "anoisesrc=color=pink:amplitude=0.03:sample_rate=16000:duration=30:seed=7")
    _, passages = listen("-i", str(voice), *noise, sound="[0][1]amix=inputs=2:duration=first:normalize=0")
    heard = text(passages)
    assert "constant time" in heard and "duplicates" in heard, heard


def test_a_long_pause_keeps_its_place(listen: Listen, tmp_path: Path) -> None:
    """The replay shows each sentence at its moment, so ten silent seconds must not disappear."""
    first, second = tmp_path / "first.wav", tmp_path / "second.wav"
    say(FIRST, first)
    say(SECOND, second)
    length, passages = listen(
        *("-i", str(first), "-i", str(second)), sound="[0]apad=pad_dur=10[a];[a][1]concat=n=2:v=0:a=1"
    )
    before = [p for p in passages if "constant" in p.text.lower()]
    after = [p for p in passages if "duplicates" in p.text.lower()]
    assert before and after, passages
    assert after[0].start_ms - before[-1].end_ms > 8_000
    assert passages[-1].end_ms <= length + 500


@pytest.mark.parametrize(
    ("condition", "source"),
    [
        ("silence", "anullsrc=channel_layout=mono:sample_rate=16000:duration=8"),
        ("a noisy room and nobody speaking", "anoisesrc=color=pink:amplitude=0.05:sample_rate=16000:duration=8:seed=3"),
        ("a hum", "sine=frequency=120:sample_rate=16000:duration=8"),
    ],
)
def test_no_words_are_made_up(listen: Listen, condition: str, source: str) -> None:
    _, passages = listen("-f", "lavfi", "-i", source)
    assert passages == [], condition


def test_a_single_word(listen: Listen, tmp_path: Path) -> None:
    voice = tmp_path / "voice.wav"
    say("Linear.", voice)
    _, passages = listen("-i", str(voice))
    assert "linear" in text(passages)


def test_a_recording_that_breaks_off_in_the_middle(listen: Listen, whisper: Whisper, tmp_path: Path) -> None:
    """The browser closed while it recorded: what arrived before that is still read."""
    voice, whole, kept, samples = (tmp_path / name for name in ("v.wav", "whole.webm", "kept.webm", "samples.raw"))
    say(f"{FIRST} {SECOND}", voice)
    ffmpeg("-i", str(voice), "-c:a", "libopus", "-b:a", "48k", "-f", "webm", "-live", "1", str(whole))
    content = whole.read_bytes()
    whole.write_bytes(content[: len(content) * 6 // 10])
    make_playable(whole, kept, WEBM)
    write_samples(kept, samples, WEBM)
    assert "hash map" in text(whisper.transcribe(samples, lambda: False))
