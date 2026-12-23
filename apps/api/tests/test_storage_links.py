"""Signed links: local links signed by the API, presigned links from a (mocked) bucket."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import boto3
import pytest
from botocore.config import Config
from moto import mock_aws

from tests.conftest import make_settings
from thinktrace_api.flags import parse_emails
from thinktrace_api.storage import LocalStorage, S3Storage, StorageError, storage_from_settings
from thinktrace_api.storage.local import LINK_PREFIX

KEY = "audio/clip.0123.mp3"
NOW = 1_800_000_000.0
BUCKET = "thinktrace-test-audio"


@pytest.fixture
def local(tmp_path: Path) -> LocalStorage:
    return LocalStorage(tmp_path, link_key=b"k" * 32)


def _parts(url: str) -> tuple[str, int, str]:
    link = urlsplit(url)
    query = parse_qs(link.query)
    return link.path, int(query["expires"][0]), query["sig"][0]


def test_local_link_points_at_the_api_and_expires(local: LocalStorage) -> None:
    path, expires, sig = _parts(local.signed_url(KEY, expires_in=300, now=NOW))
    assert path == f"{LINK_PREFIX}/{KEY}"
    assert expires == int(NOW) + 300
    assert local.link_is_valid(KEY, expires, sig, now=NOW)
    assert local.link_is_valid(KEY, expires, sig, now=NOW + 300)
    assert not local.link_is_valid(KEY, expires, sig, now=NOW + 301)


def test_local_link_is_bound_to_its_key_expiry_and_signing_key(local: LocalStorage, tmp_path: Path) -> None:
    _, expires, sig = _parts(local.signed_url(KEY, expires_in=300, now=NOW))
    assert not local.link_is_valid("audio/other.mp3", expires, sig, now=NOW)
    assert not local.link_is_valid(KEY, expires + 1, sig, now=NOW)
    assert not local.link_is_valid(KEY, expires, sig[:-1] + ("A" if sig[-1] != "A" else "B"), now=NOW)
    other = LocalStorage(tmp_path, link_key=b"x" * 32)
    assert not other.link_is_valid(KEY, expires, sig, now=NOW)


def test_a_signature_with_other_letters_is_only_wrong(local: LocalStorage) -> None:
    key, expires, _ = _parts(local.signed_url("audio/a.mp3", expires_in=60))
    assert not local.link_is_valid(key, expires, "caf\u00e9")


def test_local_links_cannot_be_made_to_last_long(local: LocalStorage) -> None:
    with pytest.raises(StorageError):
        local.signed_url(KEY, expires_in=3601)
    with pytest.raises(StorageError):
        local.signed_url(KEY, expires_in=0)
    # A link claiming a far-off expiry is refused even with a valid signature.
    far = int(NOW) + 7200
    sig = local._signature(KEY, far)
    assert not local.link_is_valid(KEY, far, sig, now=NOW)


def test_local_links_need_a_valid_key_and_a_signing_key(local: LocalStorage, tmp_path: Path) -> None:
    with pytest.raises(StorageError):
        local.signed_url("../escape.mp3", expires_in=60)
    assert not local.link_is_valid("../escape.mp3", int(NOW) + 60, "x", now=NOW)
    unsigned = LocalStorage(tmp_path)
    with pytest.raises(StorageError):
        unsigned.signed_url(KEY, expires_in=60)
    assert not unsigned.link_is_valid(KEY, int(NOW) + 60, "x", now=NOW)


def test_settings_give_local_storage_a_key_derived_from_the_session_secret() -> None:
    first = storage_from_settings(make_settings(session_secret="a" * 40))
    same = storage_from_settings(make_settings(session_secret="a" * 40))
    other = storage_from_settings(make_settings(session_secret="b" * 40))
    assert isinstance(first, LocalStorage) and isinstance(same, LocalStorage) and isinstance(other, LocalStorage)
    assert first.link_key is not None
    assert first.link_key == same.link_key != other.link_key


@pytest.fixture
def s3(monkeypatch: pytest.MonkeyPatch) -> Iterator[S3Storage]:
    for name in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SECURITY_TOKEN", "AWS_SESSION_TOKEN"):
        monkeypatch.setenv(name, "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    with mock_aws():
        client = boto3.client("s3", region_name="us-east-1", config=Config(signature_version="s3v4"))
        client.create_bucket(Bucket=BUCKET)
        yield S3Storage(client, BUCKET)


def test_bucket_links_are_presigned_get_requests(s3: S3Storage) -> None:
    link = urlsplit(s3.signed_url(KEY, expires_in=300))
    query = parse_qs(link.query)
    assert link.path.endswith(KEY)
    assert query["X-Amz-Expires"] == ["300"]
    assert query["X-Amz-Algorithm"] == ["AWS4-HMAC-SHA256"]
    with pytest.raises(StorageError):
        s3.signed_url(KEY, expires_in=3601)
    with pytest.raises(StorageError):
        s3.signed_url("../escape.mp3", expires_in=60)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, set()),
        ("", set()),
        ("A@Example.com", {"a@example.com"}),
        ("a@x.com, b@y.org;c@z.net\nd@w.io", {"a@x.com", "b@y.org", "c@z.net", "d@w.io"}),
        ("not-an-email, , a@x.com", {"a@x.com"}),
    ],
)
def test_tester_emails_are_parsed_case_insensitively(value: str | None, expected: set[str]) -> None:
    assert parse_emails(value) == expected
