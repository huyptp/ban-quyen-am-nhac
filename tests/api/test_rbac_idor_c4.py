"""Security tests for IDOR/Ownership, RBAC 8-Role C4 Document Isolation & File Vault Validation."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy import select

from packages.database.models_audit import AuditLog
from packages.database.models_doc import SignedDownloadToken
from tests.api.conftest import login_client, make_client_for_app

CASE1_ID = "30000000-0000-4000-8000-000000000001"  # client1, ops1
CASE3_ID = "30000000-0000-4000-8000-000000000003"  # client2, ops2
POA1_DOC_ID = "50000000-0000-4000-8000-000000000001"  # client1 POA


def test_client_idor_cases_invoices_and_documents(isolated_app):
    """SEC-01 & SEC-02: Client 1 cannot read Client 2's case, invoices, or download Client 2's docs."""
    app, _, _ = isolated_app
    c1 = make_client_for_app(app)
    c2 = make_client_for_app(app)

    login_client(c1, "client.demo@tuneright.local")
    c2_auth = login_client(c2, "client2.demo@tuneright.local")

    # Client 2 uploads a private business license PDF to Case 3
    sample_pdf = b"%PDF-1.4\n% Client 2 Private Business License\n%%EOF\n"
    up = c2.post(
        f"/api/v1/client/cases/{CASE3_ID}/documents",
        data={"doc_type": "BUSINESS_LICENSE"},
        files={"file": ("dkkd-client2.pdf", sample_pdf, "application/pdf")},
        headers={"X-CSRF-Token": c2_auth["csrf_token"]},
    )
    assert up.status_code == 201
    c2_doc_id = up.json()["document_id"]

    # Client 1 attempts IDOR on Case 3 detail, Case 3 invoices, and Client 2's document
    assert c1.get(f"/api/v1/client/cases/{CASE3_ID}").status_code == 404
    assert c1.get(f"/api/v1/client/cases/{CASE3_ID}/invoices").status_code == 404
    assert c1.get(f"/api/v1/client/documents/{c2_doc_id}/download-url").status_code == 404

    # Verify IDOR_ATTEMPT_DETECTED recorded in WORM Audit Store
    with app.state.runtime.db.audit_session() as audit_sess:
        idor_events = audit_sess.execute(
            select(AuditLog).where(AuditLog.action == "IDOR_ATTEMPT_DETECTED")
        ).scalars().all()
        assert len(idor_events) >= 3

    # Verify Client 1 case detail filters out internal_note
    c1_case = c1.get(f"/api/v1/client/cases/{CASE1_ID}")
    assert c1_case.status_code == 200
    for ev in c1_case.json()["step_events"]:
        assert "internal_note" not in ev


def test_rbac_c4_document_blocking_and_operator_scope(isolated_app):
    """SEC-04 & SEC-05: SALES, FINANCE, CSKH blocked from C4 legal docs; Ops restricted to assigned cases."""
    app, _, _ = isolated_app

    # 1. SALES_ADVISOR, CUSTOMER_CARE, FINANCE_ACCOUNTING MUST get 403 DOCUMENT_CLASSIFICATION_FORBIDDEN on POA
    role_clients = {}
    for role_email in (
        "sales.demo@tuneright.local",
        "cskh.demo@tuneright.local",
        "finance.demo@tuneright.local",
    ):
        c = make_client_for_app(app)
        login_client(c, role_email)
        role_clients[role_email] = c
        r = c.get(f"/api/v1/admin/documents/{POA1_DOC_ID}/download-url")
        assert r.status_code == 403, f"Expected 403 for {role_email}, got {r.status_code}"
        assert r.json()["error"]["code"] == "DOCUMENT_CLASSIFICATION_FORBIDDEN"

    # 2. FINANCE_ACCOUNTING is forbidden from /admin/leads; CUSTOMER_CARE gets masked PII
    c_fin = role_clients["finance.demo@tuneright.local"]
    assert c_fin.get("/api/v1/admin/leads").status_code == 403

    c_cskh = role_clients["cskh.demo@tuneright.local"]
    leads_resp = c_cskh.get("/api/v1/admin/leads")
    assert leads_resp.status_code == 200
    assert leads_resp.json()["pii_masked"] is True
    for ld in leads_resp.json()["leads"]:
        if ld["contact_profile"] and ld["contact_profile"]["phone"]:
            assert "***" in ld["contact_profile"]["phone"]

    # 3. Client 1 uploads PAYMENT_RECEIPT -> FINANCE_ACCOUNTING CAN download PAYMENT_RECEIPT, SALES still CANNOT
    c1 = make_client_for_app(app)
    c1_auth = login_client(c1, "client.demo@tuneright.local")
    png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
    up_receipt = c1.post(
        f"/api/v1/client/cases/{CASE1_ID}/documents",
        data={"doc_type": "PAYMENT_RECEIPT"},
        files={"file": ("bien-lai.png", png_bytes, "image/png")},
        headers={"X-CSRF-Token": c1_auth["csrf_token"]},
    )
    assert up_receipt.status_code == 201
    receipt_doc_id = up_receipt.json()["document_id"]

    assert c_fin.get(f"/api/v1/admin/documents/{receipt_doc_id}/download-url").status_code == 200

    c_sales = role_clients["sales.demo@tuneright.local"]
    assert c_sales.get(f"/api/v1/admin/documents/{receipt_doc_id}/download-url").status_code == 403

    # 4. SEC-05: CASE_OPERATOR 1 cannot read or update Case 3 (assigned to CASE_OPERATOR 2)
    c_ops1 = make_client_for_app(app)
    ops1_auth = login_client(c_ops1, "ops.demo@tuneright.local")
    assert c_ops1.get(f"/api/v1/admin/cases/{CASE3_ID}").status_code == 403
    r_patch = c_ops1.patch(
        f"/api/v1/admin/cases/{CASE3_ID}/step",
        json={"to_status": "STEP_2_CLASSIFIED"},
        headers={"X-CSRF-Token": ops1_auth["csrf_token"]},
    )
    assert r_patch.status_code == 403
    assert r_patch.json()["error"]["code"] == "RBAC_FORBIDDEN"

    # CASE_OPERATOR 1 cannot download C4 POA of Case 1 BEFORE Legal Risk approves POA
    r_ops_poa = c_ops1.get(f"/api/v1/admin/documents/{POA1_DOC_ID}/download-url")
    assert r_ops_poa.status_code == 403
    assert r_ops_poa.json()["error"]["code"] == "DOCUMENT_CLASSIFICATION_FORBIDDEN"

    # 5. LEGAL_RISK (with MFA) CAN download POA
    c_legal = make_client_for_app(app)
    login_client(c_legal, "legal.demo@tuneright.local")
    r_legal_dl = c_legal.get(f"/api/v1/admin/documents/{POA1_DOC_ID}/download-url")
    assert r_legal_dl.status_code == 200
    assert r_legal_dl.json()["expires_in_seconds"] <= 300


def test_malicious_uploads_encryption_at_rest_and_signed_url_expiry(isolated_app):
    """SEC-17 & SEC-18: Reject SVG/HTML/disguised PDF/oversized; verify AES-256-GCM at rest & signed URL expiry."""
    app, client, tmp_path = isolated_app
    auth = login_client(client, "client.demo@tuneright.local")
    csrf = {"X-CSRF-Token": auth["csrf_token"]}

    # 1. Reject .svg
    r_svg = client.post(
        f"/api/v1/client/cases/{CASE1_ID}/documents",
        data={"doc_type": "FLOOR_PLAN"},
        files={"file": ("xss.svg", b"<svg onload=alert(1)></svg>", "image/svg+xml")},
        headers=csrf,
    )
    assert r_svg.status_code == 400
    assert r_svg.json()["error"]["code"] == "FILE_TYPE_NOT_ALLOWED"

    # 2. Reject .html disguised as .pdf (magic bytes mismatch!)
    r_fake_pdf = client.post(
        f"/api/v1/client/cases/{CASE1_ID}/documents",
        data={"doc_type": "BUSINESS_LICENSE"},
        files={"file": ("evil.pdf", b"<html><script>alert(1)</script></html>", "application/pdf")},
        headers=csrf,
    )
    assert r_fake_pdf.status_code == 400
    assert r_fake_pdf.json()["error"]["code"] == "FILE_MAGIC_MISMATCH"

    # 3. Reject file > 10 MB -> 413 FILE_TOO_LARGE
    huge_pdf = b"%PDF-1.4\n" + (b"A" * (10 * 1024 * 1024 + 50))
    r_big = client.post(
        f"/api/v1/client/cases/{CASE1_ID}/documents",
        data={"doc_type": "BUSINESS_LICENSE"},
        files={"file": ("huge.pdf", huge_pdf, "application/pdf")},
        headers=csrf,
    )
    assert r_big.status_code == 413
    assert r_big.json()["error"]["code"] == "FILE_TOO_LARGE"

    # 4. Valid PDF upload -> encrypted at rest on disk -> downloadable via Signed URL with safe headers
    valid_pdf = b"%PDF-1.4\n% SECRET_WATERMARK_TUNERIGHT_TEST\n%%EOF\n"
    r_ok = client.post(
        f"/api/v1/client/cases/{CASE1_ID}/documents",
        data={"doc_type": "BUSINESS_LICENSE"},
        files={"file": ("../../etc/dkkd-real.pdf", valid_pdf, "application/pdf")},
        headers=csrf,
    )
    assert r_ok.status_code == 201
    doc_id = r_ok.json()["document_id"]

    # Check raw bytes on local_vault are encrypted (NOT plaintext PDF!)
    enc_file = Path(tmp_path / "local_vault" / CASE1_ID / f"{doc_id}.enc")
    assert enc_file.is_file()
    raw_disk = enc_file.read_bytes()
    assert b"%PDF-1.4" not in raw_disk
    assert b"SECRET_WATERMARK_TUNERIGHT_TEST" not in raw_disk

    # Issue signed URL & download
    url_resp = client.get(f"/api/v1/client/documents/{doc_id}/download-url")
    assert url_resp.status_code == 200
    dl_url = url_resp.json()["download_url"]
    assert url_resp.json()["expires_in_seconds"] <= 300

    dl_resp = client.get(dl_url)
    assert dl_resp.status_code == 200
    assert dl_resp.content == valid_pdf
    assert "attachment" in dl_resp.headers["content-disposition"]
    assert dl_resp.headers["x-content-type-options"] == "nosniff"
    assert "no-store" in dl_resp.headers["cache-control"]

    # Single-use token replay MUST fail with 401 AUTH_TOKEN_INVALID (AUTH-07 / IF-04)
    replay_resp = client.get(dl_url)
    assert replay_resp.status_code == 401
    assert replay_resp.json()["error"]["code"] == "AUTH_TOKEN_INVALID"

    # Issue a second signed URL, expire it in DB -> must return 401 AUTH_TOKEN_INVALID
    url_resp2 = client.get(f"/api/v1/client/documents/{doc_id}/download-url")
    assert url_resp2.status_code == 200
    dl_url2 = url_resp2.json()["download_url"]
    with app.state.runtime.db.doc_session() as doc_sess:
        toks = doc_sess.execute(
            select(SignedDownloadToken)
            .where(SignedDownloadToken.document_id == doc_id, SignedDownloadToken.used_at.is_(None))
        ).scalars().all()
        for tok in toks:
            tok.expires_at = datetime.now(UTC) - timedelta(seconds=10)
            doc_sess.add(tok)
        doc_sess.commit()

    expired_resp = client.get(dl_url2)
    assert expired_resp.status_code == 401
    assert expired_resp.json()["error"]["code"] == "AUTH_TOKEN_INVALID"
