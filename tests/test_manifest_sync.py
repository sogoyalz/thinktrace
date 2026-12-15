"""The committed manifest must list exactly the clips the scripts define.

The health check and the audio pack read content/audio/manifest.json, so a manifest that lags
behind the scripts silently drops clips from both. Refresh it with:

    uv run python -m tools.audio.plan --write-manifest
"""

from __future__ import annotations

import json

from tools.audio import plan
from tools.audio.scripts import load_config, load_groups


def test_manifest_matches_scripts() -> None:
    config = load_config()
    groups = load_groups(max_chars=int(config.get("max_chars_per_request", 2500)))
    expected = [(a.asset_id, g.group_id, a.spoken_text) for g in groups for a in g.assets]
    manifest = json.loads(plan.MANIFEST_PATH.read_text(encoding="utf-8"))
    actual = [(a["asset_id"], a["lesson_id"], a["spoken_text"]) for a in manifest["assets"]]
    missing = sorted({e[0] for e in expected} - {a[0] for a in actual})
    extra = sorted({a[0] for a in actual} - {e[0] for e in expected})
    assert not missing and not extra, (
        f"manifest is stale: {len(missing)} missing (e.g. {missing[:3]}), {len(extra)} extra (e.g. {extra[:3]}); "
        "run `uv run python -m tools.audio.plan --write-manifest`"
    )
    assert actual == expected, "manifest order or spoken text differs from the scripts; re-export it"
    assert manifest["asset_count"] == len(expected)
