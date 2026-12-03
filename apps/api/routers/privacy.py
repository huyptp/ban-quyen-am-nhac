"""Client Privacy Center & DSAR Routes (Art. 4 Luat 91/2025/QH15)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select

from apps.api.security.deps import (
    AppRuntime,
    AuthContext,
    decrypt_pii_profile,
    get_runtime,
    require_rate_limit,
    require_roles,
)
from packages.database.models_pii import ConsentRecord, DsarRequest, PiiProfile
from packages.shared.constants import (
    RETENTION_RULES,
    AuditAction,
    ConsentPurpose,
    DsarRequestType,
    DsarStatus,
    Role,
)
from packages.shared.crypto import sha256_hex

router = APIRouter(prefix="/api/v1/client/privacy", tags=["Privacy Center & DSAR"])


class WithdrawConsentRequest(BaseModel):
    purpose_code: Literal["MARKETING_UPDATES", "CONSULTATION_TRIAGE"] = "MARKETING_UPDATES"
    policy_version: str = Field(default="v1.0", max_length=20)


class CreateDsarRequest(BaseModel):
    request_type: Literal["ACCESS_EXPORT", "RECTIFY", "DELETE_ERASE", "RESTRICT"]
    reason_text: str | None = Field(default=None, max_length=1000)


@router.get(
    "/overview",
    dependencies=[Depends(require_rate_limit("client_privacy_overview", 30, 60))],
)
def get_privacy_overview(
    ctx: AuthContext = Depends(require_roles(Role.CLIENT_OWNER.value)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    with runtime.db.pii_session() as pii_sess:
        profiles = pii_sess.execute(
            select(PiiProfile)
            .where(PiiProfile.user_id == ctx.user.id)
            .order_by(PiiProfile.created_at.desc())
        ).scalars().all()
        owned_lead_ids = [p.lead_id for p in profiles if p.lead_id]
        consent_filter = ConsentRecord.user_id == ctx.user.id
        if owned_lead_ids:
            consent_filter = consent_filter | ConsentRecord.lead_id.in_(owned_lead_ids)
        consents = pii_sess.execute(
            select(ConsentRecord)
            .where(consent_filter)
            .order_by(ConsentRecord.recorded_at.desc())
        ).scalars().all()
        dsars = pii_sess.execute(
            select(DsarRequest)
            .where(DsarRequest.user_id == ctx.user.id)
            .order_by(DsarRequest.created_at.desc())
        ).scalars().all()

    # Compute latest effective consent state per purpose
    latest_by_purpose: dict[str, str] = {}
    for rec in consents:
        if rec.purpose_code not in latest_by_purpose:
            latest_by_purpose[rec.purpose_code] = rec.action

    return {
        "legal_basis": "Điều 4 Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15 & Nghị định 53/2022/NĐ-CP",
        "account_email": ctx.email_plaintext,
        "pii_profiles": [
            {
                "id": p.id,
                "case_id": p.case_id,
                "lead_id": p.lead_id,
                **(decrypt_pii_profile(p, runtime.kms, masked=False) or {}),
            }
            for p in profiles
        ],
        "active_consents": latest_by_purpose,
        "consent_history": [
            {
                "id": c.id,
                "purpose_code": c.purpose_code,
                "policy_version": c.policy_version,
                "action": c.action,
                "recorded_at": c.recorded_at.isoformat(),
            }
            for c in consents
        ],
        "dsar_requests": [
            {
                "id": d.id,
                "request_type": d.request_type,
                "status": d.status,
                "reason_text": d.reason_text,
                "due_at": d.due_at.isoformat(),
                "resolution_note": d.resolution_note,
                "created_at": d.created_at.isoformat(),
                "completed_at": d.completed_at.isoformat() if d.completed_at else None,
            }
            for d in dsars
        ],
        "retention_rules": dict(RETENTION_RULES),
        "legal_hold_notice_vi": (
            "Khi Quý khách yêu cầu xóa dữ liệu (DELETE_ERASE), toàn bộ thông tin cá nhân không thuộc "
            "nghĩa vụ lưu giữ luật định sẽ được xóa/ẩn danh hóa bằng cơ chế Crypto-Shredding. Chứng từ "
            "kế toán phí dịch vụ (lưu 05–10 năm theo Luật Kế toán) và nhật ký kiểm toán hệ thống (lưu tối "
            "thiểu 24 tháng theo Điều 26 Nghị định 53/2022/NĐ-CP) sẽ được bảo toàn độc lập theo quy định pháp luật."
        ),
    }


@router.post(
    "/consents/withdraw",
    dependencies=[Depends(require_rate_limit("client_consent_withdraw", 10, 60))],
)
def withdraw_consent(
    payload: WithdrawConsentRequest,
    ctx: AuthContext = Depends(require_roles(Role.CLIENT_OWNER.value, check_csrf=True)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    """Append-only WITHDRAWN record (never overwrites prior GRANTED evidence)."""
    with runtime.db.pii_session() as pii_sess:
        rec = ConsentRecord(
            subject_ref_id=ctx.user.id,
            user_id=ctx.user.id,
            purpose_code=payload.purpose_code,
            policy_version=payload.policy_version,
            action="WITHDRAWN",
            consent_text_sha256=sha256_hex(f"WITHDRAW_{payload.purpose_code}_{payload.policy_version}"),
            ip_hash=ctx.ip_hash,
            user_agent=ctx.user_agent,
        )
        pii_sess.add(rec)
        pii_sess.commit()
        pii_sess.refresh(rec)

    with runtime.db.audit_session() as audit_sess:
        runtime.audit_writer.append(
            audit_sess,
            actor_id=ctx.user.id,
            actor_role=ctx.user.role,
            action=AuditAction.CONSENT_WITHDRAWN.value,
            resource_type="consent_record",
            resource_id=rec.id,
            outcome="SUCCESS",
            ip_hash=ctx.ip_hash,
            metadata={"purpose_code": payload.purpose_code},
        )

    return {
        "id": rec.id,
        "purpose_code": rec.purpose_code,
        "action": rec.action,
        "recorded_at": rec.recorded_at.isoformat(),
        "effective_immediately": True,
        "message_vi": (
            "Đã ghi nhận rút lại sự đồng ý và có hiệu lực ngay lập tức."
            if payload.purpose_code == ConsentPurpose.MARKETING_UPDATES.value
            else "Đã ghi nhận yêu cầu rút lại sự đồng ý xử lý tư vấn."
        ),
    }


@router.post(
    "/dsar",
    status_code=201,
    dependencies=[Depends(require_rate_limit("client_dsar_create", 5, 86400))],
)
def create_dsar_request(
    payload: CreateDsarRequest,
    ctx: AuthContext = Depends(require_roles(Role.CLIENT_OWNER.value, check_csrf=True)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    now = datetime.now(UTC)
    due_at = now + timedelta(hours=RETENTION_RULES["dsar_sla_hours"])

    with runtime.db.pii_session() as pii_sess:
        req_obj = DsarRequest(
            user_id=ctx.user.id,
            request_type=DsarRequestType(payload.request_type).value,
            status=DsarStatus.SUBMITTED.value,
            reason_text=(payload.reason_text or "").strip() or None,
            due_at=due_at,
        )
        pii_sess.add(req_obj)
        pii_sess.commit()
        pii_sess.refresh(req_obj)

    with runtime.db.audit_session() as audit_sess:
        runtime.audit_writer.append(
            audit_sess,
            actor_id=ctx.user.id,
            actor_role=ctx.user.role,
            action=AuditAction.DSAR_CREATED.value,
            resource_type="dsar_request",
            resource_id=req_obj.id,
            outcome="SUCCESS",
            ip_hash=ctx.ip_hash,
            metadata={"request_type": req_obj.request_type},
        )

    return {
        "id": req_obj.id,
        "request_type": req_obj.request_type,
        "status": req_obj.status,
        "due_at": req_obj.due_at.isoformat(),
        "created_at": req_obj.created_at.isoformat(),
        "legal_hold_note_vi": (
            "Yêu cầu quyền dữ liệu cá nhân đã được tiếp nhận với thời hạn xử lý dự kiến trong 72 giờ. "
            "Các chứng từ kế toán phí dịch vụ và nhật ký kiểm toán pháp định được lưu tách biệt theo luật."
        ),
    }
