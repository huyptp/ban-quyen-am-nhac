"""Business Guardrail tests: Guardrail 1 (POA lock + Art. 569 revoke), Guardrail 3 (Refund tiers),
Guardrail 4 (Renewal reminders 30d/7d), and Dynamic Base Salary Versioning."""

from __future__ import annotations

from datetime import date, timedelta

from packages.shared.constants import POA_CHECKLIST_6_KEYS
from tests.api.conftest import login_client, make_client_for_app

CASE1_ID = "30000000-0000-4000-8000-000000000001"  # Step 3, PKG_BGM_YEARLY
CASE2_ID = "30000000-0000-4000-8000-000000000002"  # Step 2, PKG_ACOUSTIC_SHOW
POA1_ID = "60000000-0000-4000-8000-000000000001"
INV1_ID = "70000000-0000-4000-8000-000000000001"


def test_guardrail_1_poa_lock_6_criteria_approval_and_art_569_revocation(isolated_app):
    """SEC-10 & SEC-11: Representative submission locked until Legal Risk (MFA) approves 6/6 criteria,
    and immediately revoked when client exercises BLDS 2015 Art. 569."""
    app, _, _ = isolated_app
    c_ops = make_client_for_app(app)
    c_legal = make_client_for_app(app)
    c_client = make_client_for_app(app)

    ops_auth = login_client(c_ops, "ops.demo@tuneright.local")
    legal_auth = login_client(c_legal, "legal.demo@tuneright.local")
    client_auth = login_client(c_client, "client.demo@tuneright.local")

    # 1. Operator tries enabling representative submission BEFORE POA approval -> 409 POA_NOT_APPROVED
    r_block = c_ops.patch(
        f"/api/v1/admin/cases/{CASE1_ID}/step",
        json={"to_status": "STEP_4_SUPPORTING", "is_representative_submission": True},
        headers={"X-CSRF-Token": ops_auth["csrf_token"]},
    )
    assert r_block.status_code == 409
    assert r_block.json()["error"]["code"] == "POA_NOT_APPROVED"

    # 2. Legal Risk tries approving with only 5/6 criteria -> 400 VALIDATION_ERROR
    incomplete_6 = {k: True for k in POA_CHECKLIST_6_KEYS}
    incomplete_6["no_royalty_collection_clause"] = False
    r_inc = c_legal.post(
        f"/api/v1/admin/poa/{POA1_ID}/review",
        json={
            "decision": "POA_APPROVED",
            "legal_checklist_6": incomplete_6,
            "valid_from": date.today().isoformat(),
            "valid_until": (date.today() + timedelta(days=90)).isoformat(),
        },
        headers={"X-CSRF-Token": legal_auth["csrf_token"]},
    )
    assert r_inc.status_code == 400

    # 3. Legal Risk approves with all 6/6 BLDS 2015 criteria -> 200 POA_APPROVED
    full_6 = {k: True for k in POA_CHECKLIST_6_KEYS}
    r_app = c_legal.post(
        f"/api/v1/admin/poa/{POA1_ID}/review",
        json={
            "decision": "POA_APPROVED",
            "legal_checklist_6": full_6,
            "valid_from": date.today().isoformat(),
            "valid_until": (date.today() + timedelta(days=90)).isoformat(),
            "includes_royalty_payment": False,
            "review_note": "Đã thẩm định đủ 6/6 tiêu chí BLDS 2015.",
        },
        headers={"X-CSRF-Token": legal_auth["csrf_token"]},
    )
    assert r_app.status_code == 200
    assert r_app.json()["status"] == "POA_APPROVED"

    # 4. Now Operator activates representative submission & advances to STEP_4_SUPPORTING -> 200 OK
    r_ok = c_ops.patch(
        f"/api/v1/admin/cases/{CASE1_ID}/step",
        json={
            "to_status": "STEP_4_SUPPORTING",
            "is_representative_submission": True,
            "public_note": "Đã kích hoạt đại diện nộp hồ sơ theo Giấy ủy quyền hợp lệ.",
        },
        headers={"X-CSRF-Token": ops_auth["csrf_token"]},
    )
    assert r_ok.status_code == 200
    assert r_ok.json()["is_representative_submission"] is True

    # 5. Client unilaterally revokes POA (Art. 569 BLDS 2015) -> is_representative_submission immediately False
    r_rev = c_client.post(
        f"/api/v1/client/cases/{CASE1_ID}/poa/revoke",
        headers={"X-CSRF-Token": client_auth["csrf_token"]},
    )
    assert r_rev.status_code == 200
    assert r_rev.json()["poa_status"] == "POA_REVOKED"
    assert r_rev.json()["is_representative_submission"] is False

    # 6. Operator trying to re-enable representative submission is blocked again (409)
    r_reblock = c_ops.patch(
        f"/api/v1/admin/cases/{CASE1_ID}/step",
        json={"is_representative_submission": True},
        headers={"X-CSRF-Token": ops_auth["csrf_token"]},
    )
    assert r_reblock.status_code == 409
    assert r_reblock.json()["error"]["code"] == "POA_NOT_APPROVED"


def test_guardrail_3_refund_milestones_and_guardrail_4_renewal_reminders(isolated_app):
    """SEC-15 & SEC-16: Refund 100% (<Step3), 50% (Step3-4), 409 (Step5+); auto 30d & 7d reminders on Step 5."""
    app, _, _ = isolated_app
    c_client = make_client_for_app(app)
    c_fin = make_client_for_app(app)
    c_ops = make_client_for_app(app)

    client_auth = login_client(c_client, "client.demo@tuneright.local")
    fin_auth = login_client(c_fin, "finance.demo@tuneright.local")
    ops_auth = login_client(c_ops, "ops.demo@tuneright.local")

    # 1. Create & pay invoice on Case 2 (currently at Step 2) -> refund tier MUST be FULL_100 (100%)
    inv2_resp = c_fin.post(
        f"/api/v1/admin/cases/{CASE2_ID}/invoices",
        json={"package_code": "PKG_ACOUSTIC_SHOW", "amount_vnd": 800_000},
        headers={"X-CSRF-Token": fin_auth["csrf_token"]},
    )
    assert inv2_resp.status_code == 201
    inv2_id = inv2_resp.json()["id"]

    assert (
        c_fin.post(
            f"/api/v1/admin/invoices/{inv2_id}/confirm-payment",
            json={"payment_method": "BANK_TRANSFER_MANUAL"},
            headers={"X-CSRF-Token": fin_auth["csrf_token"]},
        ).status_code
        == 200
    )

    r_ref_step2 = c_client.post(
        f"/api/v1/client/invoices/{inv2_id}/refund-request",
        json={"reason": "Quán hoãn lịch đêm nhạc trước Bước 3"},
        headers={"X-CSRF-Token": client_auth["csrf_token"]},
    )
    assert r_ref_step2.status_code == 200
    assert r_ref_step2.json()["refund_policy_tier"] == "FULL_100"
    assert r_ref_step2.json()["suggested_refund_amount_vnd"] == 800_000

    # 2. Pay Case 1 invoice (Step 3) via simulated VietQR -> refund tier MUST be PARTIAL_50_OR_OFFSET (50%)
    pay1 = c_client.post(
        f"/api/v1/client/invoices/{INV1_ID}/pay-simulate",
        json={"provider": "vietqr"},
        headers={"X-CSRF-Token": client_auth["csrf_token"]},
    )
    assert pay1.status_code == 200
    assert pay1.json()["invoice_status"] == "PAID"

    r_ref_step3 = c_client.post(
        f"/api/v1/client/invoices/{INV1_ID}/refund-request",
        json={"reason": "Cần tạm dừng hồ sơ ở Bước 3"},
        headers={"X-CSRF-Token": client_auth["csrf_token"]},
    )
    assert r_ref_step3.status_code == 200
    assert r_ref_step3.json()["refund_policy_tier"] == "PARTIAL_50_OR_OFFSET"
    assert r_ref_step3.json()["suggested_refund_amount_vnd"] == 200_000

    # Finance rejects refund -> invoice returns to PAID AND Case 1 recovers to STEP_3_MAPPED (TR-01 / IF-06!)
    r_fin_rej = c_fin.post(
        f"/api/v1/admin/invoices/{INV1_ID}/process-refund",
        json={"decision": "REJECTED", "refund_reason": "Khách thống nhất tiếp tục triển khai hồ sơ"},
        headers={"X-CSRF-Token": fin_auth["csrf_token"]},
    )
    assert r_fin_rej.status_code == 200
    assert r_fin_rej.json()["status"] == "PAID"
    assert r_fin_rej.json()["case_status"] == "STEP_3_MAPPED"

    # Case 1 itself is no longer deadlocked and advances Step 3 -> Step 4 -> Step 5 cleanly!
    st4 = c_ops.patch(
        f"/api/v1/admin/cases/{CASE1_ID}/step",
        json={"to_status": "STEP_4_SUPPORTING", "is_representative_submission": False},
        headers={"X-CSRF-Token": ops_auth["csrf_token"]},
    )
    assert st4.status_code == 200

    expiry = date(2027, 12, 31)
    st5 = c_ops.patch(
        f"/api/v1/admin/cases/{CASE1_ID}/step",
        json={
            "to_status": "STEP_5_HANDOVER",
            "license_expiry_date": expiry.isoformat(),
            "public_note": "Đã bàn giao kết quả hoàn tất Bước 5.",
        },
        headers={"X-CSRF-Token": ops_auth["csrf_token"]},
    )
    assert st5.status_code == 200
    # Guardrail 4 (SEC-16): 2 reminders created at -30 days and -7 days
    rems = st5.json()["renewal_reminders_created"]
    assert len(rems) == 2
    assert {r["remind_before_days"] for r in rems} == {30, 7}
    assert {r["remind_on_date"] for r in rems} == {
        (expiry - timedelta(days=30)).isoformat(),
        (expiry - timedelta(days=7)).isoformat(),
    }

    # Request refund on Case 1 at Step 5 -> MUST return 409 REFUND_NOT_ELIGIBLE
    r_ref_step5 = c_client.post(
        f"/api/v1/client/invoices/{INV1_ID}/refund-request",
        json={"reason": "Yêu cầu hoàn phí sau Bước 5"},
        headers={"X-CSRF-Token": client_auth["csrf_token"]},
    )
    assert r_ref_step5.status_code == 409
    assert r_ref_step5.json()["error"]["code"] == "REFUND_NOT_ELIGIBLE"


def test_dynamic_base_salary_versioning_and_rbac(isolated_app):
    """SEC-14: Only ADMIN_COORDINATOR (MFA) updates base salary; M2 updates immediately & preserves history."""
    app, _, _ = isolated_app
    c_sales = make_client_for_app(app)
    c_admin = make_client_for_app(app)

    sales_auth = login_client(c_sales, "sales.demo@tuneright.local")
    admin_auth = login_client(c_admin, "admin.demo@tuneright.local")

    # Non-admin blocked 403
    r_forbid = c_sales.post(
        "/api/v1/admin/config/base-salary",
        json={"amount_vnd": 3_000_000, "decree_ref": "Nghị định Test 2027", "effective_from": "2027-07-01"},
        headers={"X-CSRF-Token": sales_auth["csrf_token"]},
    )
    assert r_forbid.status_code == 403

    # Admin updates base salary to 3.000.000 VND
    r_ok = c_admin.post(
        "/api/v1/admin/config/base-salary",
        json={"amount_vnd": 3_000_000, "decree_ref": "Nghị định Test 2027", "effective_from": "2027-07-01"},
        headers={"X-CSRF-Token": admin_auth["csrf_token"]},
    )
    assert r_ok.status_code == 201

    # M2 Estimator immediately uses 3.000.000 VND: Cafe 12m2 HN/HCM = 0.35 * 3.000.000 = 1.050.000
    est = c_admin.post(
        "/api/v1/estimator/calculate",
        json={
            "venue_type": "CAFE_BEVERAGE",
            "region_code": "HN_HCMC",
            "area_sqm": 12,
            "usage_mode": "BGM_ONLY",
        },
    )
    assert est.status_code == 200
    assert est.json()["reference_royalty"]["estimated_annual_vnd"] == 1_050_000

    # History preserves ND 161/2026 (2.530.000) and ND 73/2024 (2.340.000)
    hist = c_admin.get("/api/v1/admin/config/base-salary").json()["versions"]
    amounts = [v["amount_vnd"] for v in hist]
    assert 3_000_000 in amounts
    assert 2_530_000 in amounts
    assert 2_340_000 in amounts
