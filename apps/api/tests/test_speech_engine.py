"""The speech model's wrapper and what the interviewer picks up from words."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import make_settings
from thinktrace_api.feedback import complexity
from thinktrace_api.feedback.evidence import TRANSCRIPT, Statement
from thinktrace_api.feedback.session_rules import Approach, Criterion, ProblemFacts
from thinktrace_api.speech import engine
from thinktrace_api.speech.engine import (
    Passage,
    SpeechUnavailable,
    Stopped,
    Whisper,
    end_with_the_voice,
    join_sentences,
)
from thinktrace_api.speech.signals import signals_in


def test_cut_sentences_are_joined_but_not_across_a_pause() -> None:
    parts = [
        Passage(0, 1000, "It is already", 0.9),
        Passage(1100, 2000, "in the map.", 0.7),
        Passage(2100, 3000, "So I", 0.8),
        Passage(9000, 9500, "return it.", 0.8),
    ]
    assert join_sentences(parts) == [
        Passage(0, 2000, "It is already in the map.", 0.7),
        Passage(2100, 3000, "So I", 0.8),
        Passage(9000, 9500, "return it.", 0.8),
    ]
    # Speech with no full stops is still cut up.
    endless = [Passage(at * 5000, (at + 1) * 5000, "and then", 0.9) for at in range(12)]
    assert max(p.end_ms - p.start_ms for p in join_sentences(endless)) <= 20_000


@dataclass
class Part:
    start: float
    end: float
    text: str
    avg_logprob: float


class Model:
    def transcribe(self, audio: Any, **options: Any) -> tuple[Iterator[Part], None]:
        assert options["vad_filter"] is True
        return iter([Part(0.0, 1.0, " Hello. ", -0.1), Part(1.0, 2.0, "  ", -0.1), Part(2.0, 3.0, "Bye.", -9)]), None


def test_parts_become_passages_and_can_be_stopped(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    pytest.importorskip("numpy")
    samples = tmp_path / "samples.raw"
    samples.write_bytes(b"\0\0" * 1600)
    whisper = Whisper(make_settings())
    monkeypatch.setattr(whisper, "load", lambda **_: Model())
    assert whisper.transcribe(samples, lambda: False) == [
        Passage(0, 1000, "Hello.", 0.905),
        Passage(2000, 3000, "Bye.", 0.0),
    ]
    with pytest.raises(Stopped):
        whisper.transcribe(samples, lambda: True)


def test_a_model_that_is_not_there_is_never_fetched_by_itself(tmp_path: Path) -> None:
    whisper = Whisper(make_settings(speech_model=str(tmp_path / "nothing-here")))
    assert not whisper.ready()
    with pytest.raises(SpeechUnavailable):
        whisper.load()


class Package:
    """Stands in for faster-whisper: which chips it has, and which of them fail."""

    def __init__(
        self, folder: Path, *, will_not_load: tuple[str, ...] = (), will_not_run: tuple[str, ...] = ()
    ) -> None:
        self.folder = folder
        self.will_not_load = will_not_load
        self.will_not_run = will_not_run
        self.loaded: list[tuple[str, str]] = []

    def download_model(self, _: str, *, local_files_only: bool) -> str:
        assert local_files_only
        return str(self.folder)

    def WhisperModel(self, _: str, *, device: str, compute_type: str, **options: Any) -> Any:  # noqa: N802
        assert options["local_files_only"] is True
        if device in self.will_not_load:
            raise RuntimeError("no such chip")
        self.loaded.append((device, compute_type))
        fails = device in self.will_not_run

        class Listening(Model):
            def transcribe(self, audio: Any, **options: Any) -> tuple[Iterator[Part], None]:
                parts, about = super().transcribe(audio, **options)

                def heard() -> Iterator[Part]:
                    yield next(parts)
                    if fails:
                        raise RuntimeError("the chip gave up")
                    yield from parts

                return heard(), about

        return Listening()


@pytest.mark.parametrize(
    ("asked", "chips", "faults", "loaded"),
    [
        ("auto", [], {}, [("cpu", "int8")]),
        ("auto", ["mps"], {}, [("mps", "float16")]),
        ("auto", ["mps"], {"will_not_load": ("mps",)}, [("cpu", "int8")]),
        # It gives up in the middle: the CPU starts again from the beginning.
        ("auto", ["mps"], {"will_not_run": ("mps",)}, [("mps", "float16"), ("cpu", "int8")]),
        ("cpu", ["mps"], {}, [("cpu", "int8")]),
    ],
)
def test_a_chip_is_used_where_it_works_and_the_cpu_everywhere_else(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    asked: str,
    chips: list[str],
    faults: dict[str, tuple[str, ...]],
    loaded: list[tuple[str, str]],
) -> None:
    pytest.importorskip("numpy")
    package = Package(tmp_path, **faults)
    monkeypatch.setattr(engine, "_package", lambda: package)
    monkeypatch.setattr(engine, "_chips", lambda: chips)
    samples = tmp_path / "samples.raw"
    samples.write_bytes(b"\0\0" * 1600)
    whisper = Whisper(make_settings(speech_device=asked))
    assert not whisper.ready()
    (tmp_path / "model.bin").touch()
    assert whisper.ready()
    words = [p.text for p in whisper.transcribe(samples, lambda: False)]
    assert words == ["Hello.", "Bye."]
    assert package.loaded == loaded
    # What was heard on the chip is kept once, and the next recording does not try it again.
    whisper.transcribe(samples, lambda: False)
    assert package.loaded == loaded


def test_a_chip_asked_for_by_name_is_not_swapped_for_the_cpu(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(engine, "_package", lambda: Package(tmp_path, will_not_load=("cuda",)))
    (tmp_path / "model.bin").touch()
    whisper = Whisper(make_settings(speech_device="cuda"))
    assert whisper.ready()
    with pytest.raises(SpeechUnavailable):
        whisper.load()
    # From now on learners are told, before they speak.
    assert not whisper.ready()


@pytest.mark.parametrize(
    ("made", "end"),
    [
        ((0, 14_520), 4_300),  # the model ended it exactly where the next words begin
        ((0, 14_960), 4_300),  # and at the first of them
        ((0, 4_000), 4_000),  # an end before the pause is right
        ((0, 17_000), 17_000),  # words on both sides of the pause
        ((14_520, 17_400), 17_320),
        ((14_900, 15_100), 15_100),  # one short word
        ((20_000, 21_000), 21_000),  # nobody was found to speak then: as the model says
    ],
)
def test_a_passage_ends_where_the_voice_does(made: tuple[int, int], end: int) -> None:
    spoken = [(0, 4_300), (14_520, 17_320)]
    assert end_with_the_voice([Passage(*made, "Words.", 0.9)], spoken) == [Passage(made[0], end, "Words.", 0.9)]


def test_half_a_sentence_before_a_long_pause_stays_by_itself() -> None:
    parts = [Passage(0, 14_520, "I would", 0.9), Passage(14_520, 17_320, "sort it first.", 0.9)]
    assert len(join_sentences(parts)) == 1
    assert len(join_sentences(end_with_the_voice(parts, [(0, 1_200), (14_520, 17_320)]))) == 2


@pytest.mark.parametrize(
    ("said", "cost"),
    [
        ("It is O of n time.", "linear"),
        ("big O of N", "linear"),
        ("It takes O of n squared time", "quadratic"),
        ("O of n log n", "n log n"),
        ("O of log n time", "logarithmic"),
        ("O of one", "constant"),
        ("O of v plus e", "linear"),
        ("O of two to the n", "exponential"),
        ("O of three to the power of n", "exponential"),
        ("O of n cubed", "cubic"),
        ("O of n to the fourth", "unknown"),
        ("O of n times n", "quadratic"),
        ("O of n squared log n", "n squared log n"),
        ("O of n factorial", "factorial"),
        ("O of the square root of n", "square root"),
        ("O of rows squared", "quadratic"),
    ],
)
def test_costs_are_understood_as_they_are_said(said: str, cost: str) -> None:
    assert [claim.cost for claim in complexity.claims(said)] == [cost]


def test_words_after_o_of_are_not_taken_for_a_cost() -> None:
    assert complexity.claims("The letter O of the alphabet") == []


FACTS = ProblemFacts(
    criteria=[Criterion("approach", "Approach", []), Criterion("complexity", "Complexity", ["O(n) time"])],
    approaches=[Approach("Hash map", "store each value with its index and look up the complement", "O(n)", "O(n)")],
)


@pytest.mark.parametrize(
    ("said", "signals"),
    [
        ("I would use a hash map.", ["names_without_reason"]),
        ("I would use a hash map, because looking up the complement is then one step.", []),
        ("It takes O of n squared time.", ["complexity_wrong"]),
        ("It takes linear time.", []),
        ("Sorry, I was quiet for a moment.", ["apologizes_for_pause"]),
        ("Sorry, can you repeat the question?", []),
    ],
)
def test_signals(said: str, signals: list[str]) -> None:
    assert signals_in(FACTS, [Statement(said, 0, TRANSCRIPT, "s")]) == signals
