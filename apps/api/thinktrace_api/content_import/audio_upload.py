"""Copy the recorded MP3s listed in content/audio/manifest.json into private storage.

Each file is checked against the manifest's sha256 before it is stored, and a clip whose key
(asset id + sha256) is already in storage is skipped, so the command can be re-run safely.
Audio stays private: there is no public bucket and no public URL here.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import thinktrace_api.content_import.schemas as s
from thinktrace_api.content_import.loaders import MANIFEST, storage_key
from thinktrace_api.content_import.source import ContentError, ContentSource
from thinktrace_api.storage import Storage

CONTENT_TYPE = "audio/mpeg"


@dataclass
class UploadReport:
    total: int = 0
    uploaded: int = 0
    skipped: int = 0  # already in storage
    missing: list[str] = field(default_factory=list)  # asset ids whose file is not in the folder
    mismatched: list[str] = field(default_factory=list)  # file differs from the manifest's sha256

    @property
    def ok(self) -> bool:
        return not self.missing and not self.mismatched


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def upload_audio(
    storage: Storage,
    repo_root: Path,
    source_dir: Path,
    *,
    dry_run: bool = False,
    progress: Callable[[int, int], None] | None = None,
) -> UploadReport:
    src = ContentSource(repo_root)
    loaded = src.load(MANIFEST, s.Manifest)
    src.raise_if_problems()
    if loaded is None:  # raise_if_problems has already raised; this narrows the type
        raise ContentError([f"{MANIFEST}: could not be read"])
    assets = [(a.asset_id, a.path, a.file_sha256) for a in loaded[0].assets if a.path and a.file_sha256]
    report = UploadReport(total=len(assets))
    for done, (asset_id, manifest_path, sha256) in enumerate(assets, start=1):
        key = storage_key(asset_id, sha256)
        path = source_dir / Path(manifest_path).name
        if not path.is_file():  # a folder that was itself filled by this command
            path = source_dir / Path(key).name
        if storage.exists(key):
            report.skipped += 1
        elif not path.is_file():
            report.missing.append(asset_id)
        elif file_sha256(path) != sha256:
            report.mismatched.append(asset_id)
        else:
            if not dry_run:
                storage.put_file(key, path, content_type=CONTENT_TYPE, sha256=sha256)
            report.uploaded += 1
        if progress is not None:
            progress(done, report.total)
    return report
