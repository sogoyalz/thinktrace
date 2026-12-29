"""The speech model: faster-whisper, on the graphics chip where there is one it can use, or the CPU.

The package is an optional extra (`uv sync --extra speech`), because only the worker needs it
and it is large. The model's files are never downloaded while a job runs: `thinktrace-api
speech-model --download` fetches them once, when the server is set up.
"""

from __future__ import annotations

import importlib
import importlib.metadata
import logging
import math
import threading
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Protocol

from thinktrace_api.config import Settings

logger = logging.getLogger("thinktrace_api.speech")

# Pauses longer than this start a new passage, even in the middle of a sentence.
PAUSE_MS = 1500
# A passage without a full stop ends here, so that each is short enough to find in the replay.
LONGEST_PASSAGE_MS = 20_000
# A passage that reaches less than this into the next part with a voice does not belong to it. Each
# part begins 400 ms before its first word, and the model likes to end a passage at that word.
OVERSHOOT_MS = 700
SAMPLES_A_SECOND = 16_000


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

    def ready(self) -> bool:
        """Whether speech can be turned into text here, without loading the model. Blocking."""
        ...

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


def end_with_the_voice(passages: Iterable[Passage], spoken: list[tuple[int, int]]) -> list[Passage]:
    """The model ends a passage a moment after the last word. When a pause follows, which it was not
    given to hear, that moment lies after the pause. So the passage ends where the voice did."""
    ended = []
    for passage in passages:
        heard = [
            end
            for start, end in spoken
            if end > passage.start_ms and (start <= passage.start_ms or passage.end_ms - start > OVERSHOOT_MS)
        ]
        end = min(passage.end_ms, heard[-1]) if heard else passage.end_ms
        ended.append(replace(passage, end_ms=max(passage.start_ms, end)))
    return ended


def _spoken(audio: Any) -> list[tuple[int, int]]:
    """When somebody speaks, in ms: the same parts that `vad_filter` gives to the model."""
    parts = importlib.import_module("faster_whisper.vad").get_speech_timestamps(audio)
    return [(part["start"] * 1000 // SAMPLES_A_SECOND, part["end"] * 1000 // SAMPLES_A_SECOND) for part in parts]


def _package() -> Any:
    try:
        return importlib.import_module("faster_whisper")
    except ImportError:
        raise SpeechUnavailable("the speech package is not installed (uv sync --extra speech)") from None


CPU = "cpu"
# How the numbers are kept on each: what is fast there without hearing worse (docs/SPEECH.md).
_NUMBERS = {CPU: "int8", "mps": "float16", "cuda": "float16"}


def _chips() -> list[str]:
    """The graphics chips the engine can use here."""
    engine = importlib.import_module("ctranslate2")
    found = []
    for name in ("cuda", "mps"):
        try:
            if _NUMBERS[name] in engine.get_supported_compute_types(name):
                found.append(name)
        except (ValueError, RuntimeError):
            continue  # this build of the engine, or this computer, has none
    return found


class Whisper:
    engine = "faster-whisper"

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._model: Any = None
        self._device = CPU if settings.speech_device == "auto" else settings.speech_device
        self._broken = False
        self._loading = threading.Lock()

    @property
    def version(self) -> str:
        """What the words were made with. The CPU is not named: it is where all earlier ones were made."""
        made = f"{importlib.metadata.version('faster-whisper')} {self._settings.speech_model} {_NUMBERS[self._device]}"
        return made if self._device == CPU else f"{made} {self._device}"

    def ready(self) -> bool:
        if self._model is not None:
            return True
        if self._broken:
            return False
        try:
            # Finds the files and returns their folder. It never fetches them.
            folder = Path(_package().download_model(self._settings.speech_model, local_files_only=True))
        except (SpeechUnavailable, OSError, ValueError, RuntimeError):
            named = Path(self._settings.speech_model)
            if not named.is_dir():
                return False
            folder = named
        return (folder / "model.bin").is_file()

    def load(self, *, download: bool = False) -> Any:
        with self._loading:
            if self._model is None:
                wanted = self._settings.speech_device
                package = _package()
                self._load_on([*_chips(), CPU] if wanted == "auto" else [wanted], package, download=download)
            return self._model

    def _load_on(self, devices: list[str], package: Any, *, download: bool) -> None:
        for device in devices:
            try:
                self._model = package.WhisperModel(
                    self._settings.speech_model,
                    device=device,
                    compute_type=_NUMBERS[device],
                    cpu_threads=self._settings.speech_threads,
                    local_files_only=not download,
                )
            except (OSError, ValueError, RuntimeError) as error:
                problem = error
                continue
            self._device = device
            self._broken = False
            return
        self._broken = True
        raise SpeechUnavailable(f"the speech model {self._settings.speech_model!r} could not be loaded") from problem

    def transcribe(self, samples: Path, should_stop: Callable[[], bool]) -> list[Passage]:
        model = self.load()
        numpy = importlib.import_module("numpy")
        audio = numpy.fromfile(samples, dtype=numpy.int16).astype(numpy.float32) / 32768.0
        try:
            return self._words(model, audio, should_stop)
        except RuntimeError as error:
            if self._device == CPU or self._settings.speech_device != "auto":
                raise
            logger.warning(
                "the graphics chip could not turn speech into text; using the CPU from now on",
                extra={"device": self._device, "error": type(error).__name__},
            )
            with self._loading:
                self._load_on([CPU], _package(), download=False)
            return self._words(self._model, audio, should_stop)

    @staticmethod
    def _words(model: Any, audio: Any, should_stop: Callable[[], bool]) -> list[Passage]:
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
        return join_sentences(end_with_the_voice(passages, _spoken(audio)))
