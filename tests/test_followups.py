from __future__ import annotations

import json
import shutil
from pathlib import Path

from tools.audio import followups
from tools.audio.scripts import load_groups

PROBLEMS = Path(__file__).resolve().parents[1] / "content" / "problems"


def test_build_uses_pack_wording_and_validates(tmp_path: Path) -> None:
    doc = followups.build("pair-sum", priority="P0")
    problem = json.loads((PROBLEMS / "pair-sum" / "problem.json").read_text())
    assert [t["text"] for t in doc["turns"]] == [f["text"] for f in problem["follow_ups"]] + [
        h["text"] for h in problem["hints"]]
    (tmp_path / "fu-pair-sum.json").write_text(json.dumps(doc))
    [group] = load_groups(tmp_path)
    assert len(group.assets) == 6 and group.approved


def test_check_detects_drift(tmp_path: Path) -> None:
    probs = tmp_path / "problems"
    shutil.copytree(PROBLEMS / "pair-sum", probs / "pair-sum")
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    (scripts / "fu-pair-sum.json").write_text(json.dumps(followups.build("pair-sum", probs)))
    assert followups.check(scripts, probs) == []
    p = json.loads((probs / "pair-sum" / "problem.json").read_text())
    p["hints"][0]["text"] = "Changed."
    (probs / "pair-sum" / "problem.json").write_text(json.dumps(p))
    assert followups.check(scripts, probs)


def test_every_pack_builds_valid_spoken_scripts(tmp_path: Path) -> None:
    for pid in sorted(d.name for d in PROBLEMS.iterdir() if d.is_dir()):
        (tmp_path / f"fu-{pid}.json").write_text(json.dumps(followups.build(pid)))
    groups = load_groups(tmp_path)
    assert len(groups) == 30 and all(len(g.assets) >= 6 for g in groups)
