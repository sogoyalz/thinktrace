"""Transcript verification: does each clip say its expected words?

    uv run --group stt python -m tools.audio.transcript            # verify every validated clip (cached)
    uv run --group stt python -m tools.audio.transcript --limit 30 # quick sample
    uv run --group stt python -m tools.audio.transcript --engine fw:small.en

A local speech recognizer transcribes each unique file. The raw transcript is kept, both sides are
normalized (case, punctuation, numbers, spoken notation, contractions), and the words are aligned
to get word and character error rates, missing, substituted, inserted and repeated words.

Statuses:
  PASS                        identical after normalization
  PASS_WITH_MINOR_VARIATION   word error rate at most 5 percent, no technical or ending problems
  POSSIBLE_TRUNCATION         the last expected words were not heard
  POSSIBLE_TECHNICAL_ERROR    a technical term, number or notation word differs
  REVIEW_REQUIRED             any other disagreement
  TRANSCRIPTION_FAILED        the recognizer raised an error
  CONFIRMED_AUDIO_DEFECT      set only by a person, through tools.audio.review apply

A disagreement is evidence for a listener, not proof that the audio is wrong: recognizers also
make mistakes, especially with technical words. Nothing here triggers regeneration.

The audio is only transcribed for quality checks. It is not used to train or tune any model.
Transcripts are cached by (file sha256, engine, model revision): unchanged audio is never transcribed
again. Comparisons are cheap and are recomputed on every run with the current normalizer and verifier
versions, which are recorded with the results.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import re
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .scripts import REPO_ROOT

MANIFEST = REPO_ROOT / "content" / "audio" / "manifest.json"
RESULTS = REPO_ROOT / "docs" / "automation" / "TRANSCRIPT_VERIFICATION.json"
NORMALIZER_VERSION = 4
VERIFIER_VERSION = 1
DEFAULT_ENGINE = "mlx:mlx-community/whisper-large-v3-turbo"
MINOR_WER = 0.05

ONES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
        "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
CONTRACTIONS = {
    "it's": "it is", "that's": "that is", "there's": "there is", "what's": "what is", "let's": "let us",
    "i'd": "i would", "i'll": "i will", "i'm": "i am", "i've": "i have", "you're": "you are", "we're": "we are",
    "they're": "they are", "don't": "do not", "doesn't": "does not", "didn't": "did not", "isn't": "is not",
    "aren't": "are not", "wasn't": "was not", "can't": "cannot", "won't": "will not", "wouldn't": "would not",
    "shouldn't": "should not", "couldn't": "could not", "haven't": "have not", "hasn't": "has not",
    "we'll": "we will", "you'll": "you will", "it'll": "it will", "here's": "here is", "who's": "who is",
    "where's": "where is", "we've": "we have", "you've": "you have", "they'll": "they will", "he's": "he is",
    "she's": "she is", "can not": "cannot", "in queue": "enqueue", "de queue": "dequeue", "ok": "okay", "lo": "low", "hi": "high",
}
FILLERS = {"um", "uh", "ah", "hmm", "mm", "er", "erm"}  # hesitation sounds: recognizers drop or keep them freely
# Words a recognizer cannot tell apart by sound, and British/American spellings: both sides map to one form.
EQUIVALENT = {
    "cue": "queue", "q": "queue", "breath": "breadth", "route": "root", "write": "right", "then": "than",
    "past": "passed", "allowed": "aloud", "eye": "i", "recognise": "recognize", "judgement": "judgment",
    "memorised": "memorized", "practise": "practice", "behaviour": "behavior", "optimise": "optimize",
    "initialise": "initialize", "colour": "color", "analyse": "analyze",
}
SPOKEN_FORMS: list[tuple[str, Any]] = [  # recognizer notation -> the words the scripts use
    (r"\bo\s*\(\s*1\s*\)", " big o of one "),
    (r"\bo\s*\(", " big o of "),
    (r"\bbig[- ]o\b(?! of)", " big o of"),
    (r"\b([a-z0-9]+)\s*(?:\^\s*2|²)", r" \1 squared "),
    (r"\b([a-z0-9]+)\s*(?:\^\s*3|³)", r" \1 cubed "),
    (r"\b2\s*\^\s*n\b", " two to the n "),
    (r"\b\d+(?:-\d+){2,}\b", lambda m: " " + m.group(0).replace("-", " ") + " "),  # 10-5-12: a list
    (r"\b(\d+)\s*-\s*(\d+)\b", r" \1 to \2 "),  # 1-4: a range said aloud, "one to four"
    (r"(?<![\w])-(\d)", r" minus \1"),
    (r"\b([a-z])\s*-\s*(\d)", r"\1 minus \2"),
    (r"\b([a-z0-9])\s*\+\s*([a-z0-9])", r"\1 plus \2"),
    (r"\s\+\s", " plus "),
    (r"\s[*×]\s", " times "),
    (r"\s/\s", " over "),
    (r"\s*=\s*", " equals "),
    (r"%", " percent "),
    (r"&", " and "),
]
TECH = {
    "big", "o", "log", "squared", "cubed", "linear", "constant", "logarithmic", "quadratic", "exponential",
    "factorial", "bfs", "dfs", "bst", "avl", "lru", "fifo", "lifo", "api", "sql", "dp", "heap", "stack", "queue",
    "deque", "hash", "map", "set", "array", "tree", "graph", "node", "nodes", "edge", "edges", "pointer",
    "pointers", "index", "indices", "prefix", "suffix", "window", "binary", "search", "sort", "sorted", "merge",
    "recursion", "recursive", "memoization", "tabulation", "greedy", "dijkstra", "topological", "invariant",
    "trie", "minus", "plus", "times", "over", "infinity", "true", "false", "null", "none", "n", "k", "v", "e",
    "left", "right", "mid", "middle", "low", "high", "min", "max", "minimum", "maximum", "first", "last",
} | set(ONES) | set(TENS[2:]) | {"hundred", "thousand", "million"}


NUMBER_WORDS = set(ONES) | set(TENS[2:])


def number_words(n: int) -> str:
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + ("" if n % 10 == 0 else " " + ONES[n % 10])
    if n < 1000:
        rest = n % 100
        return ONES[n // 100] + " hundred" + ("" if rest == 0 else " " + number_words(rest))
    if n < 1_000_000:
        rest = n % 1000
        return number_words(n // 1000) + " thousand" + ("" if rest == 0 else " " + number_words(rest))
    return " ".join(ONES[int(d)] for d in str(n))


def normalize(text: str) -> list[str]:
    """Lowercase words with numbers, notation and contractions written out the way the scripts say them."""
    t = text.lower().replace("’", "'").replace("‘", "'")
    for pat, rep in SPOKEN_FORMS:
        t = re.sub(pat, rep, t)
    t = re.sub(r"(\d),(\d{3})", r"\1\2", t)
    t = re.sub(r"(\d+)'?s\b", lambda m: " " + number_words(int(m.group(1))) + "s ", t)  # 3s -> threes
    t = re.sub(r"\d+", lambda m: " " + number_words(int(m.group(0))) + " ", t)
    t = re.sub(r"[-_/]", " ", t)
    t = re.sub(r"[^a-z' ]", " ", t)
    words: list[str] = []
    for w in t.split():
        w = w.strip("'")
        if w.endswith("'s") and w[:-2] in NUMBER_WORDS:  # "five's" -> "fives"
            w = w[:-2] + "s"
        if not w or w in FILLERS:
            continue
        words.extend(EQUIVALENT.get(x, x) for x in CONTRACTIONS.get(w, w).split())
    out = " ".join(words)
    for k, v in CONTRACTIONS.items():
        if " " in k:
            out = out.replace(k, v)
    out = re.sub(r"\ba (hundred|thousand|million)\b", r"one \1", out)
    return join_letters(out.split())


def join_letters(words: list[str]) -> list[str]:
    """Spelled-out letters ("a b b") as one token, the way recognizers often write them ("abb")."""
    out: list[str] = []
    run: list[str] = []
    for w in [*words, ""]:
        if len(w) == 1:
            run.append(w)
            continue
        out.extend(["".join(run)] if len(run) >= 3 else run)
        run = []
        if w:
            out.append(w)
    return out


def align(ref: list[str], hyp: list[str]) -> list[tuple[str, str | None, str | None]]:
    """Word alignment by edit distance: ("ok"|"sub"|"del"|"ins", ref word, heard word)."""
    n, m = len(ref), len(hyp)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        d[i][0] = i
    for j in range(m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost = 0 if ref[i - 1] == hyp[j - 1] else 1
            d[i][j] = min(d[i - 1][j - 1] + cost, d[i - 1][j] + 1, d[i][j - 1] + 1)
    ops: list[tuple[str, str | None, str | None]] = []
    i, j = n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and d[i][j] == d[i - 1][j - 1] + (0 if ref[i - 1] == hyp[j - 1] else 1):
            ops.append(("ok" if ref[i - 1] == hyp[j - 1] else "sub", ref[i - 1], hyp[j - 1]))
            i, j = i - 1, j - 1
        elif i > 0 and d[i][j] == d[i - 1][j] + 1:
            ops.append(("del", ref[i - 1], None))
            i -= 1
        else:
            ops.append(("ins", None, hyp[j - 1]))
            j -= 1
    return ops[::-1]


def char_error_rate(ref: str, hyp: str) -> float:
    if not ref:
        return 0.0 if not hyp else 1.0
    prev = list(range(len(hyp) + 1))
    for i, a in enumerate(ref, 1):
        cur = [i] + [0] * len(hyp)
        for j, b in enumerate(hyp, 1):
            cur[j] = min(prev[j - 1] + (a != b), prev[j] + 1, cur[j - 1] + 1)
        prev = cur
    return prev[-1] / len(ref)


@dataclass
class Verdict:
    status: str
    wer: float
    cer: float
    missing: list[str] = field(default_factory=list)
    substituted: list[list[str]] = field(default_factory=list)
    inserted: list[str] = field(default_factory=list)
    repeated: list[str] = field(default_factory=list)
    technical: list[str] = field(default_factory=list)
    diff: list[list[Any]] = field(default_factory=list)


def join_compounds(ref: list[str], hyp: list[str]) -> list[str]:
    """Spell the heard words like the reference where they only differ by a space ("hashmap" / "hash map")."""
    pairs = {ref[i] + ref[i + 1]: [ref[i], ref[i + 1]] for i in range(len(ref) - 1)}
    out: list[str] = []
    i = 0
    while i < len(hyp):
        w = hyp[i]
        if w in pairs and w not in ref:
            out.extend(pairs[w])
        elif i + 1 < len(hyp) and w + hyp[i + 1] in ref and not any(
                ref[k] == w and ref[k + 1] == hyp[i + 1] for k in range(len(ref) - 1)):
            out.append(w + hyp[i + 1])
            i += 1
        else:
            out.append(w)
        i += 1
    return out


def compare(expected: str, heard: str) -> Verdict:
    ref = normalize(expected)
    hyp = join_compounds(ref, normalize(heard))
    ops = align(ref, hyp)
    errors = sum(1 for op in ops if op[0] != "ok")
    wer = errors / max(len(ref), 1)
    cer = char_error_rate(" ".join(ref), " ".join(hyp))
    v = Verdict(status="PASS", wer=round(wer, 4), cer=round(cer, 4), diff=[list(op) for op in ops])
    heard_seq = [h for _, _, h in ops]
    for idx, (kind, r, h) in enumerate(ops):
        if kind == "del" and r:
            v.missing.append(r)
        elif kind == "sub" and r and h:
            v.substituted.append([r, h])
        elif kind == "ins" and h:
            neighbours = {heard_seq[idx - 1] if idx else None, heard_seq[idx + 1] if idx + 1 < len(ops) else None}
            (v.repeated if h in neighbours else v.inserted).append(h)
            if h in TECH and h not in neighbours:
                v.technical.append(h)
        if kind in {"sub", "del"} and r in TECH:
            v.technical.append(r)
    tail = ops[-3:] if len(ref) >= 6 else []
    truncated = len(ref) >= 6 and sum(1 for op in tail if op[0] == "del") >= 2 and len(hyp) < len(ref)
    if errors == 0:
        v.status = "PASS"
    elif truncated:
        v.status = "POSSIBLE_TRUNCATION"
    elif v.technical:
        v.status = "POSSIBLE_TECHNICAL_ERROR"
    elif wer <= MINOR_WER:
        v.status = "PASS_WITH_MINOR_VARIATION"
    else:
        v.status = "REVIEW_REQUIRED"
    return v


Transcriber = Callable[[Path], str]


def load_engine(spec: str) -> tuple[Transcriber, str]:
    """'mlx:<hf repo>' (Apple GPU) or 'fw:<model>' (faster-whisper on CPU, int8). Returns (fn, model id)."""
    kind, _, model = spec.partition(":")
    if kind == "mlx":
        mlx_whisper = importlib.import_module("mlx_whisper")

        def run_mlx(path: Path) -> str:
            out = mlx_whisper.transcribe(str(path), path_or_hf_repo=model, language="en",
                                         condition_on_previous_text=False, temperature=0.0)
            return str(out.get("text", "")).strip()

        return run_mlx, f"mlx-whisper:{model}"
    if kind == "fw":
        fw = importlib.import_module("faster_whisper")
        engine = fw.WhisperModel(model, device="cpu", compute_type="int8")

        np = importlib.import_module("numpy")

        def run_fw(path: Path) -> str:
            # decode with ffmpeg (16 kHz mono float) rather than the bundled decoder, which breaks on some PyAV versions
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                                 capture_output=True, check=True).stdout
            audio = np.frombuffer(raw, dtype=np.float32)
            segments, _ = engine.transcribe(audio, language="en", beam_size=5, condition_on_previous_text=False)
            return " ".join(s.text.strip() for s in segments).strip()

        return run_fw, f"faster-whisper:{model}:int8"
    raise SystemExit(f"unknown engine {spec!r} (use mlx:<repo> or fw:<model>)")


def model_revision(model_id: str) -> str:
    """Best-effort pin of the downloaded weights: the Hugging Face snapshot hash if present."""
    repo = model_id.split(":", 1)[1].split(":")[0]
    if "/" not in repo:
        repo = f"Systran/faster-whisper-{repo}"
    ref = Path.home() / ".cache" / "huggingface" / "hub" / f"models--{repo.replace('/', '--')}" / "refs" / "main"
    return ref.read_text().strip() if ref.is_file() else "unknown"


def cache_key(sha: str, model_id: str, revision: str) -> str:
    raw = f"{sha}|{model_id}|{revision}"
    return hashlib.sha256(raw.encode()).hexdigest()[:24]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(assets: list[dict[str, Any]], transcribe: Transcriber, model_id: str, revision: str,
           store: dict[str, Any], root: Path = REPO_ROOT, save: Callable[[], None] | None = None,
           every: int = 25) -> list[dict[str, Any]]:
    """Transcribe each unique file once (unless cached) and compare it with every clip that uses it."""
    heard_by_key: dict[str, dict[str, Any]] = store.setdefault("transcripts", {})
    rows = []
    fresh = 0
    for a in assets:
        path = root / a["path"]
        if not path.is_file():
            rows.append({"asset_id": a["asset_id"], "path": a["path"], "status": "TRANSCRIPTION_FAILED",
                         "error": "file missing"})
            continue
        sha = a.get("file_sha256") or sha256(path)
        key = cache_key(sha, model_id, revision)
        entry = heard_by_key.get(key)
        if entry is None:
            started = time.time()
            try:
                entry = {"sha256": sha, "model": model_id, "revision": revision, "text": transcribe(path),
                         "seconds": round(time.time() - started, 2)}
            except Exception as exc:  # noqa: BLE001 - recorded, never retried in a loop
                entry = {"sha256": sha, "model": model_id, "revision": revision, "error": repr(exc)[:300]}
            heard_by_key[key] = entry
            fresh += 1
            if save and fresh % every == 0:
                save()
        if "error" in entry:
            rows.append({"asset_id": a["asset_id"], "path": a["path"], "status": "TRANSCRIPTION_FAILED",
                         "error": entry["error"]})
            continue
        v = compare(a.get("spoken_text", ""), entry["text"])
        rows.append({"asset_id": a["asset_id"], "path": a["path"], "category": a.get("category"),
                     "speaker_role": a.get("speaker_role"), "expected": a.get("spoken_text", ""),
                     "heard": entry["text"], "key": key, **v.__dict__})
    return rows


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    counts: dict[str, int] = {}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    scored = [r for r in rows if "wer" in r]
    return {"clips": len(rows), "status_counts": dict(sorted(counts.items())),
            "mean_wer": round(sum(r["wer"] for r in scored) / max(len(scored), 1), 4),
            "needs_listening": [r["asset_id"] for r in rows if r["status"] not in {"PASS", "PASS_WITH_MINOR_VARIATION"}]}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--engine", default=DEFAULT_ENGINE)
    ap.add_argument("--manifest", type=Path, default=MANIFEST)
    ap.add_argument("--results", type=Path, default=RESULTS)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--ids", nargs="*", help="only these asset ids")
    args = ap.parse_args(argv)
    manifest = json.loads(args.manifest.read_text())
    assets = [a for a in manifest["assets"] if a.get("status") == "validated" and a.get("path")]
    if args.ids:
        assets = [a for a in assets if a["asset_id"] in set(args.ids)]
    if args.limit:
        assets = assets[: args.limit]
    store: dict[str, Any] = json.loads(args.results.read_text()) if args.results.is_file() else {}
    transcribe, model_id = load_engine(args.engine)
    revision = model_revision(model_id)

    def save() -> None:
        args.results.parent.mkdir(parents=True, exist_ok=True)
        args.results.write_text(json.dumps(store, indent=1, ensure_ascii=False) + "\n")

    started = time.time()
    rows = verify(assets, transcribe, model_id, revision, store, save=save)
    summary = summarize(rows) | {"engine": model_id, "revision": revision, "normalizer_version": NORMALIZER_VERSION,
                                 "verifier_version": VERIFIER_VERSION, "seconds": round(time.time() - started, 1),
                                 "checked_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    if not args.limit and not args.ids:
        store["summary"] = summary
        store["clips"] = {r["asset_id"]: {k: v for k, v in r.items() if k not in {"diff", "expected", "heard"}}
                          for r in rows}
    save()
    print(f"{summary['clips']} clips with {model_id} in {summary['seconds']} s, mean WER {summary['mean_wer']}")
    for k, n in summary["status_counts"].items():
        print(f"  {k:<28}{n:>6}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
