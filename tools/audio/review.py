"""Offline listening review for the generated audio library.

    uv run python -m tools.audio.review build            # writes private/review/index.html
    uv run python -m tools.audio.review apply results.json

`build` makes a self-contained HTML page that plays the existing files from private/audio
(no network, no ElevenLabs). It lists every validated clip and marks a representative sample
to review first: every category, every voice, and the clips most likely to be misread
(big O and other notation, acronyms, long narration, dialogue).

`apply` takes the JSON the page exports and records the decisions in
content/audio/listening_review.json. Only an actual listening decision made in the page is
recorded; nothing here marks audio as reviewed on its own.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "content" / "audio" / "manifest.json"
OUT = ROOT / "private" / "review" / "index.html"
RESULTS = ROOT / "content" / "audio" / "listening_review.json"
TRANSCRIPTS = ROOT / "docs" / "automation" / "TRANSCRIPT_VERIFICATION.json"

DECISIONS = {"approved", "flagged"}
ACRONYMS = re.compile(r"\b(BFS|DFS|BST|AVL|LRU|FIFO|LIFO|API|SQL|DP)\b")
NOTATION = re.compile(r"\b(big O|O of|log n|n log n|n squared|two to the n|squared|cubed)\b", re.I)
NEW_VOICES = {"interviewer-b", "candidate-b", "instructor"}
LONG_CHARS = 250
PER_CATEGORY = 6


def risk_tags(asset: dict[str, Any]) -> list[str]:
    """Why a clip is worth hearing early: the things speech synthesis most often gets wrong."""
    text = str(asset.get("spoken_text", ""))
    tags = []
    if NOTATION.search(text):
        tags.append("notation")
    if ACRONYMS.search(text) or ACRONYMS.search(str(asset.get("display_text", ""))):
        tags.append("acronym")
    if len(text) >= LONG_CHARS:
        tags.append("long")
    if asset.get("speaker_role") in NEW_VOICES:
        tags.append("new-voice")
    if str(asset.get("speaker_role", "")).startswith("candidate"):
        tags.append("dialogue")
    return tags


OK_STATUSES = {"PASS", "PASS_WITH_MINOR_VARIATION"}


def transcript_checks(rows: list[dict[str, Any]], store: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """asset_id -> the local recognizer's result for that clip's file, compared with its spoken text now."""
    from .transcript import compare  # local import: the review page works without the stt group installed

    heard_by_sha: dict[str, str] = {}
    for entry in (store.get("transcripts") or {}).values():
        if "text" in entry:
            heard_by_sha.setdefault(entry["sha256"], entry["text"])
    out = {}
    for a in rows:
        heard = heard_by_sha.get(str(a.get("file_sha256")))
        if heard is None:
            continue
        v = compare(str(a.get("spoken_text", "")), heard)
        out[str(a["asset_id"])] = {"status": v.status, "wer": v.wer, "heard": heard, "diff": v.diff,
                                   "technical": sorted(set(v.technical))}
    return out


def sample(assets: list[dict[str, Any]], per_category: int = PER_CATEGORY) -> set[str]:
    """A small, deterministic sample: per category, the riskiest clips first, every voice covered."""
    by_cat: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for a in assets:
        by_cat[str(a["category"])].append(a)
    picked: set[str] = set()
    for items in by_cat.values():
        ranked = sorted(items, key=lambda a: (-len(risk_tags(a)), str(a["asset_id"])))
        roles_seen: set[str] = set()
        chosen: list[str] = []
        for a in ranked:  # first make sure every voice in the category is heard once
            if a["speaker_role"] not in roles_seen:
                roles_seen.add(str(a["speaker_role"]))
                chosen.append(str(a["asset_id"]))
        for a in ranked:
            if len(chosen) >= max(per_category, len(roles_seen)):
                break
            if a["asset_id"] not in chosen:
                chosen.append(str(a["asset_id"]))
        picked.update(chosen)
    return picked


def unique_files(assets: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """One row per audio file: clips that replay an identical file are listed under the first one."""
    seen: dict[str, dict[str, Any]] = {}
    for a in assets:
        key = str(a["file_sha256"])
        if key in seen:
            seen[key].setdefault("also", []).append(a["asset_id"])
        else:
            seen[key] = dict(a)
    return list(seen.values())


def page_rows(manifest: dict[str, Any], store: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    assets = [a for a in manifest["assets"] if a.get("status") == "validated" and a.get("path")]
    rows = unique_files(assets)
    checks = transcript_checks(rows, store or {})
    # the sample: every category and voice, plus every clip the recognizer disagrees with
    chosen = sample(rows) | {aid for aid, c in checks.items() if c["status"] not in OK_STATUSES}
    out = []
    for a in rows:
        check = checks.get(str(a["asset_id"]))
        out.append({
            "id": a["asset_id"], "group": a.get("lesson_id"), "category": a["category"],
            "problem": a.get("problem_id"), "role": a["speaker_role"], "note": a.get("note") or "",
            "display": a.get("display_text", ""), "spoken": a.get("spoken_text", ""),
            "src": "../audio/" + Path(str(a["path"])).name, "sha": a["file_sha256"],
            "ms": a.get("duration_ms"), "tags": risk_tags(a), "sample": a["asset_id"] in chosen,
            "also": a.get("also", []),
            "stt": check["status"] if check else "not-run", "wer": check["wer"] if check else None,
            "heard": check["heard"] if check else "", "diff": check["diff"] if check else [],
            "tech": check["technical"] if check else [],
        })
    return out


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>ThinkTrace listening review</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{font:15px/1.45 system-ui,sans-serif;margin:0;color:#1d2433;background:#f6f7f9}
header{position:sticky;top:0;background:#fff;border-bottom:1px solid #dde1e7;padding:12px 20px;z-index:1}
h1{font-size:18px;margin:0 0 8px}
.bar{display:flex;gap:12px;flex-wrap:wrap;align-items:center}
select,input[type=search]{font:inherit;padding:4px 6px}
button{font:inherit;padding:4px 10px;cursor:pointer}
main{padding:12px 20px;max-width:1100px}
.clip{background:#fff;border:1px solid #dde1e7;border-radius:8px;padding:12px 14px;margin:10px 0}
.clip.approved{border-left:5px solid #2e7d4f}.clip.flagged{border-left:5px solid #b3261e}
.meta{font-size:12px;color:#5b6475;display:flex;gap:10px;flex-wrap:wrap}
.tag{background:#eef1f6;border-radius:4px;padding:0 6px}
.text{margin:6px 0}.spoken{color:#5b6475;font-size:13px}
audio{width:100%;margin:6px 0}
.decide{display:flex;gap:12px;align-items:center;flex-wrap:wrap}
.decide input[type=text]{flex:1;min-width:240px;font:inherit;padding:3px 6px}
.note{font-size:12px;color:#5b6475}
.stt{font-size:13px;margin:4px 0;padding:6px 8px;background:#f8f9fb;border-radius:6px}
.st-PASS,.st-PASS_WITH_MINOR_VARIATION{background:#e3f3e8}.st-not-run{background:#eef1f6}
.st-REVIEW_REQUIRED,.st-POSSIBLE_TECHNICAL_ERROR,.st-POSSIBLE_TRUNCATION,.st-TRANSCRIPTION_FAILED{background:#fde7e5}
del{color:#b3261e}ins{color:#2e7d4f;text-decoration:none;font-weight:600}
</style></head><body>
<header><h1>ThinkTrace listening review</h1>
<div class="bar">
<label><input type="checkbox" id="onlySample" checked> sample first (__SAMPLE__ clips)</label>
<select id="cat"><option value="">all categories</option></select>
<select id="state"><option value="">any decision</option><option value="none">not decided</option>
<option value="approved">approved</option><option value="flagged">flagged</option></select>
<select id="stt"><option value="">any transcript check</option><option value="ok">recognizer agrees</option>
<option value="bad">recognizer disagrees</option><option value="not-run">not checked</option></select>
<input type="search" id="q" placeholder="search text or id">
<button id="export">Export decisions</button>
<span id="counts" class="note"></span></div>
<div class="note">Plays local files from private/audio. Decisions are kept in this browser until exported.
Synthetic speech: none of these are real candidates or interviewers. The transcript check is a local
speech recognizer: a disagreement means "listen to this", not "this is wrong".</div></header>
<main id="list"></main>
<script>
const ROWS = __DATA__;
const KEY = "thinktrace-review-v1";
const state = JSON.parse(localStorage.getItem(KEY) || "{}");
const save = () => localStorage.setItem(KEY, JSON.stringify(state));
const cats = [...new Set(ROWS.map(r => r.category))].sort();
for (const c of cats) { const o = document.createElement("option"); o.value = o.textContent = c; cat.appendChild(o); }
function esc(s){return String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));}
function sttBox(r){
  if (r.stt === "not-run") return `<div class="stt st-not-run">transcript check: not run</div>`;
  const diff = r.diff.map(([k, a, b]) => k === "ok" ? esc(a) : k === "del" ? `<del>${esc(a)}</del>`
    : k === "ins" ? `<ins>+${esc(b)}</ins>` : `<del>${esc(a)}</del><ins>${esc(b)}</ins>`).join(" ");
  return `<div class="stt st-${r.stt}"><b>${esc(r.stt)}</b> · word error rate ${(r.wer*100).toFixed(1)}%
    ${r.tech.length ? ` · technical words: ${esc(r.tech.join(", "))}` : ""}
    <div>heard: ${esc(r.heard)}</div>${r.stt.startsWith("PASS") && r.wer === 0 ? "" : `<div>expected vs heard: ${diff}</div>`}</div>`;
}
function render(){
  const q = document.getElementById("q").value.toLowerCase();
  const rows = ROWS.filter(r => (!onlySample.checked || r.sample) && (!cat.value || r.category === cat.value)
    && (!document.getElementById("state").value || (state[r.id]?.decision || "none") === document.getElementById("state").value)
    && (!q || (r.id + " " + r.display).toLowerCase().includes(q))
    && (!stt.value || (stt.value === "not-run" ? r.stt === "not-run" : stt.value === "ok"
        ? ["PASS", "PASS_WITH_MINOR_VARIATION"].includes(r.stt) : !["PASS", "PASS_WITH_MINOR_VARIATION", "not-run"].includes(r.stt))));
  list.innerHTML = rows.map(r => {
    const s = state[r.id] || {};
    return `<div class="clip ${s.decision || ""}" data-id="${r.id}">
      <div class="meta"><b>${esc(r.id)}</b><span>${esc(r.category)}</span><span>${esc(r.role)}</span>
      <span>${esc(r.problem || "")}</span><span>${r.ms ? (r.ms/1000).toFixed(1) + " s" : ""}</span>
      ${r.tags.map(t => `<span class="tag">${esc(t)}</span>`).join("")}
      ${r.also.length ? `<span class="tag">also used by ${r.also.length}</span>` : ""}</div>
      <div class="text">${esc(r.display)}</div>
      ${r.spoken !== r.display ? `<div class="spoken">spoken: ${esc(r.spoken)}</div>` : ""}
      <div class="note">${esc(r.note)}</div>
      ${sttBox(r)}
      <audio controls preload="none" src="${esc(r.src)}"></audio>
      <div class="decide">
        <label><input type="radio" name="d-${r.id}" value="approved" ${s.decision==="approved"?"checked":""}> sounds right</label>
        <label><input type="radio" name="d-${r.id}" value="flagged" ${s.decision==="flagged"?"checked":""}> flag for regeneration</label>
        <input type="text" placeholder="reason (required when flagged)" value="${esc(s.reason || "")}">
      </div></div>`;
  }).join("");
  const done = Object.values(state).filter(s => s.decision).length;
  const flagged = Object.values(state).filter(s => s.decision === "flagged").length;
  counts.textContent = `${rows.length} shown · ${done} decided · ${flagged} flagged · ${ROWS.length} files`;
}
list.addEventListener("change", e => {
  const card = e.target.closest(".clip"); if (!card) return;
  const id = card.dataset.id, r = ROWS.find(x => x.id === id);
  const s = state[id] || (state[id] = {sha: r.sha});
  if (e.target.type === "radio") s.decision = e.target.value;
  if (e.target.type === "text") s.reason = e.target.value;
  s.reviewed_at = new Date().toISOString(); save(); render();
});
for (const el of [onlySample, cat, stt, document.getElementById("state")]) el.addEventListener("change", render);
document.getElementById("q").addEventListener("input", render);
document.getElementById("export").addEventListener("click", () => {
  const out = {schema_version: 1, exported_at: new Date().toISOString(),
    decisions: Object.entries(state).filter(([, s]) => s.decision).map(([id, s]) => ({asset_id: id, ...s}))};
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([JSON.stringify(out, null, 1)], {type: "application/json"}));
  a.download = "thinktrace-listening-review.json"; a.click();
});
render();
</script></body></html>
"""


def build(manifest: dict[str, Any], store: dict[str, Any] | None = None) -> str:
    rows = page_rows(manifest, store)
    data = json.dumps(rows, ensure_ascii=False).replace("</", "<\\/")
    return PAGE.replace("__DATA__", data).replace("__SAMPLE__", str(sum(r["sample"] for r in rows)))


def apply(manifest: dict[str, Any], exported: dict[str, Any], existing: dict[str, Any] | None) -> tuple[dict[str, Any], list[str]]:
    """Merge exported page decisions into the review record. Returns (record, problems)."""
    by_id = {a["asset_id"]: a for a in manifest["assets"] if a.get("status") == "validated"}
    record = existing or {"schema_version": 1, "note": "decisions from an actual listening session in tools/audio/review.py; "
                          "clips not listed here have not been reviewed by ear", "decisions": {}}
    problems = []
    for d in exported.get("decisions", []):
        aid, decision = d.get("asset_id"), d.get("decision")
        if aid not in by_id:
            problems.append(f"{aid}: not a validated clip in the manifest")
        elif decision not in DECISIONS:
            problems.append(f"{aid}: decision {decision!r} is not approved or flagged")
        elif d.get("sha") != by_id[aid]["file_sha256"]:
            problems.append(f"{aid}: reviewed a different file than the manifest now holds")
        elif decision == "flagged" and not str(d.get("reason") or "").strip():
            problems.append(f"{aid}: flagged without a reason")
        else:
            record["decisions"][aid] = {"decision": decision, "reason": str(d.get("reason") or "").strip(),
                                        "file_sha256": d["sha"], "reviewed_at": d.get("reviewed_at")}
    record["updated_at"] = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    return record, problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build", help="write private/review/index.html")
    ap_apply = sub.add_parser("apply", help="record decisions exported from the page")
    ap_apply.add_argument("results", type=Path)
    args = ap.parse_args()
    manifest = json.loads(MANIFEST.read_text())
    if args.cmd == "build":
        store = json.loads(TRANSCRIPTS.read_text()) if TRANSCRIPTS.is_file() else {}
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(build(manifest, store))
        rows = page_rows(manifest, store)
        print(f"wrote {OUT.relative_to(ROOT)}: {len(rows)} files, {sum(r['sample'] for r in rows)} in the first sample")
        return 0
    existing = json.loads(RESULTS.read_text()) if RESULTS.exists() else None
    record, problems = apply(manifest, json.loads(args.results.read_text()), existing)
    for p in problems:
        print("rejected:", p)
    RESULTS.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n")
    flagged = [k for k, v in record["decisions"].items() if v["decision"] == "flagged"]
    print(f"recorded {len(record['decisions'])} decisions ({len(flagged)} flagged) in {RESULTS.relative_to(ROOT)}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
