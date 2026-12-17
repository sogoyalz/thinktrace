import tomllib
from pathlib import Path

import thinktrace_api

API_ROOT = Path(__file__).resolve().parents[1]


def test_version_matches_pyproject() -> None:
    project = tomllib.loads((API_ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert thinktrace_api.__version__ == project["version"]


def test_package_does_not_import_the_audio_tooling() -> None:
    sources = "\n".join(p.read_text(encoding="utf-8") for p in (API_ROOT / "thinktrace_api").rglob("*.py"))
    assert "import tools" not in sources
    assert "from tools" not in sources
