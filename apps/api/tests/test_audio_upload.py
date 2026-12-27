"""upload-audio: the upload logic and the command, on a small fake manifest."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterator
from pathlib import Path

import pytest
from typer.testing import CliRunner

from thinktrace_api.cli import cli
from thinktrace_api.config import get_settings
from thinktrace_api.content_import.audio_upload import upload_audio
from thinktrace_api.content_import.loaders import storage_key
from thinktrace_api.storage import LocalStorage

runner = CliRunner()


@pytest.fixture(autouse=True)
def fresh_settings() -> Iterator[None]:
    """The commands read settings through a cache; each test sets its own environment."""
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _asset(asset_id: str, data: bytes, folder: Path) -> dict[str, object]:
    sha = hashlib.sha256(data).hexdigest()
    name = f"{asset_id}.{sha[:12]}.mp3"
    (folder / name).write_bytes(data)
    return {
        "asset_id": asset_id,
        "lesson_id": "group-1",
        "order": 0,
        "speaker_role": "interviewer",
        "display_text": "Hello.",
        "path": f"private/audio/{name}",
        "file_sha256": sha,
        "status": "validated",
    }


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    audio = tmp_path / "private/audio"
    audio.mkdir(parents=True)
    assets = [_asset("clip-a", b"first clip", audio), _asset("clip-b", b"second clip", audio)]
    manifest = tmp_path / "content/audio/manifest.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps({"assets": assets}))
    return tmp_path


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def test_uploads_then_skips(repo: Path, tmp_path: Path) -> None:
    store = LocalStorage(tmp_path / "store")
    first = upload_audio(store, repo, repo / "private/audio")
    assert (first.total, first.uploaded, first.skipped, first.ok) == (2, 2, 0, True)
    assert store.read_bytes(storage_key("clip-a", _sha(b"first clip"))) == b"first clip"
    second = upload_audio(store, repo, repo / "private/audio")
    assert (second.uploaded, second.skipped) == (0, 2)


def test_a_folder_filled_by_an_upload_can_fill_another(repo: Path, tmp_path: Path) -> None:
    upload_audio(LocalStorage(tmp_path / "store"), repo, repo / "private/audio")
    copy = LocalStorage(tmp_path / "copy")
    assert upload_audio(copy, repo, tmp_path / "store/audio").uploaded == 2
    assert copy.read_bytes(storage_key("clip-b", _sha(b"second clip"))) == b"second clip"


def test_dry_run_stores_nothing(repo: Path, tmp_path: Path) -> None:
    store = LocalStorage(tmp_path / "store")
    report = upload_audio(store, repo, repo / "private/audio", dry_run=True)
    assert report.uploaded == 2
    assert not (tmp_path / "store").exists()


def test_a_changed_file_is_not_stored(repo: Path, tmp_path: Path) -> None:
    [path] = (repo / "private/audio").glob("clip-a.*")
    path.write_bytes(b"edited after recording")
    store = LocalStorage(tmp_path / "store")
    report = upload_audio(store, repo, repo / "private/audio")
    assert report.mismatched == ["clip-a"]
    assert report.uploaded == 1
    assert not report.ok
    assert not store.exists(storage_key("clip-a", _sha(b"first clip")))


def test_a_missing_file_is_reported(repo: Path, tmp_path: Path) -> None:
    [path] = (repo / "private/audio").glob("clip-b.*")
    path.unlink()
    report = upload_audio(LocalStorage(tmp_path / "store"), repo, repo / "private/audio")
    assert report.missing == ["clip-b"]
    assert not report.ok


def test_the_command_uploads_to_local_storage(repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CI", raising=False)
    monkeypatch.setenv("STORAGE_BACKEND", "local")
    monkeypatch.setenv("STORAGE_LOCAL_DIR", str(tmp_path / "store"))
    result = runner.invoke(cli, ["upload-audio", "--repo-root", str(repo)])
    assert result.exit_code == 0, result.output
    assert "Stored 2 clips" in result.output
    again = runner.invoke(cli, ["upload-audio", "--repo-root", str(repo)])
    assert "Stored 0 clips" in again.output
    assert "2 were already there" in again.output


def test_the_command_fails_on_a_mismatch(repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CI", raising=False)
    monkeypatch.setenv("STORAGE_LOCAL_DIR", str(tmp_path / "store"))
    [path] = (repo / "private/audio").glob("clip-a.*")
    path.write_bytes(b"edited")
    result = runner.invoke(cli, ["upload-audio", "--repo-root", str(repo)])
    assert result.exit_code == 1
    assert "do not match the manifest's sha256" in result.output


def test_the_command_refuses_to_run_in_ci(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CI", "true")
    result = runner.invoke(cli, ["upload-audio", "--repo-root", str(repo)])
    assert result.exit_code == 2
    assert "does not run in CI" in result.output


def test_import_dry_run_needs_no_database(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "")
    result = runner.invoke(cli, ["import-content", "--dry-run"])
    assert result.exit_code == 0, result.output
    assert "Content is valid" in result.output
    assert "clips 2282" in result.output


def test_import_stops_on_invalid_content(tmp_path: Path) -> None:
    (tmp_path / "content").mkdir()
    result = runner.invoke(cli, ["import-content", "--dry-run", "--repo-root", str(tmp_path)])
    assert result.exit_code == 1
    assert "nothing was imported" in result.output
