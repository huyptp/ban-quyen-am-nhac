"""Reference Cost Estimator Engine — Decree 17/2023/ND-CP Appendix II + Dynamic Base Salary.

Compliance & Arithmetic Guarantees (Gate 1 & Gate 2 Section 6.1):
- Strictly uses ``decimal.Decimal`` with ``ROUND_HALF_UP`` for all arithmetic (zero float drift).
- Enforces the statutory cap of 8x Base Salary / year (``ROYALTY_STATUTORY_CAP_COEFF``).
- Guardrail 2: Reference royalty and TuneRight service fee are strictly separated; NEVER combined.
- Always attaches the system-locked ``DISC_ESTIMATOR`` legal disclaimer.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from packages.shared.constants import (
    DEFAULT_SERVICE_PACKAGES,
    LOCKED_DISCLAIMERS,
    REGION_FACTORS,
    REGION_LABELS_VI,
    ROYALTY_STATUTORY_CAP_COEFF,
)
from packages.shared.dto import (
    BaseSalaryDTO,
    DisclaimerDTO,
    EstimateInput,
    EstimateResult,
    ReferenceRoyaltyDTO,
    ServiceFeeQuoteDTO,
)

# Decree 17/2023/ND-CP Appendix II — Cafe & Beverage progressive brackets
_CAFE_TIER1_MAX_SQM = Decimal("15")
_CAFE_TIER2_MAX_SQM = Decimal("50")
_CAFE_TIER1_COEFF = Decimal("0.35")
_CAFE_TIER2_RATE = Decimal("0.04")
_CAFE_TIER2_CUMULATIVE_COEFF = Decimal("1.75")  # 0.35 + (50 - 15) * 0.04
_CAFE_TIER3_RATE = Decimal("0.02")

# Decree 17/2023/ND-CP Appendix II — Restaurant, Lounge & Conference Room progressive brackets
_RESTAURANT_TIER1_MAX_SQM = Decimal("50")
_RESTAURANT_TIER2_MAX_SQM = Decimal("100")
_RESTAURANT_TIER1_COEFF = Decimal("2.00")
_RESTAURANT_TIER2_RATE = Decimal("0.05")
_RESTAURANT_TIER2_CUMULATIVE_COEFF = Decimal("4.50")  # 2.00 + (100 - 50) * 0.05
_RESTAURANT_TIER3_RATE = Decimal("0.03")

_ZERO = Decimal("0")
_ONE_VND = Decimal("1")
_FOUR_DECIMALS = Decimal("0.0001")
_TWO_DECIMALS = Decimal("0.01")

_LIVE_ONLY_NOTE_VI = (
    "Tiền bản quyền biểu diễn trực tiếp (Live Acoustic) không áp dụng cố định theo bảng "
    "diện tích nhạc nền mà phụ thuộc danh mục tác phẩm trình diễn (Setlist), thời lượng, "
    "quy mô sức chứa/giá vé (nếu có) và cần xác nhận trực tiếp với VCPMC hoặc chủ sở hữu quyền tác giả."
)

_BOTH_MODES_LIVE_NOTE_VI = (
    "Lưu ý: Ngoài phần nhạc nền dự kiến tham khảo tính theo diện tích trên, các đêm nhạc "
    "Live Acoustic cần kê khai riêng theo danh mục tác phẩm trình diễn (Setlist), thời lượng, "
    "tần suất và xác nhận trực tiếp với VCPMC hoặc tác giả."
)


def _format_vnd(amount: int) -> str:
    """Format integer VND with Vietnamese dot thousands separators."""
    return f"{amount:,}".replace(",", ".")


def _format_decimal_vi(value: Decimal, quantum: Decimal = _TWO_DECIMALS) -> str:
    """Format a Decimal with fixed precision using Vietnamese comma decimal separator."""
    rounded = value.quantize(quantum, rounding=ROUND_HALF_UP)
    return format(rounded, "f").replace(".", ",")


def _format_area_vi(area: Decimal) -> str:
    """Format area Decimal cleanly without trailing zeros (e.g. 40 -> '40', 15.5 -> '15,5')."""
    normalized = area.normalize()
    text = format(normalized, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text.replace(".", ",")


def _build_service_fee_quote(package_code: str) -> ServiceFeeQuoteDTO:
    pkg = DEFAULT_SERVICE_PACKAGES[package_code]
    return ServiceFeeQuoteDTO(
        package_code=str(pkg["code"]),
        package_name=str(pkg["name_vi"]),
        fee_min_vnd=int(pkg["fee_min_vnd"]),
        fee_max_vnd=int(pkg["fee_max_vnd"]),
        billing_unit=str(pkg["billing_unit"]),
        excludes_royalty=True,
    )


def _compute_progressive_coeff(venue_type: str, area: Decimal) -> tuple[Decimal, list[str]]:
    """Compute raw area coefficient & Vietnamese transparent formula breakdown using Decimal only."""
    steps: list[str] = []
    area_text = _format_area_vi(area)

    if venue_type == "CAFE_BEVERAGE":
        if area <= _CAFE_TIER1_MAX_SQM:
            raw_coeff = _CAFE_TIER1_COEFF
            steps.append(f"Diện tích {area_text} m² (≤ 15 m²): hệ số 0,35")
        elif area <= _CAFE_TIER2_MAX_SQM:
            extra = area - _CAFE_TIER1_MAX_SQM
            part = extra * _CAFE_TIER2_RATE
            raw_coeff = _CAFE_TIER1_COEFF + part
            extra_text = _format_area_vi(extra)
            steps.append("15 m² đầu tiên: hệ số 0,35")
            steps.append(
                f"{extra_text} m² tiếp theo (15–{area_text} m²): "
                f"{extra_text} × 0,04 = {_format_decimal_vi(part)}"
            )
        else:
            extra = area - _CAFE_TIER2_MAX_SQM
            part = extra * _CAFE_TIER3_RATE
            raw_coeff = _CAFE_TIER2_CUMULATIVE_COEFF + part
            extra_text = _format_area_vi(extra)
            steps.append("50 m² đầu tiên (0,35 + 35 × 0,04): hệ số 1,75")
            steps.append(
                f"{extra_text} m² trên 50 m²: "
                f"{extra_text} × 0,02 = {_format_decimal_vi(part)}"
            )
        return raw_coeff, steps

    if venue_type == "RESTAURANT_LOUNGE":
        if area <= _RESTAURANT_TIER1_MAX_SQM:
            raw_coeff = _RESTAURANT_TIER1_COEFF
            steps.append(f"Diện tích {area_text} m² (≤ 50 m²): hệ số 2,00")
        elif area <= _RESTAURANT_TIER2_MAX_SQM:
            extra = area - _RESTAURANT_TIER1_MAX_SQM
            part = extra * _RESTAURANT_TIER2_RATE
            raw_coeff = _RESTAURANT_TIER1_COEFF + part
            extra_text = _format_area_vi(extra)
            steps.append("50 m² đầu tiên: hệ số 2,00")
            steps.append(
                f"{extra_text} m² tiếp theo (50–{area_text} m²): "
                f"{extra_text} × 0,05 = {_format_decimal_vi(part)}"
            )
        else:
            extra = area - _RESTAURANT_TIER2_MAX_SQM
            part = extra * _RESTAURANT_TIER3_RATE
            raw_coeff = _RESTAURANT_TIER2_CUMULATIVE_COEFF + part
            extra_text = _format_area_vi(extra)
            steps.append("100 m² đầu tiên (2,00 + 50 × 0,05): hệ số 4,50")
            steps.append(
                f"{extra_text} m² trên 100 m²: "
                f"{extra_text} × 0,03 = {_format_decimal_vi(part)}"
            )
        return raw_coeff, steps

    raise ValueError(f"Unsupported venue_type for Decree 17/2023 estimation: {venue_type}")


def calculate_reference_cost(
    payload: EstimateInput,
    active_salary: BaseSalaryDTO,
) -> EstimateResult:
    """Calculate Decree 17/2023/ND-CP Appendix II reference royalty strictly separated from service fee.

    Args:
        payload: Validated estimator input (venue_type, region_code, area_sqm, usage_mode).
        active_salary: Active dynamic base salary configuration (e.g., 2,530,000 VND per ND 161/2026).

    Returns:
        EstimateResult with strictly separated ``reference_royalty``, ``tuneright_service_fee``,
        and system-locked ``DISC_ESTIMATOR`` disclaimer (never includes a combined total).
    """
    if active_salary.amount_vnd <= 0:
        raise ValueError("active_salary.amount_vnd must be a positive integer")

    area = Decimal(str(payload.area_sqm))
    if area <= _ZERO:
        raise ValueError("area_sqm must be positive")

    if payload.region_code not in REGION_FACTORS:
        raise ValueError(f"Unsupported region_code: {payload.region_code}")

    region_factor = REGION_FACTORS[payload.region_code]
    disclaimer = DisclaimerDTO(
        code="DISC_ESTIMATOR",
        locked=True,
        text=LOCKED_DISCLAIMERS["DISC_ESTIMATOR"],
    )

    if payload.usage_mode == "LIVE_ACOUSTIC":
        return EstimateResult(
            usage_mode=payload.usage_mode,
            reference_royalty=ReferenceRoyaltyDTO(
                applicable=False,
                estimated_annual_vnd=None,
                base_salary_vnd=active_salary.amount_vnd,
                decree_ref=active_salary.decree_ref,
                effective_from=active_salary.effective_from,
                raw_coeff=0.0,
                capped_coeff=0.0,
                is_capped_at_8x=False,
                region_factor=float(region_factor),
                formula_steps=[],
                live_acoustic_note=_LIVE_ONLY_NOTE_VI,
            ),
            tuneright_service_fee=_build_service_fee_quote("PKG_ACOUSTIC_SHOW"),
            disclaimer=disclaimer,
        )

    raw_coeff, steps = _compute_progressive_coeff(payload.venue_type, area)

    is_capped = raw_coeff > ROYALTY_STATUTORY_CAP_COEFF
    capped_coeff = ROYALTY_STATUTORY_CAP_COEFF if is_capped else raw_coeff

    if is_capped:
        steps.append(
            f"Tổng hệ số thô {_format_decimal_vi(raw_coeff)} vượt trần pháp định "
            "→ áp trần tối đa 8,00 (8 × Mức lương cơ sở/năm)"
        )
    else:
        steps.append(
            f"Tổng hệ số diện tích: {_format_decimal_vi(capped_coeff)} (dưới trần 8,00)"
        )

    base_salary_dec = Decimal(active_salary.amount_vnd)
    exact_annual = capped_coeff * base_salary_dec * region_factor
    estimated_annual_vnd = int(exact_annual.quantize(_ONE_VND, rounding=ROUND_HALF_UP))

    steps.append(
        f"Áp hệ số khu vực {REGION_LABELS_VI[payload.region_code]}: "
        f"{_format_decimal_vi(capped_coeff)} × {_format_vnd(active_salary.amount_vnd)} "
        f"× {_format_decimal_vi(region_factor)} = {_format_vnd(estimated_annual_vnd)} VNĐ/năm"
    )

    package_code = "PKG_ACOUSTIC_SHOW" if payload.usage_mode == "BOTH" else "PKG_BGM_YEARLY"
    live_note = _BOTH_MODES_LIVE_NOTE_VI if payload.usage_mode == "BOTH" else None

    return EstimateResult(
        usage_mode=payload.usage_mode,
        reference_royalty=ReferenceRoyaltyDTO(
            applicable=True,
            estimated_annual_vnd=estimated_annual_vnd,
            base_salary_vnd=active_salary.amount_vnd,
            decree_ref=active_salary.decree_ref,
            effective_from=active_salary.effective_from,
            raw_coeff=float(raw_coeff.quantize(_FOUR_DECIMALS, rounding=ROUND_HALF_UP)),
            capped_coeff=float(capped_coeff.quantize(_FOUR_DECIMALS, rounding=ROUND_HALF_UP)),
            is_capped_at_8x=is_capped,
            region_factor=float(region_factor),
            formula_steps=steps,
            live_acoustic_note=live_note,
        ),
        tuneright_service_fee=_build_service_fee_quote(package_code),
        disclaimer=disclaimer,
    )
