"""A database that cannot be reached is said in two lines, without the password."""

from __future__ import annotations

import socket
import sys

import pytest
from sqlalchemy.exc import OperationalError

from thinktrace_api import cli
from thinktrace_api.config import get_settings


@pytest.mark.parametrize("command", [["db", "upgrade"], ["import-content"]])
def test_a_database_that_is_not_there(
    command: list[str], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    with socket.socket() as taken:  # bound and not listening: nothing answers there
        taken.bind(("127.0.0.1", 0))
        address = f"127.0.0.1:{taken.getsockname()[1]}"
        monkeypatch.setenv("DATABASE_URL", f"postgresql://someone:not-to-be-shown@{address}/nowhere")
        monkeypatch.setattr(sys, "argv", ["thinktrace-api", *command])
        get_settings.cache_clear()
        with pytest.raises(SystemExit) as stopped:
            cli.main()
    get_settings.cache_clear()
    said = capsys.readouterr().err
    assert stopped.value.code == 1
    assert said.startswith("The database cannot be reached: ")
    assert len(said.splitlines()) == 2
    assert "not-to-be-shown" not in said


def test_other_faults_of_the_database_are_shown_whole(monkeypatch: pytest.MonkeyPatch) -> None:
    class Deadlock(Exception):
        sqlstate = "40P01"

    def broken() -> None:
        raise OperationalError("SELECT 1", {}, Deadlock("deadlock detected"))

    monkeypatch.setattr(cli, "cli", broken)
    with pytest.raises(OperationalError):
        cli.main()
