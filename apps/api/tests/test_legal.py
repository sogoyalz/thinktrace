"""The versions of the terms and notices, shared with the website."""

from __future__ import annotations

import re

from tests.conftest import make_settings
from thinktrace_api.config import REPO_ROOT
from thinktrace_api.legal import accepted_versions


def test_every_kind_of_text_has_a_version_in_force() -> None:
    assert set(accepted_versions()) == {"terms", "recording", "transcription"}
    assert all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", v) for versions in accepted_versions().values() for v in versions)


def test_the_privacy_notice_names_how_long_the_log_is_really_kept() -> None:
    facts = (REPO_ROOT / "apps" / "web" / "src" / "lib" / "siteFacts.ts").read_text(encoding="utf-8")
    settings = make_settings()
    assert f"SIGN_IN_LOG_DAYS = {settings.signin_log_days};" in facts
    assert f"ACCOUNT_LOG_DAYS = {settings.admin_log_days};" in facts
