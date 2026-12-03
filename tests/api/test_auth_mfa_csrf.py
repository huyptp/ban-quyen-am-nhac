"""Security tests for Auth, Argon2id, Lockout (5 attempts), MFA TOTP (3 roles), Session Rotation & CSRF."""

from __future__ import annotations

import pyotp
import pytest

from tests.api.conftest import DEMO_PASSWORD, DEMO_TOTP_SECRET, login_client, make_client_for_app


def test_register_validation_consent_and_case_linking(client):
    # 1. Missing consent -> 400 CONSENT_REQUIRED
    r1 = client.post(
        "/api/v1/auth/register",
        json={
            "email": "newcafe@example.vn",
            "password": "StrongPassword123",
            "full_name": "Chủ Quán Mới",
            "consent_account": False,
        },
    )
    assert r1.status_code == 400
    assert r1.json()["error"]["code"] == "CONSENT_REQUIRED"

    # 2. Weak password -> 400 VALIDATION_ERROR
    r2 = client.post(
        "/api/v1/auth/register",
        json={
            "email": "newcafe@example.vn",
            "password": "weak",
            "full_name": "Chủ Quán Mới",
            "consent_account": True,
        },
    )
    assert r2.status_code == 400

    # 3. Create guest triage lead first, then register & link case_code
    triage_resp = client.post(
        "/api/v1/triage/submit",
        json={
            "venue_name": "Cafe Kết Nối Test",
            "venue_type": "CAFE_BEVERAGE",
            "region_code": "HN_HCMC",
            "district_city": "Quận 10, TP.HCM",
            "area_sqm": 30,
            "usage_modes": ["BGM_RECORDED"],
            "music_sources": ["SPOTIFY_PERSONAL"],
            "support_preference": "GUIDED_SELF_SUBMIT",
            "contact_name": "Chủ Quán Kết Nối",
            "contact_phone": "0901234321",
            "contact_email": "ketnoi@example.vn",
            "preferred_channel": "ZALO",
            "consent_consultation": True,
            "consent_marketing": False,
            "bot_honeypot": "",
            "form_elapsed_ms": 6000,
        },
    )
    assert triage_resp.status_code == 201
    new_case_code = triage_resp.json()["case_code"]

    r3 = client.post(
        "/api/v1/auth/register",
        json={
            "email": "ketnoi@example.vn",
            "password": "StrongPassword123",
            "full_name": "Chủ Quán Kết Nối",
            "phone": "0901234321",
            "consent_account": True,
            "link_case_code": new_case_code,
            "phone_last4": "4321",
        },
    )
    assert r3.status_code == 201
    body = r3.json()
    assert body["role"] == "CLIENT_OWNER"
    assert body["linked_case_code"] == new_case_code
    # SEC-08: HttpOnly + SameSite=Lax cookie set
    set_cookie = r3.headers.get("set-cookie", "").lower()
    assert "tr_session=" in set_cookie
    assert "httponly" in set_cookie
    assert "samesite=lax" in set_cookie


def test_account_lockout_after_5_failed_attempts(isolated_app):
    """SEC-07: 5 consecutive failed logins lock account for 15 minutes (423 even on correct 6th password)."""
    app, client, _ = isolated_app
    for attempt in range(1, 5):
        r = client.post(
            "/api/v1/auth/login",
            json={"email": "client.demo@tuneright.local", "password": f"WrongPass{attempt}!"},
        )
        assert r.status_code == 401
        assert r.json()["error"]["code"] == "AUTH_INVALID_CREDENTIALS"

    # 5th failure triggers lockout
    r5 = client.post(
        "/api/v1/auth/login",
        json={"email": "client.demo@tuneright.local", "password": "WrongPass5!"},
    )
    assert r5.status_code == 423
    assert r5.json()["error"]["code"] == "AUTH_ACCOUNT_LOCKED"

    # 6th attempt with CORRECT password MUST STILL return 423
    r6 = client.post(
        "/api/v1/auth/login",
        json={"email": "client.demo@tuneright.local", "password": DEMO_PASSWORD},
    )
    assert r6.status_code == 423
    assert r6.json()["error"]["code"] == "AUTH_ACCOUNT_LOCKED"


@pytest.mark.parametrize(
    ("email", "protected_path"),
    [
        ("admin.demo@tuneright.local", "/api/v1/admin/users"),
        ("legal.demo@tuneright.local", "/api/v1/admin/poa/pending"),
        ("finance.demo@tuneright.local", "/api/v1/admin/audit-logs"),
    ],
)
def test_mfa_enforced_for_3_sensitive_roles_and_session_rotation(isolated_app, email, protected_path):
    """SEC-06: ADMIN_COORDINATOR, LEGAL_RISK, FINANCE_ACCOUNTING blocked (401 AUTH_MFA_REQUIRED) until TOTP verified."""
    app, _, _ = isolated_app
    c = make_client_for_app(app)

    # Step 1: Password login only (mfa_verified=False)
    login_data = login_client(c, email, complete_mfa=False)
    assert login_data["mfa_required"] is True
    assert login_data["mfa_verified"] is False
    old_cookie = c.cookies.get("tr_session")
    assert old_cookie is not None

    # Step 2: Protected admin endpoint MUST reject with 401 AUTH_MFA_REQUIRED
    blocked = c.get(protected_path)
    assert blocked.status_code == 401
    assert blocked.json()["error"]["code"] == "AUTH_MFA_REQUIRED"

    # Step 2b (EV-01 / AUTH-01): Unverified session CANNOT overwrite enabled MFA via /mfa/setup
    csrf_pre = {"X-CSRF-Token": login_data["csrf_token"]}
    assert c.post("/api/v1/auth/mfa/setup").status_code == 403  # Missing CSRF
    bypass_attempt = c.post("/api/v1/auth/mfa/setup", headers=csrf_pre)
    assert bypass_attempt.status_code == 403
    assert bypass_attempt.json()["error"]["code"] == "RBAC_FORBIDDEN"

    # Step 3: Missing CSRF on /mfa/verify -> 403; wrong TOTP code -> 401 AUTH_MFA_INVALID
    assert c.post("/api/v1/auth/mfa/verify", json={"code": "000000"}).status_code == 403
    bad_mfa = c.post("/api/v1/auth/mfa/verify", json={"code": "000000"}, headers=csrf_pre)
    assert bad_mfa.status_code == 401
    assert bad_mfa.json()["error"]["code"] == "AUTH_MFA_INVALID"

    # Step 4: Valid TOTP code upgrades session AND rotates tr_session cookie
    valid_code = pyotp.TOTP(DEMO_TOTP_SECRET).now()
    ok_mfa = c.post("/api/v1/auth/mfa/verify", json={"code": valid_code}, headers=csrf_pre)
    assert ok_mfa.status_code == 200
    assert ok_mfa.json()["mfa_verified"] is True
    new_cookie = c.cookies.get("tr_session")
    assert new_cookie != old_cookie

    # Step 5: Replaying exact same TOTP code MUST fail (anti-replay)
    csrf_post = {"X-CSRF-Token": ok_mfa.json()["csrf_token"]}
    replay = c.post("/api/v1/auth/mfa/verify", json={"code": valid_code}, headers=csrf_post)
    assert replay.status_code == 401
    assert replay.json()["error"]["code"] == "AUTH_MFA_INVALID"

    # Step 6: Old pre-MFA session cookie is revoked (anti Session Fixation)
    old_client = make_client_for_app(app)
    old_client.cookies.set("tr_session", old_cookie)
    assert old_client.get("/api/v1/auth/me").status_code == 401

    # Step 7: Protected endpoint now succeeds with rotated MFA session
    allowed = c.get(protected_path)
    assert allowed.status_code == 200


def test_csrf_protection_and_logout_revocation(isolated_app):
    """SEC-09: Missing or invalid X-CSRF-Token returns 403 CSRF_INVALID."""
    app, client, _ = isolated_app
    data = login_client(client, "client.demo@tuneright.local")
    csrf = data["csrf_token"]

    # Mutating POST without X-CSRF-Token -> 403 CSRF_INVALID
    r_missing = client.post(
        "/api/v1/client/privacy/consents/withdraw",
        json={"purpose_code": "MARKETING_UPDATES"},
    )
    assert r_missing.status_code == 403
    assert r_missing.json()["error"]["code"] == "CSRF_INVALID"

    # Mutating POST with wrong X-CSRF-Token -> 403 CSRF_INVALID
    r_wrong = client.post(
        "/api/v1/client/privacy/consents/withdraw",
        json={"purpose_code": "MARKETING_UPDATES"},
        headers={"X-CSRF-Token": "forged-token"},
    )
    assert r_wrong.status_code == 403
    assert r_wrong.json()["error"]["code"] == "CSRF_INVALID"

    # Mutating POST with valid X-CSRF-Token -> 200 OK
    r_ok = client.post(
        "/api/v1/client/privacy/consents/withdraw",
        json={"purpose_code": "MARKETING_UPDATES"},
        headers={"X-CSRF-Token": csrf},
    )
    assert r_ok.status_code == 200

    # Logout with CSRF revokes session immediately
    r_out = client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf})
    assert r_out.status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 401
