"""GET /audio/{asset_id}: who may play audio, the short-lived links, and the local file route."""

from __future__ import annotations

import json
import time
import uuid
from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import boto3
import pytest
from botocore.config import Config
from httpx import AsyncClient
from moto import mock_aws
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from tests import factories as f
from tests.conftest import client_for
from tests.content_seed import CLIP_BYTES, CLIP_KEY, Seeded, build_app, make_store, seed_content
from thinktrace_api.models import FeatureFlag
from thinktrace_api.storage import LocalStorage, S3Storage
from thinktrace_api.viewer import Viewer

pytestmark = pytest.mark.anyio

CLIP = "/api/v1/audio/course-01-01"
ADMIN = Viewer(user_id=uuid.uuid4(), email="owner@example.com", role="admin")
TESTER = Viewer(user_id=uuid.uuid4(), email="tester@example.com", role="learner", email_verified=True)
# Listed, but has not proved the address: anyone could have signed up with it.
UNVERIFIED_TESTER = Viewer(user_id=uuid.uuid4(), email="tester@example.com", role="learner")
LEARNER = Viewer(user_id=uuid.uuid4(), email="someone@example.com", role="learner")
BUCKET = "thinktrace-test-audio"


@pytest.fixture
async def content(session: AsyncSession) -> Seeded:
    return await seed_content(session)


async def _get(
    connection: AsyncConnection,
    store: LocalStorage | S3Storage | None,
    path: str = CLIP,
    viewer: Viewer | None = None,
    **settings: object,
) -> tuple[int, dict[str, str], str]:
    async with client_for(build_app(connection, viewer=viewer, storage=store, **settings)) as client:
        response = await client.get(path)
    return response.status_code, dict(response.headers), response.text


@pytest.fixture
def store(tmp_path: Path) -> LocalStorage:
    return make_store(tmp_path)


# --- who may play audio ------------------------------------------------------------------------


async def test_audio_is_refused_while_the_flag_is_off(
    connection: AsyncConnection, content: Seeded, store: LocalStorage
) -> None:
    for viewer in (None, LEARNER):
        status, headers, body = await _get(connection, store, viewer=viewer)
        assert status == 403
        assert json.loads(body)["error"]["code"] == "audio_unavailable"
        assert headers["cache-control"] == "no-store"
        assert "location" not in headers


async def test_audio_is_refused_before_looking_the_clip_up(
    connection: AsyncConnection, content: Seeded, store: LocalStorage
) -> None:
    status, _, body = await _get(connection, store, "/api/v1/audio/no-such-clip")
    assert status == 403
    assert json.loads(body)["error"]["code"] == "audio_unavailable"


async def test_an_admin_gets_a_five_minute_link(
    connection: AsyncConnection, content: Seeded, store: LocalStorage
) -> None:
    before = int(time.time())
    status, headers, _ = await _get(connection, store, viewer=ADMIN)
    assert status == 302
    assert headers["cache-control"] == "private, no-store"
    link = urlsplit(headers["location"])
    assert link.path == f"/api/v1/storage/{CLIP_KEY}"
    expires = int(parse_qs(link.query)["expires"][0])
    assert before + 300 <= expires <= int(time.time()) + 300


async def test_everyone_gets_audio_when_the_environment_turns_it_on(
    connection: AsyncConnection, content: Seeded, store: LocalStorage
) -> None:
    status, _, _ = await _get(connection, store, audio_public=True)
    assert status == 302


@pytest.mark.parametrize(("env_on", "row_on", "expected"), [(False, True, 302), (True, False, 403)])
async def test_the_stored_switch_wins_over_the_environment(
    connection: AsyncConnection,
    session: AsyncSession,
    content: Seeded,
    store: LocalStorage,
    env_on: bool,
    row_on: bool,
    expected: int,
) -> None:
    await f.add(session, FeatureFlag(key="AUDIO_PUBLIC", enabled=row_on))
    status, _, _ = await _get(connection, store, audio_public=env_on)
    assert status == expected


@pytest.mark.parametrize(
    ("viewer", "enabled", "expected"),
    [
        (TESTER, True, 302),
        (UNVERIFIED_TESTER, True, 403),
        (LEARNER, True, 403),
        (TESTER, False, 403),
        (None, True, 403),
    ],
)
async def test_listed_testers_get_audio(
    connection: AsyncConnection,
    session: AsyncSession,
    content: Seeded,
    store: LocalStorage,
    viewer: Viewer | None,
    enabled: bool,
    expected: int,
) -> None:
    await f.add(session, FeatureFlag(key="AUDIO_TESTERS", enabled=enabled, value="Tester@Example.com, x@example.com"))
    status, _, _ = await _get(connection, store, viewer=viewer)
    assert status == expected


@pytest.mark.parametrize("asset_id", ["no-such-clip", "course-01-02"])
async def test_unknown_clips_and_clips_without_a_file_are_404(
    connection: AsyncConnection, content: Seeded, store: LocalStorage, asset_id: str
) -> None:
    status, _, body = await _get(connection, store, f"/api/v1/audio/{asset_id}", viewer=ADMIN)
    assert status == 404
    assert json.loads(body)["error"]["code"] == "audio_not_found"


async def test_audio_answers_503_without_storage(connection: AsyncConnection, content: Seeded) -> None:
    # STORAGE_BACKEND=s3 without the S3 settings: the app starts, audio is unavailable.
    status, _, body = await _get(connection, None, viewer=ADMIN, storage_backend="s3")
    assert status == 503
    assert json.loads(body)["error"]["code"] == "storage_unavailable"


async def test_links_are_never_logged(
    connection: AsyncConnection, content: Seeded, store: LocalStorage, capsys: pytest.CaptureFixture[str]
) -> None:
    async with client_for(build_app(connection, viewer=ADMIN, storage=store)) as client:
        location = (await client.get(CLIP)).headers["location"]
        assert (await client.get(location)).status_code == 200
    signature = parse_qs(urlsplit(location).query)["sig"][0]
    logs = capsys.readouterr().out
    assert '"path": "/api/v1/audio/course-01-01"' in logs  # the access log is captured here
    assert signature not in logs
    assert "expires=" not in logs


# --- the local file behind a link --------------------------------------------------------------


@pytest.fixture
async def admin_client(connection: AsyncConnection, content: Seeded, store: LocalStorage) -> AsyncIterator[AsyncClient]:
    async with client_for(build_app(connection, viewer=ADMIN, storage=store)) as client:
        yield client


async def test_the_link_serves_the_clip(admin_client: AsyncClient) -> None:
    location = (await admin_client.get(CLIP)).headers["location"]
    response = await admin_client.get(location)
    assert response.status_code == 200
    assert response.content == CLIP_BYTES
    assert response.headers["content-type"] == "audio/mpeg"
    assert response.headers["accept-ranges"] == "bytes"
    assert response.headers["cache-control"].startswith("private, max-age=")


async def test_the_link_supports_range_requests(admin_client: AsyncClient) -> None:
    location = (await admin_client.get(CLIP)).headers["location"]
    response = await admin_client.get(location, headers={"Range": "bytes=10-19"})
    assert response.status_code == 206
    assert response.content == CLIP_BYTES[10:20]
    assert response.headers["content-range"] == f"bytes 10-19/{len(CLIP_BYTES)}"


async def test_a_changed_or_expired_link_is_refused(admin_client: AsyncClient, store: LocalStorage) -> None:
    location = (await admin_client.get(CLIP)).headers["location"]
    link = urlsplit(location)
    query = parse_qs(link.query)
    expires, sig = query["expires"][0], query["sig"][0]
    other_key = CLIP_KEY.replace("course-01-01", "course-01-02")
    expired = store.signed_url(CLIP_KEY, expires_in=60, now=time.time() - 120)
    for bad in (
        f"{link.path}?expires={expires}&sig={'A' * len(sig)}",
        f"{link.path}?expires={int(expires) + 1}&sig={sig}",
        f"/api/v1/storage/{other_key}?expires={expires}&sig={sig}",
        expired,
    ):
        response = await admin_client.get(bad)
        assert response.status_code == 403, bad
        assert response.json()["error"]["code"] == "invalid_link"
    assert (await admin_client.get(link.path)).status_code == 422  # no expiry or signature


async def test_a_valid_link_to_a_missing_file_is_404(admin_client: AsyncClient, store: LocalStorage) -> None:
    response = await admin_client.get(store.signed_url("audio/gone.mp3", expires_in=60))
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "file_not_found"


async def test_links_cannot_leave_the_storage_folder(admin_client: AsyncClient, store: LocalStorage) -> None:
    for key in ("../secret.txt", "audio/../../secret.txt", "/etc/passwd"):
        response = await admin_client.get(f"/api/v1/storage/{key}?expires={int(time.time()) + 60}&sig=x")
        assert response.status_code in {403, 404}, key


# --- a real bucket (mocked) -------------------------------------------------------------------


@pytest.fixture
def s3_store(monkeypatch: pytest.MonkeyPatch) -> Iterator[S3Storage]:
    for name in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SECURITY_TOKEN", "AWS_SESSION_TOKEN"):
        monkeypatch.setenv(name, "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    with mock_aws():
        client = boto3.client("s3", region_name="us-east-1", config=Config(signature_version="s3v4"))
        client.create_bucket(Bucket=BUCKET)
        yield S3Storage(client, BUCKET)


async def test_with_a_bucket_the_link_is_presigned_for_five_minutes(
    connection: AsyncConnection, content: Seeded, s3_store: S3Storage
) -> None:
    status, headers, _ = await _get(connection, s3_store, viewer=ADMIN)
    assert status == 302
    link = urlsplit(headers["location"])
    query = parse_qs(link.query)
    assert BUCKET in link.netloc + link.path
    assert link.path.endswith(CLIP_KEY)
    assert query["X-Amz-Expires"] == ["300"]
    assert "X-Amz-Signature" in query


async def test_the_local_file_route_is_off_with_a_bucket(
    connection: AsyncConnection, content: Seeded, s3_store: S3Storage
) -> None:
    status, _, _ = await _get(connection, s3_store, f"/api/v1/storage/{CLIP_KEY}?expires=1&sig=x")
    assert status == 404


# --- /health shows the stored switches --------------------------------------------------------


async def test_health_shows_the_stored_switches_but_never_the_testers(
    connection: AsyncConnection, session: AsyncSession
) -> None:
    await f.add(
        session,
        FeatureFlag(key="AUDIO_PUBLIC", enabled=True),
        FeatureFlag(key="SIGNUP_MODE", enabled=True, value="invite"),
        FeatureFlag(key="AUDIO_TESTERS", enabled=True, value="tester@example.com"),
    )
    async with client_for(build_app(connection)) as client:
        response = await client.get("/health")
    assert response.json()["flags"] == {
        "audio_public": True,
        "signup_mode": "invite",
        "transcription_enabled": False,
        "transcription_ready": False,
        "maintenance": False,
        "google_sign_in": False,
        "sends_email": True,
    }
    assert "tester@example.com" not in response.text


async def test_health_ignores_an_unknown_stored_signup_mode(connection: AsyncConnection, session: AsyncSession) -> None:
    await f.add(session, FeatureFlag(key="SIGNUP_MODE", enabled=True, value="everyone"))
    async with client_for(build_app(connection, signup_mode="closed")) as client:
        flags = (await client.get("/health")).json()["flags"]
    assert flags["signup_mode"] == "closed"
