"""The scripts behind `pnpm dev` and `pnpm bootstrap`, run in a copy with stand-ins for docker, uv and the web server."""

from __future__ import annotations

import os
import shutil
import signal
import socket
import subprocess
import time
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
# The system's own bash, because macOS has version 3.2 and people run these scripts with it.
BASH = "/bin/bash"

# Each stand-in writes its call down. A server also writes its process id, and then waits.
STAND_INS = {
    "docker": 'echo "docker $*" >>"$CALLS"; [ "$1" != info ] || [ ! -e "$HOLD/no-docker" ]',
    "uv": """echo "uv $*" >>"$CALLS"
case "$*" in
  *serve*) if [ -n "${DEAF:-}" ]; then
      trap '' INT TERM; sleep 60 & echo $! >"$HOLD/child.pid"
      echo $$ >"$HOLD/api.pid"; while :; do wait; sleep 1; done
    fi
    echo $$ >"$HOLD/api.pid"; exec sleep 60;;
  *import-content*) if [ -e "$HOLD/bad-content" ]; then echo "lesson 3 has no title" >&2; exit 1; fi;;
esac""",
    "vite": 'echo "vite $*" >>"$CALLS"; echo $$ >"$HOLD/web.pid"; exec sleep 60',
    "node": 'case "$1" in -p) echo "${NODE_MAJOR:-24}";; *) echo "v${NODE_MAJOR:-24}.0.0";; esac',
    "pnpm": 'echo "pnpm $*" >>"$CALLS"',
    "ffmpeg": "true",
}


class Copy:
    """A small copy of the repository in which the scripts can run without touching anything real."""

    def __init__(self, folder: Path) -> None:
        self.root, self.bin, self.hold = folder / "repo", folder / "bin", folder / "hold"
        for made in (self.root / "apps/api", self.root / "apps/web/node_modules/.bin", self.bin, self.hold):
            made.mkdir(parents=True)
        shutil.copytree(SCRIPTS, self.root / "scripts")
        for name, body in STAND_INS.items():
            place = self.root / "apps/web/node_modules/.bin" if name == "vite" else self.bin
            (place / name).write_text(f"#!/bin/bash\n{body}\n")
            (place / name).chmod(0o755)
        # Ports of its own, so that the tests can run next to a real `pnpm dev`.
        self.ports = (free_port(), free_port())
        dev = self.root / "scripts/dev.sh"
        dev.write_text(dev.read_text().replace("for port in 8765 5173", f"for port in {self.ports[0]} {self.ports[1]}"))
        # A database that can be reached, whatever this computer has at the real port.
        self.database = socket.create_server(("127.0.0.1", 0))
        local = self.root / "scripts/local.sh"
        waits, port = "until in_use 5433", self.database.getsockname()[1]
        assert waits in local.read_text()
        local.write_text(local.read_text().replace(waits, f"until in_use {port}"))
        self.running: list[subprocess.Popen[str]] = []

    def start(self, script: str, **extra: str) -> subprocess.Popen[str]:
        env = {
            "PATH": f"{self.bin}:/usr/bin:/bin",
            "HOME": str(self.root),
            "CALLS": str(self.hold / "calls"),
            "HOLD": str(self.hold),
            **extra,
        }
        process = subprocess.Popen(
            [BASH, f"scripts/{script}.sh"],
            cwd=self.root,
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            start_new_session=True,
            # A shell that runs the tests in the background has them ignore Ctrl-C, and bash cannot undo that.
            preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_DFL) and None,
        )
        self.running.append(process)
        return process

    def run(self, script: str, **extra: str) -> tuple[int, str]:
        process = self.start(script, **extra)
        output, _ = process.communicate(timeout=20)
        return process.returncode, output

    def calls(self) -> list[str]:
        file = self.hold / "calls"
        return file.read_text().splitlines() if file.exists() else []

    def pid(self, server: str) -> int:
        file = self.hold / f"{server}.pid"
        wait_for(lambda: file.exists() and bool(file.read_text().strip()), f"{server} to start")
        return int(file.read_text())


def free_port() -> int:
    with socket.socket() as taken:
        taken.bind(("127.0.0.1", 0))
        return int(taken.getsockname()[1])


def alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def wait_for(ready: Callable[[], bool], what: str) -> None:
    until = time.monotonic() + 15
    while not ready():
        assert time.monotonic() < until, f"waited too long for {what}"
        time.sleep(0.05)


@pytest.fixture
def copy(tmp_path: Path) -> Iterator[Copy]:
    made = Copy(tmp_path)
    yield made
    made.database.close()
    for process in made.running:
        if process.poll() is None:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()
    for pid in made.hold.glob("*.pid"):  # a server that outlived its script, when a test fails
        if alive(int(pid.read_text())):
            os.kill(int(pid.read_text()), signal.SIGKILL)


@pytest.mark.parametrize("how", [signal.SIGTERM, signal.SIGINT])
def test_a_stop_signal_ends_the_api_and_the_website(copy: Copy, how: signal.Signals) -> None:
    """The API used to stay behind, and the next start then talked to the old one."""
    dev = copy.start("dev")
    api, web = copy.pid("api"), copy.pid("web")
    assert alive(api) and alive(web)
    dev.send_signal(how)
    assert dev.wait(timeout=15) == 128 + how
    wait_for(lambda: not alive(api) and not alive(web), "both servers to end")


def test_a_locked_api_is_ended_all_the_same(copy: Copy) -> None:
    """Two stop signals close together can lock uvicorn's reloader for ever. It kept the port."""
    dev = copy.start("dev", DEAF="1")
    api, child, web = copy.pid("api"), copy.pid("child"), copy.pid("web")
    os.killpg(dev.pid, signal.SIGINT)
    dev.communicate(timeout=15)
    assert not any(alive(pid) for pid in (api, child, web))


def test_everything_is_ready_before_the_servers_start(copy: Copy) -> None:
    dev = copy.start("dev")
    copy.pid("api"), copy.pid("web")
    dev.terminate()
    dev.wait(timeout=15)
    steps = [call for call in copy.calls() if "info" not in call and not call.startswith("vite")]
    assert [next(word for word in ("compose", "upgrade", "import-content", "serve") if word in step) for step in steps] == [
        "compose",
        "upgrade",
        "import-content",
        "serve",
    ]


def test_nothing_starts_before_the_database_can_be_reached(copy: Copy) -> None:
    """Docker can call the database healthy a moment before its port leads anywhere."""
    address = copy.database.getsockname()
    copy.database.close()
    copy.start("dev")
    wait_for(lambda: any("up -d" in call for call in copy.calls()), "docker to be asked")
    time.sleep(1)
    assert not any("uv" in call.split()[0] for call in copy.calls())
    copy.database = socket.create_server(address)
    assert alive(copy.pid("api"))


@pytest.mark.parametrize(("dies", "stays"), [("api", "web"), ("web", "api")])
def test_when_one_server_ends_so_does_the_other(copy: Copy, dies: str, stays: str) -> None:
    dev = copy.start("dev")
    ended, other = copy.pid(dies), copy.pid(stays)
    os.kill(ended, signal.SIGKILL)
    output, _ = dev.communicate(timeout=15)
    assert dev.returncode == 1 and "stopped by itself" in output
    wait_for(lambda: not alive(other), "the other server to end")


def test_a_second_start_harms_nothing(copy: Copy) -> None:
    with socket.socket() as first:
        first.bind(("127.0.0.1", copy.ports[0]))
        first.listen()
        code, output = copy.run("dev")
    assert code == 1 and "running already" in output and copy.calls() == []


def test_a_mistake_in_a_content_file_does_not_stop_the_website(copy: Copy) -> None:
    (copy.hold / "bad-content").touch()
    dev = copy.start("dev")
    copy.pid("api"), copy.pid("web")
    dev.terminate()
    output, _ = dev.communicate(timeout=15)
    assert "lesson 3 has no title" in output and "The content was not loaded" in output


@pytest.mark.parametrize("script", ["dev", "bootstrap"])
def test_docker_that_is_not_running_is_said_plainly(copy: Copy, script: str) -> None:
    (copy.hold / "no-docker").touch()
    code, output = copy.run(script)
    assert code == 1 and "Docker is not running" in output
    assert copy.calls() == ["docker info"]


def test_a_database_of_ones_own_needs_no_docker(copy: Copy) -> None:
    (copy.hold / "no-docker").touch()
    (copy.root / ".env").write_text("DATABASE_URL=postgresql://somewhere/else\n")
    code, output = copy.run("bootstrap")
    assert code == 0 and "named by DATABASE_URL" in output
    assert not any(call.startswith("docker") for call in copy.calls())


def test_dev_before_the_packages_are_installed(copy: Copy) -> None:
    shutil.rmtree(copy.root / "apps/web/node_modules")
    code, output = copy.run("dev")
    assert code == 1 and "pnpm bootstrap" in output


def test_bootstrap_names_every_missing_tool_at_once(copy: Copy) -> None:
    (copy.bin / "uv").unlink()
    (copy.bin / "pnpm").unlink()
    code, output = copy.run("bootstrap")
    assert code == 1 and "pnpm.io" in output and "docs.astral.sh/uv" in output
    assert copy.calls() == []


def test_bootstrap_refuses_an_old_node(copy: Copy) -> None:
    code, output = copy.run("bootstrap", NODE_MAJOR="20")
    assert code == 1 and "Node.js 24 or newer is needed; this is v20.0.0." in output


def test_bootstrap_can_run_twice_and_never_removes_anything(copy: Copy) -> None:
    assert copy.run("bootstrap")[0] == 0
    first = copy.calls()
    assert copy.run("bootstrap")[0] == 0
    assert copy.calls() == first * 2
    assert "uv sync --quiet --inexact" in first
    assert not any(word in call for call in first for word in ("down", "drop", "downgrade", " -v"))
