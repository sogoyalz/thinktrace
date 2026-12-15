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
AUDIT = ROOT / "private" / "audit" / "per_file_audit.json"

DECISIONS = {"approved", "flagged", "rejected"}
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


def page_rows(manifest: dict[str, Any], store: dict[str, Any] | None = None,
              audit: dict[str, Any] | None = None) -> list[dict[str, Any]]:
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
            "audit": (audit or {}).get(str(a["asset_id"]), {}),
        })
    return out


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>ThinkTrace listening review</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{font:15px/1.45 system-ui,sans-serif;margin:0;color:#1d2433;background:#f6f7f9}
header{position:sticky;top:0;background:#fff;border-bottom:1px solid #dde1e7;padding:10px 20px;z-index:1}
h1{font-size:18px;margin:0 0 6px}
.bar{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin:3px 0}
select,input[type=search]{font:inherit;padding:3px 6px}
button{font:inherit;padding:3px 10px;cursor:pointer}
main{padding:12px 20px;max-width:1150px}
.clip{background:#fff;border:1px solid #dde1e7;border-radius:8px;padding:12px 14px;margin:10px 0}
.clip.approved{border-left:5px solid #2e7d4f}.clip.flagged{border-left:5px solid #c77700}.clip.rejected{border-left:5px solid #b3261e}
.clip.playing{outline:2px solid #3b6fd8}
.meta{font-size:12px;color:#5b6475;display:flex;gap:10px;flex-wrap:wrap}
.tag{background:#eef1f6;border-radius:4px;padding:0 6px}.tag.bad{background:#fde7e5}.tag.crit{background:#b3261e;color:#fff}
.text{margin:6px 0}.spoken{color:#5b6475;font-size:13px}
audio{width:100%;margin:6px 0}
.decide{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.decide input[type=text]{flex:1;min-width:200px;font:inherit;padding:3px 6px}
.note{font-size:12px;color:#5b6475}
.box{font-size:13px;margin:4px 0;padding:6px 8px;background:#f8f9fb;border-radius:6px}
.st-PASS,.st-PASS_WITH_MINOR_VARIATION{background:#e3f3e8}.st-not-run{background:#eef1f6}
.st-REVIEW_REQUIRED,.st-POSSIBLE_TECHNICAL_ERROR,.st-POSSIBLE_TRUNCATION,.st-TRANSCRIPTION_FAILED{background:#fde7e5}
.finding{background:#fff4e5}
del{color:#b3261e}ins{color:#2e7d4f;text-decoration:none;font-weight:600}
table.st{font-size:12px;border-collapse:collapse}table.st td{padding:0 8px 0 0}
</style></head><body>
<header><h1>ThinkTrace listening review</h1>
<div class="bar">
<select id="queue"><option value="">all recordings</option><option value="critical">critical review queue</option>
<option value="educational">educational review queue</option><option value="sample">first sample (__SAMPLE__)</option></select>
<select id="state"><option value="">any decision</option><option value="none">not reviewed</option>
<option value="approved">approved</option><option value="flagged">flagged</option><option value="rejected">rejected</option></select>
<select id="issue"><option value="">any issue</option></select>
<select id="stt"><option value="">any transcript check</option><option value="ok">recognizer agrees</option>
<option value="bad">recognizer disagrees</option><option value="not-run">not checked</option></select>
<select id="cat"><option value="">all categories</option></select>
<select id="voice"><option value="">all voices</option></select>
<select id="batch"><option value="">all batches</option></select>
<input type="search" id="q" placeholder="search text, id or problem">
</div><div class="bar">
<label>speed <select id="speed"><option>0.75</option><option selected>1</option><option>1.25</option>
<option>1.5</option><option>2</option></select></label>
<label><input type="checkbox" id="auto"> play shown clips in order (auto-advance)</label>
<button id="resume">Resume at first unreviewed</button>
<button id="export">Export decisions</button>
<label><button id="importBtn">Import decisions</button><input type="file" id="importFile" accept="application/json" hidden></label>
<span id="counts" class="note"></span></div>
<div class="note">Plays local files from private/audio; no network. Decisions are saved in this browser as you go and
survive reloads; export them to record them with tools.audio.review apply. Synthetic speech: none of these are real people.
Automated checks (decode, loudness, local speech recognition, script review) are evidence for a listener, not a verdict.</div></header>
<main id="list"></main>
<script>
const ROWS = __DATA__;
const KEY = "thinktrace-review-v1";
const state = JSON.parse(localStorage.getItem(KEY) || "{}");
const save = () => localStorage.setItem(KEY, JSON.stringify(state));
const $ = id => document.getElementById(id);
function fill(sel, values){
  for (const v of [...new Set(values)].filter(Boolean).sort()) {
    const o = document.createElement("option"); o.value = o.textContent = v; sel.appendChild(o);
  }
}
fill($("cat"), ROWS.map(r => r.category));
fill($("voice"), ROWS.map(r => r.audit.voice || r.role));
fill($("batch"), ROWS.map(r => r.audit.batch));
fill($("issue"), ROWS.flatMap(r => r.audit.issues || []));
function esc(s){return String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));}
const OK = ["PASS", "PASS_WITH_MINOR_VARIATION"];
function sttBox(r){
  if (r.stt === "not-run") return `<div class="box st-not-run">transcript check: not run</div>`;
  const diff = r.diff.map(([k, a, b]) => k === "ok" ? esc(a) : k === "del" ? `<del>${esc(a)}</del>`
    : k === "ins" ? `<ins>+${esc(b)}</ins>` : `<del>${esc(a)}</del><ins>${esc(b)}</ins>`).join(" ");
  const cer = r.audit.cer != null ? ` · character error rate ${(r.audit.cer*100).toFixed(1)}%` : "";
  return `<div class="box st-${r.stt}"><b>${esc(r.stt)}</b> · word error rate ${(r.wer*100).toFixed(1)}%${cer}
    ${r.tech.length ? ` · technical words: ${esc(r.tech.join(", "))}` : ""}
    <div>heard: ${esc(r.heard)}</div>${r.stt.startsWith("PASS") && r.wer === 0 ? "" : `<div>expected vs heard: ${diff}</div>`}</div>`;
}
function auditBox(r){
  const a = r.audit; if (!a || !a.status) return "";
  const q = a.quality || {};
  const st = Object.entries(a.status).map(([k, v]) => `<td>${esc(k.replaceAll("_", " "))}: <b>${esc(v)}</b></td>`).join("");
  const f = (a.findings || []).map(x => `<div class="box finding"><b>script review, ${esc(x.severity)}</b>: ${esc(x.issue)}
    ${x.suggested_text ? `<div>suggested: ${esc(x.suggested_text)}</div>` : ""}</div>`).join("");
  return `<table class="st"><tr>${st}</tr></table>
    <div class="note">loudness ${q.lufs ?? "?"} LUFS · true peak ${q.true_peak ?? "?"} dBFS
    · lead ${q.lead_ms ?? "?"} ms · trail ${q.trail_ms ?? "?"} ms
    · longest pause ${q.pause_ms ?? "?"} ms ${a.recommended_action ? " · suggested action: " + esc(a.recommended_action) : ""}</div>${f}`;
}
function visible(){
  const q = $("q").value.toLowerCase(), qu = $("queue").value;
  return ROWS.filter(r => (!qu || (qu === "sample" ? r.sample : (r.audit.queues || []).includes(qu)))
    && (!$("cat").value || r.category === $("cat").value)
    && (!$("voice").value || (r.audit.voice || r.role) === $("voice").value)
    && (!$("batch").value || r.audit.batch === $("batch").value)
    && (!$("issue").value || (r.audit.issues || []).includes($("issue").value))
    && (!$("state").value || (state[r.id]?.decision || "none") === $("state").value)
    && (!q || (r.id + " " + r.display + " " + (r.problem || "") + " " + (r.group || "")).toLowerCase().includes(q))
    && (!$("stt").value || ($("stt").value === "not-run" ? r.stt === "not-run" : $("stt").value === "ok"
        ? OK.includes(r.stt) : ![...OK, "not-run"].includes(r.stt))));
}
function render(){
  const rows = visible();
  list.innerHTML = rows.map(r => {
    const s = state[r.id] || {}, a = r.audit || {};
    return `<div class="clip ${s.decision || ""}" data-id="${r.id}" id="c-${r.id}">
      <div class="meta"><b>${esc(r.id)}</b><span>${esc(r.category)}</span><span>${esc(a.voice || r.role)} (${esc(r.role)})</span>
      <span>${esc(r.problem || "")}</span><span>${esc(r.group || "")}</span><span>${esc(a.batch || "")}</span>
      <span>${r.ms ? (r.ms/1000).toFixed(1) + " s" : ""}</span>
      ${(a.queues || []).includes("critical") ? `<span class="tag crit">critical queue</span>` : ""}
      ${(a.issues || []).map(t => `<span class="tag bad">${esc(t)}</span>`).join("")}
      ${r.tags.map(t => `<span class="tag">${esc(t)}</span>`).join("")}
      ${r.also.length ? `<span class="tag">also used by ${r.also.length}: ${esc(r.also.join(", "))}</span>` : ""}</div>
      <div class="text">${esc(r.display)}</div>
      ${r.spoken !== r.display ? `<div class="spoken">spoken: ${esc(r.spoken)}</div>` : ""}
      <div class="note">${esc(r.note)}</div>
      ${sttBox(r)}${auditBox(r)}
      <audio controls preload="none" src="${esc(r.src)}"></audio>
      <div class="decide">
        <label><input type="radio" name="d-${r.id}" value="approved" ${s.decision==="approved"?"checked":""}> approve</label>
        <label><input type="radio" name="d-${r.id}" value="flagged" ${s.decision==="flagged"?"checked":""}> flag for review</label>
        <label><input type="radio" name="d-${r.id}" value="rejected" ${s.decision==="rejected"?"checked":""}> reject</label>
        <input type="text" data-k="reason" placeholder="reason (required to flag or reject)" value="${esc(s.reason || "")}">
        <input type="text" data-k="action" placeholder="suggested corrective action" value="${esc(s.action || "")}">
      </div></div>`;
  }).join("");
  for (const el of list.querySelectorAll("audio")) el.playbackRate = +$("speed").value;
  const vals = Object.values(state);
  const n = d => vals.filter(s => s.decision === d).length;
  counts.textContent = `${rows.length} shown · ${vals.filter(s => s.decision).length} reviewed · ${n("flagged")} flagged`
    + ` · ${n("rejected")} rejected · ${ROWS.length} files`;
}
list.addEventListener("change", e => {
  const card = e.target.closest(".clip"); if (!card) return;
  const id = card.dataset.id, r = ROWS.find(x => x.id === id);
  const s = state[id] || (state[id] = {sha: r.sha});
  if (e.target.type === "radio") s.decision = e.target.value;
  if (e.target.type === "text") s[e.target.dataset.k] = e.target.value;
  s.reviewed_at = new Date().toISOString(); save();
  card.className = "clip " + (s.decision || "");
});
list.addEventListener("play", e => {
  for (const c of list.querySelectorAll(".clip.playing")) c.classList.remove("playing");
  e.target.closest(".clip").classList.add("playing"); e.target.playbackRate = +$("speed").value;
  for (const other of list.querySelectorAll("audio")) if (other !== e.target) other.pause();
}, true);
list.addEventListener("ended", e => {
  if (!$("auto").checked) return;
  const next = e.target.closest(".clip").nextElementSibling;
  if (next) { next.scrollIntoView({block: "center"}); next.querySelector("audio").play(); }
}, true);
$("speed").addEventListener("change", () => { for (const el of list.querySelectorAll("audio")) el.playbackRate = +$("speed").value; });
for (const id of ["queue", "cat", "stt", "state", "voice", "batch", "issue"]) $(id).addEventListener("change", render);
$("q").addEventListener("input", render);
$("resume").addEventListener("click", () => {
  const r = visible().find(x => !state[x.id]?.decision);
  if (r) { const el = document.getElementById("c-" + r.id); el.scrollIntoView({block: "center"}); el.querySelector("audio").play(); }
});
$("export").addEventListener("click", () => {
  const out = {schema_version: 1, exported_at: new Date().toISOString(),
    decisions: Object.entries(state).filter(([, s]) => s.decision).map(([id, s]) => ({asset_id: id, ...s}))};
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([JSON.stringify(out, null, 1)], {type: "application/json"}));
  a.download = "thinktrace-listening-review.json"; a.click();
});
$("importBtn").addEventListener("click", () => $("importFile").click());
$("importFile").addEventListener("change", async e => {
  const f = e.target.files[0]; if (!f) return;
  const data = JSON.parse(await f.text()); let n = 0;
  for (const d of data.decisions || []) {
    const r = ROWS.find(x => x.id === d.asset_id);
    if (!r || d.sha !== r.sha) continue;  // only decisions about the exact file on disk
    const {asset_id, ...rest} = d; state[asset_id] = rest; n++;
  }
  save(); render(); alert(`imported ${n} decisions`);
});
render();
</script></body></html>
"""


def build(manifest: dict[str, Any], store: dict[str, Any] | None = None, audit: dict[str, Any] | None = None) -> str:
    rows = page_rows(manifest, store, audit)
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
        elif decision in ("flagged", "rejected") and not str(d.get("reason") or "").strip():
            problems.append(f"{aid}: {decision} without a reason")
        else:
            record["decisions"][aid] = {"decision": decision, "reason": str(d.get("reason") or "").strip(),
                                        "action": str(d.get("action") or "").strip(),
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
        audit = json.loads(AUDIT.read_text()).get("clips", {}) if AUDIT.is_file() else {}
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(build(manifest, store, audit))
        rows = page_rows(manifest, store, audit)
        print(f"wrote {OUT.relative_to(ROOT)}: {len(rows)} files, {sum(r['sample'] for r in rows)} in the first sample")
        return 0
    existing = json.loads(RESULTS.read_text()) if RESULTS.exists() else None
    record, problems = apply(manifest, json.loads(args.results.read_text()), existing)
    for p in problems:
        print("rejected:", p)
    RESULTS.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n")
    flagged = [k for k, v in record["decisions"].items() if v["decision"] in ("flagged", "rejected")]
    print(f"recorded {len(record['decisions'])} decisions ({len(flagged)} flagged or rejected) in {RESULTS.relative_to(ROOT)}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
