"""Per-asset audit record: one row per manifest clip, with separate status fields.

    python3 scripts/audit/per_file.py

Reads the audit outputs in private/audit (health_full.json, quality.json, second_opinion_summary.json,
script_review/findings*.json), the transcript results and the manifest. Writes:
  private/audit/per_file_audit.json   full record (used by the review page)
  docs/archive/2026-12-15-audit/per_file_audit.csv       ids and statuses only: no audio, no paths, no script text

No status here says a person listened to anything. manual_review stays NOT_VERIFIED unless
content/audio/listening_review.json holds a decision for that exact file.
"""

from __future__ import annotations

import csv
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AUD = ROOT / "private" / "audit"
MANIFEST = ROOT / "content" / "audio" / "manifest.json"
TRANSCRIPTS = ROOT / "docs" / "automation" / "TRANSCRIPT_VERIFICATION.json"
LISTENING = ROOT / "content" / "audio" / "listening_review.json"

ROLE_VOICE = {"interviewer": "Matilda", "coach": "Matilda", "narrator": "Matilda", "candidate": "Will",
              "interviewer-b": "Eric", "candidate-b": "River", "instructor": "Alice"}
VOICE_IDS = {"XrExE9yKIg1WjnnlVkGX": "Matilda", "bIHbv24MWmeRgasZH58o": "Will", "cjVigY5qzO86Huf0OWal": "Eric",
             "SAz9YHcvj6GT2YYXdXww": "River", "Xb7hH8MSUJpSbSDYk0k2": "Alice"}
EDUCATIONAL = {"algohear", "course", "debugging", "exercise", "worked-interview", "comparison", "drill",
               "coaching", "solution-studio", "communication-gym"}

# Flagged by both recognizers; judged by reading both transcripts (not by ear).
PRONUNCIATION = {
    "ivb-open-14": "both recognizers hear 'unfollowing' for 'I'm following'",
    "fu-sorted-first-match-1": "both hear 'he' for the variable 'hi' (high bound)",
    "merge-intervals-strong-12": "both hear 'sort of copy' for 'sort a copy'",
    "ah-deques-02": "'deque' heard as 'dequeue' / 'DQ': dequeue is a different word",
    "anagram-groups-recover-04": "spelled letters 'a e t' heard as 'an E.T.'",
}
# Flagged by the first recognizer only for spelling, apostrophes or a correct alternative pronunciation.
SPELLING_ONLY = {
    "reverse-list-recover-02": "current's / currents (apostrophe only)",
    "reverse-list-recover-05": "current's / currents (apostrophe only)",
    "tree-depth-recover-04": "its / it's (homophone)",
    "dbg-1-02-hint": "neighbours / neighbors (spelling)",
    "ah-tries-01": "'trie' is pronounced 'try': recognizers write tri/try",
}


def load(p: Path) -> dict:
    return json.loads(p.read_text()) if p.is_file() else {}


def batches() -> dict[str, str]:
    out: dict[str, str] = {}
    for f in sorted((ROOT / "private" / "incoming").glob("b*-pending.txt")):
        b = f.name.split("-")[0]
        for line in f.read_text().splitlines():
            if line.strip() and not line.startswith("#"):
                out.setdefault(line.split()[0], b)
    return out


def main() -> int:
    manifest = load(MANIFEST)["assets"]
    health = {c["asset_id"]: c for c in load(AUD / "health_full.json").get("clips", [])}
    quality = {f["path"]: f for f in load(AUD / "quality.json").get("files", [])}
    tv = load(TRANSCRIPTS)
    first = tv.get("clips", {})
    heard_by_sha = {v["sha256"]: v.get("text", "") for v in tv.get("transcripts", {}).values()}
    second = load(AUD / "second_opinion_summary.json")
    listening = load(LISTENING).get("decisions", {})
    findings: dict[str, list[dict]] = {}
    for f in sorted((AUD / "script_review").glob("findings*.json")):
        for x in load(f).get("findings", []):
            findings.setdefault(x["asset_id"], []).append(
                {k: x.get(k) for k in ("severity", "kind", "issue", "suggested_text")} | {"bundle": f.stem})
    batch_of = batches()
    sha_users = Counter(a.get("file_sha256") for a in manifest if a.get("status") == "validated")

    records = {}
    for a in manifest:
        aid = a["asset_id"]
        gen = a.get("status") == "validated"
        voice = VOICE_IDS.get(a.get("voice_id", ""), "unknown")
        rec: dict = {"asset_id": aid, "category": a["category"], "group": a.get("lesson_id"),
                     "problem": a.get("problem_id"), "role": a["speaker_role"], "voice": voice,
                     "generated": gen, "batch": batch_of.get(aid, "base" if gen else "queued"),
                     "chars": a.get("chars"), "duration_ms": a.get("duration_ms"),
                     "shared_file_users": sha_users.get(a.get("file_sha256"), 0) if gen else 0,
                     "findings": findings.get(aid, []), "issues": []}
        st = {}
        # speaker by metadata only; the audio's actual speaker identity is not verified
        st["speaker"] = "PASS_AUTOMATED" if ROLE_VOICE.get(a["speaker_role"]) == voice else "POSSIBLE_SPEAKER_ERROR"
        sev = {x["severity"] for x in rec["findings"]}
        st["technical_accuracy"] = ("POSSIBLE_TECHNICAL_ERROR" if sev & {"critical", "major"}
                                    else "PASS_WITH_MINOR_VARIATION" if sev else "PASS_AUTOMATED")
        if not gen:
            for k in ("integrity", "audio_quality", "transcript"):
                st[k] = "NOT_VERIFIED"
            st["integration_readiness"] = "NOT_VERIFIED"
            st["manual_review"] = "NOT_VERIFIED"
            rec["note"] = "queued: script only, no audio yet"
        else:
            h = health.get(aid)
            q = quality.get(a.get("path", ""))
            if not h or not q:
                st["integrity"] = "MISSING"
            elif h["measure"].get("decode_errors") or q.get("decode_stderr"):
                st["integrity"] = "CORRUPTED"
            else:
                st["integrity"] = "PASS_AUTOMATED"
            if q:
                rec["quality"] = {"lufs": q["integrated_lufs"], "true_peak": q["true_peak_dbfs"],
                                  "lead_ms": q["leading_silence_ms"], "trail_ms": q["trailing_silence_ms"],
                                  "pause_ms": q["longest_internal_pause_ms"], "speech_ratio": q["speech_ratio"]}
            qflags = (q or {}).get("flags", []) + (h or {}).get("flags", [])
            st["audio_quality"] = "PASS_WITH_MINOR_VARIATION" if qflags else "PASS_AUTOMATED"
            rec["issues"] += [str(f) for f in qflags]
            t = first.get(aid)
            if not t:
                st["transcript"] = "NOT_VERIFIED"
            else:
                rec["wer"], rec["cer"] = t.get("wer"), t.get("cer")
                rec["heard"] = heard_by_sha.get(a.get("file_sha256"), "")
                if aid in PRONUNCIATION:
                    st["transcript"] = "POSSIBLE_PRONUNCIATION_ERROR"
                    rec["issues"].append("pronunciation: " + PRONUNCIATION[aid])
                elif aid in SPELLING_ONLY:
                    st["transcript"] = "PASS_WITH_MINOR_VARIATION"
                    rec["transcript_note"] = SPELLING_ONLY[aid]
                elif t["status"] == "PASS":
                    st["transcript"] = "PASS_AUTOMATED"
                elif t["status"] == "PASS_WITH_MINOR_VARIATION":
                    st["transcript"] = "PASS_WITH_MINOR_VARIATION"
                elif second.get(aid, {}).get("second") == "PASS":
                    st["transcript"] = "PASS_WITH_MINOR_VARIATION"
                    rec["transcript_note"] = "first recognizer misheard; second recognizer matches the script"
                else:
                    st["transcript"] = {"POSSIBLE_TRUNCATION": "POSSIBLE_TRUNCATION",
                                        "POSSIBLE_TECHNICAL_ERROR": "POSSIBLE_TRANSCRIPT_ERROR"}.get(
                                            t["status"], "NEEDS_MANUAL_REVIEW")
            st["integration_readiness"] = "NOT_VERIFIED"  # no application player exists yet
            d = listening.get(aid)
            if d and d.get("file_sha256") == a.get("file_sha256"):
                st["manual_review"] = {"approved": "PASS_MANUAL", "flagged": "NEEDS_MANUAL_REVIEW",
                                       "rejected": "CONFIRMED_DEFECT"}[d["decision"]]
            else:
                st["manual_review"] = "NOT_VERIFIED"
        if sev & {"critical", "major"}:
            rec["issues"].append("script: " + "; ".join(x["issue"] for x in rec["findings"]
                                                       if x["severity"] in ("critical", "major")))
        rec["status"] = st
        bad = {v for k, v in st.items() if k not in ("integration_readiness", "manual_review")} - {
            "PASS_AUTOMATED", "PASS_WITH_MINOR_VARIATION", "NOT_VERIFIED"}
        rec["queues"] = (["critical"] if gen and bad else []) + (
            ["educational"] if gen and (a["category"] in EDUCATIONAL or rec["findings"]) else []) + (["full"] if gen else [])
        if not gen and sev & {"critical", "major"}:
            rec["recommended_action"] = "correct the script before it is generated (no credits spent yet)"
        elif gen and sev & {"critical", "major"}:
            rec["recommended_action"] = "owner decides: replacement script, then regeneration (billable)"
        elif gen and "POSSIBLE_PRONUNCIATION_ERROR" in st.values():
            rec["recommended_action"] = "listen; regenerate only if a listener confirms the error"
        records[aid] = rec

    (AUD / "per_file_audit.json").write_text(json.dumps({"clips": records}, indent=1, ensure_ascii=False) + "\n")
    out = ROOT / "docs" / "archive" / "2026-12-15-audit" / "per_file_audit.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    keys = ["integrity", "audio_quality", "transcript", "technical_accuracy", "speaker",
            "integration_readiness", "manual_review"]
    with out.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["asset_id", "category", "role", "voice", "batch", "generated", "duration_ms", "wer", "cer",
                    *keys, "script_findings", "queues", "recommended_action"])
        for r in records.values():
            w.writerow([r["asset_id"], r["category"], r["role"], r["voice"], r["batch"], r["generated"],
                        r.get("duration_ms") or "", r.get("wer", ""), r.get("cer", ""),
                        *[r["status"][k] for k in keys],
                        ";".join(f"{x['severity']}:{x['kind']}" for x in r["findings"]),
                        ";".join(r["queues"]), r.get("recommended_action", "")])
    summary = {k: dict(Counter(r["status"][k] for r in records.values())) for k in keys}
    summary["queues"] = dict(Counter(q for r in records.values() for q in r["queues"]))
    summary["batches"] = len({r["batch"] for r in records.values()})
    (AUD / "per_file_summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary, indent=1))
    assert not re.search(r"private/|\.mp3", out.read_text()), "csv must not carry paths"
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
