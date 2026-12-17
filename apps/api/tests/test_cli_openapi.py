"""`thinktrace-api openapi` writes the schema the web app's client is generated from."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from thinktrace_api.cli import cli

runner = CliRunner()


def test_writes_the_schema_without_a_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    out = tmp_path / "nested" / "openapi.json"
    result = runner.invoke(cli, ["openapi", "--out", str(out)])
    assert result.exit_code == 0, result.output
    schema = json.loads(out.read_text())
    assert schema["info"]["title"] == "ThinkTrace API"
    for path in ("/api/v1/auth/me", "/api/v1/auth/csrf", "/api/v1/me/settings", "/api/v1/modules", "/health"):
        assert path in schema["paths"], path
    assert "/api/v1/storage/{key}" not in schema["paths"]  # the local file route stays out of the schema
