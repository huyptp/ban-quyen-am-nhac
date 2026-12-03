"""Unit tests for services.triage_engine.rules (Licensing Triage Rule Engine)."""

from __future__ import annotations

import pytest

from apps.api.services_bridge import invoke_triage_engine
from packages.shared.constants import LOCKED_DISCLAIMERS
from packages.shared.dto import TriageInput
from services.triage_engine.rules import evaluate_triage

FORBIDDEN_INTIMIDATION_OR_CLAIM_PHRASES: tuple[str, ...] = (
    "phạt tiền",
    "đóng cửa quán",
    "bị khởi kiện",
    "tịch thu",
    "bao đậu",
    "đảm bảo 100%",
    "bán bản quyền",
    "tự cấp giấy phép",
)


def _assert_neutral_compliance_tone(text_blobs: list[str]) -> None:
    combined = " ".join(text_blobs).lower()
    for phrase in FORBIDDEN_INTIMIDATION_OR_CLAIM_PHRASES:
        assert phrase not in combined, f"Forbidden phrase detected in triage output: {phrase!r}"


def test_bgm_recorded_separates_author_and_related_rights() -> None:
    payload = TriageInput(
        venue_name="Cà phê Mộc Demo",
        venue_type="CAFE_BEVERAGE",
        region_code="HN_HCMC",
        district_city="Quận 3, TP.HCM",
        area_sqm=45,
        usage_modes=["BGM_RECORDED"],
        music_sources=["LOCAL_PLAYLIST"],
        support_preference="GUIDED_SELF_SUBMIT",
        case_code="TR-202612-1001",
    )
    res = evaluate_triage(payload)

    assert res.case_code == "TR-202612-1001"
    layer_codes = [layer.layer_code for layer in res.triage_summary.rights_layers]
    assert "AUTHOR_RIGHTS" in layer_codes
    assert "RELATED_RIGHTS" in layer_codes
    assert all(layer.applicable for layer in res.triage_summary.rights_layers)

    auth_codes = {a.code for a in res.recommended_authorities}
    assert auth_codes == {"VCPMC", "RIAV"}

    item_codes = {item.item_code for item in res.checklist}
    assert {"DOC_DKKD", "DOC_FLOOR"} <= item_codes
    assert "DOC_SETLIST" not in item_codes
    assert "DOC_POA" not in item_codes

    assert res.recommended_package.package_code == "PKG_BGM_YEARLY"
    assert res.recommended_package.excludes_royalty is True
    assert res.triage_summary.personal_account_notice_vi is None
    assert res.triage_summary.commercial_stock_notice_vi is None

    assert res.disclaimer_code == "DISC_TRIAGE"
    assert res.disclaimer.code == "DISC_TRIAGE"
    assert res.disclaimer.locked is True
    assert res.disclaimer.text == LOCKED_DISCLAIMERS["DISC_TRIAGE"]


@pytest.mark.parametrize(
    "source",
    ["SPOTIFY_PERSONAL", "YOUTUBE_PERSONAL", "APPLE_MUSIC_PERSONAL", " spotify_personal "],
)
def test_personal_streaming_sources_trigger_neutral_statutory_notice(source: str) -> None:
    payload = TriageInput(
        venue_name="Trà sữa Demo",
        venue_type="CAFE_BEVERAGE",
        region_code="HN_HCMC",
        district_city="Quận 1, TP.HCM",
        area_sqm=30,
        usage_modes=["BGM_RECORDED"],
        music_sources=[source],
        case_code="TR-202612-1002",
    )
    res = evaluate_triage(payload)
    notice = res.triage_summary.personal_account_notice_vi
    assert notice is not None
    assert "Điều 33" in notice
    assert "Điều 34" in notice
    assert "17/2023/NĐ-CP" in notice
    assert "phi thương mại" in notice

    _assert_neutral_compliance_tone(
        [
            res.triage_summary.headline_vi,
            notice,
            res.triage_summary.support_mode_note_vi,
            *(layer.explanation_vi for layer in res.triage_summary.rights_layers),
            *(a.reason_vi for a in res.recommended_authorities),
        ]
    )


def test_live_acoustic_branch_requires_setlist_and_recommends_acoustic_package() -> None:
    payload = TriageInput(
        venue_name="Acoustic Corner Demo",
        venue_type="ACOUSTIC_SPACE",
        region_code="HN_HCMC",
        district_city="Quận Bình Thạnh, TP.HCM",
        area_sqm=75,
        usage_modes=["LIVE_ACOUSTIC"],
        music_sources=["LIVE_BAND"],
        acoustic_frequency="2 đêm/tuần",
        support_preference="GUIDED_SELF_SUBMIT",
        case_code="TR-202612-1003",
    )
    res = evaluate_triage(payload)

    layer_codes = [layer.layer_code for layer in res.triage_summary.rights_layers]
    assert layer_codes == ["PUBLIC_PERFORMANCE"]
    assert "2 đêm/tuần" in res.triage_summary.rights_layers[0].explanation_vi

    setlist_items = [item for item in res.checklist if item.item_code == "DOC_SETLIST"]
    assert len(setlist_items) == 1
    assert setlist_items[0].is_required is True
    assert "Setlist" in setlist_items[0].title_vi

    assert [a.code for a in res.recommended_authorities] == ["VCPMC"]
    assert res.recommended_package.package_code == "PKG_ACOUSTIC_SHOW"
    assert res.recommended_package.excludes_royalty is True


def test_combined_bgm_and_live_acoustic_merges_vcpmc_cleanly() -> None:
    payload = TriageInput(
        venue_name="Lounge Acoustic Demo",
        venue_type="PUB_LOUNGE",
        region_code="URBAN_1",
        district_city="Đà Nẵng",
        area_sqm=110,
        usage_modes=["BGM_RECORDED", "LIVE_ACOUSTIC"],
        music_sources=["YOUTUBE_PERSONAL", "LIVE_BAND"],
        acoustic_frequency="Cuối tuần T6-T7",
        support_preference="EXPLORE_POA_REPRESENTATIVE",
        case_code="TR-202612-1004",
    )
    res = evaluate_triage(payload)

    layer_codes = {layer.layer_code for layer in res.triage_summary.rights_layers}
    assert layer_codes == {"AUTHOR_RIGHTS", "RELATED_RIGHTS", "PUBLIC_PERFORMANCE"}

    # VCPMC appears once, covering both author rights & live public performance
    vcpmc_entries = [a for a in res.recommended_authorities if a.code == "VCPMC"]
    assert len(vcpmc_entries) == 1
    assert "Quyền tác giả" in vcpmc_entries[0].rights_layer
    assert "biểu diễn trực tiếp" in vcpmc_entries[0].rights_layer
    assert any(a.code == "RIAV" for a in res.recommended_authorities)

    item_codes = {item.item_code for item in res.checklist}
    assert {"DOC_DKKD", "DOC_FLOOR", "DOC_SETLIST", "DOC_POA"} <= item_codes
    poa_item = next(item for item in res.checklist if item.item_code == "DOC_POA")
    assert poa_item.is_required is False
    assert "Bộ luật Dân sự 2015" in res.triage_summary.support_mode_note_vi
    assert res.recommended_package.package_code == "PKG_ACOUSTIC_SHOW"


def test_commercial_stock_cc_warns_neutrally_about_cc_nc() -> None:
    payload = TriageInput(
        venue_name="Specialty Coffee Demo",
        venue_type="CAFE_BEVERAGE",
        region_code="HN_HCMC",
        district_city="Quận 2, TP.HCM",
        area_sqm=55,
        usage_modes=["COMMERCIAL_STOCK_CC"],
        music_sources=["STOCK_LIBRARY"],
        case_code="TR-202612-1005",
    )
    res = evaluate_triage(payload)

    stock_notice = res.triage_summary.commercial_stock_notice_vi
    assert stock_notice is not None
    assert "CC-NC" in stock_notice
    assert "phi thương mại" in stock_notice

    assert any(item.item_code == "DOC_STOCK_CERT" for item in res.checklist)
    assert any(a.code == "STOCK_PROVIDER" for a in res.recommended_authorities)
    assert len(res.triage_summary.rights_layers) == 1
    assert res.recommended_package.package_code == "PKG_BGM_YEARLY"

    _assert_neutral_compliance_tone(
        [stock_notice, res.triage_summary.support_mode_note_vi]
    )


def test_zalo_copy_message_contains_zero_pii_and_sanitizes_case_code() -> None:
    # Deliberately pack PII-like strings into venue_name & district_city
    payload = TriageInput(
        venue_name="Quán Nguyễn Văn A - 0909123456 - secret@example.vn",
        venue_type="CAFE_BEVERAGE",
        region_code="HN_HCMC",
        district_city="123 Lê Lợi, Q.1 - 0912345678",
        area_sqm=40,
        usage_modes=["BGM_RECORDED", "LIVE_ACOUSTIC"],
        music_sources=["SPOTIFY_PERSONAL"],
        case_code="TR-202612-9999\r\n&phone=0909123456",
    )
    res = evaluate_triage(payload)
    msg = res.zalo_copy_message

    assert "Nguyễn Văn A" not in msg
    assert "secret@example.vn" not in msg
    assert "123 Lê Lợi" not in msg
    assert "0912345678" not in msg
    assert "\r" not in msg
    assert "\n" not in msg
    assert "&" not in msg.replace("Nhạc nền & Acoustic", "")
    assert "TR-202612-9999" in msg

    # When case_code is omitted, falls back cleanly to TR-DRAFT
    res_draft = evaluate_triage(
        TriageInput(
            venue_name="Quán Ẩn Danh",
            venue_type="CAFE_BEVERAGE",
            district_city="TP.HCM",
            area_sqm=25,
            usage_modes=["BGM_RECORDED"],
            case_code=None,
        )
    )
    assert res_draft.case_code == "TR-DRAFT"
    assert "TR-DRAFT" in res_draft.zalo_copy_message
    assert "Quán Ẩn Danh" not in res_draft.zalo_copy_message


def test_bridge_delegates_to_phase_4c_triage_engine() -> None:
    payload = TriageInput(
        venue_name="Bridge Test Cafe",
        venue_type="CAFE_BEVERAGE",
        region_code="HN_HCMC",
        district_city="Quận 1, TP.HCM",
        area_sqm=35,
        usage_modes=["BGM_RECORDED"],
        music_sources=["SPOTIFY_PERSONAL"],
        case_code="TR-202612-2001",
    )
    res = invoke_triage_engine(payload)
    assert res.disclaimer_code == "DISC_TRIAGE"
    assert res.triage_summary.personal_account_notice_vi is not None
    assert {a.code for a in res.recommended_authorities} == {"VCPMC", "RIAV"}
