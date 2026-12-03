"""Unit tests for services.cost_estimator.engine (Decree 17/2023 Appendix II + ND 161/2026)."""

from __future__ import annotations

import time
from datetime import date

import pytest

from apps.api.services_bridge import invoke_cost_estimator
from packages.shared.constants import LOCKED_DISCLAIMERS
from packages.shared.dto import BaseSalaryDTO, EstimateInput
from services.cost_estimator.engine import calculate_reference_cost


@pytest.fixture
def active_salary_2026() -> BaseSalaryDTO:
    """Decree 161/2026/ND-CP active base salary: 2,530,000 VND."""
    return BaseSalaryDTO(
        amount_vnd=2_530_000,
        decree_ref="Nghị định 161/2026/NĐ-CP",
        effective_from=date(2026, 7, 1),
        is_active=True,
    )


@pytest.mark.parametrize(
    ("venue_type", "area_sqm", "region_code", "expected_vnd", "expected_raw", "expected_capped", "is_capped"),
    [
        # Gate 2 Section 6.1 — 4 Mandatory Standard Cases (Base Salary 2,530,000 VND)
        ("CAFE_BEVERAGE", 12, "HN_HCMC", 885_500, 0.35, 0.35, False),
        ("CAFE_BEVERAGE", 40, "HN_HCMC", 3_415_500, 1.35, 1.35, False),
        ("CAFE_BEVERAGE", 80, "URBAN_1", 4_756_400, 2.35, 2.35, False),
        ("RESTAURANT_LOUNGE", 400, "HN_HCMC", 20_240_000, 13.5, 8.0, True),
    ],
)
def test_four_mandatory_decree_17_cases(
    active_salary_2026: BaseSalaryDTO,
    venue_type: str,
    area_sqm: float,
    region_code: str,
    expected_vnd: int,
    expected_raw: float,
    expected_capped: float,
    is_capped: bool,
) -> None:
    payload = EstimateInput(
        venue_type=venue_type,  # type: ignore[arg-type]
        region_code=region_code,  # type: ignore[arg-type]
        area_sqm=area_sqm,
        usage_mode="BGM_ONLY",
    )
    result = calculate_reference_cost(payload, active_salary_2026)

    assert result.usage_mode == "BGM_ONLY"
    assert result.reference_royalty.applicable is True
    assert result.reference_royalty.estimated_annual_vnd == expected_vnd
    assert result.reference_royalty.raw_coeff == expected_raw
    assert result.reference_royalty.capped_coeff == expected_capped
    assert result.reference_royalty.is_capped_at_8x is is_capped
    assert result.reference_royalty.base_salary_vnd == 2_530_000
    assert result.reference_royalty.decree_ref == "Nghị định 161/2026/NĐ-CP"
    assert result.reference_royalty.live_acoustic_note is None
    assert len(result.reference_royalty.formula_steps) >= 3

    # TuneRight service fee strictly separated
    assert result.tuneright_service_fee.package_code == "PKG_BGM_YEARLY"
    assert result.tuneright_service_fee.fee_min_vnd == 300_000
    assert result.tuneright_service_fee.fee_max_vnd == 500_000
    assert result.tuneright_service_fee.excludes_royalty is True

    # Locked disclaimer always present verbatim
    assert result.disclaimer.code == "DISC_ESTIMATOR"
    assert result.disclaimer.locked is True
    assert result.disclaimer.text == LOCKED_DISCLAIMERS["DISC_ESTIMATOR"]


def test_guardrail_2_never_combines_royalty_and_service_fee(
    active_salary_2026: BaseSalaryDTO,
) -> None:
    payload = EstimateInput(
        venue_type="CAFE_BEVERAGE",
        region_code="HN_HCMC",
        area_sqm=40,
        usage_mode="BGM_ONLY",
    )
    result = calculate_reference_cost(payload, active_salary_2026)
    dumped = result.model_dump()

    assert "combined_total" not in dumped
    assert "total_vnd" not in dumped
    assert set(dumped.keys()) == {
        "usage_mode",
        "reference_royalty",
        "tuneright_service_fee",
        "disclaimer",
    }
    # Ensure formula steps never add TuneRight's 300k/500k service fee to royalty
    joined_steps = " ".join(result.reference_royalty.formula_steps)
    assert "3.715.500" not in joined_steps
    assert "3.915.500" not in joined_steps
    assert "3.415.500" in joined_steps


def test_live_acoustic_only_returns_not_applicable_and_acoustic_package(
    active_salary_2026: BaseSalaryDTO,
) -> None:
    payload = EstimateInput(
        venue_type="CAFE_BEVERAGE",
        region_code="HN_HCMC",
        area_sqm=60,
        usage_mode="LIVE_ACOUSTIC",
    )
    result = calculate_reference_cost(payload, active_salary_2026)

    assert result.usage_mode == "LIVE_ACOUSTIC"
    assert result.reference_royalty.applicable is False
    assert result.reference_royalty.estimated_annual_vnd is None
    assert result.reference_royalty.raw_coeff == 0.0
    assert result.reference_royalty.capped_coeff == 0.0
    assert result.reference_royalty.is_capped_at_8x is False
    assert result.reference_royalty.formula_steps == []
    assert result.reference_royalty.live_acoustic_note is not None
    assert "Setlist" in result.reference_royalty.live_acoustic_note
    assert "VCPMC" in result.reference_royalty.live_acoustic_note

    assert result.tuneright_service_fee.package_code == "PKG_ACOUSTIC_SHOW"
    assert result.tuneright_service_fee.fee_min_vnd == 500_000
    assert result.tuneright_service_fee.fee_max_vnd == 1_500_000
    assert result.tuneright_service_fee.excludes_royalty is True
    assert result.disclaimer.code == "DISC_ESTIMATOR"
    assert result.disclaimer.locked is True


def test_both_usage_mode_calculates_bgm_and_attaches_acoustic_note(
    active_salary_2026: BaseSalaryDTO,
) -> None:
    payload = EstimateInput(
        venue_type="CAFE_BEVERAGE",
        region_code="HN_HCMC",
        area_sqm=40,
        usage_mode="BOTH",
    )
    result = calculate_reference_cost(payload, active_salary_2026)

    assert result.usage_mode == "BOTH"
    assert result.reference_royalty.applicable is True
    assert result.reference_royalty.estimated_annual_vnd == 3_415_500
    assert result.reference_royalty.live_acoustic_note is not None
    assert "Setlist" in result.reference_royalty.live_acoustic_note
    assert result.tuneright_service_fee.package_code == "PKG_ACOUSTIC_SHOW"
    assert result.tuneright_service_fee.excludes_royalty is True


def test_bracket_boundaries_and_cap_before_region_factor(
    active_salary_2026: BaseSalaryDTO,
) -> None:
    # Cafe exactly 15 sqm -> 0.35
    r15 = calculate_reference_cost(
        EstimateInput(venue_type="CAFE_BEVERAGE", region_code="HN_HCMC", area_sqm=15),
        active_salary_2026,
    )
    assert r15.reference_royalty.raw_coeff == 0.35
    assert r15.reference_royalty.estimated_annual_vnd == 885_500

    # Cafe exactly 50 sqm -> 0.35 + 35 * 0.04 = 1.75
    r50 = calculate_reference_cost(
        EstimateInput(venue_type="CAFE_BEVERAGE", region_code="HN_HCMC", area_sqm=50),
        active_salary_2026,
    )
    assert r50.reference_royalty.raw_coeff == 1.75
    assert r50.reference_royalty.estimated_annual_vnd == 4_427_500

    # Cafe 362.5 sqm -> 1.75 + 312.5 * 0.02 = 8.00 exact (NOT capped)
    r_exact_cap = calculate_reference_cost(
        EstimateInput(venue_type="CAFE_BEVERAGE", region_code="HN_HCMC", area_sqm=362.5),
        active_salary_2026,
    )
    assert r_exact_cap.reference_royalty.raw_coeff == 8.0
    assert r_exact_cap.reference_royalty.capped_coeff == 8.0
    assert r_exact_cap.reference_royalty.is_capped_at_8x is False
    assert r_exact_cap.reference_royalty.estimated_annual_vnd == 20_240_000

    # Restaurant exactly 50 sqm -> 2.00; exactly 100 sqm -> 4.50
    rest50 = calculate_reference_cost(
        EstimateInput(venue_type="RESTAURANT_LOUNGE", region_code="HN_HCMC", area_sqm=50),
        active_salary_2026,
    )
    assert rest50.reference_royalty.raw_coeff == 2.0
    assert rest50.reference_royalty.estimated_annual_vnd == 5_060_000

    rest100 = calculate_reference_cost(
        EstimateInput(venue_type="RESTAURANT_LOUNGE", region_code="HN_HCMC", area_sqm=100),
        active_salary_2026,
    )
    assert rest100.reference_royalty.raw_coeff == 4.5
    assert rest100.reference_royalty.estimated_annual_vnd == 11_385_000

    # Restaurant 400 sqm in REMOTE (0.10): capped to 8.00 BEFORE multiplying 0.10
    rest_remote = calculate_reference_cost(
        EstimateInput(venue_type="RESTAURANT_LOUNGE", region_code="REMOTE", area_sqm=400),
        active_salary_2026,
    )
    assert rest_remote.reference_royalty.raw_coeff == 13.5
    assert rest_remote.reference_royalty.capped_coeff == 8.0
    assert rest_remote.reference_royalty.is_capped_at_8x is True
    assert rest_remote.reference_royalty.estimated_annual_vnd == 2_024_000


def test_decimal_round_half_up_precision_vs_float_bankers_rounding() -> None:
    """Verify exact Decimal ROUND_HALF_UP where Python float/round() would suffer drift or round-to-even."""
    # Choose values that yield exact .5 VND:
    # Cafe 15 sqm -> coeff = 0.35; region URBAN_2 = 0.50 -> 0.35 * 0.50 = 0.175
    # With base salary = 1_000_003 (odd): 0.175 * 1_000_003 = 175_000.525 -> 175_001
    # With base salary = 2_000_010:
    # Better: Restaurant 50 sqm -> coeff = 2.00; REMOTE = 0.10 -> 0.20;
    # Use Cafe 16 sqm -> coeff = 0.39; URBAN_2 = 0.50 -> 0.195; salary = 10 -> 1.95
    # Exact .5 case with even integer part (tests ROUND_HALF_UP vs banker's round-to-even):
    # Restaurant 50 sqm -> coeff = 2.00; URBAN_2 = 0.50 -> 1.00 (no)
    # Cafe 15 sqm -> coeff = 0.35; HN_HCMC = 1.00; salary = 10 -> 3.5 -> ROUND_HALF_UP = 4 (banker's would also be 4)
    # Cafe 15 sqm -> coeff = 0.35; HN_HCMC = 1.00; salary = 1_000_010 -> 350_003.5 -> 350_004
    # Even integer + .5 case: Cafe 15.5 sqm -> 0.35 + 0.5*0.04 = 0.37; salary = 1_000_050; URBAN_2 = 0.50 ->
    # 0.37 * 0.50 * 1_000_050 = 185_009.25
    # For exact 2.5 (even integer 2): coeff 0.35 * 1.00 * salary = ...
    # Restaurant 51 sqm -> coeff = 2.05; REMOTE = 0.10 -> 0.205; salary = 10 -> 2.05
    # Restaurant 50 sqm -> coeff = 2.00; URBAN_3 = 0.20 -> 0.40;
    # Cafe 25 sqm -> 0.35 + 10 * 0.04 = 0.75; URBAN_2 = 0.50 -> 0.375; salary = 2_000_004 -> 750_001.5 -> 750_002
    # Cafe 25 sqm -> coeff = 0.75; HN_HCMC = 1.00; salary = 2_000_002 -> 1_500_001.5 -> 1_500_002
    # Even integer + 0.5: Cafe 25 sqm (0.75) * HN_HCMC (1.00) * salary 2_000_006 = 1_500_004.5!
    # Python round(1500004.5) == 1500004 (banker's), while ROUND_HALF_UP MUST give 1500005!
    salary = BaseSalaryDTO(
        amount_vnd=2_000_006,
        decree_ref="Test Rounding",
        effective_from=date(2026, 1, 1),
    )
    payload = EstimateInput(
        venue_type="CAFE_BEVERAGE",
        region_code="HN_HCMC",
        area_sqm=25,
        usage_mode="BGM_ONLY",
    )
    result = calculate_reference_cost(payload, salary)
    assert result.reference_royalty.estimated_annual_vnd == 1_500_005

    # Also test classic binary float representation hazard: 0.35 + 3 * 0.04 = 0.47 (18 sqm)
    # In IEEE 754 float: 0.35 + (18 - 15) * 0.04 = 0.47000000000000003
    payload_float_hazard = EstimateInput(
        venue_type="CAFE_BEVERAGE",
        region_code="HN_HCMC",
        area_sqm=18,
        usage_mode="BGM_ONLY",
    )
    salary_2530 = BaseSalaryDTO(
        amount_vnd=2_530_000,
        decree_ref="Nghị định 161/2026/NĐ-CP",
        effective_from=date(2026, 7, 1),
    )
    res_hazard = calculate_reference_cost(payload_float_hazard, salary_2530)
    assert res_hazard.reference_royalty.raw_coeff == 0.47
    assert res_hazard.reference_royalty.estimated_annual_vnd == 1_189_100
    # Ensure formula_steps contains clean '0,47' without floating-point garbage
    assert any("0,47" in step for step in res_hazard.reference_royalty.formula_steps)
    assert not any("000000" in step for step in res_hazard.reference_royalty.formula_steps)


def test_dynamic_base_salary_historical_vs_current() -> None:
    payload = EstimateInput(
        venue_type="CAFE_BEVERAGE",
        region_code="HN_HCMC",
        area_sqm=40,
        usage_mode="BGM_ONLY",
    )
    salary_2024 = BaseSalaryDTO(
        amount_vnd=2_340_000,
        decree_ref="Nghị định 73/2024/NĐ-CP",
        effective_from=date(2024, 7, 1),
        effective_to=date(2026, 6, 30),
        is_active=False,
    )
    result = calculate_reference_cost(payload, salary_2024)
    # 1.35 * 2,340,000 = 3,159,000
    assert result.reference_royalty.estimated_annual_vnd == 3_159_000
    assert result.reference_royalty.decree_ref == "Nghị định 73/2024/NĐ-CP"


def test_bridge_delegates_to_phase_4c_and_meets_sla(active_salary_2026: BaseSalaryDTO) -> None:
    payload = EstimateInput(
        venue_type="CAFE_BEVERAGE",
        region_code="URBAN_1",
        area_sqm=80,
        usage_mode="BGM_ONLY",
    )
    start = time.perf_counter()
    res = invoke_cost_estimator(payload, active_salary_2026)
    elapsed_ms = (time.perf_counter() - start) * 1000

    assert res.reference_royalty.estimated_annual_vnd == 4_756_400
    assert elapsed_ms < 300.0
