"""Tests for Public Bootstrap, M5 Knowledge/Legal, M2 Estimator, M3 Triage & M4 Quick Lookup."""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest
from sqlalchemy import select

from packages.database.models_pii import ConsentRecord, PiiProfile


def test_health_and_security_headers(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["db_core"] == "ok"
    assert body["db_pii"] == "ok"
    assert "secret" not in json.dumps(body).lower()

    # SEC-28: mandatory Security Headers & no-store on /api/*
    assert "default-src 'self'" in resp.headers["content-security-policy"]
    assert "unsafe-eval" not in resp.headers["content-security-policy"]
    assert resp.headers["x-content-type-options"] == "nosniff"
    assert resp.headers["x-frame-options"] == "DENY"
    assert resp.headers["referrer-policy"] == "strict-origin-when-cross-origin"
    assert "camera=()" in resp.headers["permissions-policy"]
    assert "max-age=63072000" in resp.headers["strict-transport-security"]
    assert "no-store" in resp.headers["cache-control"]
    assert resp.headers["pragma"] == "no-cache"


def test_public_bootstrap_has_7_locked_disclaimers_and_nd161_salary(client):
    resp = client.get("/api/v1/public/bootstrap")
    assert resp.status_code == 200
    data = resp.json()
    assert data["staging_banner_enabled"] is True
    assert data["active_base_salary"]["amount_vnd"] == 2_530_000
    assert "161/2026" in data["active_base_salary"]["decree_ref"]
    assert len(data["service_packages"]) == 3
    for disc_key in (
        "DISC_FOOTER",
        "DISC_ESTIMATOR",
        "DISC_TRIAGE",
        "DISC_INVOICE",
        "DISC_POA",
        "DISC_ARTICLE",
        "DISC_STAGING",
    ):
        assert disc_key in data["disclaimers"]
        assert data["disclaimers"][disc_key]["locked"] is True
        assert len(data["disclaimers"][disc_key]["text"]) > 30
    assert "11/2026" in data["survey_citation_text"]
    assert len(data["owner_placeholders"]) == 12


def test_knowledge_faqs_sqli_safe_and_5_legal_pages(client):
    resp = client.get("/api/v1/public/knowledge")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["articles"]) >= 4
    assert len(data["faqs"]) >= 10
    assert data["disclaimer"]["code"] == "DISC_ARTICLE"

    # SEC-24: SQL Injection probe in search query does not 500 or leak
    sqli = client.get("/api/v1/public/knowledge", params={"q": "' OR 1=1 --"})
    assert sqli.status_code == 200
    assert sqli.json()["items"] == []

    # Detail endpoint includes locked disclaimer text
    slug = data["articles"][0]["slug"]
    detail = client.get(f"/api/v1/public/knowledge/{slug}")
    assert detail.status_code == 200
    assert detail.json()["disclaimer_code"] == "DISC_ARTICLE"

    # All 5 mandatory legal pages exist with pre-go-live placeholder tags
    for legal_slug in (
        "gioi-han-vai-tro",
        "dieu-kien-giao-dich",
        "chinh-sach-phi-va-hoan-tien",
        "chinh-sach-bao-ve-du-lieu",
        "thong-tin-chu-so-huu",
    ):
        lp = client.get(f"/api/v1/public/legal/{legal_slug}")
        assert lp.status_code == 200, f"Missing legal page {legal_slug}"
        body = lp.json()
        assert body["printable"] is True
        assert body["version"] == "v1.0"
        if legal_slug != "gioi-han-vai-tro":
            assert "[CHỜ CẬP NHẬT TRƯỚC GO-LIVE" in body["content_md"]


@pytest.mark.parametrize(
    ("venue_type", "area_sqm", "region_code", "expected_vnd", "expected_cap"),
    [
        ("CAFE_BEVERAGE", 12, "HN_HCMC", 885_500, False),
        ("CAFE_BEVERAGE", 40, "HN_HCMC", 3_415_500, False),
        ("CAFE_BEVERAGE", 80, "URBAN_1", 4_756_400, False),
        ("RESTAURANT_LOUNGE", 400, "HN_HCMC", 20_240_000, True),
    ],
)
def test_estimator_4_statutory_cases_and_guardrail_2(
    client, venue_type, area_sqm, region_code, expected_vnd, expected_cap
):
    """SEC-12 & SEC-13: Decree 17/2023 Appendix II exact arithmetic & strict fee separation."""
    t0 = time.perf_counter()
    resp = client.post(
        "/api/v1/estimator/calculate",
        json={
            "venue_type": venue_type,
            "region_code": region_code,
            "area_sqm": area_sqm,
            "usage_mode": "BGM_ONLY",
        },
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000
    assert resp.status_code == 200
    assert elapsed_ms < 300
    data = resp.json()
    assert data["reference_royalty"]["estimated_annual_vnd"] == expected_vnd
    assert data["reference_royalty"]["is_capped_at_8x"] is expected_cap
    assert data["tuneright_service_fee"]["excludes_royalty"] is True
    assert data["disclaimer"]["code"] == "DISC_ESTIMATOR"
    assert "combined_total" not in data


def test_estimator_live_acoustic_mode(client):
    resp = client.post(
        "/api/v1/estimator/calculate",
        json={
            "venue_type": "CAFE_BEVERAGE",
            "region_code": "HN_HCMC",
            "area_sqm": 50,
            "usage_mode": "LIVE_ACOUSTIC",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["reference_royalty"]["applicable"] is False
    assert data["reference_royalty"]["estimated_annual_vnd"] is None
    assert data["reference_royalty"]["live_acoustic_note"] is not None
    assert data["tuneright_service_fee"]["package_code"] == "PKG_ACOUSTIC_SHOW"


def test_triage_consent_antibot_encrypted_pii_zalo_zero_pii_and_rate_limit(isolated_app):
    """SEC-19, SEC-21, SEC-25, SEC-26."""
    app, client, _ = isolated_app
    base_payload = {
        "venue_name": "Cà phê Hoa Sứ Test",
        "venue_type": "CAFE_BEVERAGE",
        "region_code": "HN_HCMC",
        "district_city": "Quận 3, TP.HCM",
        "area_sqm": 45,
        "usage_modes": ["BGM_RECORDED", "LIVE_ACOUSTIC"],
        "music_sources": ["SPOTIFY_PERSONAL", "LIVE_BAND"],
        "acoustic_frequency": "2 đêm/tháng",
        "support_preference": "GUIDED_SELF_SUBMIT",
        "contact_name": "Nguyễn Thị Kiểm Thử",
        "contact_phone": "0909887766",
        "contact_email": "hoasu@example.vn",
        "preferred_channel": "ZALO",
        "consent_consultation": True,
        "consent_marketing": True,
        "policy_version": "v1.0",
        "bot_honeypot": "",
        "form_elapsed_ms": 9500,
    }

    # 1. Missing opt-in consent -> 400 CONSENT_REQUIRED
    r_no_consent = client.post(
        "/api/v1/triage/submit", json={**base_payload, "consent_consultation": False}
    )
    assert r_no_consent.status_code == 400
    assert r_no_consent.json()["error"]["code"] == "CONSENT_REQUIRED"

    # 2. Bot honeypot filled -> 400 BOT_CHECK_FAILED
    r_hp = client.post("/api/v1/triage/submit", json={**base_payload, "bot_honeypot": "http://spam"})
    assert r_hp.status_code == 400
    assert r_hp.json()["error"]["code"] == "BOT_CHECK_FAILED"

    # 3. Submitted too fast (< 2500ms) -> 400 BOT_CHECK_FAILED
    r_fast = client.post("/api/v1/triage/submit", json={**base_payload, "form_elapsed_ms": 500})
    assert r_fast.status_code == 400
    assert r_fast.json()["error"]["code"] == "BOT_CHECK_FAILED"

    # 4. Valid submit -> 201 Created, Zero PII in Zalo handoff, Encrypted PII at rest
    r_ok = client.post("/api/v1/triage/submit", json=base_payload)
    assert r_ok.status_code == 201
    out = r_ok.json()
    case_code = out["case_code"]
    assert case_code.startswith("TR-")
    assert out["disclaimer"]["code"] == "DISC_TRIAGE"
    assert out["triage_summary"]["personal_account_notice_vi"] is not None

    # SEC-26: Zalo handoff MUST contain case_code and ZERO PII
    zalo_json = json.dumps(out["zalo_handoff"], ensure_ascii=False)
    assert case_code in out["zalo_handoff"]["copy_message"]
    for pii_val in ("0909887766", "hoasu@example.vn", "Nguyễn Thị Kiểm Thử", "Cà phê Hoa Sứ"):
        assert pii_val not in zalo_json

    # SEC-21: Verify DB at-rest encryption in pii_profiles
    runtime = app.state.runtime
    with runtime.db.pii_session() as pii_sess:
        prof = pii_sess.execute(
            select(PiiProfile).where(PiiProfile.lead_id == out["lead_id"])
        ).scalar_one()
        assert prof.full_name_enc.startswith("v1:")
        assert "Nguyễn Thị Kiểm Thử" not in prof.full_name_enc
        assert "0909887766" not in prof.phone_enc
        assert "hoasu@example.vn" not in prof.email_enc
        assert prof.wrapped_dek.startswith("v1:")
        consents = pii_sess.execute(
            select(ConsentRecord).where(ConsentRecord.lead_id == out["lead_id"])
        ).scalars().all()
        assert len(consents) == 2

    # 5. Quick lookup with new case_code + 7766 -> ZERO PII returned (SEC-03)
    ql = client.post(
        "/api/v1/cases/quick-lookup",
        json={"case_code": case_code, "verification_value": "7766"},
    )
    assert ql.status_code == 200
    ql_data = ql.json()
    assert ql_data["case_code"] == case_code
    ql_dump = json.dumps(ql_data, ensure_ascii=False)
    for forbidden in ("Nguyễn", "0909", "hoasu@example.vn", "Hoa Sứ", "Quận 3"):
        assert forbidden not in ql_dump

    # 6. Rate limiting: 6th request within 10-min window -> 429 RATE_LIMIT_EXCEEDED
    r_extra = client.post("/api/v1/triage/submit", json=base_payload)
    assert r_extra.status_code == 201  # 5th total call to /triage/submit
    r_limited = client.post("/api/v1/triage/submit", json=base_payload)
    assert r_limited.status_code == 429
    assert r_limited.json()["error"]["code"] == "RATE_LIMIT_EXCEEDED"
    assert "retry-after" in r_limited.headers


def test_seed_case_quick_lookup_zero_pii(client):
    """SEC-03: Demo case TR-202612-0001 + last4 '3456' returns strictly 5 C2 fields."""
    resp = client.post(
        "/api/v1/cases/quick-lookup",
        json={"case_code": "TR-202612-0001", "verification_value": "3456"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["case_code"] == "TR-202612-0001"
    assert body["current_step_number"] == 3
    assert body["current_status"] == "STEP_3_MAPPED"
    raw = json.dumps(body, ensure_ascii=False)
    for pii in ("Nguyễn Minh An", "0909003456", "client.demo", "Giai Điệu", "400000", "giay-uy-quyen"):
        assert pii not in raw

    # Wrong verification value -> 404
    bad = client.post(
        "/api/v1/cases/quick-lookup",
        json={"case_code": "TR-202612-0001", "verification_value": "9999"},
    )
    assert bad.status_code == 404


def test_vercel_json_and_asgi_entrypoint():
    """SEC-30: Verify vercel.json schema alignment and clean api.index:app import."""
    repo_root = Path(__file__).resolve().parent.parent.parent
    cfg = json.loads((repo_root / "vercel.json").read_text(encoding="utf-8"))
    assert cfg["outputDirectory"] == "apps/web"
    assert any(r["destination"] == "/api/index.py" for r in cfg["rewrites"])
    headers_all = {h["key"] for block in cfg["headers"] for h in block["headers"]}
    for required in (
        "Content-Security-Policy",
        "Strict-Transport-Security",
        "X-Content-Type-Options",
        "X-Frame-Options",
        "Referrer-Policy",
        "Permissions-Policy",
        "Cache-Control",
    ):
        assert required in headers_all

    from api.index import app as vercel_app

    assert vercel_app is not None
