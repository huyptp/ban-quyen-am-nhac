"""Group 3 — Free Licensing Triage Intake M3 (PDPL Consent + Anti-bot) & Quick Lookup M4 (Zero PII).

QA Round 1 Hardening:
- EV-08 / EV-16: Strict whitespace stripping before min_length, strict email format & 8-15 digit
  phone validation, bounded music_sources entries, deduplicated usage_modes.
- EV-08 / IF-13: Quick lookup branches strictly on '@' (email HMAC vs >=4-digit phone HMAC) with
  hmac.compare_digest so emails containing 4 digits can never match phone_last4_hmac.
- AUTH-03: Enforce CSRF when an authenticated cookie session submits triage.
- AUTH-06: Higher-entropy 8-char hex case_code generation (TR-YYYYMM-XXXXXXXX).
- IF-07: Compensating cleanup of core_ops TriageLead/Estimate if pii_vault persistence fails.
"""

from __future__ import annotations

import hmac
import secrets
from datetime import UTC, datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import delete, select

from apps.api.errors import ApiError
from apps.api.security.antibot import verify_antibot
from apps.api.security.deps import (
    AppRuntime,
    AuthContext,
    get_client_ip,
    get_optional_auth,
    get_runtime,
    require_rate_limit,
    verify_csrf_for_context,
)
from apps.api.services_bridge import invoke_cost_estimator, invoke_triage_engine
from packages.database.models_core import (
    BaseSalaryConfig,
    Case,
    ReferenceRoyaltyEstimate,
    ServicePackage,
    TriageLead,
)
from packages.database.models_pii import ConsentRecord, PiiProfile
from packages.shared.constants import (
    CASE_STATUS_LABELS_VI,
    AuditAction,
    ConsentPurpose,
    ErrorCode,
    Role,
)
from packages.shared.crypto import (
    EnvelopeCipher,
    extract_phone_digits,
    is_valid_email,
    sha256_hex,
)
from packages.shared.dto import BaseSalaryDTO, EstimateInput, TriageInput

router = APIRouter(tags=["Triage M3 & Quick Lookup M4"])


class TriageSubmitRequest(BaseModel):
    venue_name: str = Field(min_length=2, max_length=200)
    venue_type: Literal[
        "CAFE_BEVERAGE",
        "RESTAURANT_LOUNGE",
        "PUB_LOUNGE",
        "ACOUSTIC_SPACE",
        "SMALL_EVENT",
    ]
    region_code: Literal["HN_HCMC", "URBAN_1", "URBAN_2", "URBAN_3", "REMOTE"] = "HN_HCMC"
    district_city: str = Field(min_length=2, max_length=120)
    area_sqm: float = Field(ge=1.0, le=10_000.0)
    usage_modes: list[Literal["BGM_RECORDED", "LIVE_ACOUSTIC", "COMMERCIAL_STOCK_CC"]] = Field(
        min_length=1, max_length=3
    )
    music_sources: list[Annotated[str, Field(max_length=80)]] = Field(
        default_factory=list, max_length=10
    )
    acoustic_frequency: str | None = Field(default=None, max_length=120)
    support_preference: Literal["GUIDED_SELF_SUBMIT", "EXPLORE_POA_REPRESENTATIVE"] = (
        "GUIDED_SELF_SUBMIT"
    )
    contact_name: str = Field(min_length=2, max_length=120)
    contact_phone: str = Field(min_length=8, max_length=24)
    contact_email: str = Field(min_length=5, max_length=160)
    preferred_channel: Literal["ZALO", "EMAIL", "PHONE"] = "ZALO"
    consent_consultation: bool = False
    consent_marketing: bool = False
    policy_version: str = Field(default="v1.0", max_length=20)
    bot_honeypot: str | None = Field(default="", max_length=200)
    form_elapsed_ms: int | None = Field(default=None)
    turnstile_token: str | None = Field(default=None, max_length=2048)

    @field_validator(
        "venue_name",
        "district_city",
        "contact_name",
        "contact_phone",
        "contact_email",
        "policy_version",
        mode="before",
    )
    @classmethod
    def _strip_required(cls, v: Any) -> Any:
        return v.strip() if isinstance(v, str) else v

    @field_validator("acoustic_frequency", mode="before")
    @classmethod
    def _strip_optional(cls, v: Any) -> Any:
        if isinstance(v, str):
            s = v.strip()
            return s or None
        return v

    @field_validator("usage_modes")
    @classmethod
    def _dedupe_usage_modes(cls, v: list[str]) -> list[str]:
        return list(dict.fromkeys(v))

    @field_validator("music_sources")
    @classmethod
    def _clean_music_sources(cls, v: list[str]) -> list[str]:
        cleaned: list[str] = []
        for item in v:
            s = str(item).strip()[:64]
            if s and s not in cleaned:
                cleaned.append(s)
        return cleaned


class QuickLookupRequest(BaseModel):
    case_code: str = Field(min_length=6, max_length=32)
    verification_value: str = Field(min_length=4, max_length=160)

    @field_validator("case_code", "verification_value", mode="before")
    @classmethod
    def _strip_fields(cls, v: Any) -> Any:
        return v.strip() if isinstance(v, str) else v


def _generate_case_code(core_sess: Any) -> str:
    """Generate high-entropy unpredictable case code (TR-YYYYMM-XXXXXXXX — AUTH-06)."""
    prefix = f"TR-{datetime.now(UTC).strftime('%Y%m')}"
    for _ in range(20):
        suffix = secrets.token_hex(4).upper()
        candidate = f"{prefix}-{suffix}"
        exists_lead = core_sess.execute(
            select(TriageLead.id).where(TriageLead.case_code == candidate)
        ).scalar_one_or_none()
        exists_case = core_sess.execute(
            select(Case.id).where(Case.case_code == candidate)
        ).scalar_one_or_none()
        if exists_lead is None and exists_case is None:
            return candidate
    return f"{prefix}-{secrets.token_hex(5).upper()}"


@router.post(
    "/api/v1/triage/submit",
    status_code=201,
    dependencies=[Depends(require_rate_limit("triage_submit", 5, 600))],
)
def submit_triage(
    payload: TriageSubmitRequest,
    request: Request,
    optional_auth: AuthContext | None = Depends(get_optional_auth),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    # 0. AUTH-03: If cookie session is present, require valid CSRF before binding to user
    if optional_auth is not None:
        verify_csrf_for_context(request, optional_auth, runtime)

    # 1. PDPL Luat 91/2025/QH15 explicit opt-in consent check (silence is NOT consent)
    if payload.consent_consultation is not True:
        raise ApiError(
            status_code=400,
            code=ErrorCode.CONSENT_REQUIRED,
            message=(
                "Theo Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15, Quý khách cần chủ động đồng ý xử lý "
                "thông tin cho mục đích sàng lọc và tư vấn trước khi gửi biểu mẫu."
            ),
        )

    # 2. Strict email & phone digit validation (EV-08)
    if not is_valid_email(payload.contact_email):
        raise ApiError(
            status_code=400,
            code=ErrorCode.VALIDATION_ERROR,
            message="Địa chỉ email liên hệ không đúng định dạng hợp lệ.",
        )
    phone_digits = extract_phone_digits(payload.contact_phone)
    if not (8 <= len(phone_digits) <= 15):
        raise ApiError(
            status_code=400,
            code=ErrorCode.VALIDATION_ERROR,
            message="Số điện thoại/Zalo phải chứa từ 8 đến 15 chữ số hợp lệ.",
        )

    # 3. Anti-bot verification (Honeypot + min-time 2500ms + optional Turnstile)
    client_ip = get_client_ip(request, runtime.settings)
    verify_antibot(
        honeypot=payload.bot_honeypot,
        form_elapsed_ms=payload.form_elapsed_ms,
        turnstile_token=payload.turnstile_token,
        turnstile_adapter=runtime.turnstile_adapter,
        client_ip=client_ip,
    )

    owner_user_id = (
        optional_auth.user.id
        if optional_auth is not None and optional_auth.user.role == Role.CLIENT_OWNER.value
        else None
    )

    # 4. Generate case_code & evaluate triage rules via Phase 4c Domain Service bridge
    with runtime.db.core_session() as core_sess:
        case_code = _generate_case_code(core_sess)
        triage_result = invoke_triage_engine(
            TriageInput(
                venue_name=payload.venue_name,
                venue_type=payload.venue_type,
                region_code=payload.region_code,
                district_city=payload.district_city,
                area_sqm=payload.area_sqm,
                usage_modes=payload.usage_modes,
                music_sources=payload.music_sources,
                acoustic_frequency=payload.acoustic_frequency,
                support_preference=payload.support_preference,
                case_code=case_code,
            )
        )

        lead = TriageLead(
            case_code=case_code,
            owner_user_id=owner_user_id,
            venue_type=payload.venue_type,
            region_code=payload.region_code,
            district_city=payload.district_city,
            area_sqm=payload.area_sqm,
            usage_modes_json=list(payload.usage_modes),
            music_sources_json=list(payload.music_sources),
            acoustic_frequency=payload.acoustic_frequency,
            support_preference=payload.support_preference,
            preferred_channel=payload.preferred_channel,
            triage_summary_json=triage_result.triage_summary.model_dump(mode="json"),
            checklist_json=[item.model_dump(mode="json") for item in triage_result.checklist],
            recommended_authorities_json=[
                auth.model_dump(mode="json") for auth in triage_result.recommended_authorities
            ],
            recommended_package_code=triage_result.recommended_package.package_code,
            status="SCREENING_SUBMITTED",
        )
        core_sess.add(lead)
        core_sess.flush()

        # Also persist a separated reference royalty estimate snapshot when BGM applies
        if "BGM_RECORDED" in payload.usage_modes:
            active_salary = core_sess.execute(
                select(BaseSalaryConfig)
                .where(BaseSalaryConfig.is_active.is_(True))
                .order_by(BaseSalaryConfig.effective_from.desc())
                .limit(1)
            ).scalar_one_or_none()
            if active_salary is not None:
                est_venue = (
                    "CAFE_BEVERAGE"
                    if payload.venue_type in ("CAFE_BEVERAGE", "ACOUSTIC_SPACE")
                    else "RESTAURANT_LOUNGE"
                )
                est = invoke_cost_estimator(
                    EstimateInput(
                        venue_type=est_venue,
                        region_code=payload.region_code,
                        area_sqm=payload.area_sqm,
                        usage_mode="BGM_ONLY",
                    ),
                    BaseSalaryDTO.model_validate(active_salary),
                )
                core_sess.add(
                    ReferenceRoyaltyEstimate(
                        lead_id=lead.id,
                        base_salary_config_id=active_salary.id,
                        venue_type=est_venue,
                        region_code=payload.region_code,
                        area_sqm=payload.area_sqm,
                        raw_coeff=est.reference_royalty.raw_coeff,
                        capped_coeff=est.reference_royalty.capped_coeff,
                        region_factor=est.reference_royalty.region_factor,
                        estimated_annual_vnd=est.reference_royalty.estimated_annual_vnd,
                        disclaimer_code="DISC_ESTIMATOR",
                    )
                )

        core_sess.commit()
        lead_id = lead.id

    # 5. Store encrypted PII + Append-Only Consent Records in Store 2 (pii_vault) with compensation (IF-07)
    ip_hash = runtime.blind_hasher.hash_ip(client_ip)
    user_agent = request.headers.get("user-agent", "")[:255]
    try:
        with runtime.db.pii_session() as pii_sess:
            profile = PiiProfile(
                user_id=owner_user_id,
                lead_id=lead_id,
                case_id=None,
                key_version=runtime.kms.active_key_version,
                wrapped_dek="",
            )
            pii_sess.add(profile)
            pii_sess.flush()

            dek = EnvelopeCipher.generate_dek()
            key_ver, wrapped_dek = runtime.kms.wrap_key(dek, profile.id.encode("utf-8"))
            profile.key_version = key_ver
            profile.wrapped_dek = wrapped_dek
            profile.full_name_enc = EnvelopeCipher.encrypt_field(
                dek,
                payload.contact_name,
                EnvelopeCipher.build_aad("pii_profiles", profile.id, "full_name"),
                key_ver,
            )
            profile.phone_enc = EnvelopeCipher.encrypt_field(
                dek,
                payload.contact_phone,
                EnvelopeCipher.build_aad("pii_profiles", profile.id, "phone"),
                key_ver,
            )
            profile.phone_last4_hmac = runtime.blind_hasher.hash_phone_last4(
                case_code, phone_digits
            )
            profile.email_enc = EnvelopeCipher.encrypt_field(
                dek,
                payload.contact_email.lower(),
                EnvelopeCipher.build_aad("pii_profiles", profile.id, "email"),
                key_ver,
            )
            profile.email_hmac = runtime.blind_hasher.hash_email(payload.contact_email)
            profile.venue_name_enc = EnvelopeCipher.encrypt_field(
                dek,
                payload.venue_name,
                EnvelopeCipher.build_aad("pii_profiles", profile.id, "venue_name"),
                key_ver,
            )
            profile.venue_address_enc = EnvelopeCipher.encrypt_field(
                dek,
                payload.district_city,
                EnvelopeCipher.build_aad("pii_profiles", profile.id, "venue_address"),
                key_ver,
            )

            subject_ref = owner_user_id or profile.id
            pii_sess.add(
                ConsentRecord(
                    subject_ref_id=subject_ref,
                    user_id=owner_user_id,
                    lead_id=lead_id,
                    purpose_code=ConsentPurpose.CONSULTATION_TRIAGE.value,
                    policy_version=payload.policy_version,
                    action="GRANTED",
                    consent_text_sha256=sha256_hex(f"CONSENT_CONSULTATION_{payload.policy_version}"),
                    ip_hash=ip_hash,
                    user_agent=user_agent,
                )
            )
            if payload.consent_marketing:
                pii_sess.add(
                    ConsentRecord(
                        subject_ref_id=subject_ref,
                        user_id=owner_user_id,
                        lead_id=lead_id,
                        purpose_code=ConsentPurpose.MARKETING_UPDATES.value,
                        policy_version=payload.policy_version,
                        action="GRANTED",
                        consent_text_sha256=sha256_hex(f"CONSENT_MARKETING_{payload.policy_version}"),
                        ip_hash=ip_hash,
                        user_agent=user_agent,
                    )
                )
            pii_sess.commit()
    except Exception:
        # Compensating cleanup so core_ops never holds an orphaned lead without PDPL consent evidence
        with runtime.db.core_session() as cleanup_sess:
            cleanup_sess.execute(
                delete(ReferenceRoyaltyEstimate).where(ReferenceRoyaltyEstimate.lead_id == lead_id)
            )
            cleanup_sess.execute(delete(TriageLead).where(TriageLead.id == lead_id))
            cleanup_sess.commit()
        raise

    # 6. Append to WORM Audit Store (zero PII in metadata)
    with runtime.db.audit_session() as audit_sess:
        runtime.audit_writer.append(
            audit_sess,
            actor_id=owner_user_id,
            actor_role=optional_auth.user.role if optional_auth else Role.GUEST.value,
            action=AuditAction.TRIAGE_SUBMITTED.value,
            resource_type="triage_lead",
            resource_id=lead_id,
            outcome="SUCCESS",
            ip_hash=ip_hash,
            metadata={
                "case_code": case_code,
                "recommended_package": triage_result.recommended_package.package_code,
                "consent_marketing": payload.consent_marketing,
            },
        )

    zalo_handoff = runtime.zalo_adapter.build_handoff(
        case_code=case_code,
        usage_modes=list(payload.usage_modes),
    )

    return {
        "lead_id": lead_id,
        "case_code": case_code,
        "triage_summary": triage_result.triage_summary.model_dump(mode="json"),
        "checklist": [item.model_dump(mode="json") for item in triage_result.checklist],
        "recommended_authorities": [
            auth.model_dump(mode="json") for auth in triage_result.recommended_authorities
        ],
        "recommended_package": triage_result.recommended_package.model_dump(mode="json"),
        "zalo_handoff": zalo_handoff.model_dump(mode="json"),
        "disclaimer": triage_result.disclaimer.model_dump(mode="json"),
    }


@router.post(
    "/api/v1/cases/quick-lookup",
    dependencies=[Depends(require_rate_limit("quick_lookup", 15, 60))],
)
def quick_lookup_case(
    payload: QuickLookupRequest,
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    """Zero-PII status lookup (SEC-03 / Threat T-05 / EV-08).

    Strictly branches on '@' (email HMAC ONLY if '@' present; phone_last4_hmac ONLY if '@' absent
    and >= 4 numeric digits) and returns strictly 5 high-level C2 fields + login CTA hint.
    """
    code_norm = payload.case_code.upper()
    verif_raw = payload.verification_value

    is_email_mode = "@" in verif_raw
    expected_email_hmac: str | None = None
    expected_phone_hmac: str | None = None

    if is_email_mode:
        if not is_valid_email(verif_raw):
            raise ApiError(
                status_code=404,
                code=ErrorCode.RESOURCE_NOT_FOUND,
                message="Không tìm thấy hồ sơ khớp mã hồ sơ và thông tin xác nhận.",
            )
        expected_email_hmac = runtime.blind_hasher.hash_email(verif_raw)
    else:
        digits = extract_phone_digits(verif_raw)
        if len(digits) < 4:
            raise ApiError(
                status_code=404,
                code=ErrorCode.RESOURCE_NOT_FOUND,
                message="Không tìm thấy hồ sơ khớp mã hồ sơ và thông tin xác nhận.",
            )
        expected_phone_hmac = runtime.blind_hasher.hash_phone_last4(code_norm, digits)

    with runtime.db.core_session() as core_sess:
        case_obj = core_sess.execute(
            select(Case).where(Case.case_code == code_norm)
        ).scalar_one_or_none()
        lead_obj = core_sess.execute(
            select(TriageLead).where(TriageLead.case_code == code_norm)
        ).scalar_one_or_none()

        if case_obj is None and lead_obj is None:
            raise ApiError(
                status_code=404,
                code=ErrorCode.RESOURCE_NOT_FOUND,
                message="Không tìm thấy hồ sơ khớp mã hồ sơ và thông tin xác nhận.",
            )

        pkg_code = (
            case_obj.package_code
            if case_obj is not None
            else lead_obj.recommended_package_code  # type: ignore[union-attr]
        )
        pkg = core_sess.get(ServicePackage, pkg_code)
        package_name = pkg.name_vi if pkg else pkg_code

    matched = False
    with runtime.db.pii_session() as pii_sess:
        stmt = select(PiiProfile)
        if case_obj is not None and lead_obj is not None:
            stmt = stmt.where(
                (PiiProfile.case_id == case_obj.id) | (PiiProfile.lead_id == lead_obj.id)
            )
        elif case_obj is not None:
            stmt = stmt.where(PiiProfile.case_id == case_obj.id)
        elif lead_obj is not None:
            stmt = stmt.where(PiiProfile.lead_id == lead_obj.id)

        profiles = pii_sess.execute(stmt).scalars().all()
        for prof in profiles:
            if prof.anonymized_at is not None:
                continue
            if is_email_mode:
                if (
                    expected_email_hmac
                    and prof.email_hmac
                    and hmac.compare_digest(prof.email_hmac, expected_email_hmac)
                ):
                    matched = True
                    break
            else:
                if (
                    expected_phone_hmac
                    and prof.phone_last4_hmac
                    and hmac.compare_digest(prof.phone_last4_hmac, expected_phone_hmac)
                ):
                    matched = True
                    break

    if not matched:
        raise ApiError(
            status_code=404,
            code=ErrorCode.RESOURCE_NOT_FOUND,
            message="Không tìm thấy hồ sơ khớp mã hồ sơ và thông tin xác nhận.",
        )

    if case_obj is not None:
        status_code = case_obj.current_status
        step_num = case_obj.step_number
        updated_at = case_obj.updated_at
    elif lead_obj is not None:
        status_code = lead_obj.status
        step_num = 0
        updated_at = lead_obj.updated_at
    else:
        raise ApiError(
            status_code=404,
            code=ErrorCode.RESOURCE_NOT_FOUND,
            message="Không tìm thấy hồ sơ khớp mã hồ sơ và thông tin xác nhận.",
        )

    return {
        "case_code": code_norm,
        "package_name": package_name,
        "current_step_number": step_num,
        "current_status": status_code,
        "current_status_label": CASE_STATUS_LABELS_VI.get(status_code, status_code),
        "last_updated_at": updated_at.isoformat(),
        "login_cta_hint": (
            "Đăng nhập Cổng Khách hàng để xem checklist chi tiết, tải tài liệu và quản lý quyền dữ liệu."
        ),
    }
