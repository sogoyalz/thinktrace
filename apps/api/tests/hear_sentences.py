"""How well, how fast and with how much memory this computer turns speech into text.

Not a test: `uv run --extra speech python -m tests.hear_sentences [cpu|mps|cuda|auto]`, about a
minute, on a Mac. The computer's own voices say twenty technical sentences, clean and in noise.
They are not learners: a real voice, accent, room and microphone can be heard much worse. The
results are in docs/SPEECH.md. Never use ElevenLabs clips here.
"""

from __future__ import annotations

import importlib
import re
import resource
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from thinktrace_api.config import get_settings
from thinktrace_api.speech.engine import Whisper

VOICES = ("Daniel", "Karen", "Rishi")
RATE = 16_000
NOISE_BELOW_DB = 10
# What is said, and the words in it that the feedback needs.
SENTENCES: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "I would use a hash map from each value to its index, and look up the complement before I store it.",
        (
            "hash map",
            "index",
            "complement",
        ),
    ),
    ("The time complexity is O of n and the space is O of n in the worst case.", ("o of n",)),
    (
        "Sorting first costs O of n log n, and then two pointers move toward each other.",
        (
            "n log n",
            "two pointers",
        ),
    ),
    (
        "I will do a breadth first search with a queue, so I visit nodes level by level.",
        (
            "breadth first search",
            "queue",
            "nodes",
        ),
    ),
    (
        "The loop invariant is that everything left of the pointer is smaller than the target.",
        (
            "invariant",
            "pointer",
            "target",
        ),
    ),
    (
        "For the linked list I keep a previous pointer and a current pointer, and reverse each link.",
        (
            "linked list",
            "previous",
            "current",
        ),
    ),
    (
        "Binary search halves the range, so I compare the middle element and move low or high.",
        (
            "binary search",
            "middle",
            "low",
            "high",
        ),
    ),
    (
        "I keep a monotonic stack of indices, and pop while the new bar is lower.",
        (
            "monotonic stack",
            "indices",
            "pop",
        ),
    ),
    (
        "The recurrence is d p of i equals the maximum of d p of i minus one and d p of i minus two plus the value.",
        (
            "recurrence",
            "maximum",
        ),
    ),
    (
        "An in order traversal of a binary search tree gives the values in ascending order.",
        (
            "traversal",
            "binary search tree",
            "ascending",
        ),
    ),
    (
        "I assume the input fits in memory and that the integers can be negative.",
        (
            "assume",
            "memory",
            "negative",
        ),
    ),
    (
        "Let me test an empty array, a single element, and an array with duplicates.",
        (
            "empty array",
            "single element",
            "duplicates",
        ),
    ),
    (
        "A min heap of size k gives me the k most frequent elements in n log k.",
        (
            "min heap",
            "log k",
        ),
    ),
    (
        "I use a sliding window, and when I see a repeated character I move the left edge past it.",
        (
            "sliding window",
            "character",
            "left edge",
        ),
    ),
    (
        "This is topological sorting. I count the in degree of every course and start with the ones at zero.",
        (
            "topological",
            "degree",
        ),
    ),
    (
        "A doubly linked list with a dictionary gives me constant time get and put for the L R U cache.",
        (
            "doubly linked list",
            "dictionary",
            "constant time",
            "cache",
        ),
    ),
    (
        "Memoization avoids the exponential recursion, because each subproblem is solved once.",
        (
            "memoization",
            "exponential",
            "recursion",
            "subproblem",
        ),
    ),
    (
        "I would use depth first search with a visited set to mark each island.",
        (
            "depth first search",
            "visited set",
            "island",
        ),
    ),
    (
        "The amortized cost of an append is constant, even though one append can be linear.",
        (
            "amortized",
            "append",
            "linear",
        ),
    ),
    (
        "If the list has a cycle, the fast pointer catches the slow pointer.",
        (
            "cycle",
            "fast pointer",
            "slow pointer",
        ),
    ),
)


def plain(text: str) -> list[str]:
    """Words alone, with the usual ways of writing the same sounds made one."""
    text = re.sub(r"o\s*\(([^)]*)\)", r"o of \1", text.lower().replace("-", " "))
    for short, long in (
        (r"\bdp\b", "d p"),
        (r"\blru\b", "l r u"),
        (r"\bdfs\b", "depth first search"),
        (r"\bbfs\b", "breadth first search"),
        (r"\bnlogn\b", "n log n"),
        (r"\bhashmap\b", "hash map"),
        (r"\[", " of "),
        (r" 0", " zero"),
        (r" 1", " one"),
        (r" 2", " two"),
    ):
        text = re.sub(short, long, text)
    return re.sub(r"[^a-z ]", " ", text).split()


def changes(said: list[str], heard: list[str]) -> int:
    """Words to add, drop or replace to turn one into the other."""
    before = list(range(len(heard) + 1))
    for row, word in enumerate(said, 1):
        now = [row]
        for column, other in enumerate(heard, 1):
            now.append(min(before[column] + 1, now[-1] + 1, before[column - 1] + (word != other)))
        before = now
    return before[-1]


def say(voice: str, folder: Path) -> Any:
    numpy = importlib.import_module("numpy")

    file = folder / f"{voice}.wav"
    words = " [[slnc 600]] ".join(sentence for sentence, _ in SENTENCES)
    subprocess.run(  # noqa: S603  (fixed words, no shell)
        ["/usr/bin/say", "-v", voice, "-r", "185", "-o", str(file), f"--data-format=LEI16@{RATE}", words], check=True
    )
    raw = file.read_bytes()
    return numpy.frombuffer(raw[raw.index(b"data") + 8 :], dtype=numpy.int16).astype(numpy.float32)


def main() -> None:
    numpy = importlib.import_module("numpy")

    device = sys.argv[1] if len(sys.argv) > 1 else "auto"
    engine = Whisper(get_settings().model_copy(update={"speech_device": device}))
    engine.load()
    said = plain(" ".join(sentence for sentence, _ in SENTENCES))
    print(f"{engine.version}, {len(VOICES)} voices")
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        spoken = {voice: say(voice, folder) for voice in VOICES}
        for noisy in (False, True):
            wrong = found = 0
            seconds = took = used = 0.0
            for voice, clean in spoken.items():
                sound = clean
                if noisy:
                    loud = float(numpy.sqrt(numpy.mean(clean**2)))
                    hiss = numpy.random.default_rng(7).normal(0, loud / 10 ** (NOISE_BELOW_DB / 20), len(clean))
                    sound = numpy.clip(clean + hiss, -32768, 32767)
                file = folder / f"{voice}.raw"
                sound.astype(numpy.int16).tofile(file)
                clock, work = time.perf_counter(), time.process_time()
                heard = plain(" ".join(part.text for part in engine.transcribe(file, lambda: False)))
                took += time.perf_counter() - clock
                used += time.process_time() - work
                seconds += len(sound) / RATE
                wrong += changes(said, heard)
                text = f" {' '.join(heard)} "
                found += sum(f" {term} " in text or f" {term}s " in text for _, terms in SENTENCES for term in terms)
            terms = len(VOICES) * sum(len(needed) for _, needed in SENTENCES)
            print(
                f"{'in noise' if noisy else 'clean'}: {seconds:.0f} s of speech in {took:.1f} s "
                f"({seconds / took:.1f} times as fast as speaking, {used:.0f} s of CPU), "
                f"{100 * wrong / (len(said) * len(VOICES)):.1f}% of words wrong, "
                f"{found} of {terms} technical terms heard"
            )
    print(f"at most {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6:.0f} MB of memory")


if __name__ == "__main__":
    main()
