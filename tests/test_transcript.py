"""Transcript verification: normalization of spoken notation, alignment and the status rules."""

from __future__ import annotations

from pathlib import Path

from tools.audio.transcript import align, compare, normalize, summarize, verify


def test_normalize_writes_notation_and_numbers_as_spoken() -> None:
    heard = normalize("It's O(n log n), n^2 when k=2; -1 if 100 items, OK?")
    said = normalize("It is big O of n log n, n squared when k equals two; minus one if one hundred items, okay?")
    assert heard == said
    assert normalize("O(1) space") == ["big", "o", "of", "one", "space"]


def test_align_reports_each_kind_of_edit() -> None:
    ops = align("a b c d".split(), "a x c d e".split())
    assert [o[0] for o in ops] == ["ok", "sub", "ok", "ok", "ins"]


def test_statuses() -> None:
    assert compare("Use a hash map here.", "use a hashmap here").status == "PASS"
    assert compare("Sort the list, then scan it once from left to right.",
                   "Sort the list, then scan it once from left to right right.").repeated == ["right"]
    v = compare("Then the answer is seven, because the window holds three unique letters.",
                "Then the answer is eleven, because the window holds three unique letters.")
    assert v.status == "POSSIBLE_TECHNICAL_ERROR" and v.substituted == [["seven", "eleven"]]
    assert compare("one two three four five six seven eight", "one two three four five six").status == "POSSIBLE_TRUNCATION"
    long = " ".join(["the", "candidate", "explains", "each", "step", "clearly", "and", "calmly"] * 5)
    assert compare(long, long.replace("calmly", "calm", 1)).status == "PASS_WITH_MINOR_VARIATION"
    assert compare("We could explain this better.", "We should complain about letters.").status == "REVIEW_REQUIRED"


def test_verify_caches_by_file_and_never_retranscribes(tmp_path: Path) -> None:
    (tmp_path / "a.mp3").write_bytes(b"x")
    calls: list[Path] = []

    def fake(path: Path) -> str:
        calls.append(path)
        return "hello there"

    store: dict[str, object] = {}
    assets = [{"asset_id": "a1", "path": "a.mp3", "file_sha256": "s1", "spoken_text": "Hello there."},
              {"asset_id": "a2", "path": "a.mp3", "file_sha256": "s1", "spoken_text": "Hello there."},
              {"asset_id": "gone", "path": "missing.mp3", "spoken_text": "x"}]
    rows = verify(assets, fake, "m", "r", store, root=tmp_path)
    assert len(calls) == 1 and [r["status"] for r in rows] == ["PASS", "PASS", "TRANSCRIPTION_FAILED"]
    verify(assets, fake, "m", "r", store, root=tmp_path)
    assert len(calls) == 1
    verify(assets, fake, "m2", "r", store, root=tmp_path)  # another model is a new key
    assert len(calls) == 2

    def broken(path: Path) -> str:
        raise RuntimeError("decoder")

    failed = verify([assets[0] | {"file_sha256": "s2"}], broken, "m", "r", {}, root=tmp_path)
    assert failed[0]["status"] == "TRANSCRIPTION_FAILED"
    assert summarize(rows)["needs_listening"] == ["gone"]


def test_index_arithmetic_and_spoken_variants() -> None:
    said = "best of i minus one, and best of i minus two plus locker i, from lo to hi"
    assert compare(said, "best of i-1 and best of i-2 plus locker i, from low to high").status == "PASS"
    assert normalize("n+1") == ["n", "plus", "one"]


def test_normalizer_v4_equivalences() -> None:
    from tools.audio.transcript import compare, normalize

    assert normalize("Push it on the cue, breath first") == normalize("Push it on the queue, breadth first")
    assert normalize("Hmm, practise it aloud") == normalize("practice it allowed")
    assert normalize("all the 3s") == normalize("all the threes")
    assert normalize("five's and ten's") == ["fives", "and", "tens"]
    assert normalize("group a b b with b a b") == ["group", "abb", "with", "bab"]
    assert normalize("a tree") == ["a", "tree"]
    assert compare("An inorder walk, then enqueue it.", "An in order walk, then in queue it.").status == "PASS"
    # a genuine word change is still reported
    assert compare("compare the middle with high", "can pair the middle with high").status != "PASS"


def test_ranges_and_a_hundred() -> None:
    from tools.audio.transcript import normalize

    assert normalize("So 1-4 and 4-5 touch") == normalize("So one to four and four to five touch")
    assert normalize("100 million items") == normalize("a hundred million items")
    assert normalize("i-1") == ["i", "minus", "one"]


def test_hyphenated_number_lists_are_not_ranges() -> None:
    from tools.audio.transcript import normalize

    assert normalize("Try 10-1-1-10.") == normalize("Try ten, one, one, ten.")
    assert normalize("the 10-5-12 example") == normalize("the ten, five, twelve example")
