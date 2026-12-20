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
from thinktrace_api.speech.engine import Passage, SpeechUnavailable, Stopped, Whisper, join_sentences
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
    with pytest.raises(SpeechUnavailable):
        whisper.load()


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
