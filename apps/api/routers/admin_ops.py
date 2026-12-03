"""Group 7 — Internal Operations Portal M6 (6 Internal Roles RBAC + MFA Guard + WORM Audit).

QA Round 1 Hardening:
- EV-04 / IF-06 / EV-12: Strict precondition guards across Invoice, Refund (including case status
  recovery on REJECTED + CaseStepEvent), POA review (cannot re-approve POA_REVOKED, resets rep flag
  on POA_REVISION_REQUIRED), DSAR (blocks terminal mutations, revokes POAs on DELETE_ERASE), and
  ON_HOLD_MISSING_DOCS resumption (no step skipping/downgrading).
- EV-05 / EV-08 / EV-11: Whitespace stripping, realistic date bounds (no OverflowError), chronological
  base-salary ordering, strict email validation, target operator role validation.
- EV-06 / AUTH-02 / IF-02: Immediate session revocation on role/active change; block modifying
  CLIENT_OWNER accounts and block admin self-deactivation/self-demotion.
- RBAC-01: CASE_OPERATOR lead isolation + PII masking; SALES_ADVISOR R* scoping; hide Setlist &
  Checklists from FINANCE_ACCOUNTING.
- AUTH-10 / IF-07 / IF-09 / IF-11: Full DSAR session revocation + User email anonymization + DB-before-blob
  deletion ordering; hash-only refund_reason in WORM logs; update Guardrail 4 reminders on expiry edit.
"""

from __future__ import annotations

import json
import logging
import secrets
from datetime import UTC, date, datetime, timedelta
from typing import Any, Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select, update

from apps.api.errors import ApiError
from apps.api.routers.client_portal import compute_refund_policy, issue_signed_download_url
from apps.api.security.deps import (
    AppRuntime,
    AuthContext,
    decrypt_pii_profile,
    decrypt_user_email,
    get_runtime,
    require_rate_limit,
    require_roles,
)
from apps.api.security.passwords import hash_password, validate_password_strength
from apps.api.security.rbac import (
    AUDIT_READ_ROLES,
    CASE_STEP_UPDATE_ROLES,
    DSAR_REVIEW_ROLES,
    FINANCE_AUDIT_ACTIONS,
    INVOICE_CREATE_ROLES,
    LEAD_CONVERT_ROLES,
    LEAD_READ_ROLES,
    check_admin_document_access,
    is_poa_currently_valid,
)
from packages.database.models_audit import AuditLog, verify_audit_chain
from packages.database.models_core import (
    AcousticSetlist,
    BaseSalaryConfig,
    Case,
    CaseChecklist,
    CaseStepEvent,
    PowerOfAttorney,
    ReferenceRoyaltyEstimate,
    RenewalReminder,
    ServiceFeeInvoice,
    ServicePackage,
    TriageLead,
)
from packages.database.models_doc import Document
from packages.database.models_pii import DsarRequest, PiiProfile, User, UserSession
from packages.shared.constants import (
    C4_LEGAL_RESTRICTED_DOC_TYPES,
    CASE_STATUS_LABELS_VI,
    CASE_STATUS_STEP_MAP,
    INTERNAL_ROLES,
    LOCKED_DISCLAIMERS,
    MFA_ENFORCED_ROLES,
    POA_CHECKLIST_6_KEYS,
    STEP_NUMBER_TO_STATUS_MAP,
    VALID_CASE_TRANSITIONS,
    AuditAction,
    CaseStatus,
    DsarRequestType,
    DsarStatus,
    ErrorCode,
    InvoiceStatus,
    PoaStatus,
    Role,
)
from packages.shared.crypto import EnvelopeCipher, is_valid_email, mask_email, sha256_hex

logger = logging.getLogger("tuneright.admin_ops")
router = APIRouter(prefix="/api/v1/admin", tags=["Admin Ops Portal M6"])

_MIN_SALARY_DATE = date(2000, 1, 1)
_MIN_EXPIRY_DATE = date(2020, 1, 1)
_MAX_VALID_DATE = date(2100, 1, 1)


# ------------------------------------------------------------------------------
# Request Schemas (with strict whitespace stripping & realistic date/length bounds)
# ------------------------------------------------------------------------------


def _strip_or_none(v: Any) -> Any:
    if isinstance(v, str):
        s = v.strip()
        return s or None
    return v


def _strip_str(v: Any) -> Any:
    return v.strip() if isinstance(v, str) else v


class ConvertLeadRequest(BaseModel):
    package_code: Literal["PKG_BGM_YEARLY", "PKG_ACOUSTIC_SHOW"]
    assigned_operator_id: str | None = Field(default=None, max_length=36)
    public_note: str | None = Field(default=None, max_length=500)

    @field_validator("assigned_operator_id", "public_note", mode="before")
    @classmethod
    def _clean(cls, v: Any) -> Any:
        return _strip_or_none(v)


class UpdateCaseStepRequest(BaseModel):
    to_status: str | None = Field(default=None, max_length=40)
    is_representative_submission: bool | None = None
    license_expiry_date: date | None = None
    assigned_operator_id: str | None = Field(default=None, max_length=36)
    public_note: str | None = Field(default=None, max_length=1000)
    internal_note: str | None = Field(default=None, max_length=1000)

    @field_validator("to_status", "assigned_operator_id", "public_note", "internal_note", mode="before")
    @classmethod
    def _clean(cls, v: Any) -> Any:
        return _strip_or_none(v)

    @field_validator("license_expiry_date")
    @classmethod
    def _check_expiry_bounds(cls, v: date | None) -> date | None:
        if v is not None and not (_MIN_EXPIRY_DATE <= v <= _MAX_VALID_DATE):
            raise ValueError("Ngày hết hạn giấy phép phải nằm trong khoảng 2020-01-01 đến 2100-01-01.")
        return v


class ReviewPoaRequest(BaseModel):
    decision: Literal["POA_APPROVED", "POA_REVISION_REQUIRED", "POA_REVOKED"]
    legal_checklist_6: dict[str, bool] = Field(default_factory=dict)
    valid_from: date | None = None
    valid_until: date | None = None
    scope_summary: str | None = Field(default=None, max_length=1000)
    includes_royalty_payment: bool = False
    special_legal_exception_note: str | None = Field(default=None, max_length=500)
    review_note: str | None = Field(default=None, max_length=1000)

    @field_validator("scope_summary", "special_legal_exception_note", "review_note", mode="before")
    @classmethod
    def _clean(cls, v: Any) -> Any:
        return _strip_or_none(v)


class CreateInvoiceRequest(BaseModel):
    package_code: Literal["PKG_BGM_YEARLY", "PKG_ACOUSTIC_SHOW"]
    amount_vnd: int = Field(gt=0, le=50_000_000)
    description_note: str | None = Field(default=None, max_length=300)

    @field_validator("description_note", mode="before")
    @classmethod
    def _clean(cls, v: Any) -> Any:
        return _strip_or_none(v)


class ConfirmPaymentRequest(BaseModel):
    payment_method: Literal["BANK_TRANSFER_MANUAL", "VIETQR", "VNPAY"] = "BANK_TRANSFER_MANUAL"
    finance_note: str | None = Field(default=None, max_length=500)

    @field_validator("finance_note", mode="before")
    @classmethod
    def _clean(cls, v: Any) -> Any:
        return _strip_or_none(v)


class ProcessRefundRequest(BaseModel):
    decision: Literal["REFUNDED_100", "REFUNDED_PARTIAL", "REJECTED"]
    refund_amount_vnd: int | None = Field(default=None, ge=0)
    refund_reason: str = Field(min_length=5, max_length=500)

    @field_validator("refund_reason", mode="before")
    @classmethod
    def _clean(cls, v: Any) -> Any:
        return _strip_str(v)


class AddBaseSalaryRequest(BaseModel):
    amount_vnd: int = Field(gt=0, le=100_000_000)
    decree_ref: str = Field(min_length=3, max_length=120)
    effective_from: date

    @field_validator("decree_ref", mode="before")
    @classmethod
    def _clean(cls, v: Any) -> Any:
        return _strip_str(v)

    @field_validator("effective_from")
    @classmethod
    def _check_date_bounds(cls, v: date) -> date:
        if not (_MIN_SALARY_DATE <= v <= _MAX_VALID_DATE):
            raise ValueError("Ngày hiệu lực phải nằm trong khoảng 2000-01-01 đến 2100-01-01.")
        return v


class ProcessDsarRequest(BaseModel):
    stage: Literal["LEGAL_APPROVE", "FINANCE_CHECK", "EXECUTE", "REJECT"]
    note: str = Field(min_length=3, max_length=1000)

    @field_validator("note", mode="before")
    @classmethod
    def _clean(cls, v: Any) -> Any:
        return _strip_str(v)


class CreateInternalUserRequest(BaseModel):
    email: str = Field(min_length=5, max_length=160)
    password: str = Field(min_length=10, max_length=128)
    role: Literal[
        "ADMIN_COORDINATOR",
        "SALES_ADVISOR",
        "LEGAL_RISK",
        "FINANCE_ACCOUNTING",
        "CUSTOMER_CARE",
        "CASE_OPERATOR",
    ]

    @field_validator("email", mode="before")
    @classmethod
    def _clean(cls, v: Any) -> Any:
        return _strip_str(v)


class UpdateInternalUserRequest(BaseModel):
    role: (
        Literal[
            "ADMIN_COORDINATOR",
            "SALES_ADVISOR",
            "LEGAL_RISK",
            "FINANCE_ACCOUNTING",
            "CUSTOMER_CARE",
            "CASE_OPERATOR",
        ]
        | None
    ) = None
    is_active: bool | None = None


# ------------------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------------------


def _validate_operator_target(runtime: AppRuntime, operator_id: str) -> None:
    """Verify assigned_operator_id references an active CASE_OPERATOR user (RBAC-02 / EV-11)."""
    with runtime.db.pii_session() as pii_sess:
        target = pii_sess.get(User, operator_id)
        if target is None or not target.is_active or target.role != Role.CASE_OPERATOR.value:
            raise ApiError(
                status_code=400,
                code=ErrorCode.VALIDATION_ERROR,
                message="Nhân sự phân công phải là tài khoản Chuyên viên Vận hành (CASE_OPERATOR) đang hoạt động.",
            )


def _has_active_approved_poa(core_sess: Any, case_id: str) -> tuple[bool, ErrorCode | None]:
    poas = core_sess.execute(
        select(PowerOfAttorney)
        .where(PowerOfAttorney.case_id == case_id)
        .order_by(PowerOfAttorney.created_at.desc())
    ).scalars().all()
    if not poas:
        return False, ErrorCode.POA_NOT_APPROVED
    saw_expired = False
    for poa in poas:
        ok, err_code = is_poa_currently_valid(
            status=poa.status,
            valid_from=poa.valid_from,
            valid_until=poa.valid_until,
            revoked_at=poa.revoked_at,
        )
        if ok:
            return True, None
        if err_code == ErrorCode.POA_EXPIRED:
            saw_expired = True
    return False, (ErrorCode.POA_EXPIRED if saw_expired else ErrorCode.POA_NOT_APPROVED)


def _sync_renewal_reminders(core_sess: Any, case_obj: Case) -> list[dict[str, Any]]:
    """Guardrail 4: Create or update 30-day & 7-day renewal reminders on Step 5 / expiry updates (IF-11)."""
    if case_obj.package_code != "PKG_BGM_YEARLY" or case_obj.license_expiry_date is None:
        return []
    existing_by_days = {
        r.remind_before_days: r
        for r in core_sess.execute(
            select(RenewalReminder).where(RenewalReminder.case_id == case_obj.id)
        ).scalars().all()
    }
    touched: list[dict[str, Any]] = []
    for before_days in (30, 7):
        remind_date = case_obj.license_expiry_date - timedelta(days=before_days)
        existing = existing_by_days.get(before_days)
        if existing is None:
            rem = RenewalReminder(
                case_id=case_obj.id,
                remind_before_days=before_days,
                remind_on_date=remind_date,
                status="SCHEDULED",
            )
            core_sess.add(rem)
            touched.append(
                {"remind_before_days": before_days, "remind_on_date": remind_date.isoformat()}
            )
        elif existing.status == "SCHEDULED" and existing.remind_on_date != remind_date:
            existing.remind_on_date = remind_date
            core_sess.add(existing)
            touched.append(
                {"remind_before_days": before_days, "remind_on_date": remind_date.isoformat()}
            )
    return touched


# ------------------------------------------------------------------------------
# 1. Leads Management (FORBIDS FINANCE_ACCOUNTING; Horizontal Scoping for Ops/Sales — RBAC-01)
# ------------------------------------------------------------------------------


@router.get(
    "/leads",
    dependencies=[Depends(require_rate_limit("admin_leads_list", 60, 60))],
)
def admin_list_leads(
    ctx: AuthContext = Depends(require_roles(*LEAD_READ_ROLES)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    masked = ctx.user.role in (Role.CUSTOMER_CARE.value, Role.CASE_OPERATOR.value)
    with runtime.db.core_session() as core_sess:
        stmt = select(TriageLead).order_by(TriageLead.created_at.desc())

        if ctx.user.role == Role.CASE_OPERATOR.value:
            # RBAC-01: CASE_OPERATOR only sees leads linked to their OWN assigned cases
            assigned_lead_ids = [
                c.lead_id
                for c in core_sess.execute(
                    select(Case).where(Case.assigned_operator_id == ctx.user.id)
                ).scalars().all()
                if c.lead_id
            ]
            if not assigned_lead_ids:
                leads = []
            else:
                leads = core_sess.execute(
                    stmt.where(TriageLead.id.in_(assigned_lead_ids))
                ).scalars().all()
        elif ctx.user.role == Role.SALES_ADVISOR.value:
            # RBAC-01: SALES_ADVISOR sees unassigned leads or leads assigned to themselves
            leads = core_sess.execute(
                stmt.where(
                    (TriageLead.assigned_sales_id.is_(None))
                    | (TriageLead.assigned_sales_id == ctx.user.id)
                )
            ).scalars().all()
        else:
            leads = core_sess.execute(stmt).scalars().all()

    lead_ids = [ld.id for ld in leads]
    prof_by_lead: dict[str, PiiProfile] = {}
    if lead_ids:
        with runtime.db.pii_session() as pii_sess:
            profs = pii_sess.execute(
                select(PiiProfile).where(PiiProfile.lead_id.in_(lead_ids))
            ).scalars().all()
            prof_by_lead = {p.lead_id: p for p in profs if p.lead_id}

    return {
        "viewer_role": ctx.user.role,
        "pii_masked": masked,
        "leads": [
            {
                "id": ld.id,
                "case_code": ld.case_code,
                "venue_type": ld.venue_type,
                "region_code": ld.region_code,
                "district_city": ld.district_city,
                "area_sqm": ld.area_sqm,
                "usage_modes": ld.usage_modes_json,
                "recommended_package_code": ld.recommended_package_code,
                "status": ld.status,
                "assigned_sales_id": ld.assigned_sales_id,
                "contact_profile": decrypt_pii_profile(
                    prof_by_lead.get(ld.id), runtime.kms, masked=masked
                ),
                "created_at": ld.created_at.isoformat(),
            }
            for ld in leads
        ],
    }


@router.post(
    "/leads/{lead_id}/convert-to-case",
    status_code=201,
    dependencies=[Depends(require_rate_limit("admin_lead_convert", 30, 60))],
)
def admin_convert_lead_to_case(
    lead_id: str,
    payload: ConvertLeadRequest,
    ctx: AuthContext = Depends(require_roles(*LEAD_CONVERT_ROLES, check_csrf=True)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    if payload.assigned_operator_id is not None:
        _validate_operator_target(runtime, payload.assigned_operator_id)

    with runtime.db.core_session() as core_sess:
        lead = core_sess.get(TriageLead, lead_id)
        if lead is None:
            raise ApiError(
                status_code=404,
                code=ErrorCode.RESOURCE_NOT_FOUND,
                message="Không tìm thấy yêu cầu sàng lọc (Lead).",
            )
        if (
            ctx.user.role == Role.SALES_ADVISOR.value
            and lead.assigned_sales_id is not None
            and lead.assigned_sales_id != ctx.user.id
        ):
            raise ApiError(
                status_code=403,
                code=ErrorCode.RBAC_FORBIDDEN,
                message="Chuyên viên Kinh doanh chỉ được chuyển đổi Lead được giao cho mình.",
            )

        existing_case = core_sess.execute(
            select(Case).where(Case.lead_id == lead.id)
        ).scalar_one_or_none()
        if existing_case is not None:
            raise ApiError(
                status_code=409,
                code=ErrorCode.INVALID_STATE_TRANSITION,
                message="Yêu cầu sàng lọc này đã được chuyển đổi thành hồ sơ dịch vụ.",
            )

        case_obj = Case(
            case_code=lead.case_code,
            lead_id=lead.id,
            owner_user_id=lead.owner_user_id,
            package_code=payload.package_code,
            current_status=CaseStatus.STEP_1_RECEIVED.value,
            step_number=1,
            is_representative_submission=False,
            assigned_sales_id=(
                ctx.user.id if ctx.user.role == Role.SALES_ADVISOR.value else lead.assigned_sales_id
            ),
            assigned_operator_id=payload.assigned_operator_id,
        )
        core_sess.add(case_obj)
        core_sess.flush()

        lead.status = "CONVERTED_TO_CASE"
        core_sess.add(lead)

        core_sess.add(
            CaseStepEvent(
                case_id=case_obj.id,
                from_status=CaseStatus.SCREENING_SUBMITTED.value,
                to_status=CaseStatus.STEP_1_RECEIVED.value,
                actor_user_id=ctx.user.id,
                actor_role=ctx.user.role,
                public_note=payload.public_note
                or "Hồ sơ đã được tiếp nhận chính thức ở Bước 1 theo gói dịch vụ đã chọn.",
            )
        )

        for item in lead.checklist_json or []:
            core_sess.add(
                CaseChecklist(
                    case_id=case_obj.id,
                    item_code=str(item.get("item_code", "DOC_OTHER")),
                    title_vi=str(item.get("title_vi", "Tài liệu hồ sơ")),
                    is_required=bool(item.get("is_required", True)),
                    status="PENDING",
                )
            )

        lead_ests = core_sess.execute(
            select(ReferenceRoyaltyEstimate).where(ReferenceRoyaltyEstimate.lead_id == lead.id)
        ).scalars().all()
        for est in lead_ests:
            est.case_id = case_obj.id
            core_sess.add(est)

        core_sess.commit()
        case_id = case_obj.id
        case_code = case_obj.case_code

    # Link PII profile to new case_id (idempotent & repairable on detail read — IF-07)
    try:
        with runtime.db.pii_session() as pii_sess:
            prof = pii_sess.execute(
                select(PiiProfile).where(PiiProfile.lead_id == lead_id)
            ).scalar_one_or_none()
            if prof is not None:
                prof.case_id = case_id
                pii_sess.add(prof)
                pii_sess.commit()
    except Exception:
        logger.exception("Failed linking PiiProfile for lead_id=%s case_id=%s", lead_id, case_id)

    with runtime.db.audit_session() as audit_sess:
        runtime.audit_writer.append(
            audit_sess,
            actor_id=ctx.user.id,
            actor_role=ctx.user.role,
            action=AuditAction.CASE_CREATED.value,
            resource_type="case",
            resource_id=case_id,
            case_id=case_id,
            outcome="SUCCESS",
            ip_hash=ctx.ip_hash,
            metadata={"lead_id": lead_id, "package_code": payload.package_code},
        )

    return {
        "case_id": case_id,
        "case_code": case_code,
        "package_code": payload.package_code,
        "current_status": CaseStatus.STEP_1_RECEIVED.value,
        "step_number": 1,
    }


# ------------------------------------------------------------------------------
# 2. Cases Management & 5-Step State Machine (Guardrails 1 & 4 + RBAC-01)
# ------------------------------------------------------------------------------


@router.get(
    "/cases",
    dependencies=[Depends(require_rate_limit("admin_cases_list", 60, 60))],
)
def admin_list_cases(
    ctx: AuthContext = Depends(require_roles(*INTERNAL_ROLES)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    with runtime.db.core_session() as core_sess:
        stmt = select(Case).order_by(Case.updated_at.desc())
        if ctx.user.role == Role.CASE_OPERATOR.value:
            stmt = stmt.where(Case.assigned_operator_id == ctx.user.id)
        elif ctx.user.role == Role.SALES_ADVISOR.value:
            stmt = stmt.where(
                (Case.assigned_sales_id.is_(None)) | (Case.assigned_sales_id == ctx.user.id)
            )
        cases = core_sess.execute(stmt).scalars().all()
        pkgs = {
            p.code: p.name_vi
            for p in core_sess.execute(select(ServicePackage)).scalars().all()
        }

    return {
        "viewer_role": ctx.user.role,
        "cases": [
            {
                "id": c.id,
                "case_code": c.case_code,
                "package_code": c.package_code,
                "package_name": pkgs.get(c.package_code, c.package_code),
                "current_status": c.current_status,
                "current_status_label": CASE_STATUS_LABELS_VI.get(c.current_status, c.current_status),
                "step_number": c.step_number,
                "is_representative_submission": c.is_representative_submission,
                "assigned_sales_id": c.assigned_sales_id,
                "assigned_operator_id": c.assigned_operator_id,
                "license_expiry_date": c.license_expiry_date.isoformat()
                if c.license_expiry_date
                else None,
                "updated_at": c.updated_at.isoformat(),
            }
            for c in cases
        ],
    }


@router.get(
    "/cases/{case_id}",
    dependencies=[Depends(require_rate_limit("admin_case_detail", 60, 60))],
)
def admin_get_case_detail(
    case_id: str,
    ctx: AuthContext = Depends(require_roles(*INTERNAL_ROLES)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    with runtime.db.core_session() as core_sess:
        case_obj = core_sess.get(Case, case_id)
        if case_obj is None:
            raise ApiError(
                status_code=404,
                code=ErrorCode.RESOURCE_NOT_FOUND,
                message="Không tìm thấy hồ sơ dịch vụ.",
            )
        # SEC-05: CASE_OPERATOR strictly limited to assigned cases
        if (
            ctx.user.role == Role.CASE_OPERATOR.value
            and case_obj.assigned_operator_id != ctx.user.id
        ):
            with runtime.db.audit_session() as audit_sess:
                runtime.audit_writer.append(
                    audit_sess,
                    actor_id=ctx.user.id,
                    actor_role=ctx.user.role,
                    action=AuditAction.RBAC_ACCESS_DENIED.value,
                    resource_type="case",
                    resource_id=case_id,
                    case_id=case_id,
                    outcome="DENIED",
                    ip_hash=ctx.ip_hash,
                    metadata={"reason": "case_operator_not_assigned"},
                )
            raise ApiError(
                status_code=403,
                code=ErrorCode.RBAC_FORBIDDEN,
                message="Chuyên viên Vận hành chỉ được xem hồ sơ được phân công trực tiếp.",
            )
        # RBAC-01: SALES_ADVISOR strictly limited to own or unassigned cases
        if (
            ctx.user.role == Role.SALES_ADVISOR.value
            and case_obj.assigned_sales_id is not None
            and case_obj.assigned_sales_id != ctx.user.id
        ):
            with runtime.db.audit_session() as audit_sess:
                runtime.audit_writer.append(
                    audit_sess,
                    actor_id=ctx.user.id,
                    actor_role=ctx.user.role,
                    action=AuditAction.RBAC_ACCESS_DENIED.value,
                    resource_type="case",
                    resource_id=case_id,
                    case_id=case_id,
                    outcome="DENIED",
                    ip_hash=ctx.ip_hash,
                    metadata={"reason": "sales_advisor_not_assigned"},
                )
            raise ApiError(
                status_code=403,
                code=ErrorCode.RBAC_FORBIDDEN,
                message="Chuyên viên Kinh doanh chỉ được xem hồ sơ thuộc phạm vi phụ trách của mình.",
            )

        events = core_sess.execute(
            select(CaseStepEvent)
            .where(CaseStepEvent.case_id == case_id)
            .order_by(CaseStepEvent.created_at.asc())
        ).scalars().all()
        # RBAC-01: PRD Section 3.2 denies Setlist & Checklists to FINANCE_ACCOUNTING
        is_finance = ctx.user.role == Role.FINANCE_ACCOUNTING.value
        checklists = (
            []
            if is_finance
            else core_sess.execute(
                select(CaseChecklist).where(CaseChecklist.case_id == case_id)
            ).scalars().all()
        )
        setlist = (
            []
            if is_finance
            else core_sess.execute(
                select(AcousticSetlist).where(AcousticSetlist.case_id == case_id)
            ).scalars().all()
        )
        poas = core_sess.execute(
            select(PowerOfAttorney)
            .where(PowerOfAttorney.case_id == case_id)
            .order_by(PowerOfAttorney.created_at.desc())
        ).scalars().all()
        invoices = core_sess.execute(
            select(ServiceFeeInvoice)
            .where(ServiceFeeInvoice.case_id == case_id)
            .order_by(ServiceFeeInvoice.created_at.desc())
        ).scalars().all()
        reminders = core_sess.execute(
            select(RenewalReminder)
            .where(RenewalReminder.case_id == case_id)
            .order_by(RenewalReminder.remind_on_date.asc())
        ).scalars().all()
        has_valid_poa, _ = _has_active_approved_poa(core_sess, case_id)

    # PII visibility according to RBAC R-Mask rule (with lead_id fallback repair — IF-07)
    pii_masked = ctx.user.role in (Role.FINANCE_ACCOUNTING.value, Role.CUSTOMER_CARE.value)
    with runtime.db.pii_session() as pii_sess:
        prof = pii_sess.execute(
            select(PiiProfile).where(PiiProfile.case_id == case_id).limit(1)
        ).scalar_one_or_none()
        if prof is None and case_obj.lead_id:
            prof = pii_sess.execute(
                select(PiiProfile).where(PiiProfile.lead_id == case_obj.lead_id).limit(1)
            ).scalar_one_or_none()

    # Document metadata filtered strictly by role classification (Threat T-06 / SEC-04)
    visible_docs: list[dict[str, Any]] = []
    with runtime.db.doc_session() as doc_sess:
        docs = doc_sess.execute(
            select(Document)
            .where(Document.case_id == case_id, Document.deleted_at.is_(None))
            .order_by(Document.created_at.desc())
        ).scalars().all()
        for d in docs:
            allowed, _, _ = check_admin_document_access(
                actor_role=ctx.user.role,
                actor_user_id=ctx.user.id,
                doc_type=d.doc_type,
                case_assigned_operator_id=case_obj.assigned_operator_id,
                has_active_approved_poa=has_valid_poa,
            )
            if allowed:
                visible_docs.append(
                    {
                        "id": d.id,
                        "doc_type": d.doc_type,
                        "classification": d.classification,
                        "mime_type": d.mime_type,
                        "size_bytes": d.size_bytes,
                        "created_at": d.created_at.isoformat(),
                    }
                )

    return {
        "case": {
            "id": case_obj.id,
            "case_code": case_obj.case_code,
            "package_code": case_obj.package_code,
            "current_status": case_obj.current_status,
            "current_status_label": CASE_STATUS_LABELS_VI.get(
                case_obj.current_status, case_obj.current_status
            ),
            "step_number": case_obj.step_number,
            "is_representative_submission": case_obj.is_representative_submission,
            "representative_submission_unlocked": has_valid_poa,
            "assigned_sales_id": case_obj.assigned_sales_id,
            "assigned_operator_id": case_obj.assigned_operator_id,
            "license_expiry_date": case_obj.license_expiry_date.isoformat()
            if case_obj.license_expiry_date
            else None,
        },
        "contact_profile": decrypt_pii_profile(prof, runtime.kms, masked=pii_masked),
        "step_events": [
            {
                "id": ev.id,
                "from_status": ev.from_status,
                "to_status": ev.to_status,
                "actor_role": ev.actor_role,
                "public_note": ev.public_note,
                "internal_note": ev.internal_note,
                "created_at": ev.created_at.isoformat(),
            }
            for ev in events
        ],
        "checklists": [
            {
                "id": ch.id,
                "item_code": ch.item_code,
                "title_vi": ch.title_vi,
                "status": ch.status,
            }
            for ch in checklists
        ],
        "acoustic_setlist": [
            {
                "id": s.id,
                "song_title": s.song_title,
                "composer_author": s.composer_author,
                "duration_seconds": s.duration_seconds,
                "performance_date": s.performance_date.isoformat() if s.performance_date else None,
            }
            for s in setlist
        ],
        "documents": visible_docs,
        "power_of_attorneys": [
            {
                "id": p.id,
                "document_id": (
                    p.document_id
                    if ctx.user.role in (Role.LEGAL_RISK.value, Role.ADMIN_COORDINATOR.value)
                    else None
                ),
                "status": p.status,
                "scope_summary": p.scope_summary,
                "valid_from": p.valid_from.isoformat() if p.valid_from else None,
                "valid_until": p.valid_until.isoformat() if p.valid_until else None,
                "revoked_at": p.revoked_at.isoformat() if p.revoked_at else None,
            }
            for p in poas
        ],
        "service_fee_invoices": [
            {
                "id": inv.id,
                "invoice_code": inv.invoice_code,
                "amount_vnd": inv.amount_vnd,
                "status": inv.status,
                "payment_method": inv.payment_method,
                "refund_policy_tier": inv.refund_policy_tier,
                "refund_amount_vnd": inv.refund_amount_vnd,
                "disclaimer_code": inv.disclaimer_code,
            }
            for inv in invoices
        ],
        "renewal_reminders": [
            {
                "id": r.id,
                "remind_before_days": r.remind_before_days,
                "remind_on_date": r.remind_on_date.isoformat(),
                "status": r.status,
            }
            for r in reminders
        ],
    }


@router.patch(
    "/cases/{case_id}/step",
    dependencies=[Depends(require_rate_limit("admin_case_step", 30, 60))],
)
def admin_update_case_step(
    case_id: str,
    payload: UpdateCaseStepRequest,
    ctx: AuthContext = Depends(require_roles(*CASE_STEP_UPDATE_ROLES, check_csrf=True)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    """Enforces State Machine, ON_HOLD step integrity (IF-06), Operator Ownership (SEC-05),
    Guardrail 1 (POA lock), and Guardrail 4 (Renewal reminders create/update)."""
    if payload.assigned_operator_id is not None and ctx.user.role == Role.ADMIN_COORDINATOR.value:
        _validate_operator_target(runtime, payload.assigned_operator_id)

    with runtime.db.core_session() as core_sess:
        case_obj = core_sess.get(Case, case_id)
        if case_obj is None:
            raise ApiError(
                status_code=404,
                code=ErrorCode.RESOURCE_NOT_FOUND,
                message="Không tìm thấy hồ sơ dịch vụ.",
            )

        if (
            ctx.user.role == Role.CASE_OPERATOR.value
            and case_obj.assigned_operator_id != ctx.user.id
        ):
            with runtime.db.audit_session() as audit_sess:
                runtime.audit_writer.append(
                    audit_sess,
                    actor_id=ctx.user.id,
                    actor_role=ctx.user.role,
                    action=AuditAction.RBAC_ACCESS_DENIED.value,
                    resource_type="case",
                    resource_id=case_id,
                    case_id=case_id,
                    outcome="DENIED",
                    ip_hash=ctx.ip_hash,
                    metadata={"reason": "operator_cannot_modify_unassigned_case"},
                )
            raise ApiError(
                status_code=403,
                code=ErrorCode.RBAC_FORBIDDEN,
                message="Chuyên viên Vận hành chỉ được cập nhật hồ sơ được phân công cho mình.",
            )

        from_status = case_obj.current_status
        target_status = payload.to_status or from_status

        if target_status != from_status:
            allowed_next = VALID_CASE_TRANSITIONS.get(from_status, frozenset())
            if target_status not in allowed_next:
                raise ApiError(
                    status_code=409,
                    code=ErrorCode.INVALID_STATE_TRANSITION,
                    message=f"Không thể chuyển trạng thái hồ sơ từ {from_status} sang {target_status}.",
                )
            # IF-06: Resuming from ON_HOLD_MISSING_DOCS MUST return strictly to the saved step_number
            if (
                from_status == CaseStatus.ON_HOLD_MISSING_DOCS.value
                and target_status in STEP_NUMBER_TO_STATUS_MAP.values()
            ):
                expected_resume_status = STEP_NUMBER_TO_STATUS_MAP.get(case_obj.step_number)
                if expected_resume_status is not None and target_status != expected_resume_status:
                    raise ApiError(
                        status_code=409,
                        code=ErrorCode.INVALID_STATE_TRANSITION,
                        message=(
                            f"Khi mở lại từ trạng thái tạm dừng, hồ sơ phải quay đúng về bước trước khi tạm dừng ({expected_resume_status}), "
                            "không được bỏ bước hoặc hạ bước."
                        ),
                    )

        # Guardrail 1 (HARD LOCK — BLDS 2015): representative submission requires valid APPROVED POA
        effective_rep = (
            payload.is_representative_submission
            if payload.is_representative_submission is not None
            else case_obj.is_representative_submission
        )
        if effective_rep is True:
            poa_valid, poa_err = _has_active_approved_poa(core_sess, case_obj.id)
            if not poa_valid:
                err_code = poa_err or ErrorCode.POA_NOT_APPROVED
                with runtime.db.audit_session() as audit_sess:
                    runtime.audit_writer.append(
                        audit_sess,
                        actor_id=ctx.user.id,
                        actor_role=ctx.user.role,
                        action=AuditAction.CASE_STEP_CHANGED.value,
                        resource_type="case",
                        resource_id=case_obj.id,
                        case_id=case_obj.id,
                        outcome="DENIED",
                        ip_hash=ctx.ip_hash,
                        metadata={"blocked_by": "GUARDRAIL_1", "error_code": err_code.value},
                    )
                raise ApiError(
                    status_code=409,
                    code=err_code,
                    message=(
                        "Giấy ủy quyền đã hết hạn hiệu lực — không thể đại diện nộp thay theo BLDS 2015."
                        if err_code == ErrorCode.POA_EXPIRED
                        else "Không thể kích hoạt đại diện nộp hồ sơ khi chưa có Giấy ủy quyền hợp lệ được Bộ phận Pháp lý phê duyệt."
                    ),
                )

        if payload.assigned_operator_id is not None and ctx.user.role == Role.ADMIN_COORDINATOR.value:
            case_obj.assigned_operator_id = payload.assigned_operator_id

        if payload.license_expiry_date is not None:
            case_obj.license_expiry_date = payload.license_expiry_date

        case_obj.current_status = target_status
        if target_status in CASE_STATUS_STEP_MAP and CASE_STATUS_STEP_MAP[target_status] > 0:
            case_obj.step_number = CASE_STATUS_STEP_MAP[target_status]
        case_obj.is_representative_submission = effective_rep
        core_sess.add(case_obj)

        core_sess.add(
            CaseStepEvent(
                case_id=case_obj.id,
                from_status=from_status,
                to_status=target_status,
                actor_user_id=ctx.user.id,
                actor_role=ctx.user.role,
                public_note=payload.public_note,
                internal_note=payload.internal_note,
            )
        )

        # Guardrail 4: Auto-create or sync 30d & 7d renewal reminders on Step 5 / Renewal Tracking (IF-11)
        synced_reminders: list[dict[str, Any]] = []
        if target_status in (
            CaseStatus.STEP_5_HANDOVER.value,
            CaseStatus.RENEWAL_TRACKING.value,
        ):
            synced_reminders = _sync_renewal_reminders(core_sess, case_obj)

        core_sess.commit()

    with runtime.db.audit_session() as audit_sess:
        runtime.audit_writer.append(
            audit_sess,
            actor_id=ctx.user.id,
            actor_role=ctx.user.role,
            action=AuditAction.CASE_STEP_CHANGED.value,
            resource_type="case",
            resource_id=case_id,
            case_id=case_id,
            outcome="SUCCESS",
            ip_hash=ctx.ip_hash,
            metadata={
                "from_status": from_status,
                "to_status": target_status,
                "is_representative_submission": effective_rep,
                "reminders_created": len(synced_reminders),
            },
        )

    return {
        "case_id": case_id,
        "from_status": from_status,
        "current_status": target_status,
        "step_number": case_obj.step_number,
        "is_representative_submission": effective_rep,
        "renewal_reminders_created": synced_reminders,
    }


# ------------------------------------------------------------------------------
# 3. POA Legal Review (ONLY LEGAL_RISK + MFA — 6 Criteria BLDS 2015)
# ------------------------------------------------------------------------------


@router.get(
    "/poa/pending",
    dependencies=[Depends(require_rate_limit("admin_poa_pending", 60, 60))],
)
def admin_list_pending_poas(
    ctx: AuthContext = Depends(require_roles(Role.LEGAL_RISK.value)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    with runtime.db.core_session() as core_sess:
        poas = core_sess.execute(
            select(PowerOfAttorney)
            .where(PowerOfAttorney.status == PoaStatus.POA_PENDING_REVIEW.value)
            .order_by(PowerOfAttorney.created_at.asc())
        ).scalars().all()
        case_ids = [p.case_id for p in poas]
        cases_map = (
            {
                c.id: c
                for c in core_sess.execute(select(Case).where(Case.id.in_(case_ids))).scalars().all()
            }
            if case_ids
            else {}
        )

    return {
        "pending_poas": [
            {
                "id": p.id,
                "case_id": p.case_id,
                "case_code": cases_map[p.case_id].case_code if p.case_id in cases_map else None,
                "document_id": p.document_id,
                "status": p.status,
                "scope_summary": p.scope_summary,
                "includes_royalty_payment": p.includes_royalty_payment,
                "valid_from": p.valid_from.isoformat() if p.valid_from else None,
                "valid_until": p.valid_until.isoformat() if p.valid_until else None,
                "created_at": p.created_at.isoformat(),
            }
            for p in poas
        ],
        "required_checklist_6_keys": list(POA_CHECKLIST_6_KEYS),
    }


@router.post(
    "/poa/{poa_id}/review",
    dependencies=[Depends(require_rate_limit("admin_poa_review", 30, 60))],
)
def admin_review_poa(
    poa_id: str,
    payload: ReviewPoaRequest,
    ctx: AuthContext = Depends(require_roles(Role.LEGAL_RISK.value, check_csrf=True)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    now = datetime.now(UTC)
    with runtime.db.core_session() as core_sess:
        poa = core_sess.get(PowerOfAttorney, poa_id)
        if poa is None:
            raise ApiError(
                status_code=404,
                code=ErrorCode.RESOURCE_NOT_FOUND,
                message="Không tìm thấy hồ sơ Giấy ủy quyền.",
            )
        # EV-12 / IF-06: Terminal POA_REVOKED cannot be re-approved or modified
        if poa.status == PoaStatus.POA_REVOKED.value or poa.revoked_at is not None:
            raise ApiError(
                status_code=409,
                code=ErrorCode.INVALID_STATE_TRANSITION,
                message="Giấy ủy quyền đã bị thu hồi (POA_REVOKED) và không thể thẩm định lại. Chủ quán cần tải lên bản ủy quyền mới.",
            )

        case_obj = core_sess.get(Case, poa.case_id)

        if payload.decision == PoaStatus.POA_APPROVED.value:
            missing_criteria = [
                k for k in POA_CHECKLIST_6_KEYS if payload.legal_checklist_6.get(k) is not True
            ]
            if missing_criteria:
                raise ApiError(
                    status_code=400,
                    code=ErrorCode.VALIDATION_ERROR,
                    message="Phê duyệt Giấy ủy quyền bắt buộc xác nhận đạt đủ 6/6 tiêu chí BLDS 2015.",
                    details=[{"field": k, "reason": "Must be true"} for k in missing_criteria],
                )
            v_from = payload.valid_from or poa.valid_from
            v_until = payload.valid_until or poa.valid_until
            if v_from is None or v_until is None or v_from > v_until:
                raise ApiError(
                    status_code=400,
                    code=ErrorCode.VALIDATION_ERROR,
                    message="Vui lòng nhập đầy đủ ngày hiệu lực và ngày hết hạn hợp lệ (valid_from <= valid_until).",
                )
            if v_until <= date.today():
                raise ApiError(
                    status_code=409,
                    code=ErrorCode.POA_EXPIRED,
                    message="Không thể phê duyệt Giấy ủy quyền có ngày hết hạn không lớn hơn ngày hiện tại.",
                )
            if payload.includes_royalty_payment and not payload.special_legal_exception_note:
                raise ApiError(
                    status_code=400,
                    code=ErrorCode.VALIDATION_ERROR,
                    message=(
                        "Nguyên tắc tách bạch dòng tiền: Không phê duyệt Giấy ủy quyền có điều khoản thu hộ tiền bản quyền "
                        "nếu không có ghi chú thẩm định pháp lý đặc biệt."
                    ),
                )

            poa.valid_from = v_from
            poa.valid_until = v_until
            poa.includes_royalty_payment = payload.includes_royalty_payment
            poa.legal_checklist_6_json = {k: True for k in POA_CHECKLIST_6_KEYS}
            if payload.scope_summary:
                poa.scope_summary = payload.scope_summary
            poa.status = PoaStatus.POA_APPROVED.value
            audit_action = AuditAction.POA_APPROVED.value
        elif payload.decision == PoaStatus.POA_REVOKED.value:
            poa.status = PoaStatus.POA_REVOKED.value
            poa.revoked_at = now
            if case_obj is not None:
                case_obj.is_representative_submission = False
                core_sess.add(case_obj)
            audit_action = AuditAction.POA_REVOKED.value
        else:
            poa.status = PoaStatus.POA_REVISION_REQUIRED.value
            poa.legal_checklist_6_json = dict(payload.legal_checklist_6)
            # IF-06: Disable representative submission if POA is sent back for revision
            if case_obj is not None:
                case_obj.is_representative_submission = False
                core_sess.add(case_obj)
            audit_action = AuditAction.POA_REJECTED.value

        poa.review_note = payload.review_note
        poa.reviewed_by_legal_id = ctx.user.id
        poa.reviewed_at = now
        core_sess.add(poa)
        core_sess.commit()
        case_id = poa.case_id

    with runtime.db.audit_session() as audit_sess:
        runtime.audit_writer.append(
            audit_sess,
            actor_id=ctx.user.id,
            actor_role=ctx.user.role,
            action=audit_action,
            resource_type="power_of_attorney",
            resource_id=poa_id,
            case_id=case_id,
            outcome="SUCCESS",
            ip_hash=ctx.ip_hash,
            metadata={"decision": payload.decision},
        )

    return {
        "poa_id": poa_id,
        "case_id": case_id,
        "status": poa.status,
        "valid_from": poa.valid_from.isoformat() if poa.valid_from else None,
        "valid_until": poa.valid_until.isoformat() if poa.valid_until else None,
        "reviewed_at": now.isoformat(),
    }


# ------------------------------------------------------------------------------
# 4. C4 Document Signed URL for Internal Roles (Strict Classification Guard — SEC-04)
# ------------------------------------------------------------------------------


@router.get(
    "/documents/{doc_id}/download-url",
    dependencies=[Depends(require_rate_limit("admin_doc_signed_url", 30, 60))],
)
def admin_get_document_download_url(
    doc_id: str,
    ctx: AuthContext = Depends(require_roles(*INTERNAL_ROLES)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    with runtime.db.doc_session() as doc_sess:
        doc = doc_sess.get(Document, doc_id)
        if doc is None or doc.deleted_at is not None:
            raise ApiError(
                status_code=404,
                code=ErrorCode.RESOURCE_NOT_FOUND,
                message="Không tìm thấy tài liệu yêu cầu.",
            )

    with runtime.db.core_session() as core_sess:
        case_obj = core_sess.get(Case, doc.case_id)
        assigned_op_id = case_obj.assigned_operator_id if case_obj else None
        has_valid_poa, _ = _has_active_approved_poa(core_sess, doc.case_id)

    allowed, err_code, err_msg = check_admin_document_access(
        actor_role=ctx.user.role,
        actor_user_id=ctx.user.id,
        doc_type=doc.doc_type,
        case_assigned_operator_id=assigned_op_id,
        has_active_approved_poa=has_valid_poa,
    )
    if not allowed:
        with runtime.db.audit_session() as audit_sess:
            runtime.audit_writer.append(
                audit_sess,
                actor_id=ctx.user.id,
                actor_role=ctx.user.role,
                action=AuditAction.RBAC_ACCESS_DENIED.value,
                resource_type="document",
                resource_id=doc_id,
                case_id=doc.case_id,
                outcome="DENIED",
                ip_hash=ctx.ip_hash,
                metadata={
                    "doc_type": doc.doc_type,
                    "error_code": (err_code or ErrorCode.DOCUMENT_CLASSIFICATION_FORBIDDEN).value,
                },
            )
        raise ApiError(
            status_code=403,
            code=err_code or ErrorCode.DOCUMENT_CLASSIFICATION_FORBIDDEN,
            message=err_msg,
        )

    return issue_signed_download_url(
        runtime=runtime,
        doc=doc,
        issued_to_user_id=ctx.user.id,
        actor_role=ctx.user.role,
        ip_hash=ctx.ip_hash,
    )


# ------------------------------------------------------------------------------
# 5. Service Fee Invoices & Refunds (Guardrails 2 & 3 + EV-04 / IF-06 / RBAC-01)
# ------------------------------------------------------------------------------


@router.post(
    "/cases/{case_id}/invoices",
    status_code=201,
    dependencies=[Depends(require_rate_limit("admin_invoice_create", 30, 60))],
)
def admin_create_service_fee_invoice(
    case_id: str,
    payload: CreateInvoiceRequest,
    ctx: AuthContext = Depends(require_roles(*INVOICE_CREATE_ROLES, check_csrf=True)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    note_lower = (payload.description_note or "").lower()
    if any(
        forbidden in note_lower
        for forbidden in ("tiền bản quyền trọn gói", "royalty", "thu hộ bản quyền")
    ):
        raise ApiError(
            status_code=400,
            code=ErrorCode.VALIDATION_ERROR,
            message="Phiếu thu chỉ được lập cho phí dịch vụ hỗ trợ quy trình TuneRight, nghiêm cấm gộp tiền bản quyền.",
        )

    with runtime.db.core_session() as core_sess:
        case_obj = core_sess.get(Case, case_id)
        if case_obj is None:
            raise ApiError(
                status_code=404,
                code=ErrorCode.RESOURCE_NOT_FOUND,
                message="Không tìm thấy hồ sơ dịch vụ.",
            )
        # RBAC-01: SALES_ADVISOR only creates invoices for assigned or unassigned cases
        if (
            ctx.user.role == Role.SALES_ADVISOR.value
            and case_obj.assigned_sales_id is not None
            and case_obj.assigned_sales_id != ctx.user.id
        ):
            raise ApiError(
                status_code=403,
                code=ErrorCode.RBAC_FORBIDDEN,
                message="Chuyên viên Kinh doanh chỉ được đề xuất phiếu phí cho hồ sơ mình phụ trách.",
            )

        inv_code = f"INV-{case_obj.case_code}-{secrets.token_hex(2).upper()}"
        inv = ServiceFeeInvoice(
            invoice_code=inv_code,
            case_id=case_obj.id,
            package_code=payload.package_code,
            amount_vnd=payload.amount_vnd,
            status=InvoiceStatus.UNPAID.value,
            disclaimer_code="DISC_INVOICE",
        )
        core_sess.add(inv)
        core_sess.commit()
        core_sess.refresh(inv)

    with runtime.db.audit_session() as audit_sess:
        runtime.audit_writer.append(
            audit_sess,
            actor_id=ctx.user.id,
            actor_role=ctx.user.role,
            action=AuditAction.INVOICE_CREATED.value,
            resource_type="service_fee_invoice",
            resource_id=inv.id,
            case_id=case_id,
            outcome="SUCCESS",
            ip_hash=ctx.ip_hash,
            metadata={"invoice_code": inv.invoice_code, "amount_vnd": inv.amount_vnd},
        )

    return {
        "id": inv.id,
        "invoice_code": inv.invoice_code,
        "case_id": case_id,
        "package_code": inv.package_code,
        "amount_vnd": inv.amount_vnd,
        "status": inv.status,
        "disclaimer": {
            "code": "DISC_INVOICE",
            "locked": True,
            "text": LOCKED_DISCLAIMERS["DISC_INVOICE"],
        },
    }


@router.post(
    "/invoices/{invoice_id}/confirm-payment",
    dependencies=[Depends(require_rate_limit("admin_invoice_confirm", 30, 60))],
)
def admin_confirm_invoice_payment(
    invoice_id: str,
    payload: ConfirmPaymentRequest,
    ctx: AuthContext = Depends(require_roles(Role.FINANCE_ACCOUNTING.value, check_csrf=True)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    now = datetime.now(UTC)
    with runtime.db.core_session() as core_sess:
        inv = core_sess.get(ServiceFeeInvoice, invoice_id)
        if inv is None:
            raise ApiError(
                status_code=404,
                code=ErrorCode.RESOURCE_NOT_FOUND,
                message="Không tìm thấy phiếu phí dịch vụ.",
            )
        # EV-04 / IF-06: Strictly allow confirm-payment ONLY from UNPAID or PENDING_VERIFICATION
        if inv.status not in (
            InvoiceStatus.UNPAID.value,
            InvoiceStatus.PENDING_VERIFICATION.value,
        ):
            raise ApiError(
                status_code=409,
                code=ErrorCode.INVALID_STATE_TRANSITION,
                message=f"Không thể xác nhận thanh toán cho phiếu đang ở trạng thái {inv.status}.",
            )
        inv.status = InvoiceStatus.PAID.value
        inv.payment_method = payload.payment_method
        inv.approved_by_finance_id = ctx.user.id
        inv.paid_at = now
        core_sess.add(inv)
        core_sess.commit()
        case_id = inv.case_id

    with runtime.db.audit_session() as audit_sess:
        runtime.audit_writer.append(
            audit_sess,
            actor_id=ctx.user.id,
            actor_role=ctx.user.role,
            action=AuditAction.PAYMENT_CONFIRMED.value,
            resource_type="service_fee_invoice",
            resource_id=invoice_id,
            case_id=case_id,
            outcome="SUCCESS",
            ip_hash=ctx.ip_hash,
            metadata={"payment_method": payload.payment_method, "amount_vnd": inv.amount_vnd},
        )

    return {
        "invoice_id": invoice_id,
        "invoice_code": inv.invoice_code,
        "status": inv.status,
        "paid_at": now.isoformat(),
        "receipt_label": "Phí dịch vụ hỗ trợ quy trình TuneRight — Không bao gồm tiền bản quyền âm nhạc",
        "disclaimer": {
            "code": "DISC_INVOICE",
            "locked": True,
            "text": LOCKED_DISCLAIMERS["DISC_INVOICE"],
        },
    }


@router.post(
    "/invoices/{invoice_id}/process-refund",
    dependencies=[Depends(require_rate_limit("admin_invoice_refund", 30, 60))],
)
def admin_process_refund(
    invoice_id: str,
    payload: ProcessRefundRequest,
    ctx: AuthContext = Depends(require_roles(Role.FINANCE_ACCOUNTING.value, check_csrf=True)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    with runtime.db.core_session() as core_sess:
        inv = core_sess.get(ServiceFeeInvoice, invoice_id)
        if inv is None:
            raise ApiError(
                status_code=404,
                code=ErrorCode.RESOURCE_NOT_FOUND,
                message="Không tìm thấy phiếu phí dịch vụ.",
            )
        case_obj = core_sess.get(Case, inv.case_id)
        if case_obj is None:
            raise ApiError(
                status_code=404,
                code=ErrorCode.RESOURCE_NOT_FOUND,
                message="Không tìm thấy hồ sơ liên kết.",
            )

        # EV-04 / IF-06: Strict invoice status precondition guard
        if inv.status not in (InvoiceStatus.PAID.value, InvoiceStatus.REFUND_PENDING.value):
            raise ApiError(
                status_code=409,
                code=ErrorCode.INVALID_STATE_TRANSITION,
                message=f"Không thể xử lý hoàn phí cho phiếu đang ở trạng thái {inv.status}.",
            )

        tier, suggested_amount = compute_refund_policy(case_obj.step_number, inv.amount_vnd)
        old_case_status = case_obj.current_status

        if payload.decision == "REJECTED":
            if inv.status != InvoiceStatus.REFUND_PENDING.value:
                raise ApiError(
                    status_code=409,
                    code=ErrorCode.INVALID_STATE_TRANSITION,
                    message="Chỉ có thể từ chối yêu cầu hoàn phí khi phiếu đang ở trạng thái REFUND_PENDING.",
                )
            final_refund = 0
            inv.status = InvoiceStatus.PAID.value
            # IF-06 / TR-01: Restore case status cleanly back to the pre-refund step so it is never deadlocked!
            if case_obj.current_status == CaseStatus.CANCELLED_REFUND_PENDING.value:
                restored_status = STEP_NUMBER_TO_STATUS_MAP.get(
                    case_obj.step_number, CaseStatus.STEP_1_RECEIVED.value
                )
                case_obj.current_status = restored_status
            event_note = "Bộ phận Tài chính đã từ chối yêu cầu hoàn phí và khôi phục trạng thái hồ sơ tiếp tục xử lý."
        else:
            if tier == "NO_REFUND_0":
                raise ApiError(
                    status_code=409,
                    code=ErrorCode.REFUND_NOT_ELIGIBLE,
                    message="Không thể duyệt hoàn phí cho hồ sơ đã hoàn tất bàn giao Bước 5.",
                )
            if payload.decision == "REFUNDED_100":
                if tier != "FULL_100":
                    raise ApiError(
                        status_code=409,
                        code=ErrorCode.REFUND_NOT_ELIGIBLE,
                        message="Mốc hoàn 100% chỉ áp dụng cho hồ sơ chưa chuyển sang Bước 3 (FULL_100).",
                    )
                final_refund = inv.amount_vnd
                inv.status = InvoiceStatus.REFUNDED_100.value
                case_obj.current_status = CaseStatus.CANCELLED_REFUNDED.value
                event_note = "Bộ phận Tài chính đã phê duyệt hoàn 100% phí dịch vụ TuneRight."
            else:  # REFUNDED_PARTIAL
                final_refund = (
                    payload.refund_amount_vnd
                    if payload.refund_amount_vnd is not None
                    else suggested_amount
                )
                if final_refund <= 0 or final_refund > inv.amount_vnd:
                    raise ApiError(
                        status_code=400,
                        code=ErrorCode.VALIDATION_ERROR,
                        message="Số tiền hoàn một phần phải lớn hơn 0 và không vượt quá giá trị phiếu phí dịch vụ.",
                    )
                inv.status = InvoiceStatus.REFUNDED_PARTIAL.value
                case_obj.current_status = CaseStatus.CANCELLED_REFUNDED.value
                event_note = f"Bộ phận Tài chính đã phê duyệt hoàn một phần phí dịch vụ ({final_refund:,} VNĐ)."

        inv.refund_policy_tier = tier
        inv.refund_amount_vnd = final_refund
        inv.refund_reason = payload.refund_reason
        inv.approved_by_finance_id = ctx.user.id
        core_sess.add(inv)
        core_sess.add(case_obj)
        core_sess.add(
            CaseStepEvent(
                case_id=case_obj.id,
                from_status=old_case_status,
                to_status=case_obj.current_status,
                actor_user_id=ctx.user.id,
                actor_role=ctx.user.role,
                public_note=event_note,
            )
        )
        core_sess.commit()
        new_case_status = case_obj.current_status

    # IF-09: Store hashed digest of free-text refund_reason in WORM logs (never raw potential PII text)
    with runtime.db.audit_session() as audit_sess:
        runtime.audit_writer.append(
            audit_sess,
            actor_id=ctx.user.id,
            actor_role=ctx.user.role,
            action=AuditAction.REFUND_PROCESSED.value,
            resource_type="service_fee_invoice",
            resource_id=invoice_id,
            case_id=case_obj.id,
            outcome="SUCCESS",
            ip_hash=ctx.ip_hash,
            metadata={
                "decision": payload.decision,
                "refund_policy_tier": tier,
                "refund_amount_vnd": final_refund,
                "reason_sha256": sha256_hex(payload.refund_reason),
                "case_status_after": new_case_status,
            },
        )

    return {
        "invoice_id": invoice_id,
        "status": inv.status,
        "case_status": new_case_status,
        "refund_policy_tier": tier,
        "refund_amount_vnd": final_refund,
        "refund_reason": inv.refund_reason,
    }


# ------------------------------------------------------------------------------
# 6. Dynamic Base Salary Configuration (GET: 6 roles; POST: ADMIN_COORDINATOR + MFA)
# ------------------------------------------------------------------------------


@router.get(
    "/config/base-salary",
    dependencies=[Depends(require_rate_limit("admin_base_salary_get", 60, 60))],
)
def admin_list_base_salaries(
    ctx: AuthContext = Depends(require_roles(*INTERNAL_ROLES)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    with runtime.db.core_session() as core_sess:
        rows = core_sess.execute(
            select(BaseSalaryConfig).order_by(BaseSalaryConfig.effective_from.desc())
        ).scalars().all()
    return {
        "versions": [
            {
                "id": r.id,
                "amount_vnd": r.amount_vnd,
                "decree_ref": r.decree_ref,
                "effective_from": r.effective_from.isoformat(),
                "effective_to": r.effective_to.isoformat() if r.effective_to else None,
                "is_active": r.is_active,
            }
            for r in rows
        ]
    }


@router.post(
    "/config/base-salary",
    status_code=201,
    dependencies=[Depends(require_rate_limit("admin_base_salary_post", 10, 60))],
)
def admin_add_base_salary(
    payload: AddBaseSalaryRequest,
    ctx: AuthContext = Depends(require_roles(Role.ADMIN_COORDINATOR.value, check_csrf=True)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    """Append new active Base Salary version chronologically while preserving full history (EV-05 / SEC-14)."""
    with runtime.db.core_session() as core_sess:
        prev_actives = core_sess.execute(
            select(BaseSalaryConfig).where(BaseSalaryConfig.is_active.is_(True))
        ).scalars().all()
        for old in prev_actives:
            if payload.effective_from <= old.effective_from:
                raise ApiError(
                    status_code=409,
                    code=ErrorCode.INVALID_STATE_TRANSITION,
                    message=(
                        f"Ngày hiệu lực mức lương cơ sở mới ({payload.effective_from.isoformat()}) "
                        f"phải lớn hơn ngày hiệu lực phiên bản hiện hành ({old.effective_from.isoformat()})."
                    ),
                )
        for old in prev_actives:
            old.is_active = False
            if old.effective_to is None:
                old.effective_to = payload.effective_from - timedelta(days=1)
            core_sess.add(old)

        new_cfg = BaseSalaryConfig(
            amount_vnd=payload.amount_vnd,
            decree_ref=payload.decree_ref,
            effective_from=payload.effective_from,
            effective_to=None,
            is_active=True,
            created_by_user_id=ctx.user.id,
        )
        core_sess.add(new_cfg)
        core_sess.commit()
        core_sess.refresh(new_cfg)

    with runtime.db.audit_session() as audit_sess:
        runtime.audit_writer.append(
            audit_sess,
            actor_id=ctx.user.id,
            actor_role=ctx.user.role,
            action=AuditAction.BASE_SALARY_UPDATED.value,
            resource_type="base_salary_config",
            resource_id=new_cfg.id,
            outcome="SUCCESS",
            ip_hash=ctx.ip_hash,
            metadata={
                "amount_vnd": new_cfg.amount_vnd,
                "decree_ref": new_cfg.decree_ref,
                "effective_from": new_cfg.effective_from.isoformat(),
            },
        )

    return {
        "id": new_cfg.id,
        "amount_vnd": new_cfg.amount_vnd,
        "decree_ref": new_cfg.decree_ref,
        "effective_from": new_cfg.effective_from.isoformat(),
        "is_active": True,
    }


# ------------------------------------------------------------------------------
# 7. DSAR Two-Signature Processing & Crypto-Shredding (Luat 91/2025/QH15 — SEC-20 / AUTH-10 / IF-06 / IF-07)
# ------------------------------------------------------------------------------


@router.get(
    "/dsar",
    dependencies=[Depends(require_rate_limit("admin_dsar_list", 60, 60))],
)
def admin_list_dsar(
    ctx: AuthContext = Depends(require_roles(*DSAR_REVIEW_ROLES)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    with runtime.db.pii_session() as pii_sess:
        rows = pii_sess.execute(
            select(DsarRequest).order_by(DsarRequest.created_at.desc())
        ).scalars().all()
    return {
        "requests": [
            {
                "id": r.id,
                "user_id": r.user_id,
                "request_type": r.request_type,
                "status": r.status,
                "reason_text": r.reason_text,
                "due_at": r.due_at.isoformat(),
                "legal_reviewer_id": r.legal_reviewer_id,
                "finance_reviewer_id": r.finance_reviewer_id,
                "finance_has_accounting_hold": r.finance_has_accounting_hold,
                "resolution_note": r.resolution_note,
                "completed_at": r.completed_at.isoformat() if r.completed_at else None,
            }
            for r in rows
        ]
    }


@router.post(
    "/dsar/{dsar_id}/process",
    dependencies=[Depends(require_rate_limit("admin_dsar_process", 20, 60))],
)
def admin_process_dsar(
    dsar_id: str,
    payload: ProcessDsarRequest,
    ctx: AuthContext = Depends(require_roles(*DSAR_REVIEW_ROLES, check_csrf=True)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    now = datetime.now(UTC)
    terminal_statuses = {
        DsarStatus.COMPLETED.value,
        DsarStatus.PARTIALLY_COMPLETED_LEGAL_HOLD.value,
        DsarStatus.REJECTED.value,
    }
    blob_keys_to_delete: list[str] = []

    with runtime.db.pii_session() as pii_sess:
        dsar = pii_sess.get(DsarRequest, dsar_id)
        if dsar is None:
            raise ApiError(
                status_code=404,
                code=ErrorCode.RESOURCE_NOT_FOUND,
                message="Không tìm thấy phiếu yêu cầu quyền dữ liệu (DSAR).",
            )

        # EV-12 / IF-06: Terminal DSAR states are immutable
        if dsar.status in terminal_statuses:
            raise ApiError(
                status_code=409,
                code=ErrorCode.INVALID_STATE_TRANSITION,
                message=f"Phiếu DSAR đã hoàn tất ở trạng thái {dsar.status} và không thể thay đổi thêm.",
            )

        if payload.stage == "LEGAL_APPROVE":
            if ctx.user.role != Role.LEGAL_RISK.value:
                raise ApiError(
                    status_code=403,
                    code=ErrorCode.RBAC_FORBIDDEN,
                    message="Chỉ Bộ phận Pháp lý – Rủi ro mới được xác nhận pháp lý cho phiếu DSAR.",
                )
            if dsar.status != DsarStatus.SUBMITTED.value:
                raise ApiError(
                    status_code=409,
                    code=ErrorCode.INVALID_STATE_TRANSITION,
                    message="Chỉ có thể phê duyệt pháp lý khi phiếu DSAR đang ở trạng thái SUBMITTED.",
                )
            dsar.legal_reviewer_id = ctx.user.id
            dsar.legal_note = payload.note
            dsar.status = DsarStatus.LEGAL_APPROVED.value
            pii_sess.add(dsar)
            pii_sess.commit()
            audit_act = AuditAction.DSAR_LEGAL_REVIEWED.value

        elif payload.stage == "FINANCE_CHECK":
            if ctx.user.role != Role.FINANCE_ACCOUNTING.value:
                raise ApiError(
                    status_code=403,
                    code=ErrorCode.RBAC_FORBIDDEN,
                    message="Chỉ Bộ phận Tài chính – Kế toán mới được xác nhận kiểm tra chứng từ kế toán.",
                )
            with runtime.db.core_session() as core_sess:
                user_case_ids = [
                    c.id
                    for c in core_sess.execute(
                        select(Case).where(Case.owner_user_id == dsar.user_id)
                    ).scalars().all()
                ]
                has_inv = (
                    bool(
                        core_sess.execute(
                            select(ServiceFeeInvoice.id)
                            .where(ServiceFeeInvoice.case_id.in_(user_case_ids))
                            .limit(1)
                        ).scalar_one_or_none()
                    )
                    if user_case_ids
                    else False
                )
            dsar.finance_reviewer_id = ctx.user.id
            dsar.finance_has_accounting_hold = has_inv
            dsar.resolution_note = payload.note
            pii_sess.add(dsar)
            pii_sess.commit()
            audit_act = AuditAction.DSAR_PROCESSED.value

        elif payload.stage == "REJECT":
            if ctx.user.role not in (Role.LEGAL_RISK.value, Role.ADMIN_COORDINATOR.value):
                raise ApiError(
                    status_code=403,
                    code=ErrorCode.RBAC_FORBIDDEN,
                    message="Không có quyền từ chối phiếu DSAR.",
                )
            dsar.status = DsarStatus.REJECTED.value
            dsar.resolution_note = payload.note
            dsar.completed_at = now
            pii_sess.add(dsar)
            pii_sess.commit()
            audit_act = AuditAction.DSAR_PROCESSED.value

        else:  # EXECUTE — ADMIN_COORDINATOR only, requires LEGAL_APPROVED first
            if ctx.user.role != Role.ADMIN_COORDINATOR.value:
                raise ApiError(
                    status_code=403,
                    code=ErrorCode.RBAC_FORBIDDEN,
                    message="Chỉ Điều phối viên Quản trị (ADMIN_COORDINATOR) mới được kích hoạt thực thi DSAR.",
                )
            if dsar.status != DsarStatus.LEGAL_APPROVED.value:
                raise ApiError(
                    status_code=409,
                    code=ErrorCode.INVALID_STATE_TRANSITION,
                    message="Thực thi xóa/ẩn danh DSAR yêu cầu quy trình 2 chữ ký: Bộ phận Pháp lý (LEGAL_RISK) phải duyệt trước.",
                )

            has_accounting_hold = False

            if dsar.request_type == DsarRequestType.DELETE_ERASE.value:
                # 1. Revoke ALL active sessions & anonymize User account email PII (AUTH-10)
                pii_sess.execute(
                    update(UserSession)
                    .where(
                        UserSession.user_id == dsar.user_id,
                        UserSession.revoked_at.is_(None),
                    )
                    .values(revoked_at=now)
                )
                subj_user = pii_sess.get(User, dsar.user_id)
                if subj_user is not None:
                    anon_email = f"anonymized-{subj_user.id}@redacted.local"
                    new_dek = EnvelopeCipher.generate_dek()
                    k_ver, wrapped = runtime.kms.wrap_key(new_dek, subj_user.id.encode("utf-8"))
                    subj_user.key_version = k_ver
                    subj_user.wrapped_dek = wrapped
                    subj_user.email_enc = EnvelopeCipher.encrypt_field(
                        new_dek,
                        anon_email,
                        EnvelopeCipher.build_aad("users", subj_user.id, "email"),
                        k_ver,
                    )
                    subj_user.email_hmac = runtime.blind_hasher.hash_email(anon_email)
                    subj_user.mfa_secret_enc = None
                    subj_user.pending_mfa_secret_enc = None
                    subj_user.mfa_enabled = False
                    subj_user.is_active = False
                    pii_sess.add(subj_user)

                # 2. Crypto-shred all PiiProfile rows for this subject
                profiles = pii_sess.execute(
                    select(PiiProfile).where(PiiProfile.user_id == dsar.user_id)
                ).scalars().all()
                for prof in profiles:
                    prof.full_name_enc = None
                    prof.phone_enc = None
                    prof.phone_last4_hmac = None
                    prof.email_enc = None
                    prof.email_hmac = None
                    prof.venue_name_enc = None
                    prof.venue_address_enc = None
                    prof.cccd_number_enc = None
                    prof.wrapped_dek = None  # Crypto-shredding DEK
                    prof.anonymized_at = now
                    pii_sess.add(prof)

                # 3. Check accounting invoice legal hold AND revoke active POAs on user's cases (IF-06)
                with runtime.db.core_session() as core_sess:
                    user_cases = core_sess.execute(
                        select(Case).where(Case.owner_user_id == dsar.user_id)
                    ).scalars().all()
                    user_case_ids = [c.id for c in user_cases]
                    if user_case_ids:
                        has_accounting_hold = bool(
                            core_sess.execute(
                                select(ServiceFeeInvoice.id)
                                .where(ServiceFeeInvoice.case_id.in_(user_case_ids))
                                .limit(1)
                            ).scalar_one_or_none()
                        )
                        active_poas = core_sess.execute(
                            select(PowerOfAttorney).where(
                                PowerOfAttorney.case_id.in_(user_case_ids),
                                PowerOfAttorney.status != PoaStatus.POA_REVOKED.value,
                            )
                        ).scalars().all()
                        for poa in active_poas:
                            poa.status = PoaStatus.POA_REVOKED.value
                            poa.revoked_at = now
                            core_sess.add(poa)
                        for uc in user_cases:
                            if uc.is_representative_submission:
                                uc.is_representative_submission = False
                                core_sess.add(uc)
                        core_sess.commit()

                dsar.finance_has_accounting_hold = has_accounting_hold
                dsar.status = (
                    DsarStatus.PARTIALLY_COMPLETED_LEGAL_HOLD.value
                    if has_accounting_hold
                    else DsarStatus.COMPLETED.value
                )
            else:
                dsar.status = DsarStatus.COMPLETED.value

            dsar.resolution_note = payload.note
            dsar.completed_at = now
            pii_sess.add(dsar)
            pii_sess.commit()
            audit_act = AuditAction.DSAR_PROCESSED.value

        final_status = dsar.status
        target_user_id = dsar.user_id
        should_delete_docs = (
            payload.stage == "EXECUTE"
            and dsar.request_type == DsarRequestType.DELETE_ERASE.value
        )

    # 4. Mark non-accounting C4 legal documents deleted in doc_meta OUTSIDE pii_sess
    # (prevents SQLite same-file write lock contention while keeping DB commit before physical delete — IF-07)
    if should_delete_docs:
        with runtime.db.doc_session() as doc_sess:
            docs = doc_sess.execute(
                select(Document).where(
                    Document.owner_user_id == target_user_id,
                    Document.doc_type.in_(C4_LEGAL_RESTRICTED_DOC_TYPES),
                    Document.deleted_at.is_(None),
                )
            ).scalars().all()
            for doc in docs:
                blob_keys_to_delete.append(doc.storage_object_key)
                doc.deleted_at = now
                doc_sess.add(doc)
            doc_sess.commit()

    # 5. Execute physical blob secure_delete AFTER DB commits with per-object error capture (IF-07)
    for obj_key in blob_keys_to_delete:
        try:
            runtime.vault_service.secure_delete(obj_key)
        except Exception:
            logger.exception("DSAR secure_delete failed for object_key=%s", obj_key)

    with runtime.db.audit_session() as audit_sess:
        runtime.audit_writer.append(
            audit_sess,
            actor_id=ctx.user.id,
            actor_role=ctx.user.role,
            action=audit_act,
            resource_type="dsar_request",
            resource_id=dsar_id,
            outcome="SUCCESS",
            ip_hash=ctx.ip_hash,
            metadata={
                "stage": payload.stage,
                "final_status": final_status,
                "subject_user_id": target_user_id,
                "deleted_docs_count": len(blob_keys_to_delete),
            },
        )

    return {
        "dsar_id": dsar_id,
        "status": final_status,
        "completed_at": now.isoformat() if payload.stage in ("EXECUTE", "REJECT") else None,
    }


# ------------------------------------------------------------------------------
# 8. WORM Audit Logs (STRICTLY READ-ONLY + Hash-Chain Verification)
# ------------------------------------------------------------------------------


@router.get(
    "/audit-logs",
    dependencies=[Depends(require_rate_limit("admin_audit_read", 60, 60))],
)
def admin_list_audit_logs(
    actor_id: str | None = Query(default=None),
    action: str | None = Query(default=None),
    case_id: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    ctx: AuthContext = Depends(require_roles(*AUDIT_READ_ROLES)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    with runtime.db.audit_session() as audit_sess:
        stmt = select(AuditLog).order_by(AuditLog.seq_no.desc()).limit(limit)
        if ctx.user.role == Role.FINANCE_ACCOUNTING.value:
            stmt = stmt.where(AuditLog.action.in_(FINANCE_AUDIT_ACTIONS))
        if actor_id:
            stmt = stmt.where(AuditLog.actor_id == actor_id)
        if action:
            stmt = stmt.where(AuditLog.action == action)
        if case_id:
            stmt = stmt.where(AuditLog.case_id == case_id)
        rows = audit_sess.execute(stmt).scalars().all()

    return {
        "read_only": True,
        "viewer_role": ctx.user.role,
        "entries": [
            {
                "seq_no": r.seq_no,
                "id": r.id,
                "occurred_at": r.occurred_at_iso,
                "actor_id": r.actor_id,
                "actor_role": r.actor_role,
                "action": r.action,
                "resource_type": r.resource_type,
                "resource_id": r.resource_id,
                "case_id": r.case_id,
                "outcome": r.outcome,
                "metadata": json.loads(r.metadata_json) if r.metadata_json else {},
                "prev_hash": r.prev_hash,
                "entry_hash": r.entry_hash,
            }
            for r in rows
        ],
    }


@router.get(
    "/audit-logs/verify-chain",
    dependencies=[Depends(require_rate_limit("admin_audit_verify", 20, 60))],
)
def admin_verify_audit_chain(
    ctx: AuthContext = Depends(
        require_roles(Role.ADMIN_COORDINATOR.value, Role.LEGAL_RISK.value)
    ),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    with runtime.db.audit_session() as audit_sess:
        result = verify_audit_chain(audit_sess, runtime.audit_hmac_key)
    return result


# ------------------------------------------------------------------------------
# 9. Internal Team Users Management (ONLY ADMIN_COORDINATOR + MFA + EV-06/AUTH-02/IF-02)
# ------------------------------------------------------------------------------


@router.get(
    "/users",
    dependencies=[Depends(require_rate_limit("admin_users_list", 60, 60))],
)
def admin_list_users(
    ctx: AuthContext = Depends(require_roles(Role.ADMIN_COORDINATOR.value)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    with runtime.db.pii_session() as pii_sess:
        users = pii_sess.execute(select(User).order_by(User.created_at.asc())).scalars().all()
    return {
        "users": [
            {
                "id": u.id,
                "email_masked": mask_email(decrypt_user_email(u, runtime.kms)),
                "role": u.role,
                "is_active": u.is_active,
                "mfa_enabled": u.mfa_enabled,
                "mfa_enforced": u.mfa_enforced,
                "created_at": u.created_at.isoformat(),
            }
            for u in users
        ]
    }


@router.post(
    "/users",
    status_code=201,
    dependencies=[Depends(require_rate_limit("admin_users_create", 20, 60))],
)
def admin_create_internal_user(
    payload: CreateInternalUserRequest,
    ctx: AuthContext = Depends(require_roles(Role.ADMIN_COORDINATOR.value, check_csrf=True)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    if not is_valid_email(payload.email):
        raise ApiError(
            status_code=400,
            code=ErrorCode.VALIDATION_ERROR,
            message="Địa chỉ email nhân sự không đúng định dạng hợp lệ.",
        )

    ok_pwd, pwd_msg = validate_password_strength(payload.password)
    if not ok_pwd:
        raise ApiError(status_code=400, code=ErrorCode.VALIDATION_ERROR, message=pwd_msg)

    email_norm = payload.email.lower()
    email_hmac = runtime.blind_hasher.hash_email(email_norm)

    with runtime.db.pii_session() as pii_sess:
        if pii_sess.execute(select(User.id).where(User.email_hmac == email_hmac)).scalar_one_or_none():
            raise ApiError(
                status_code=409,
                code=ErrorCode.VALIDATION_ERROR,
                message="Email nhân sự này đã tồn tại trong hệ thống.",
            )
        user = User(
            email_enc="",
            email_hmac=email_hmac,
            password_hash=hash_password(payload.password),
            role=payload.role,
            is_active=True,
            mfa_enabled=False,
            mfa_enforced=payload.role in MFA_ENFORCED_ROLES,
            key_version=runtime.kms.active_key_version,
            wrapped_dek="",
        )
        pii_sess.add(user)
        pii_sess.flush()
        dek = EnvelopeCipher.generate_dek()
        k_ver, wrapped = runtime.kms.wrap_key(dek, user.id.encode("utf-8"))
        user.key_version = k_ver
        user.wrapped_dek = wrapped
        user.email_enc = EnvelopeCipher.encrypt_field(
            dek, email_norm, EnvelopeCipher.build_aad("users", user.id, "email"), k_ver
        )
        pii_sess.commit()
        user_id = user.id

    with runtime.db.audit_session() as audit_sess:
        runtime.audit_writer.append(
            audit_sess,
            actor_id=ctx.user.id,
            actor_role=ctx.user.role,
            action=AuditAction.USER_ADMIN_UPDATED.value,
            resource_type="user",
            resource_id=user_id,
            outcome="SUCCESS",
            ip_hash=ctx.ip_hash,
            metadata={"op": "create", "role": payload.role},
        )

    return {
        "id": user_id,
        "email_masked": mask_email(email_norm),
        "role": payload.role,
        "mfa_enforced": payload.role in MFA_ENFORCED_ROLES,
        "is_active": True,
    }


@router.patch(
    "/users/{user_id}",
    dependencies=[Depends(require_rate_limit("admin_users_patch", 20, 60))],
)
def admin_update_internal_user(
    user_id: str,
    payload: UpdateInternalUserRequest,
    ctx: AuthContext = Depends(require_roles(Role.ADMIN_COORDINATOR.value, check_csrf=True)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    # EV-06 / AUTH-02 / IF-02: Prevent admin self-deactivation or self-demotion
    if user_id == ctx.user.id:
        raise ApiError(
            status_code=403,
            code=ErrorCode.RBAC_FORBIDDEN,
            message="Không thể tự thay đổi vai trò hoặc tự vô hiệu hóa chính tài khoản Quản trị đang đăng nhập.",
        )

    now = datetime.now(UTC)
    revoked_sessions_count = 0

    with runtime.db.pii_session() as pii_sess:
        user = pii_sess.get(User, user_id)
        if user is None:
            raise ApiError(
                status_code=404,
                code=ErrorCode.RESOURCE_NOT_FOUND,
                message="Không tìm thấy tài khoản người dùng.",
            )
        # EV-06 / AUTH-02: Block mutating external CLIENT_OWNER accounts through internal team endpoint
        if user.role == Role.CLIENT_OWNER.value:
            raise ApiError(
                status_code=403,
                code=ErrorCode.RBAC_FORBIDDEN,
                message="Không thể chuyển đổi tài khoản Chủ quán (CLIENT_OWNER) qua API quản trị nhân sự nội bộ.",
            )

        role_changed = payload.role is not None and payload.role != user.role
        active_changed = payload.is_active is not None and payload.is_active != user.is_active

        if payload.role is not None:
            user.role = payload.role
            user.mfa_enforced = payload.role in MFA_ENFORCED_ROLES
        if payload.is_active is not None:
            user.is_active = payload.is_active
        pii_sess.add(user)

        # Immediately revoke ALL active sessions whenever role changes or account is deactivated (EV-06 / AUTH-02 / IF-02)
        if role_changed or (active_changed and user.is_active is False):
            rev_res = pii_sess.execute(
                update(UserSession)
                .where(UserSession.user_id == user.id, UserSession.revoked_at.is_(None))
                .values(revoked_at=now)
            )
            revoked_sessions_count = int(rev_res.rowcount or 0)

        pii_sess.commit()
        updated = {
            "id": user.id,
            "role": user.role,
            "is_active": user.is_active,
            "mfa_enforced": user.mfa_enforced,
            "sessions_revoked": revoked_sessions_count,
        }

    with runtime.db.audit_session() as audit_sess:
        runtime.audit_writer.append(
            audit_sess,
            actor_id=ctx.user.id,
            actor_role=ctx.user.role,
            action=AuditAction.USER_ADMIN_UPDATED.value,
            resource_type="user",
            resource_id=user_id,
            outcome="SUCCESS",
            ip_hash=ctx.ip_hash,
            metadata={
                "op": "update",
                "role": updated["role"],
                "is_active": updated["is_active"],
                "sessions_revoked": revoked_sessions_count,
            },
        )

    return updated
