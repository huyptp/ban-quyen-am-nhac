"""Licensing Triage Rule Engine — F&B & Acoustic Music Copyright Facilitation (Gate 2 Section 6.2).

Business & Compliance Guarantees:
- Neutral, non-intimidating tone aligned with Vietnam IP Law 07/2022/QH15 & Decree 17/2023/ND-CP.
- Explicitly separates Author's Rights (VCPMC) and Related Rights (RIAV / Phonogram Producers).
- Handles Personal Streaming Accounts (Spotify/YouTube/Apple Music), Live Acoustic (Setlist),
  and Commercial Stock / Creative Commons (CC-NC neutral warning).
- Enforces BLDS 2015 boundary for optional Power of Attorney representative submission.
- Always attaches the system-locked ``DISC_TRIAGE`` legal disclaimer.
- Generates ``zalo_copy_message`` strictly with ZERO PII (only sanitized ``case_code`` & mode labels).
"""

from __future__ import annotations

import re
from decimal import Decimal

from packages.shared.constants import DEFAULT_SERVICE_PACKAGES, LOCKED_DISCLAIMERS
from packages.shared.dto import (
    AuthorityHintDTO,
    ChecklistItemDTO,
    DisclaimerDTO,
    RightsLayerAnalysisDTO,
    ServiceFeeQuoteDTO,
    TriageInput,
    TriageResult,
    TriageSummaryDTO,
)

PERSONAL_STREAMING_SOURCES: frozenset[str] = frozenset(
    {
        "SPOTIFY_PERSONAL",
        "YOUTUBE_PERSONAL",
        "APPLE_MUSIC_PERSONAL",
    }
)

_SAFE_CASE_CODE_RE = re.compile(r"[^A-Za-z0-9_-]+")
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]+")

_PERSONAL_ACCOUNT_NOTICE_VI = (
    "Lưu ý trung tính: Các tài khoản Spotify, YouTube hoặc Apple Music gói cá nhân "
    "(kể cả gói trả phí Premium) chỉ cấp quyền nghe cá nhân, phi thương mại. "
    "Theo Khoản 1, 2 Điều 33 Luật Sở hữu trí tuệ 07/2022/QH15 và Điều 34 Nghị định 17/2023/NĐ-CP, "
    "việc phát bản ghi âm đã công bố phục vụ khách tại cơ sở kinh doanh không cần xin phép trước "
    "từng tác giả nhưng cần thực hiện nghĩa vụ trả tiền bản quyền tương ứng cho chủ sở hữu "
    "quyền tác giả và quyền liên quan."
)

_COMMERCIAL_STOCK_NOTICE_VI = (
    "Lưu ý rà soát kho nhạc thương mại / Creative Commons: Quý khách nên kiểm tra chứng nhận "
    "giải tỏa quyền phát công cộng tại địa điểm kinh doanh từ nhà cung cấp kho nhạc (Business Music) "
    "và lưu ý tránh sử dụng nhầm các bản nhạc gắn giấy phép Creative Commons ký hiệu CC-NC "
    "(Non-Commercial — chỉ dành cho mục đích phi thương mại) hoặc kênh gắn nhãn miễn phí chưa rõ "
    "điều khoản thương mại."
)


def _sanitize_case_code(raw_code: str | None) -> str:
    """Ensure case_code placed in Zalo copy message contains only safe identifier characters."""
    if not raw_code:
        return "TR-DRAFT"
    cleaned = _SAFE_CASE_CODE_RE.sub("", raw_code.strip().upper())
    return cleaned[:32] if cleaned else "TR-DRAFT"


def _sanitize_inline_text(value: str, max_len: int = 120) -> str:
    """Strip ASCII control characters and normalize whitespace for clean display."""
    return _CONTROL_CHARS_RE.sub(" ", value).strip()[:max_len]


def _format_area_vi(area_sqm: float) -> str:
    dec = Decimal(str(area_sqm)).normalize()
    text = format(dec, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text.replace(".", ",")


def _build_package_quote(package_code: str) -> ServiceFeeQuoteDTO:
    pkg = DEFAULT_SERVICE_PACKAGES[package_code]
    return ServiceFeeQuoteDTO(
        package_code=str(pkg["code"]),
        package_name=str(pkg["name_vi"]),
        fee_min_vnd=int(pkg["fee_min_vnd"]),
        fee_max_vnd=int(pkg["fee_max_vnd"]),
        billing_unit=str(pkg["billing_unit"]),
        excludes_royalty=True,
    )


def evaluate_triage(payload: TriageInput) -> TriageResult:
    """Evaluate venue music usage scenario and generate structured Vietnamese triage output.

    Args:
        payload: Validated TriageInput (venue metadata, usage_modes, music_sources, preferences).

    Returns:
        TriageResult containing separated rights layers, tailored document checklist,
        recommended competent authorities, TuneRight service package suggestion (service fee only),
        zero-PII Zalo handoff message, and system-locked ``DISC_TRIAGE`` disclaimer.
    """
    modes = set(payload.usage_modes)
    normalized_sources = {
        src.strip().upper() for src in payload.music_sources if src and src.strip()
    }
    safe_case_code = _sanitize_case_code(payload.case_code)
    area_vi = _format_area_vi(payload.area_sqm)
    safe_district = _sanitize_inline_text(payload.district_city, max_len=120)

    # 1. Neutral legal notices (personal streaming & commercial stock/CC)
    personal_notice = (
        _PERSONAL_ACCOUNT_NOTICE_VI
        if bool(normalized_sources & PERSONAL_STREAMING_SOURCES)
        else None
    )
    stock_notice = _COMMERCIAL_STOCK_NOTICE_VI if "COMMERCIAL_STOCK_CC" in modes else None

    # 2. Core baseline checklist (always required to orient the facility profile)
    checklist: list[ChecklistItemDTO] = [
        ChecklistItemDTO(
            item_code="DOC_DKKD",
            title_vi="Bản chụp Giấy ĐKKD / Giấy chứng nhận đăng ký Hộ kinh doanh của cơ sở",
            is_required=True,
            note_vi="Dùng để xác định đúng pháp nhân hoặc hộ kinh doanh kê khai hồ sơ.",
        ),
        ChecklistItemDTO(
            item_code="DOC_FLOOR",
            title_vi=f"Thông tin diện tích & mô tả không gian kinh doanh ({area_vi} m²)",
            is_required=True,
            note_vi="Giúp xác định khung diện tích tham chiếu khi trao đổi với đầu mối có thẩm quyền.",
        ),
    ]

    rights_layers: list[RightsLayerAnalysisDTO] = []
    authorities: list[AuthorityHintDTO] = []

    # 3. Branch A — Recorded Background Music (BGM): strictly 2 independent rights layers
    if "BGM_RECORDED" in modes:
        rights_layers.append(
            RightsLayerAnalysisDTO(
                layer_code="AUTHOR_RIGHTS",
                layer_name_vi="Quyền tác giả (Phần nhạc và lời bài hát)",
                applicable=True,
                explanation_vi=(
                    "Phát nhạc nền tại cơ sở F&B làm phát sinh nghĩa vụ tiền bản quyền đối với "
                    "chủ sở hữu quyền tác giả (nhạc sĩ/tác giả hoặc tổ chức đại diện tập thể)."
                ),
            )
        )
        rights_layers.append(
            RightsLayerAnalysisDTO(
                layer_code="RELATED_RIGHTS",
                layer_name_vi="Quyền liên quan (Bản ghi âm thương mại & người biểu diễn)",
                applicable=True,
                explanation_vi=(
                    "Sử dụng bản ghi âm thương mại đã công bố làm phát sinh lớp quyền độc lập "
                    "đối với nhà sản xuất bản ghi âm (hãng thu âm) và người biểu diễn."
                ),
            )
        )
        authorities.append(
            AuthorityHintDTO(
                code="VCPMC",
                name_vi="VCPMC — Trung tâm Bảo vệ Quyền tác giả Âm nhạc Việt Nam",
                rights_layer="Quyền tác giả",
                reason_vi=(
                    "Đầu mối đại diện tập thể tham khảo cho quyền tác giả của các nhạc sĩ thành viên."
                ),
            )
        )
        authorities.append(
            AuthorityHintDTO(
                code="RIAV",
                name_vi="RIAV / Nhà sản xuất bản ghi âm (Hãng thu âm)",
                rights_layer="Quyền liên quan",
                reason_vi=(
                    "Đầu mối tham khảo cho quyền liên quan đối với bản ghi âm thương mại đã công bố."
                ),
            )
        )

    # 4. Branch B — Live Acoustic / Public Performance: requires Setlist declaration
    if "LIVE_ACOUSTIC" in modes:
        freq_clean = (
            _sanitize_inline_text(payload.acoustic_frequency, max_len=120)
            if payload.acoustic_frequency
            else ""
        )
        freq_clause = f" (tần suất dự kiến: {freq_clean})" if freq_clean else ""
        rights_layers.append(
            RightsLayerAnalysisDTO(
                layer_code="PUBLIC_PERFORMANCE",
                layer_name_vi="Quyền biểu diễn tác phẩm trực tiếp trước công chúng (Live Acoustic)",
                applicable=True,
                explanation_vi=(
                    "Biểu diễn tác phẩm âm nhạc trực tiếp trước công chúng là quyền tài sản độc quyền "
                    "của chủ sở hữu quyền tác giả; cơ sở cần kê khai trước danh mục tác phẩm trình diễn, "
                    f"thời lượng và lịch tổ chức{freq_clause}."
                ),
            )
        )
        checklist.append(
            ChecklistItemDTO(
                item_code="DOC_SETLIST",
                title_vi=(
                    "Danh mục tác phẩm dự kiến trình diễn (Setlist: tên bài, tác giả, thời lượng, ngày diễn)"
                ),
                is_required=True,
                note_vi=(
                    f"Chuẩn bị trước cho lịch diễn dự kiến ({freq_clean})."
                    if freq_clean
                    else "Cập nhật đủ tên tác phẩm, tác giả và thời lượng trước khi tổ chức đêm nhạc."
                ),
            )
        )
        existing_vcpmc = next((item for item in authorities if item.code == "VCPMC"), None)
        if existing_vcpmc is not None:
            existing_vcpmc.rights_layer = "Quyền tác giả & Quyền biểu diễn trực tiếp"
            existing_vcpmc.reason_vi = (
                "Đầu mối tham khảo cho quyền tác giả nhạc nền và tiếp nhận kê khai danh mục "
                "tác phẩm biểu diễn Acoustic trực tiếp."
            )
        else:
            authorities.append(
                AuthorityHintDTO(
                    code="VCPMC",
                    name_vi="VCPMC / Chủ sở hữu quyền tác giả",
                    rights_layer="Quyền biểu diễn trực tiếp",
                    reason_vi=(
                        "Đầu mối tiếp nhận kê khai danh mục tác phẩm (Setlist) cho chương trình "
                        "biểu diễn Acoustic trực tiếp."
                    ),
                )
            )

    # 5. Branch C — Commercial Stock Music / Creative Commons verification
    if "COMMERCIAL_STOCK_CC" in modes:
        rights_layers.append(
            RightsLayerAnalysisDTO(
                layer_code="COMMERCIAL_LICENSE_REVIEW",
                layer_name_vi="Xác minh phạm vi giấy phép kho nhạc thương mại / Creative Commons",
                applicable=True,
                explanation_vi=(
                    "Cần đối chiếu điều khoản hợp đồng kho nhạc thương mại (Business Music) hoặc "
                    "giấy phép Creative Commons để bảo đảm phạm vi phát công cộng tại cơ sở kinh doanh "
                    "và loại trừ giấy phép phi thương mại (CC-NC)."
                ),
            )
        )
        checklist.append(
            ChecklistItemDTO(
                item_code="DOC_STOCK_CERT",
                title_vi=(
                    "Chứng nhận giải tỏa quyền thương mại của kho nhạc Business Music "
                    "hoặc bản sao điều khoản giấy phép Creative Commons"
                ),
                is_required=True,
                note_vi=(
                    "Lưu ý kiểm tra rõ quyền phát công cộng thương mại và không dùng bản nhạc gắn CC-NC."
                ),
            )
        )
        authorities.append(
            AuthorityHintDTO(
                code="STOCK_PROVIDER",
                name_vi="Nhà cung cấp kho nhạc thương mại / Chủ sở hữu giấy phép",
                rights_layer="Xác minh hợp đồng thương mại",
                reason_vi=(
                    "Xác nhận bằng văn bản hoặc chứng nhận phạm vi cho phép phát công cộng "
                    "tại địa điểm kinh doanh của cơ sở."
                ),
            )
        )

    # 6. Support mode & BLDS 2015 POA boundary
    if payload.support_preference == "EXPLORE_POA_REPRESENTATIVE":
        checklist.append(
            ChecklistItemDTO(
                item_code="DOC_POA",
                title_vi=(
                    "Giấy ủy quyền hợp lệ theo Bộ luật Dân sự 2015 "
                    "(chỉ cần nếu Quý khách chọn nhờ TuneRight đại diện nộp hồ sơ thay)"
                ),
                is_required=False,
                note_vi=(
                    "Chỉ kích hoạt nộp thay sau khi Bộ phận Pháp lý TuneRight xác minh đủ điều kiện; "
                    "Quý khách có quyền thu hồi ủy quyền bất cứ lúc nào."
                ),
            )
        )
        support_note = (
            "Quý khách chọn tìm hiểu phương án đại diện nộp thay: TuneRight chỉ thực hiện nộp hồ sơ "
            "thay trong đúng phạm vi, thời hạn ghi trên Giấy ủy quyền hợp lệ theo Bộ luật Dân sự 2015 "
            "sau khi Bộ phận Pháp lý TuneRight xác minh."
        )
    else:
        support_note = (
            "Quý khách chọn phương án Tự nộp có hướng dẫn: TuneRight sẽ chuẩn hóa checklist tài liệu, "
            "biểu mẫu kê khai và đồng hành hướng dẫn từng bước để chủ quán trực tiếp nộp tới đơn vị "
            "có thẩm quyền."
        )

    # 7. Package recommendation (Service Fee ONLY — excludes royalty)
    recommended_pkg_code = "PKG_ACOUSTIC_SHOW" if "LIVE_ACOUSTIC" in modes else "PKG_BGM_YEARLY"
    recommended_package = _build_package_quote(recommended_pkg_code)

    # 8. Zero-PII Zalo handoff copy message (ONLY safe_case_code + generic mode label)
    mode_parts = [
        label
        for enabled, label in (
            ("BGM_RECORDED" in modes, "Nhạc nền"),
            ("LIVE_ACOUSTIC" in modes, "Acoustic"),
            ("COMMERCIAL_STOCK_CC" in modes, "Rà soát kho nhạc"),
        )
        if enabled
    ]
    mode_label = " & ".join(mode_parts) if mode_parts else "Sàng lọc"
    zalo_copy_message = (
        f"Xin chào TuneRight, tôi cần tư vấn hồ sơ mã {safe_case_code} ({mode_label})."
    )

    next_steps = [
        "Rà soát lại Checklist tài liệu phù hợp với tình huống sử dụng âm nhạc của cơ sở.",
        "Sao chép mã hồ sơ để trao đổi nhanh qua Zalo (không gửi ảnh CCCD/Giấy ĐKKD qua tin nhắn công khai).",
        "Đăng nhập Cổng Khách hàng để theo dõi tiến độ 5 bước và tải lên tài liệu trong kho mã hóa an toàn.",
    ]

    disclaimer = DisclaimerDTO(
        code="DISC_TRIAGE",
        locked=True,
        text=LOCKED_DISCLAIMERS["DISC_TRIAGE"],
    )

    return TriageResult(
        case_code=safe_case_code,
        triage_summary=TriageSummaryDTO(
            headline_vi=(
                f"Tóm tắt nhu cầu sơ bộ cho cơ sở ({area_vi} m², {safe_district}): {mode_label}"
            ),
            rights_layers=rights_layers,
            personal_account_notice_vi=personal_notice,
            commercial_stock_notice_vi=stock_notice,
            support_mode_note_vi=support_note,
            next_steps_vi=next_steps,
        ),
        checklist=checklist,
        recommended_authorities=authorities,
        recommended_package=recommended_package,
        zalo_copy_message=zalo_copy_message,
        disclaimer_code="DISC_TRIAGE",
        disclaimer=disclaimer,
    )
