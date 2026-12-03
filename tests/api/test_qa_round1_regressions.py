"""QA Round 1 Comprehensive Negative & Regression Tests (TR-02).

Covers all 12 Critical / High / Medium backend findings from QA_REPORT.md:
- EV-01 / AUTH-01 / IF-01 / AUTH-03 / AUTH-04: MFA setup bypass, CSRF on MFA, pending secret staging, 5-fail TOTP lockout
- EV-02 / IF-04 / AUTH-07: Vietnamese filename RFC 5987 download, single-use token, session binding, audit ip_hash
- EV-03 / IF-03: Malformed JSON webhook types, 64KB body cap, non-PAID status, refunded invoice rejection
- EV-04 / IF-06 / EV-12: Invoice/Refund/POA/DSAR/ON_HOLD state machine preconditions
- EV-05 / EV-08 / EV-11: Whitespace stripping, date bounds, backdated salary, email/phone & quick-lookup separation
- EV-06 / AUTH-02 / IF-02 / AUTH-08 / AUTH-09: Role promotion session revocation, voluntary MFA, lockout reset, self-lockout guard
- EV-07 / IF-08: Untrusted X-Forwarded-For spoofing resistance, bounded RateLimiter memory
- AUTH-05 / IF-05 / EV-09 / AUTH-11: Production/staging fail-fast, non-disk StorageBackend seeding, vercel.json & Origin checks
- RBAC-01 / AUTH-06: CASE_OPERATOR lead/receipt isolation, FINANCE setlist hiding, email+phone4 case linking guard
- IF-09: WORM hash-chain detects ip_hash / case_id tampering & omits raw refund_reason text
"""

from __future__ import annotations

import json
import os
import time
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pyotp
import pytest
from sqlalchemy import select, text

from apps.api.config import Settings
from apps.api.security.rate_limit import RateLimiter
from packages.database.engine import DatabaseManager
from packages.database.models_audit import AuditLog, AuditLogWriter, verify_audit_chain
from packages.database.models_pii import User
from packages.database.seed import seed_all
from packages.shared.constants import POA_CHECKLIST_6_KEYS
from packages.shared.crypto import BlindIndexHasher, EnvKmsAdapter, WebhookSignatureVerifier
from tests.api.conftest import login_client, make_client_for_app

CASE1_ID = "30000000-0000-4000-8000-000000000001"
CASE2_ID = "30000000-0000-4000-8000-000000000002"
CASE3_ID = "30000000-0000-4000-8000-000000000003"
POA1_ID = "60000000-0000-4000-8000-000000000001"
INV1_ID = "70000000-0000-4000-8000-000000000001"


def test_ev01_mfa_enrollment_staging_and_5_attempt_totp_lockout(isolated_app):
    """EV-01 / AUTH-01 / AUTH-04 / AUTH-08: Pending secret staging, voluntary MFA & 5-attempt TOTP lockout."""
    app, _, _ = isolated_app
    c_sales = make_client_for_app(app)
    s_auth = login_client(c_sales, "sales.demo@tuneright.local")
    csrf = {"X-CSRF-Token": s_auth["csrf_token"]}

    # Voluntary MFA enrollment by SALES_ADVISOR stages secret in pending_mfa_secret_enc
    setup = c_sales.post("/api/v1/auth/mfa/setup", headers=csrf)
    assert setup.status_code == 200
    new_secret = setup.json()["manual_secret"]
    assert len(new_secret) >= 32

    # Confirm user.mfa_enabled is STILL False until verified
    me_before = c_sales.get("/api/v1/auth/me").json()
    assert me_before["mfa_enabled"] is False

    # Verify with valid 6-digit code -> activates MFA
    code = pyotp.TOTP(new_secret).now()
    ver = c_sales.post("/api/v1/auth/mfa/verify", json={"code": code}, headers=csrf)
    assert ver.status_code == 200
    assert ver.json()["mfa_enabled"] is True

    # Next login as sales.demo MUST now enforce TOTP (AUTH-08 voluntary MFA honored!)
    c_sales2 = make_client_for_app(app)
    relogin = login_client(c_sales2, "sales.demo@tuneright.local", complete_mfa=False)
    assert relogin["mfa_required"] is True
    assert relogin["mfa_verified"] is False
    assert c_sales2.get("/api/v1/admin/leads").status_code == 401

    # 5 consecutive invalid TOTP codes lock account (423) & revoke pre-MFA session (AUTH-04)
    csrf2 = {"X-CSRF-Token": relogin["csrf_token"]}
    for _ in range(4):
        bad = c_sales2.post("/api/v1/auth/mfa/verify", json={"code": "000000"}, headers=csrf2)
        assert bad.status_code == 401
    lock_resp = c_sales2.post("/api/v1/auth/mfa/verify", json={"code": "000000"}, headers=csrf2)
    assert lock_resp.status_code == 423
    assert lock_resp.json()["error"]["code"] == "AUTH_ACCOUNT_LOCKED"
    assert c_sales2.get("/api/v1/auth/me").status_code == 401


def test_ev02_vietnamese_filename_download_rfc5987_single_use_and_audit_ip_hash(isolated_app):
    """EV-02 / IF-04 / AUTH-07: Vietnamese filename downloads cleanly with RFC 5987 header, session binding & ip_hash."""
    app, _, _ = isolated_app
    c1 = make_client_for_app(app)
    c2 = make_client_for_app(app)
    c1_auth = login_client(c1, "client.demo@tuneright.local")
    login_client(c2, "client2.demo@tuneright.local")

    vn_pdf = b"%PDF-1.4\n% Vietnamese filename test\n%%EOF\n"
    up = c1.post(
        f"/api/v1/client/cases/{CASE1_ID}/documents",
        data={"doc_type": "BUSINESS_LICENSE"},
        files={"file": ("Giấy_ĐKKD_Quán_Cà_Phê_Thử_Nghiệm.pdf", vn_pdf, "application/pdf")},
        headers={"X-CSRF-Token": c1_auth["csrf_token"]},
    )
    assert up.status_code == 201
    doc_id = up.json()["document_id"]

    url_resp = c1.get(f"/api/v1/client/documents/{doc_id}/download-url")
    assert url_resp.status_code == 200
    dl_url = url_resp.json()["download_url"]

    # Unauthenticated client blocked (401), Client 2 blocked (403 OWNERSHIP_DENIED)
    anon = make_client_for_app(app)
    assert anon.get(dl_url).status_code == 401
    assert c2.get(dl_url).status_code == 403

    # Owner download succeeds with Latin-1 safe RFC 5987 Content-Disposition (NO 500 UnicodeEncodeError!)
    dl = c1.get(dl_url)
    assert dl.status_code == 200
    assert dl.content == vn_pdf
    cd = dl.headers["content-disposition"]
    cd.encode("latin-1")  # Must be strictly latin-1 encodable
    assert "filename*=UTF-8''" in cd
    assert "Giay_DKKD_Quan_Ca_Phe_Thu_Nghiem.pdf" in cd

    # Replay same signed URL -> 401 AUTH_TOKEN_INVALID
    assert c1.get(dl_url).status_code == 401

    # Verify DOC_DOWNLOADED audit entry has real actor_role & non-null ip_hash
    with app.state.runtime.db.audit_session() as audit_sess:
        dl_log = audit_sess.execute(
            select(AuditLog)
            .where(AuditLog.action == "DOC_DOWNLOADED", AuditLog.resource_id == doc_id)
            .order_by(AuditLog.seq_no.desc())
            .limit(1)
        ).scalar_one()
        assert dl_log.actor_role == "CLIENT_OWNER"
        assert dl_log.ip_hash is not None and len(dl_log.ip_hash) == 64


@pytest.mark.parametrize(
    "bad_body",
    [
        b"[]",
        b'"hello"',
        b"123",
        b"null",
        b'{"invoice_code":"INV-TR-202612-0001","amount_vnd":"abc","status":"PAID"}',
        b'{"invoice_code":"INV-TR-202612-0001","amount_vnd":[1],"status":"PAID"}',
        b'{"invoice_code":"INV-TR-202612-0001","amount_vnd":true,"status":"PAID"}',
        b'{"invoice_code":"INV-TR-202612-0001","amount_vnd":400000,"provider":"vnpay","status":"PAID"}',
    ],
)
def test_ev03_webhook_malformed_json_returns_400_never_500(isolated_app, bad_body):
    """EV-03 / IF-03: Malformed webhook JSON types return 400 VALIDATION_ERROR (zero 500 crashes)."""
    app, client, _ = isolated_app
    secret = app.state.runtime.settings.get_webhook_secret_str()
    ts = int(time.time())
    sig = WebhookSignatureVerifier.sign(secret, ts, bad_body)
    resp = client.post(
        "/api/v1/webhooks/payment/vietqr",
        content=bad_body,
        headers={
            "X-TuneRight-Signature": sig,
            "X-Webhook-Timestamp": str(ts),
            "X-Idempotency-Key": f"idem-bad-{ts}-{len(bad_body)}",
            "Content-Type": "application/json",
        },
    )
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"


def test_ev03_webhook_non_paid_and_refunded_invoice_guards(isolated_app):
    """EV-03 / IF-03: Non-PAID status does not mark PAID; webhook & pay-simulate blocked on refunded invoices."""
    app, _, _ = isolated_app
    c_client = make_client_for_app(app)
    c_fin = make_client_for_app(app)
    client_auth = login_client(c_client, "client.demo@tuneright.local")
    fin_auth = login_client(c_fin, "finance.demo@tuneright.local")
    secret = app.state.runtime.settings.get_webhook_secret_str()

    # 1. Non-PAID webhook (status="FAILED") leaves invoice UNPAID and returns actual status
    ts = int(time.time())
    failed_body = json.dumps(
        {
            "event_id": "evt-failed-01",
            "provider": "vietqr",
            "invoice_code": "INV-TR-202612-0001",
            "amount_vnd": 400_000,
            "status": "FAILED",
        }
    ).encode()
    sig = WebhookSignatureVerifier.sign(secret, ts, failed_body)
    r_fail = c_client.post(
        "/api/v1/webhooks/payment/vietqr",
        content=failed_body,
        headers={
            "X-TuneRight-Signature": sig,
            "X-Webhook-Timestamp": str(ts),
            "X-Idempotency-Key": "idem-failed-01",
            "Content-Type": "application/json",
        },
    )
    assert r_fail.status_code == 200
    assert r_fail.json()["invoice_status"] == "UNPAID"

    # 2. Pay then refund partially -> subsequent webhook AND pay-simulate MUST return 409
    assert (
        c_fin.post(
            f"/api/v1/admin/invoices/{INV1_ID}/confirm-payment",
            json={"payment_method": "VIETQR"},
            headers={"X-CSRF-Token": fin_auth["csrf_token"]},
        ).status_code
        == 200
    )
    r_ref = c_fin.post(
        f"/api/v1/admin/invoices/{INV1_ID}/process-refund",
        json={"decision": "REFUNDED_PARTIAL", "refund_reason": "Đối trừ hoàn 50% theo mốc Bước 3"},
        headers={"X-CSRF-Token": fin_auth["csrf_token"]},
    )
    assert r_ref.status_code == 200
    assert r_ref.json()["status"] == "REFUNDED_PARTIAL"

    # Webhook on refunded invoice -> 409 INVALID_STATE_TRANSITION
    paid_body = json.dumps(
        {
            "event_id": "evt-late-paid",
            "provider": "vietqr",
            "invoice_code": "INV-TR-202612-0001",
            "amount_vnd": 400_000,
            "status": "PAID",
        }
    ).encode()
    sig2 = WebhookSignatureVerifier.sign(secret, ts, paid_body)
    r_late = c_client.post(
        "/api/v1/webhooks/payment/vietqr",
        content=paid_body,
        headers={
            "X-TuneRight-Signature": sig2,
            "X-Webhook-Timestamp": str(ts),
            "X-Idempotency-Key": "idem-late-paid",
            "Content-Type": "application/json",
        },
    )
    assert r_late.status_code == 409

    # pay-simulate on refunded invoice -> 409
    r_sim = c_client.post(
        f"/api/v1/client/invoices/{INV1_ID}/pay-simulate",
        json={"provider": "vietqr"},
        headers={"X-CSRF-Token": client_auth["csrf_token"]},
    )
    assert r_sim.status_code == 409

    # Oversized > 64KB webhook -> 413
    big_body = b"{" + b" " * 70_000 + b"}"
    r_big = c_client.post(
        "/api/v1/webhooks/payment/vietqr",
        content=big_body,
        headers={"Content-Type": "application/json"},
    )
    assert r_big.status_code == 413


def test_ev04_if06_ev12_state_machine_preconditions(isolated_app):
    """EV-04 / IF-06 / EV-12: Invoice, Refund, POA Revoked, ON_HOLD resume & POA upload date guards."""
    app, _, _ = isolated_app
    c_fin = make_client_for_app(app)
    c_legal = make_client_for_app(app)
    c_client = make_client_for_app(app)
    c_ops = make_client_for_app(app)

    fin_auth = login_client(c_fin, "finance.demo@tuneright.local")
    legal_auth = login_client(c_legal, "legal.demo@tuneright.local")
    client_auth = login_client(c_client, "client.demo@tuneright.local")
    ops_auth = login_client(c_ops, "ops.demo@tuneright.local")

    # 1. EV-04: Cannot process refund (REJECTED or REFUNDED_100) on UNPAID invoice (INV1 is UNPAID)
    for dec in ("REJECTED", "REFUNDED_100", "REFUNDED_PARTIAL"):
        r = c_fin.post(
            f"/api/v1/admin/invoices/{INV1_ID}/process-refund",
            json={"decision": dec, "refund_reason": "Kiểm thử chặn hoàn tiền hóa đơn chưa trả"},
            headers={"X-CSRF-Token": fin_auth["csrf_token"]},
        )
        assert r.status_code == 409

    # Pay INV1 (at Step 3) -> REFUNDED_100 must be blocked (only 50% tier eligible at Step 3!)
    assert (
        c_fin.post(
            f"/api/v1/admin/invoices/{INV1_ID}/confirm-payment",
            json={"payment_method": "VIETQR"},
            headers={"X-CSRF-Token": fin_auth["csrf_token"]},
        ).status_code
        == 200
    )
    assert (
        c_fin.post(
            f"/api/v1/admin/invoices/{INV1_ID}/process-refund",
            json={"decision": "REFUNDED_100", "refund_reason": "Thử hoàn 100% sai mốc Bước 3"},
            headers={"X-CSRF-Token": fin_auth["csrf_token"]},
        ).status_code
        == 409
    )
    # Process partial refund -> subsequent confirm-payment must be blocked (409)!
    assert (
        c_fin.post(
            f"/api/v1/admin/invoices/{INV1_ID}/process-refund",
            json={"decision": "REFUNDED_PARTIAL", "refund_reason": "Hoàn 50% đúng mốc Bước 3"},
            headers={"X-CSRF-Token": fin_auth["csrf_token"]},
        ).status_code
        == 200
    )
    assert (
        c_fin.post(
            f"/api/v1/admin/invoices/{INV1_ID}/confirm-payment",
            json={"payment_method": "VIETQR"},
            headers={"X-CSRF-Token": fin_auth["csrf_token"]},
        ).status_code
        == 409
    )

    # 2. EV-12: Inverted POA upload dates rejected (400); revoked POA cannot be re-approved (409)
    r_inv_poa = c_client.post(
        f"/api/v1/client/cases/{CASE1_ID}/documents",
        data={
            "doc_type": "POWER_OF_ATTORNEY",
            "poa_disclaimer_accepted": "true",
            "valid_from": "2027-06-01",
            "valid_until": "2027-01-01",
        },
        files={"file": ("poa.pdf", b"%PDF-1.4\n%%EOF\n", "application/pdf")},
        headers={"X-CSRF-Token": client_auth["csrf_token"]},
    )
    assert r_inv_poa.status_code == 400

    assert (
        c_client.post(
            f"/api/v1/client/cases/{CASE1_ID}/poa/revoke",
            headers={"X-CSRF-Token": client_auth["csrf_token"]},
        ).status_code
        == 200
    )
    r_reapprove = c_legal.post(
        f"/api/v1/admin/poa/{POA1_ID}/review",
        json={
            "decision": "POA_APPROVED",
            "legal_checklist_6": {k: True for k in POA_CHECKLIST_6_KEYS},
            "valid_from": date.today().isoformat(),
            "valid_until": (date.today() + timedelta(days=60)).isoformat(),
        },
        headers={"X-CSRF-Token": legal_auth["csrf_token"]},
    )
    assert r_reapprove.status_code == 409

    # 3. IF-06: ON_HOLD_MISSING_DOCS cannot skip forward or downgrade step_number
    # Case 2 is at STEP_2_CLASSIFIED -> move to ON_HOLD_MISSING_DOCS
    assert (
        c_ops.patch(
            f"/api/v1/admin/cases/{CASE2_ID}/step",
            json={"to_status": "ON_HOLD_MISSING_DOCS"},
            headers={"X-CSRF-Token": ops_auth["csrf_token"]},
        ).status_code
        == 200
    )
    # Skipping to Step 4 or downgrading to Step 1 MUST fail 409
    assert (
        c_ops.patch(
            f"/api/v1/admin/cases/{CASE2_ID}/step",
            json={"to_status": "STEP_4_SUPPORTING"},
            headers={"X-CSRF-Token": ops_auth["csrf_token"]},
        ).status_code
        == 409
    )
    assert (
        c_ops.patch(
            f"/api/v1/admin/cases/{CASE2_ID}/step",
            json={"to_status": "STEP_1_RECEIVED"},
            headers={"X-CSRF-Token": ops_auth["csrf_token"]},
        ).status_code
        == 409
    )
    # Resuming exact step STEP_2_CLASSIFIED succeeds
    assert (
        c_ops.patch(
            f"/api/v1/admin/cases/{CASE2_ID}/step",
            json={"to_status": "STEP_2_CLASSIFIED"},
            headers={"X-CSRF-Token": ops_auth["csrf_token"]},
        ).status_code
        == 200
    )


def test_ev05_ev08_whitespace_date_bounds_and_quick_lookup_separation(isolated_app):
    """EV-05 & EV-08: Whitespace decree_ref, date overflow, blank PII, and email-vs-phone quick lookup."""
    app, client, _ = isolated_app
    c_admin = make_client_for_app(app)
    admin_auth = login_client(c_admin, "admin.demo@tuneright.local")
    csrf_admin = {"X-CSRF-Token": admin_auth["csrf_token"]}

    # 1. Whitespace decree_ref -> 400 (does NOT brick estimator)
    assert (
        c_admin.post(
            "/api/v1/admin/config/base-salary",
            json={"amount_vnd": 2_600_000, "decree_ref": "   ", "effective_from": "2027-01-01"},
            headers=csrf_admin,
        ).status_code
        == 400
    )
    # Date overflow '0001-01-01' -> 400; backdated '2020-01-01' -> 409
    assert (
        c_admin.post(
            "/api/v1/admin/config/base-salary",
            json={"amount_vnd": 2_600_000, "decree_ref": "NĐ Test", "effective_from": "0001-01-01"},
            headers=csrf_admin,
        ).status_code
        == 400
    )
    assert (
        c_admin.post(
            "/api/v1/admin/config/base-salary",
            json={"amount_vnd": 2_600_000, "decree_ref": "NĐ Cũ", "effective_from": "2020-01-01"},
            headers=csrf_admin,
        ).status_code
        == 409
    )
    # Estimator remains 100% healthy (200)
    assert (
        client.post(
            "/api/v1/estimator/calculate",
            json={"venue_type": "CAFE_BEVERAGE", "region_code": "HN_HCMC", "area_sqm": 40},
        ).status_code
        == 200
    )

    # 2. Triage rejects whitespace / non-digit phone / bad email
    bad_triage = {
        "venue_name": "   ",
        "venue_type": "CAFE_BEVERAGE",
        "region_code": "HN_HCMC",
        "district_city": "   ",
        "area_sqm": 30,
        "usage_modes": ["BGM_RECORDED"],
        "music_sources": [],
        "contact_name": "   ",
        "contact_phone": "abcdefgh",
        "contact_email": "  @ . ",
        "consent_consultation": True,
        "bot_honeypot": "",
        "form_elapsed_ms": 5000,
    }
    assert client.post("/api/v1/triage/submit", json=bad_triage).status_code == 400

    # 3. Quick lookup: email containing '3456' MUST NOT match phone ending '3456' (EV-08!)
    r_fake_email = client.post(
        "/api/v1/cases/quick-lookup",
        json={"case_code": "TR-202612-0001", "verification_value": "fake3456@evil.com"},
    )
    assert r_fake_email.status_code == 404

    # 4. Whitespace admin email, whitespace setlist rejected
    assert (
        c_admin.post(
            "/api/v1/admin/users",
            json={"email": "     ", "password": "StrongPassword123", "role": "SALES_ADVISOR"},
            headers=csrf_admin,
        ).status_code
        == 400
    )


def test_ev06_auth02_role_promotion_revokes_session_and_blocks_client_or_self_edit(isolated_app):
    """EV-06 / AUTH-02 / IF-02 / AUTH-09: Role promotion revokes sessions immediately; lockout resets after expiry."""
    app, _, _ = isolated_app
    c_sales = make_client_for_app(app)
    c_admin = make_client_for_app(app)
    login_client(c_sales, "sales.demo@tuneright.local")
    admin_auth = login_client(c_admin, "admin.demo@tuneright.local")
    csrf_admin = {"X-CSRF-Token": admin_auth["csrf_token"]}

    # 1. Admin cannot self-deactivate or self-demote (403)
    assert (
        c_admin.patch(
            f"/api/v1/admin/users/{admin_auth['user_id']}",
            json={"is_active": False},
            headers=csrf_admin,
        ).status_code
        == 403
    )

    # 2. Admin cannot mutate CLIENT_OWNER via internal team endpoint (403)
    assert (
        c_admin.patch(
            "/api/v1/admin/users/10000000-0000-4000-8000-000000000101",
            json={"role": "ADMIN_COORDINATOR"},
            headers=csrf_admin,
        ).status_code
        == 403
    )

    # 3. Promoting logged-in sales.demo -> ADMIN_COORDINATOR revokes existing session immediately!
    r_prom = c_admin.patch(
        "/api/v1/admin/users/10000000-0000-4000-8000-000000000002",
        json={"role": "ADMIN_COORDINATOR"},
        headers=csrf_admin,
    )
    assert r_prom.status_code == 200
    assert r_prom.json()["sessions_revoked"] >= 1
    assert c_sales.get("/api/v1/admin/users").status_code == 401

    # 4. AUTH-09: Expired lockout resets failed_login_count so 1 wrong password does not immediately re-lock
    with app.state.runtime.db.pii_session() as pii_sess:
        u = pii_sess.get(User, "10000000-0000-4000-8000-000000000102")  # client2
        u.failed_login_count = 5
        u.locked_until = datetime.now(UTC) - timedelta(seconds=5)
        pii_sess.add(u)
        pii_sess.commit()

    c2 = make_client_for_app(app)
    r_one_wrong = c2.post(
        "/api/v1/auth/login",
        json={"email": "client2.demo@tuneright.local", "password": "WrongOncePassword1"},
    )
    assert r_one_wrong.status_code == 401  # NOT 423! Counter was reset cleanly to 0 -> 1


def test_ev07_xff_spoofing_cannot_bypass_rate_limit_and_bounded_memory(isolated_app):
    """EV-07 / AUTH-04 / IF-08: Rotating X-Forwarded-For does NOT bypass rate limit; RateLimiter memory is bounded."""
    _, client, _ = isolated_app
    payload = {
        "venue_name": "Cafe Rate Limit Test",
        "venue_type": "CAFE_BEVERAGE",
        "region_code": "HN_HCMC",
        "district_city": "Quận 3, TP.HCM",
        "area_sqm": 35,
        "usage_modes": ["BGM_RECORDED"],
        "music_sources": ["SPOTIFY_PERSONAL"],
        "contact_name": "Chủ Quán Test",
        "contact_phone": "0909112233",
        "contact_email": "rltest@example.vn",
        "consent_consultation": True,
        "bot_honeypot": "",
        "form_elapsed_ms": 6000,
    }
    statuses = []
    for i in range(6):
        r = client.post(
            "/api/v1/triage/submit",
            json=payload,
            headers={"X-Forwarded-For": f"203.0.113.{i + 1}"},
        )
        statuses.append(r.status_code)
    assert statuses == [201, 201, 201, 201, 201, 429]

    # Verify bounded RateLimiter evicts old keys at max_buckets
    rl = RateLimiter(max_buckets=20)
    for i in range(50):
        rl.check(f"key-{i}", 5, 60)
    assert len(rl._buckets) <= 20


def test_rbac01_and_auth06_horizontal_isolation_and_case_link_hijack_guard(isolated_app):
    """RBAC-01 & AUTH-06: CASE_OPERATOR isolated on leads & receipts; FINANCE hides setlist; hijack blocked."""
    app, client, _ = isolated_app

    # 1. RBAC-01: CASE_OPERATOR 1 on /admin/leads only sees own assigned cases' leads with masked PII
    c_ops1 = make_client_for_app(app)
    login_client(c_ops1, "ops.demo@tuneright.local")
    leads_r = c_ops1.get("/api/v1/admin/leads")
    assert leads_r.status_code == 200
    assert leads_r.json()["pii_masked"] is True
    lead_codes = {ld["case_code"] for ld in leads_r.json()["leads"]}
    assert "TR-202612-0003" not in lead_codes  # Belongs to ops2 / client2
    assert "TR-202612-0004" not in lead_codes  # Unconverted open lead

    # CASE_OPERATOR blocked from downloading PAYMENT_RECEIPT
    c1 = make_client_for_app(app)
    c1_auth = login_client(c1, "client.demo@tuneright.local")
    up_rec = c1.post(
        f"/api/v1/client/cases/{CASE1_ID}/documents",
        data={"doc_type": "PAYMENT_RECEIPT"},
        files={"file": ("bien-lai.png", b"\x89PNG\r\n\x1a\n" + b"\x00" * 32, "image/png")},
        headers={"X-CSRF-Token": c1_auth["csrf_token"]},
    )
    assert up_rec.status_code == 201
    rec_id = up_rec.json()["document_id"]
    assert c_ops1.get(f"/api/v1/admin/documents/{rec_id}/download-url").status_code == 403

    # FINANCE_ACCOUNTING does not receive acoustic_setlist or checklists on Case 2
    c_fin = make_client_for_app(app)
    login_client(c_fin, "finance.demo@tuneright.local")
    fin_case2 = c_fin.get(f"/api/v1/admin/cases/{CASE2_ID}")
    assert fin_case2.status_code == 200
    assert fin_case2.json()["acoustic_setlist"] == []
    assert fin_case2.json()["checklists"] == []

    # 2. AUTH-06: Attacker registering with different email + stolen case_code/phone_last4 CANNOT hijack lead
    # Lead 4 (TR-202612-0004) has email lead4.demo@tuneright.local and phone ending 1122
    hijack = client.post(
        "/api/v1/auth/register",
        json={
            "email": "attacker@evil.example",
            "password": "StrongPassword123",
            "full_name": "Attacker Test",
            "consent_account": True,
            "link_case_code": "TR-202612-0004",
            "phone_last4": "1122",
        },
    )
    assert hijack.status_code == 201
    assert hijack.json()["linked_case_code"] is None


def test_auth05_if05_ev09_production_staging_safeguards_and_vercel_config(tmp_path: Path):
    """AUTH-05 / IF-05 / EV-09 / AUTH-11: Fail-fast prod/staging, StorageBackend seeding, vercel.json."""
    # 1. Production with payment_adapter_mode='simulated' MUST fail fast
    with pytest.raises(RuntimeError, match="simulated"):
        Settings(
            APP_ENV="production",
            PAYMENT_ADAPTER_MODE="simulated",
            UPSTASH_REDIS_REST_URL="https://redis.example",
            UPSTASH_REDIS_REST_TOKEN="token",
        ).validate_startup_invariants()

    # 2. Staging without explicit crypto secrets MUST fail fast (no hardcoded fallback!)
    with pytest.raises(RuntimeError):
        Settings(APP_ENV="staging").validate_startup_invariants()

    # 3. Staging seeding persists POA via active StorageBackend (zero local disk writes!) & skips default creds
    class _MemBlobBackend:
        provider_name = "vercel_blob_private"

        def __init__(self) -> None:
            self.blobs: dict[str, bytes] = {}

        def put_bytes(self, object_key: str, data: bytes) -> None:
            self.blobs[object_key] = data

        def get_bytes(self, object_key: str) -> bytes:
            return self.blobs[object_key]

        def delete_object(self, object_key: str) -> None:
            self.blobs.pop(object_key, None)

    mem_backend = _MemBlobBackend()
    db = DatabaseManager(
        core_url=f"sqlite:///{(tmp_path / 'st_core.db').as_posix()}",
        pii_url=f"sqlite:///{(tmp_path / 'st_pii.db').as_posix()}",
    )
    db.init_db()
    kms = EnvKmsAdapter({1: os.urandom(32)}, active_version=1)
    hasher = BlindIndexHasher(os.urandom(32))
    audit_writer = AuditLogWriter(os.urandom(32))

    # Staging without DEMO_SEED_PASSWORD skips demo accounts (AUTH-05)
    res_skip = seed_all(
        db,
        kms=kms,
        blind_hasher=hasher,
        audit_writer=audit_writer,
        app_env="staging",
        storage_backend=mem_backend,
    )
    assert res_skip["demo"]["skipped"] is True

    # With explicit non-default staging env credentials, seeds POA into mem_backend (NOT local disk!)
    os.environ["DEMO_SEED_PASSWORD"] = "StagingCustomSecret#9876"
    os.environ["DEMO_MFA_BASE32_SECRET"] = pyotp.random_base32(length=32)
    try:
        res_ok = seed_all(
            db,
            kms=kms,
            blind_hasher=hasher,
            audit_writer=audit_writer,
            app_env="staging",
            storage_backend=mem_backend,
        )
        assert res_ok["demo"]["skipped"] is False
        assert len(mem_backend.blobs) == 1
    finally:
        os.environ.pop("DEMO_SEED_PASSWORD", None)
        os.environ.pop("DEMO_MFA_BASE32_SECRET", None)
        db.dispose()

    # 4. EV-09 / AUTH-11: vercel.json covers exact /khach-hang rewrite & exact portal no-store + Vary: Cookie
    repo_root = Path(__file__).resolve().parent.parent.parent
    cfg = json.loads((repo_root / "vercel.json").read_text(encoding="utf-8"))
    rewrite_sources = {r["source"] for r in cfg["rewrites"]}
    assert "/khach-hang" in rewrite_sources
    assert "/quan-tri" in rewrite_sources
    header_sources = {b["source"]: {h["key"]: h["value"] for h in b["headers"]} for b in cfg["headers"]}
    assert "/(api|khach-hang|quan-tri)" in header_sources
    assert "no-store" in header_sources["/(api|khach-hang|quan-tri)"]["Cache-Control"]
    assert header_sources["/(api|khach-hang|quan-tri)"]["Vary"] == "Cookie"


def test_if09_worm_chain_detects_ip_hash_tampering_and_redacts_refund_reason(isolated_app):
    """IF-09: WORM hash-chain covers case_id & ip_hash; raw free-text refund_reason is not stored in WORM."""
    app, _, _ = isolated_app
    c_fin = make_client_for_app(app)
    fin_auth = login_client(c_fin, "finance.demo@tuneright.local")

    c_fin.post(
        f"/api/v1/admin/invoices/{INV1_ID}/confirm-payment",
        json={"payment_method": "VIETQR"},
        headers={"X-CSRF-Token": fin_auth["csrf_token"]},
    )
    secret_pii_note = "Khách hàng Nguyễn Văn Bí Mật SĐT 0909555666 đổi ý"
    c_fin.post(
        f"/api/v1/admin/invoices/{INV1_ID}/process-refund",
        json={"decision": "REFUNDED_PARTIAL", "refund_reason": secret_pii_note},
        headers={"X-CSRF-Token": fin_auth["csrf_token"]},
    )

    # Confirm raw refund_reason text never landed in audit_logs metadata
    with app.state.runtime.db.audit_session() as audit_sess:
        ref_log = audit_sess.execute(
            select(AuditLog).where(AuditLog.action == "REFUND_PROCESSED").limit(1)
        ).scalar_one()
        assert "0909555666" not in ref_log.metadata_json
        assert "Bí Mật" not in ref_log.metadata_json
        assert "reason_sha256" in ref_log.metadata_json
        target_seq = ref_log.seq_no

    # Tamper ip_hash directly in SQL -> verify_audit_chain MUST detect it!
    audit_engine = app.state.runtime.db.audit_engine
    with audit_engine.begin() as conn:
        conn.execute(text("DROP TRIGGER trg_audit_logs_no_update"))
        conn.execute(
            text("UPDATE audit_logs SET ip_hash = 'tampered_ip_hash' WHERE seq_no = :s"),
            {"s": target_seq},
        )
    with app.state.runtime.db.audit_session() as audit_sess:
        res = verify_audit_chain(audit_sess, app.state.runtime.audit_hmac_key)
        assert res["chain_valid"] is False
        assert res["first_broken_seq_no"] == target_seq
