"""Security tests for Payment Webhooks (HMAC + Replay + Idempotency), Privacy/DSAR Crypto-Shredding,
WORM Audit Triggers + Hash-Chain Tamper Detection, and KMS Key Rotation."""

from __future__ import annotations

import json
import os
import time

import pytest
from cryptography.exceptions import InvalidTag
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError

from packages.database.models_audit import verify_audit_chain
from packages.database.models_core import ServiceFeeInvoice
from packages.database.models_doc import Document
from packages.database.models_pii import ConsentRecord, PiiProfile
from packages.shared.crypto import EnvelopeCipher, EnvKmsAdapter
from tests.api.conftest import login_client, make_client_for_app

INV1_ID = "70000000-0000-4000-8000-000000000001"
POA1_DOC_ID = "50000000-0000-4000-8000-000000000001"


def test_payment_webhook_hmac_antireplay_and_idempotency(isolated_app):
    """SEC-23: Reject bad HMAC, reject stale timestamp > 300s, process valid once, deduplicate replays."""
    app, client, _ = isolated_app
    adapter = app.state.runtime.payment_adapter
    raw_body, headers, _ = adapter.build_simulated_webhook_payload(
        provider="vietqr",
        invoice_code="INV-TR-202612-0001",
        amount_vnd=400_000,
        idempotency_key="idem-test-001",
    )

    # 1. Tampered HMAC signature -> 401 WEBHOOK_SIGNATURE_INVALID
    bad_sig = client.post(
        "/api/v1/webhooks/payment/vietqr",
        content=raw_body,
        headers={**headers, "X-TuneRight-Signature": "0" * 64, "Content-Type": "application/json"},
    )
    assert bad_sig.status_code == 401
    assert bad_sig.json()["error"]["code"] == "WEBHOOK_SIGNATURE_INVALID"

    # 2. Stale timestamp (> 300s old) -> 401 WEBHOOK_SIGNATURE_INVALID
    stale_ts = int(time.time()) - 400
    stale_body, stale_headers, _ = adapter.build_simulated_webhook_payload(
        provider="vietqr",
        invoice_code="INV-TR-202612-0001",
        amount_vnd=400_000,
        idempotency_key="idem-test-stale",
        timestamp=stale_ts,
    )
    r_stale = client.post(
        "/api/v1/webhooks/payment/vietqr",
        content=stale_body,
        headers={**stale_headers, "Content-Type": "application/json"},
    )
    assert r_stale.status_code == 401
    assert r_stale.json()["error"]["code"] == "WEBHOOK_SIGNATURE_INVALID"

    # 3. Valid webhook -> 200 processed, invoice updated to PAID
    r_ok = client.post(
        "/api/v1/webhooks/payment/vietqr",
        content=raw_body,
        headers={**headers, "Content-Type": "application/json"},
    )
    assert r_ok.status_code == 200
    assert r_ok.json()["idempotent"] is False
    assert r_ok.json()["invoice_status"] == "PAID"

    # 4. Replay exact same idempotency key -> 200 idempotent (no duplicate processing)
    r_dup = client.post(
        "/api/v1/webhooks/payment/vietqr",
        content=raw_body,
        headers={**headers, "Content-Type": "application/json"},
    )
    assert r_dup.status_code == 200
    assert r_dup.json()["idempotent"] is True
    assert r_dup.json()["status"] == "already_processed"


def test_privacy_center_consent_withdraw_and_two_signature_dsar_crypto_shredding(isolated_app):
    """SEC-20: Withdraw consent (append-only) + 2-signature DSAR DELETE_ERASE crypto-shreds PII
    while preserving accounting invoices & WORM audit logs."""
    app, _, _ = isolated_app
    c_client = make_client_for_app(app)
    c_legal = make_client_for_app(app)
    c_admin = make_client_for_app(app)

    client_auth = login_client(c_client, "client.demo@tuneright.local")
    legal_auth = login_client(c_legal, "legal.demo@tuneright.local")
    admin_auth = login_client(c_admin, "admin.demo@tuneright.local")

    # 1. Privacy overview works & shows active consents
    ov = c_client.get("/api/v1/client/privacy/overview")
    assert ov.status_code == 200
    assert ov.json()["active_consents"]["MARKETING_UPDATES"] == "GRANTED"

    # 2. Withdraw marketing consent -> appends WITHDRAWN row (does NOT overwrite GRANTED)
    w = c_client.post(
        "/api/v1/client/privacy/consents/withdraw",
        json={"purpose_code": "MARKETING_UPDATES"},
        headers={"X-CSRF-Token": client_auth["csrf_token"]},
    )
    assert w.status_code == 200
    with app.state.runtime.db.pii_session() as pii_sess:
        mkt_rows = pii_sess.execute(
            select(ConsentRecord).where(
                ConsentRecord.user_id == client_auth["user_id"],
                ConsentRecord.purpose_code == "MARKETING_UPDATES",
            )
        ).scalars().all()
        assert {r.action for r in mkt_rows} == {"GRANTED", "WITHDRAWN"}

    # 3. Client submits DSAR DELETE_ERASE
    dsar_resp = c_client.post(
        "/api/v1/client/privacy/dsar",
        json={"request_type": "DELETE_ERASE", "reason_text": "Yêu cầu xóa dữ liệu theo Điều 4 Luật 91/2025"},
        headers={"X-CSRF-Token": client_auth["csrf_token"]},
    )
    assert dsar_resp.status_code == 201
    dsar_id = dsar_resp.json()["id"]

    # 4. Admin tries executing BEFORE Legal Risk approval -> 409 INVALID_STATE_TRANSITION (2-sig control)
    r_premature = c_admin.post(
        f"/api/v1/admin/dsar/{dsar_id}/process",
        json={"stage": "EXECUTE", "note": "Thử chạy trước khi Pháp lý duyệt"},
        headers={"X-CSRF-Token": admin_auth["csrf_token"]},
    )
    assert r_premature.status_code == 409

    # 5. Legal Risk approves first
    r_leg = c_legal.post(
        f"/api/v1/admin/dsar/{dsar_id}/process",
        json={"stage": "LEGAL_APPROVE", "note": "Đã xác minh đủ điều kiện xóa theo Luật 91/2025"},
        headers={"X-CSRF-Token": legal_auth["csrf_token"]},
    )
    assert r_leg.status_code == 200
    assert r_leg.json()["status"] == "LEGAL_APPROVED"

    # 6. Admin executes Crypto-Shredding -> PARTIALLY_COMPLETED_LEGAL_HOLD (because invoice exists)
    r_exec = c_admin.post(
        f"/api/v1/admin/dsar/{dsar_id}/process",
        json={"stage": "EXECUTE", "note": "Đã crypto-shred PII & bảo toàn chứng từ kế toán"},
        headers={"X-CSRF-Token": admin_auth["csrf_token"]},
    )
    assert r_exec.status_code == 200
    assert r_exec.json()["status"] == "PARTIALLY_COMPLETED_LEGAL_HOLD"

    # Verify PII profiles wiped + DEK shredded, User session revoked & email anonymized (AUTH-10),
    # C4 POA marked deleted, while ServiceFeeInvoice preserved
    assert c_client.get("/api/v1/auth/me").status_code == 401

    with app.state.runtime.db.pii_session() as pii_sess:
        from apps.api.security.deps import decrypt_user_email
        from packages.database.models_pii import User

        subj_user = pii_sess.get(User, client_auth["user_id"])
        assert subj_user is not None and subj_user.is_active is False
        assert "redacted.local" in decrypt_user_email(subj_user, app.state.runtime.kms)

        profs = pii_sess.execute(
            select(PiiProfile).where(PiiProfile.user_id == client_auth["user_id"])
        ).scalars().all()
        assert len(profs) >= 1
        for prof in profs:
            assert prof.anonymized_at is not None
            assert prof.wrapped_dek is None
            assert prof.full_name_enc is None
            assert prof.phone_enc is None

    # Attempting to overwrite terminal DSAR must be rejected with 409 (EV-12 / IF-06)
    r_overwrite = c_admin.post(
        f"/api/v1/admin/dsar/{dsar_id}/process",
        json={"stage": "REJECT", "note": "Cố ghi đè phiếu DSAR đã hoàn tất"},
        headers={"X-CSRF-Token": admin_auth["csrf_token"]},
    )
    assert r_overwrite.status_code == 409

    with app.state.runtime.db.doc_session() as doc_sess:
        poa_doc = doc_sess.get(Document, POA1_DOC_ID)
        assert poa_doc is not None and poa_doc.deleted_at is not None

    with app.state.runtime.db.core_session() as core_sess:
        inv = core_sess.get(ServiceFeeInvoice, INV1_ID)
        assert inv is not None  # Accounting record preserved for 5-10 years


def test_worm_audit_triggers_and_hash_chain_tamper_detection(isolated_app):
    """SEC-22: DB triggers block UPDATE & DELETE on audit_logs; verify-chain detects any tampered row."""
    app, _, _ = isolated_app
    c_admin = make_client_for_app(app)
    login_client(c_admin, "admin.demo@tuneright.local")

    # 1. Verify chain is valid via API
    v_resp = c_admin.get("/api/v1/admin/audit-logs/verify-chain")
    assert v_resp.status_code == 200
    v_data = v_resp.json()
    assert v_data["chain_valid"] is True
    assert v_data["total_entries"] >= 2

    # 2. Direct SQL UPDATE and DELETE MUST be blocked by WORM trigger
    audit_engine = app.state.runtime.db.audit_engine
    with pytest.raises(IntegrityError, match="WORM_VIOLATION"):
        with audit_engine.begin() as conn:
            conn.execute(text("UPDATE audit_logs SET outcome = 'TAMPERED' WHERE seq_no = 1"))

    with pytest.raises(IntegrityError, match="WORM_VIOLATION"):
        with audit_engine.begin() as conn:
            conn.execute(text("DELETE FROM audit_logs WHERE seq_no = 1"))

    # 3. Simulate offline DB tampering (dropping trigger on test DB to alter 1 row) -> verify_audit_chain catches it!
    with audit_engine.begin() as conn:
        conn.execute(text("DROP TRIGGER trg_audit_logs_no_update"))
        conn.execute(text("UPDATE audit_logs SET outcome = 'TAMPERED' WHERE seq_no = 1"))

    with app.state.runtime.db.audit_session() as audit_sess:
        tamper_result = verify_audit_chain(audit_sess, app.state.runtime.audit_hmac_key)
        assert tamper_result["chain_valid"] is False
        assert tamper_result["first_broken_seq_no"] == 1
        assert tamper_result["reason"] == "entry_hash_mismatch"


def test_kms_key_ring_zero_downtime_rotation():
    """Verify AES-256-GCM Envelope Encryption decrypts v1 records after rotating active KEK to v2."""
    kek_v1 = os.urandom(32)
    kek_v2 = os.urandom(32)
    kms_v1 = EnvKmsAdapter({1: kek_v1}, active_version=1)
    kms_v2 = EnvKmsAdapter({1: kek_v1, 2: kek_v2}, active_version=2)

    record_id = "90000000-0000-4000-8000-000000000001"
    dek1 = EnvelopeCipher.generate_dek()
    ver1, wrapped1 = kms_v1.wrap_key(dek1, record_id.encode("utf-8"))
    aad = EnvelopeCipher.build_aad("pii_profiles", record_id, "full_name")
    enc_name = EnvelopeCipher.encrypt_field(dek1, "Nguyễn Văn Xoay Khóa", aad, ver1)
    assert enc_name.startswith("v1:")

    # Decrypt v1 record using rotated KMS (active v2)
    unwrapped = kms_v2.unwrap_key(wrapped1, record_id.encode("utf-8"), ver1)
    assert EnvelopeCipher.decrypt_field(unwrapped, enc_name, aad) == "Nguyễn Văn Xoay Khóa"

    # AAD tampering (ciphertext swapping to another field) MUST fail decryption
    wrong_aad = EnvelopeCipher.build_aad("pii_profiles", record_id, "phone")
    with pytest.raises(InvalidTag):
        EnvelopeCipher.decrypt_field(unwrapped, enc_name, wrong_aad)

    # New record encrypted with active v2
    dek2 = EnvelopeCipher.generate_dek()
    ver2, wrapped2 = kms_v2.wrap_key(dek2, record_id.encode("utf-8"))
    assert ver2 == 2
    assert wrapped2.startswith("v2:")
    assert json.dumps({"ver": ver2}) == '{"ver": 2}'
