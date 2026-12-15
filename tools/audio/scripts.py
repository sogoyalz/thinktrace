"""Load and validate authored audio scripts and generation config. No network."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .speech import to_spoken

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "content" / "audio" / "scripts"
CONFIG_PATH = REPO_ROOT / "content" / "audio" / "config.json"

ROLES = {"interviewer", "candidate", "coach", "narrator",
         # expansion cast: second interviewer, second candidate, course/AlgoHear instructor
         "interviewer-b", "candidate-b", "instructor"}
PRIORITIES = ("P0", "P1", "P2", "P3")
REVIEW_STATES = {"draft", "approved", "rejected"}
CATEGORIES = {
    "prompt-bank", "worked-interview", "contrast-interview", "drill", "onboarding", "concept",
    # Phase 2 expansion (content/audio/expansion/inventory.json)
    "full-interview", "weak-variant", "recovery-interview", "comparison", "interviewer-bank", "course", "algohear",
    "exercise", "debugging", "coaching", "voice-sample",
    # advanced modules (owner directive 2026-12-15, section 10)
    "pressure", "solution-studio", "branching", "communication-gym", "speech-code", "behavioral", "interruptions",
    "system-design",
    # content modules 7, 17-22, 25 and 26 (owner request 2026-12-15); drafts until the owner approves them
    "knowledge", "resume", "code-review",
}
# Expansion scripts must say what they teach and which app module plays them.
EXPANSION_CATEGORIES = {
    "full-interview", "weak-variant", "recovery-interview", "comparison", "interviewer-bank", "course", "algohear",
    "exercise", "debugging", "coaching", "voice-sample",
    # advanced modules (owner directive 2026-12-15, section 10)
    "pressure", "solution-studio", "branching", "communication-gym", "speech-code", "behavioral", "interruptions",
    "system-design", "knowledge", "resume", "code-review",
}
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
# Notation a TTS voice reads badly: O(n), -1, ==, snake_case, x * y, a % b.
SYMBOL_RE = re.compile(r"O\(|(?<![\w])-\d|==|!=|<=|>=|\b[a-z]+_[a-z_]+\b|\s[*/%]\s|×")


class ScriptError(ValueError):
    """Raised with every validation problem found, one per line."""


@dataclass(frozen=True)
class Asset:
    asset_id: str
    group_id: str
    priority: str
    category: str
    speaker_role: str
    display_text: str
    spoken_text: str
    note: str
    order: int

    @property
    def chars(self) -> int:
        return len(self.spoken_text)


@dataclass
class Group:
    group_id: str
    title: str
    priority: str
    sequence: int
    category: str
    review_status: str
    allow_partial: bool
    problem_id: str | None
    assets: list[Asset] = field(default_factory=list)

    @property
    def chars(self) -> int:
        return sum(a.chars for a in self.assets)

    @property
    def approved(self) -> bool:
        return self.review_status == "approved"


def load_groups(scripts_dir: Path = SCRIPTS_DIR, max_chars: int = 2500) -> list[Group]:
    errors: list[str] = []
    groups: list[Group] = []
    seen_ids: dict[str, str] = {}
    reused: list[tuple[str, str, str]] = []
    files = sorted(scripts_dir.glob("*.json"))
    if not files:
        raise ScriptError(f"no script files in {scripts_dir}")
    for path in files:
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"{path.name}: invalid JSON: {exc}")
            continue
        where = path.name
        gid = raw.get("group_id")
        if gid != path.stem:
            errors.append(f"{where}: group_id {gid!r} must equal file name {path.stem!r}")
        if raw.get("schema_version") != 1:
            errors.append(f"{where}: schema_version must be 1")
        if raw.get("priority") not in PRIORITIES:
            errors.append(f"{where}: bad priority {raw.get('priority')!r}")
        if raw.get("category") not in CATEGORIES:
            errors.append(f"{where}: bad category {raw.get('category')!r}")
        if raw.get("review_status") not in REVIEW_STATES:
            errors.append(f"{where}: bad review_status {raw.get('review_status')!r}")
        if raw.get("category") in EXPANSION_CATEGORIES:
            for key in ("objective", "integration"):
                if not isinstance(raw.get(key), str) or not raw[key].strip():
                    errors.append(f"{where}: expansion scripts need a non-empty {key!r}")
        if not isinstance(raw.get("sequence"), int):
            errors.append(f"{where}: sequence must be an integer")
        turns = raw.get("turns")
        if not isinstance(turns, list) or not turns:
            errors.append(f"{where}: turns must be a non-empty list")
            continue
        group = Group(
            group_id=str(gid),
            title=str(raw.get("title", "")),
            priority=str(raw.get("priority")),
            sequence=raw.get("sequence") if isinstance(raw.get("sequence"), int) else 0,
            category=str(raw.get("category")),
            review_status=str(raw.get("review_status")),
            allow_partial=bool(raw.get("allow_partial", False)),
            problem_id=raw.get("problem_id"),
        )
        for i, turn in enumerate(turns):
            tid = turn.get("id")
            loc = f"{where}[{i}]"
            if not isinstance(tid, str) or not ID_RE.match(tid):
                errors.append(f"{loc}: bad id {tid!r} (lowercase letters, digits, hyphens)")
                continue
            if tid in seen_ids:
                errors.append(f"{loc}: duplicate id {tid!r} (also in {seen_ids[tid]})")
            seen_ids[tid] = where
            speaker = turn.get("speaker")
            if speaker not in ROLES:
                errors.append(f"{loc}: unknown speaker {speaker!r}")
            text = turn.get("text")
            if not isinstance(text, str) or not text.strip():
                errors.append(f"{loc}: empty text")
                continue
            if "reuse" in turn:  # plays an existing clip; nothing to generate
                reused.append((where, tid, str(turn["reuse"])))
                continue
            spoken = turn.get("spoken") or (to_spoken(text) if raw.get("auto_spoken") else text)
            if not isinstance(spoken, str) or not spoken.strip():
                errors.append(f"{loc}: empty spoken text")
                continue
            if len(spoken) > max_chars:
                errors.append(f"{loc}: spoken text {len(spoken)} chars exceeds {max_chars}")
            if re.search(r"[<>{}\[\]]|TODO|TBD", spoken):
                errors.append(f"{loc}: spoken text contains placeholder or bracket characters")
            notation = SYMBOL_RE.search(spoken)
            if notation:
                errors.append(f"{loc}: spoken text has code notation ({notation.group(0)!r}); "
                              "add a 'spoken' field that says it in words")
            group.assets.append(
                Asset(
                    asset_id=tid,
                    group_id=group.group_id,
                    priority=group.priority,
                    category=group.category,
                    speaker_role=str(speaker),
                    display_text=text,
                    spoken_text=spoken,
                    note=str(turn.get("note", "")),
                    order=i,
                )
            )
        groups.append(group)
    generated_ids = {a.asset_id for g in groups for a in g.assets}
    for where, tid, target in reused:
        if target not in generated_ids:
            errors.append(f"{where}: {tid} reuses unknown clip {target!r}")
    if errors:
        raise ScriptError("\n".join(errors))
    groups.sort(key=lambda g: (PRIORITIES.index(g.priority), g.sequence, g.group_id))
    return groups


def load_config(path: Path = CONFIG_PATH) -> dict[str, Any]:
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return data


def voice_for(config: dict[str, Any], role: str) -> str | None:
    """Resolve the approved voice_id for a role, following same_as links."""
    voices = config.get("voices", {})
    seen: set[str] = set()
    while role in voices and "same_as" in voices[role]:
        if role in seen:
            return None
        seen.add(role)
        role = voices[role]["same_as"]
    entry = voices.get(role) or {}
    vid = entry.get("voice_id")
    return vid if isinstance(vid, str) and vid else None


def request_payload(asset: Asset, config: dict[str, Any]) -> dict[str, Any] | None:
    """Exact generation inputs for one asset, or None if config is incomplete."""
    voice_id = voice_for(config, asset.speaker_role)
    model_id = config.get("model_id")
    if not voice_id or not model_id:
        return None
    return {
        "voice_id": voice_id,
        "model_id": model_id,
        "output_format": config.get("output_format"),
        "voice_settings": config.get("voice_settings") or {},
        "text": asset.spoken_text,
    }


def canonical_digest(payload: dict[str, Any]) -> str:
    blob = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def execution_blockers(config: dict[str, Any], groups: list[Group]) -> list[str]:
    """Reasons a real (paid) run must not start. Empty list means config is ready."""
    out = []
    if not config.get("model_id"):
        out.append("config.model_id is not set (choose and verify a model)")
    rate = config.get("credits_per_char")
    if not isinstance(rate, (int, float)) or rate <= 0:
        out.append("config.credits_per_char is not set (verify the account's rate for the chosen model)")
    roles = {a.speaker_role for g in groups for a in g.assets}
    for role in sorted(roles):
        if not voice_for(config, role):
            out.append(f"voice for role {role!r} is not approved (config.voices.{role}.voice_id)")
    return out
