"""`thinktrace-api preflight`: what it says about a deployment that is right, and one that is not.

The e-mail sign-in is tested in test_mailer.py, and everything together in scripts/rehearse.sh.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import boto3
import pytest
from moto import mock_aws
from typer.testing import CliRunner

from tests.conftest import make_settings
from tests.test_config import SAFE_DEPLOYED
from thinktrace_api import preflight
from thinktrace_api.cli import cli
from thinktrace_api.config import Settings
from thinktrace_api.preflight import check_addresses, check_alerts, check_bucket, check_database, check_email, same_site

pytestmark = pytest.mark.anyio

BUCKET = "thinktrace-test"


def deployed(**overrides: Any) -> Settings:
    return make_settings(app_env="staging", **{**SAFE_DEPLOYED, **overrides})


@pytest.mark.parametrize(
    ("site", "api", "same"),
    [
        ("example.com", "api.example.com", True),
        ("www.example.com", "api.example.com", True),
        ("example.com", "example.org", False),
        ("thinktrace.pages.dev", "thinktrace.fly.dev", False),
        ("thinktrace.onrender.com", "thinktrace-api.onrender.com", False),
        ("staging.thinktrace.pages.dev", "api.thinktrace.pages.dev", True),
    ],
)
def test_knows_when_a_browser_would_send_the_cookies(site: str, api: str, same: bool) -> None:
    assert same_site(site, api) is same
    result = check_addresses(deployed(web_origin=f"https://{site}", allowed_hosts=api))
    assert result.outcome == ("ok" if same else "FAIL")


@pytest.fixture
def bucket(monkeypatch: pytest.MonkeyPatch) -> Iterator[Any]:
    for name in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY"):
        monkeypatch.setenv(name, "testing")
    with mock_aws():
        client = boto3.client("s3", region_name="us-east-1")
        client.create_bucket(Bucket=BUCKET)
        yield client


def use_bucket(monkeypatch: pytest.MonkeyPatch, *, signed: int = 200, unsigned: int = 403) -> Settings:
    def get(url: str) -> tuple[int, bytes]:
        status = signed if "?" in url else unsigned
        key = url.split("?")[0].split(".com/", 1)[1].removeprefix(f"{BUCKET}/")
        body = boto3.client("s3", region_name="us-east-1").get_object(Bucket=BUCKET, Key=key)["Body"].read()
        return status, body if status == 200 else b""

    monkeypatch.setattr(preflight, "_get", get)
    return deployed(s3_endpoint="https://s3.amazonaws.com", s3_region="us-east-1", s3_bucket=BUCKET)


def test_a_private_bucket_passes_and_nothing_stays_in_it(bucket: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    result = check_bucket(use_bucket(monkeypatch))
    assert (result.outcome, result.detail) == ("ok", "stores, reads and deletes files; strangers are refused")
    assert bucket.list_objects_v2(Bucket=BUCKET)["KeyCount"] == 0


def test_a_bucket_that_anyone_can_read_fails(bucket: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    result = check_bucket(use_bucket(monkeypatch, unsigned=200))
    assert result.outcome == "FAIL"
    assert "ANYONE can read" in result.detail
    assert bucket.list_objects_v2(Bucket=BUCKET)["KeyCount"] == 0


def test_a_bucket_whose_links_do_not_work_fails(bucket: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    assert check_bucket(use_bucket(monkeypatch, signed=403)).outcome == "FAIL"


def test_a_missing_bucket_fails_without_naming_the_key(bucket: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    bucket.delete_bucket(Bucket=BUCKET)
    result = check_bucket(use_bucket(monkeypatch))
    assert result.outcome == "FAIL"
    assert "NoSuchBucket" in result.detail


def test_e_mail_needs_a_server() -> None:
    assert check_email(make_settings()).outcome == "note"
    assert check_email(make_settings(email_backend="provider")).outcome == "FAIL"


def test_a_site_without_e_mail_is_noted() -> None:
    settings = make_settings(email_backend="none", alert_email="owner@example.com")
    assert check_email(settings).outcome == "note"
    assert "forgotten password" in check_email(settings).detail
    assert check_alerts(settings).outcome == "note"


def test_a_site_that_tells_nobody_about_errors_is_noted() -> None:
    assert check_alerts(make_settings()).outcome == "note"
    assert check_alerts(make_settings(alert_email="owner@example.com")).outcome == "ok"


async def test_a_database_that_is_ready_but_empty(database_url: str) -> None:
    results = {result.name: result for result in await check_database(make_settings(database_url=database_url))}
    assert results["database"].outcome == "ok"
    assert results["content"].outcome == "FAIL"
    assert "import-content --activate" in results["content"].detail
    assert results["admin"].outcome == "note"
    assert results["switches"].detail == "public audio is off; sign-up is open"


async def test_a_database_behind_the_code_fails(database_url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("thinktrace_api.migrate.current_revision", lambda url: "0001")
    (result,) = await check_database(make_settings(database_url=database_url))
    assert result.outcome == "FAIL"
    assert "db upgrade" in result.detail


async def test_a_database_that_does_not_answer_fails() -> None:
    (result,) = await check_database(make_settings(database_url="postgresql://u:hidden@127.0.0.1:1/x"))
    assert result.outcome == "FAIL"
    assert "hidden" not in result.detail


def test_the_command_fails_when_a_check_does(database_url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("thinktrace_api.cli.get_settings", lambda: make_settings(database_url=database_url))
    answer = CliRunner().invoke(cli, ["preflight"])
    assert answer.exit_code == 1
    assert "FAIL  content: no release is active" in answer.stdout
