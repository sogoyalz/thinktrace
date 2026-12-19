"""The speech model: faster-whisper on the CPU.

The package is an optional extra (`uv sync --extra speech`), because only the worker needs it
and it is large. The model's files are never downloaded while a job runs: `thinktrace-api
speech-model --download` fetches them once, when the server is set up.
"""

from __future__ import annotations

import importlib
import importlib.metadata
import math
import threading
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from thinktrace_api.config import Settings

# Pauses longer than this start a new passage, even in the middle of a sentence.
PAUSE_MS = 1500
# A passage without a full stop ends here, so that each is short enough to find in the replay.
LONGEST_PASSAGE_MS = 20_000


class SpeechUnavailable(Exception):
    """The package or the model is not installed."""


class Stopped(Exception):
    """The job was stopped before all of the recording was heard."""


@dataclass(frozen=True)
class Passage:
    """About a sentence, with where it is in the recording."""

    start_ms: int
    end_ms: int
    text: str
    # How sure the model is of the words, 0 to 1. It is not a judgement of the speaker.
    confidence: float


class Transcriber(Protocol):
    @property
    def engine(self) -> str: ...

    @property
    def version(self) -> str: ...

    def transcribe(self, samples: Path, should_stop: Callable[[], bool]) -> list[Passage]:
        """The words in a file of 16 kHz mono 16-bit samples. Blocking: run it in a thread."""
        ...


def join_sentences(passages: Iterable[Passage]) -> list[Passage]:
    """The model cuts in the middle of sentences; the feedback rules read whole ones."""
    joined: list[Passage] = []
    for passage in passages:
        last = joined[-1] if joined else None
        if (
            last is None
            or last.text.endswith((".", "?", "!"))
            or passage.start_ms - last.end_ms > PAUSE_MS
            or passage.end_ms - last.start_ms > LONGEST_PASSAGE_MS
        ):
            joined.append(passage)
        else:
            joined[-1] = Passage(
                last.start_ms,
                passage.end_ms,
                f"{last.text} {passage.text}",
                min(last.confidence, passage.confidence),
            )
    return joined


def _load(settings: Settings, *, download: bool) -> Any:
    try:
        package = importlib.import_module("faster_whisper")
    except ImportError:
        raise SpeechUnavailable("the speech package is not installed (uv sync --extra speech)") from None
    try:
        return package.WhisperModel(
            settings.speech_model,
            device="cpu",
            compute_type="int8",
            cpu_threads=settings.speech_threads,
            local_files_only=not download,
        )
    except (OSError, ValueError, RuntimeError) as error:
        raise SpeechUnavailable(f"the speech model {settings.speech_model!r} could not be loaded") from error


class Whisper:
    engine = "faster-whisper"

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._model: Any = None
        self._loading = threading.Lock()

    @property
    def version(self) -> str:
        return f"{importlib.metadata.version('faster-whisper')} {self._settings.speech_model} int8"

    def load(self, *, download: bool = False) -> Any:
        with self._loading:
            if self._model is None:
                self._model = _load(self._settings, download=download)
            return self._model

    def transcribe(self, samples: Path, should_stop: Callable[[], bool]) -> list[Passage]:
        model = self.load()
        numpy = importlib.import_module("numpy")
        audio = numpy.fromfile(samples, dtype=numpy.int16).astype(numpy.float32) / 32768.0
        heard, _ = model.transcribe(
            audio,
            language="en",
            beam_size=5,
            # Skips the silences, where the model would otherwise make words up.
            vad_filter=True,
            # A mistake must not be repeated for the rest of the recording.
            condition_on_previous_text=False,
        )
        passages = []
        # The model works while this is read, so stopping here stops it.
        for part in heard:
            if should_stop():
                raise Stopped
            text = part.text.strip()
            if text:
                start = max(0, round(part.start * 1000))
                sure = min(1.0, math.exp(min(0.0, part.avg_logprob)))
                passages.append(Passage(start, max(start, round(part.end * 1000)), text, round(sure, 3)))
        return join_sentences(passages)
