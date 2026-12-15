import json
from typing import Any

from tools.audio import review


def clip(aid: str, cat: str, role: str, text: str, sha: str | None = None) -> dict[str, Any]:
    return {"asset_id": aid, "lesson_id": aid.rsplit("-", 1)[0], "category": cat, "problem_id": None,
            "speaker_role": role, "display_text": text, "spoken_text": text, "note": "",
            "path": f"private/audio/{aid}.mp3", "file_sha256": sha or f"sha-{aid}", "duration_ms": 1000,
            "status": "validated"}


def manifest() -> dict[str, Any]:
    assets = [clip(f"c{i}-0{j}", f"cat{i}", "candidate" if j % 2 else "interviewer", "Plain text.")
              for i in range(3) for j in range(9)]
    assets.append(clip("c0-big", "cat0", "instructor", "It runs in O of n log n using BFS."))
    assets.append(clip("c0-dup", "cat0", "interviewer", "Plain text.", sha="sha-c0-00"))
    assets.append({**clip("c9-01", "cat9", "interviewer", "Not generated."), "status": "reviewed"})
    return {"assets": assets}


def test_risk_tags_find_notation_acronyms_and_new_voices() -> None:
    tags = review.risk_tags(clip("x", "c", "instructor", "It runs in O of n log n using BFS."))
    assert {"notation", "acronym", "new-voice"} <= set(tags)
    assert review.risk_tags(clip("y", "c", "interviewer", "Hello.")) == []


def test_sample_covers_every_category_and_voice_and_prefers_risky_clips() -> None:
    rows = review.unique_files([a for a in manifest()["assets"] if a["status"] == "validated"])
    chosen = review.sample(rows, per_category=3)
    cats = {a["category"] for a in rows if a["asset_id"] in chosen}
    assert cats == {"cat0", "cat1", "cat2"}
    assert "c0-big" in chosen  # the riskiest clip is always heard
    roles = {(a["category"], a["speaker_role"]) for a in rows if a["asset_id"] in chosen}
    assert ("cat1", "candidate") in roles and ("cat1", "interviewer") in roles
    assert chosen == review.sample(rows, per_category=3)  # deterministic


def test_page_lists_each_file_once_with_relative_paths_only() -> None:
    rows = review.page_rows(manifest())
    ids = [r["id"] for r in rows]
    assert "c0-dup" not in ids and "c9-01" not in ids  # duplicate file folded in, ungenerated clip left out
    assert next(r for r in rows if r["id"] == "c0-00")["also"] == ["c0-dup"]
    assert all(r["src"].startswith("../audio/") for r in rows)
    page = review.build(manifest())
    assert "/Users/" not in page and "elevenlabs" not in page.lower()


def test_apply_records_only_valid_listening_decisions() -> None:
    m = manifest()
    exported = {"decisions": [
        {"asset_id": "c0-00", "decision": "approved", "sha": "sha-c0-00", "reviewed_at": "t"},
        {"asset_id": "c0-01", "decision": "flagged", "sha": "sha-c0-01", "reason": "says O as zero"},
        {"asset_id": "c0-02", "decision": "flagged", "sha": "sha-c0-02", "reason": " "},
        {"asset_id": "c0-03", "decision": "approved", "sha": "stale"},
        {"asset_id": "nope", "decision": "approved", "sha": "x"},
        {"asset_id": "c0-04", "decision": "maybe", "sha": "sha-c0-04"},
    ]}
    record, problems = review.apply(m, exported, None)
    assert set(record["decisions"]) == {"c0-00", "c0-01"}
    assert record["decisions"]["c0-01"]["reason"] == "says O as zero"
    assert len(problems) == 4
    json.dumps(record)


def test_page_shows_transcript_checks_and_samples_every_disagreement() -> None:
    from tools.audio.review import build, page_rows

    def clip(i: int, text: str) -> dict[str, object]:
        return {"asset_id": f"c-{i}", "lesson_id": "g", "category": "drill", "problem_id": None,
                "speaker_role": "interviewer", "display_text": text, "spoken_text": text,
                "path": f"private/audio/c-{i}.abc.mp3", "file_sha256": f"s{i}", "duration_ms": 1000,
                "status": "validated"}

    manifest = {"assets": [clip(i, f"Explain step number {i} of the loop.") for i in range(20)]}
    store = {"transcripts": {"k1": {"sha256": "s3", "text": "Explain step number three of the loop."},
                             "k2": {"sha256": "s15", "text": "Explain step number fifty of the loop."}}}
    rows = {r["id"]: r for r in page_rows(manifest, store)}
    assert rows["c-3"]["stt"] == "PASS" and rows["c-0"]["stt"] == "not-run"
    assert rows["c-15"]["stt"] == "POSSIBLE_TECHNICAL_ERROR" and rows["c-15"]["sample"]
    assert ["sub", "fifteen", "fifty"] in rows["c-15"]["diff"]
    assert "recognizer disagrees" in build(manifest, store)


def test_apply_accepts_rejections_with_reason_and_action() -> None:
    manifest = {"assets": [{"asset_id": "c-1", "status": "validated", "file_sha256": "s1"},
                           {"asset_id": "c-2", "status": "validated", "file_sha256": "s2"}]}
    exported = {"decisions": [
        {"asset_id": "c-1", "decision": "rejected", "sha": "s1", "reason": "says dequeue", "action": "regenerate"},
        {"asset_id": "c-2", "decision": "rejected", "sha": "s2", "reason": ""},
    ]}
    record, problems = review.apply(manifest, exported, None)
    assert record["decisions"]["c-1"]["decision"] == "rejected"
    assert record["decisions"]["c-1"]["action"] == "regenerate"
    assert "c-2" not in record["decisions"] and problems == ["c-2: rejected without a reason"]
