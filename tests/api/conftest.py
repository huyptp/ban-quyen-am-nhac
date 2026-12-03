"""Pytest fixtures providing isolated 4-store SQLite DBs, local vault & TestClient per test."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path
from typing import Any

import pyotp
import pytest
from fastapi.testclient import TestClient

from apps.api.config import Settings
from apps.api.main import create_app
from packages.database.seed import DEMO_DEFAULT_TOTP_BASE32

DEMO_PASSWORD = "TuneRightDemo#2026"
DEMO_TOTP_SECRET = DEMO_DEFAULT_TOTP_BASE32


@pytest.fixture()
def isolated_app(tmp_path: Path):
    core_db = tmp_path / "core_ops.db"
    pii_db = tmp_path / "pii_audit_vault.db"
    vault_dir = tmp_path / "local_vault"

    settings = Settings(
        APP_ENV="local",
        APP_BASE_URL="http://testserver",
        CORS_ALLOWED_ORIGINS="http://testserver,http://127.0.0.1:8000",
        CORE_DATABASE_URL=f"sqlite:///{core_db.as_posix()}",
        PII_DATABASE_URL=f"sqlite:///{pii_db.as_posix()}",
        AUDIT_DATABASE_URL=f"sqlite:///{pii_db.as_posix()}",
        STORAGE_BACKEND="local_vault",
        LOCAL_VAULT_DIR=vault_dir.as_posix(),
        PAYMENT_ADAPTER_MODE="simulated",
        TURNSTILE_ENABLED=False,
        AUTO_SEED_DEMO=True,
    )
    application = create_app(settings)
    with TestClient(application) as client:
        yield application, client, tmp_path


@pytest.fixture()
def client(isolated_app) -> Generator[TestClient, None, None]:
    _, test_client, _ = isolated_app
    yield test_client


def make_client_for_app(application) -> TestClient:
    return TestClient(application)


def login_client(
    test_client: TestClient,
    email: str,
    password: str = DEMO_PASSWORD,
    *,
    complete_mfa: bool = True,
    totp_secret: str = DEMO_TOTP_SECRET,
) -> dict[str, Any]:
    resp = test_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert resp.status_code == 200, f"Login failed for {email}: {resp.text}"
    data = resp.json()
    if data.get("mfa_required") and complete_mfa:
        code = pyotp.TOTP(totp_secret).now()
        mfa_resp = test_client.post(
            "/api/v1/auth/mfa/verify",
            json={"code": code},
            headers={"X-CSRF-Token": data["csrf_token"]},
        )
        assert mfa_resp.status_code == 200, f"MFA failed for {email}: {mfa_resp.text}"
        data = mfa_resp.json()
    return data
