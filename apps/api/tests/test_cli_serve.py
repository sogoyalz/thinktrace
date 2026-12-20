"""`thinktrace-api serve`: the settings that only show behind a proxy."""

from __future__ import annotations

from typing import Any

import pytest
import uvicorn
from typer.testing import CliRunner

from thinktrace_api.cli import cli


def test_idle_connections_outlive_the_proxys(monkeypatch: pytest.MonkeyPatch) -> None:
    given: dict[str, Any] = {}

    def run(_app: str, **options: Any) -> None:
        given.update(options)

    monkeypatch.setattr(uvicorn, "run", run)
    result = CliRunner().invoke(cli, ["serve", "--port", "8799"])
    assert result.exit_code == 0, result.output
    # Common proxies drop an idle connection after 60 to 120 seconds. The API must not be first.
    assert given["timeout_keep_alive"] > 120
