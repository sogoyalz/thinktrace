"""Build a private, self-verifying audio pack (zip). No network.

    uv run python -m tools.audio.pack --output private/thinktrace-audio-pack.zip

Contents (all paths relative): audio/*.mp3, manifest.json, scripts/*.json,
transcripts/<lesson>.txt, rights.json, ledger.redacted.jsonl, SHA256SUMS.
After writing, the pack is extracted to a temp dir and every checksum is re-verified.
Copy the result to two places you control (e.g. external disk + private cloud).
Do not publish it until rights are confirmed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
import zipfile
from pathlib import Path

from .ledger import Ledger
from .plan import CHECKS_PATH, build_manifest
from .scripts import REPO_ROOT, SCRIPTS_DIR, ScriptError, load_config, load_groups

RIGHTS_PATH = REPO_ROOT / "content" / "audio" / "rights.json"
DEFAULT_LEDGER = REPO_ROOT / "private" / "ledger.jsonl"
# Fields never copied into the pack's ledger.
LEDGER_DROP = {"error"}
SECRET_RE = re.compile(rb"xi-api-key|sk_[A-Za-z0-9]{20,}|ELEVENLABS_API_KEY=\S")


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def collect(ledger: Ledger) -> dict[str, bytes]:
    """Map of pack-relative path -> bytes."""
    config = load_config()
    groups = load_groups(max_chars=int(config.get("max_chars_per_request", 2500)))
    checks = json.loads(CHECKS_PATH.read_text(encoding="utf-8")) if CHECKS_PATH.is_file() else {}
    manifest = build_manifest(groups, config, ledger, checks)
    files: dict[str, bytes] = {}
    for asset in manifest["assets"]:
        if asset["path"]:
            src = REPO_ROOT / asset["path"]
            data = src.read_bytes()
            if _sha(data) != asset["file_sha256"]:
                raise ValueError(f"{asset['asset_id']}: checksum mismatch, run validate --assets")
            rel = f"audio/{src.name}"
            files[rel] = data
            asset["path"] = rel
    files["manifest.json"] = (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode()
    for p in sorted(SCRIPTS_DIR.glob("*.json")):
        files[f"scripts/{p.name}"] = p.read_bytes()
    for g in groups:
        lines = [f"# {g.title} ({g.group_id}) - AI-generated fictional dialogue for practice", ""]
        lines += [f"{a.speaker_role.upper()}: {a.display_text}" for a in g.assets]
        files[f"transcripts/{g.group_id}.txt"] = ("\n".join(lines) + "\n").encode()
    if RIGHTS_PATH.is_file():
        files["rights.json"] = RIGHTS_PATH.read_bytes()
    redacted = [json.dumps({k: v for k, v in e.items() if k not in LEDGER_DROP}, sort_keys=True)
                for e in ledger.entries]
    files["ledger.redacted.jsonl"] = ("\n".join(redacted) + ("\n" if redacted else "")).encode()
    files["SHA256SUMS"] = "".join(f"{_sha(d)}  {n}\n" for n, d in sorted(files.items())).encode()
    return files


def write_pack(files: dict[str, bytes], output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    tmp = output.with_suffix(output.suffix + ".tmp")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data in sorted(files.items()):
            zf.writestr(name, data)
    tmp.replace(output)


def verify_pack(path: Path) -> list[str]:
    """Extract to a temp dir and re-check names, secrets and every checksum."""
    problems: list[str] = []
    with tempfile.TemporaryDirectory() as tmpdir, zipfile.ZipFile(path) as zf:
        for info in zf.infolist():
            n = info.filename
            if n.startswith("/") or ".." in Path(n).parts or ":" in n:
                problems.append(f"unsafe path in pack: {n}")
        if problems:
            return problems
        zf.extractall(tmpdir)
        root = Path(tmpdir)
        sums = (root / "SHA256SUMS").read_text().splitlines()
        listed = set()
        for line in sums:
            digest, name = line.split("  ", 1)
            listed.add(name)
            data = (root / name).read_bytes()
            if _sha(data) != digest:
                problems.append(f"checksum mismatch after extraction: {name}")
            if SECRET_RE.search(data):
                problems.append(f"possible secret in {name}")
            if str(REPO_ROOT).encode() in data:
                problems.append(f"absolute local path in {name}")
        extra = {i.filename for i in zf.infolist()} - listed - {"SHA256SUMS"}
        problems += [f"file not in SHA256SUMS: {n}" for n in sorted(extra)]
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--output", type=Path, default=REPO_ROOT / "private" / "thinktrace-audio-pack.zip")
    ap.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER)
    args = ap.parse_args(argv)
    try:
        files = collect(Ledger(args.ledger))
    except (ScriptError, ValueError) as exc:
        print(f"FAIL {exc}", file=sys.stderr)
        return 1
    write_pack(files, args.output)
    problems = verify_pack(args.output)
    audio = sum(1 for n in files if n.startswith("audio/"))
    print(f"wrote {args.output} ({len(files)} files, {audio} audio clips)")
    for p in problems:
        print(f"FAIL {p}", file=sys.stderr)
    if not problems:
        print("verified: extracted to a temp dir, all checksums match, no secrets or absolute paths found")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
