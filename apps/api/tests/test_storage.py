"""Storage backends: the local folder, and S3 against a mocked S3 (moto)."""

from __future__ import annotations

import io
from collections.abc import Iterator
from pathlib import Path
from typing import Any, BinaryIO, cast

import boto3
import pytest
from botocore.config import Config
from moto import mock_aws

from tests.conftest import make_settings
from thinktrace_api.config import REPO_ROOT
from thinktrace_api.storage import LocalStorage, S3Storage, Storage, StorageError, storage_from_settings, validate_key

SHA = "0" * 64
BUCKET = "thinktrace-test-audio"


@pytest.fixture
def source(tmp_path: Path) -> Path:
    path = tmp_path / "clip.mp3"
    path.write_bytes(b"ID3 not really an mp3")
    return path


@pytest.fixture
def aws_env(monkeypatch: pytest.MonkeyPatch) -> None:
    # Fake credentials, so nothing can reach a real account even if the mock were missing.
    for name in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SECURITY_TOKEN", "AWS_SESSION_TOKEN"):
        monkeypatch.setenv(name, "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")


@pytest.fixture
def s3_storage(aws_env: None) -> Iterator[S3Storage]:
    with mock_aws():
        client = boto3.client("s3", region_name="us-east-1")
        client.create_bucket(Bucket=BUCKET)
        yield S3Storage(client, BUCKET)


@pytest.fixture(params=["local", "s3"])
def storage(request: pytest.FixtureRequest, tmp_path: Path) -> Storage:
    if request.param == "local":
        return LocalStorage(tmp_path / "store")
    return request.getfixturevalue("s3_storage")  # type: ignore[no-any-return]


@pytest.mark.parametrize("key", ["audio/a.mp3", "audio/x-1.0123abcd.mp3", "recordings/2026/abc_def.webm"])
def test_valid_keys(key: str) -> None:
    assert validate_key(key) == key


@pytest.mark.parametrize(
    "key",
    [
        "",
        "/audio/a.mp3",
        "../a.mp3",
        "audio/../../a.mp3",
        "audio/A.mp3",
        "audio\\a.mp3",
        "audio//a.mp3",
        ".hidden",
        "a" * 513,
    ],
)
def test_unsafe_keys_are_refused(key: str) -> None:
    with pytest.raises(StorageError, match="invalid storage key"):
        validate_key(key)


def test_every_backend_stores_reads_and_deletes(storage: Storage, source: Path) -> None:
    key = "audio/clip.mp3"
    assert not storage.exists(key)
    storage.put_file(key, source, content_type="audio/mpeg", sha256=SHA)
    assert storage.exists(key)
    assert storage.read_bytes(key) == source.read_bytes()
    storage.delete(key)
    assert not storage.exists(key)
    storage.delete(key)  # deleting twice is fine


def test_every_backend_replaces_an_object(storage: Storage, source: Path, tmp_path: Path) -> None:
    other = tmp_path / "other.mp3"
    other.write_bytes(b"second version")
    storage.put_file("audio/clip.mp3", source, content_type="audio/mpeg", sha256=SHA)
    storage.put_file("audio/clip.mp3", other, content_type="audio/mpeg", sha256=SHA)
    assert storage.read_bytes("audio/clip.mp3") == b"second version"


def test_every_backend_deletes_one_folder_and_nothing_beside_it(storage: Storage, source: Path) -> None:
    keys = ["recordings/a/1/chunks/00000", "recordings/a/1/audio.webm", "recordings/a/10/audio.webm"]
    for key in keys:
        storage.put_file(key, source, content_type="audio/webm", sha256=SHA)
    storage.delete_prefix("recordings/a/1/")
    assert [storage.exists(key) for key in keys] == [False, False, True]
    storage.delete_prefix("recordings/a/1/")  # deleting twice is fine


@pytest.mark.parametrize("prefix", ["", "/", "recordings", "recordings/../", "../"])
def test_a_folder_to_delete_must_be_named_exactly(storage: Storage, prefix: str) -> None:
    with pytest.raises(StorageError, match="invalid storage"):
        storage.delete_prefix(prefix)


def test_every_backend_copies_a_large_object_in_pieces(storage: Storage, tmp_path: Path) -> None:
    """A long recording must not be held in memory whole (TT-09)."""
    large = tmp_path / "large"
    block = bytes(range(256)) * 4096  # 1 MB
    with large.open("wb") as file:
        for _ in range(8):
            file.write(block)
    storage.put_file("recordings/a/large", large, content_type="audio/webm", sha256="0" * 64)

    class Pieces(io.RawIOBase):
        largest, total = 0, 0

        def writable(self) -> bool:
            return True

        def write(self, data: Any) -> int:
            self.largest, self.total = max(self.largest, len(data)), self.total + len(data)
            return len(data)

    out = Pieces()
    storage.copy_to("recordings/a/large", cast(BinaryIO, out))
    assert (out.total, out.largest <= 1024 * 1024) == (8 * len(block), True)
    with pytest.raises(StorageError):
        storage.copy_to("recordings/a/none", io.BytesIO())


def test_reading_a_missing_object_fails(storage: Storage) -> None:
    with pytest.raises(StorageError):
        storage.read_bytes("audio/none.mp3")


def test_local_storage_writes_whole_files_only(tmp_path: Path, source: Path) -> None:
    store = LocalStorage(tmp_path / "store")
    store.put_file("audio/clip.mp3", source, content_type="audio/mpeg", sha256=SHA)
    assert sorted(p.name for p in (tmp_path / "store" / "audio").iterdir()) == ["clip.mp3"]  # no temp files left


def test_local_storage_cleans_up_after_a_failed_copy(tmp_path: Path) -> None:
    store = LocalStorage(tmp_path / "store")
    with pytest.raises(FileNotFoundError):
        store.put_file("audio/clip.mp3", tmp_path / "missing.mp3", content_type="audio/mpeg", sha256=SHA)
    assert list((tmp_path / "store" / "audio").iterdir()) == []


def test_s3_keeps_the_type_and_digest(s3_storage: S3Storage, source: Path) -> None:
    s3_storage.put_file("audio/clip.mp3", source, content_type="audio/mpeg", sha256="ab" * 32)
    head = s3_storage.client.head_object(Bucket=BUCKET, Key="audio/clip.mp3")
    assert head["ContentType"] == "audio/mpeg"
    assert s3_storage.sha256_of("audio/clip.mp3") == "ab" * 32
    assert s3_storage.sha256_of("audio/none.mp3") is None


def test_s3_objects_are_private(s3_storage: S3Storage, source: Path) -> None:
    s3_storage.put_file("audio/clip.mp3", source, content_type="audio/mpeg", sha256=SHA)
    grants = s3_storage.client.get_object_acl(Bucket=BUCKET, Key="audio/clip.mp3")["Grants"]
    assert [g["Grantee"].get("URI") for g in grants if g["Grantee"].get("Type") == "Group"] == []


def test_s3_errors_name_the_key_but_not_the_credentials(s3_storage: S3Storage, source: Path) -> None:
    broken = S3Storage(s3_storage.client, "no-such-bucket")
    with pytest.raises(StorageError, match="audio/clip.mp3") as caught:
        broken.put_file("audio/clip.mp3", source, content_type="audio/mpeg", sha256=SHA)
    assert "testing" not in str(caught.value)


def test_s3_says_so_when_the_connection_is_lost(aws_env: None, source: Path) -> None:
    # Nothing listens on port 9, and there is no mock here.
    client = boto3.client(
        "s3",
        endpoint_url="http://127.0.0.1:9",
        region_name="us-east-1",
        config=Config(connect_timeout=1, retries={"total_max_attempts": 1}),
    )
    gone = S3Storage(client, BUCKET)
    for call in (gone.read_bytes, gone.delete, gone.exists, gone.sha256_of, gone.delete_prefix):
        with pytest.raises(StorageError, match="audio"):
            call("audio/" if call == gone.delete_prefix else "audio/clip.mp3")


def test_s3_connect_builds_a_working_client(aws_env: None, source: Path) -> None:
    with mock_aws():
        storage = S3Storage.connect(
            endpoint="https://s3.us-east-1.amazonaws.com",
            bucket=BUCKET,
            access_key="testing",
            secret_key="testing",
            region="us-east-1",
        )
        storage.client.create_bucket(Bucket=BUCKET)
        storage.put_file("audio/clip.mp3", source, content_type="audio/mpeg", sha256=SHA)
        assert storage.exists("audio/clip.mp3")


def test_local_backend_from_settings(tmp_path: Path) -> None:
    storage = storage_from_settings(make_settings(storage_backend="local", storage_local_dir=tmp_path / "s"))
    assert isinstance(storage, LocalStorage)
    assert storage.root == (tmp_path / "s").resolve()


def test_relative_local_dir_starts_at_the_repo_root() -> None:
    settings = make_settings(storage_local_dir=Path(".local/storage"))
    assert settings.storage_root() == REPO_ROOT / ".local/storage"


def test_s3_backend_needs_every_setting() -> None:
    with pytest.raises(StorageError, match="S3_BUCKET"):
        storage_from_settings(make_settings(storage_backend="s3", s3_endpoint="https://example.test"))


def test_s3_backend_from_settings() -> None:
    storage = storage_from_settings(
        make_settings(
            storage_backend="s3",
            s3_endpoint="https://example.test",
            s3_bucket=BUCKET,
            s3_access_key="testing",
            s3_secret_key="testing",
        )
    )
    assert isinstance(storage, S3Storage)
    assert storage.bucket == BUCKET
