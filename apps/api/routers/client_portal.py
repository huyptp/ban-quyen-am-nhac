"""Group 5 — Client Portal M4 (Strict Ownership Anti-IDOR + C4 Vault Upload + Signed URLs + POA Revoke).

QA Round 1 Hardening:
- EV-02 / IF-04: RFC 6266 / RFC 5987 Content-Disposition header for Vietnamese Unicode filenames.
- AUTH-07 / IF-04: Atomic single-use SignedDownloadToken consumption (WHERE used_at IS NULL -> 401 AUTH_TOKEN_INVALID),
  authenticated session binding to issued_to_user_id (+ live POA/RBAC re-check), and ip_hash + actor_role in audit log.
- AUTH-05 / EV-03: Block pay-simulate in production and reject non-payable invoice states (409).
- EV-08 / EV-11 / EV-12: Whitespace stripping on Setlist/Refund, POA valid_from <= valid_until validation on upload,
  bounded audit resource_id.
- IF-07 / IF-10 / IF-12: Compensating secure_delete cleanup on upload DB failure, checklist sync on document upload,
  User+IP rate limit on uploads, threadpool offload for sync upload I/O.
"""

from __future__ import annotations

import logging
from datetime import UTC, date, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, Form, Request, Response, UploadFile
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from apps.api.errors import ApiError
from apps.api.routers.webhooks import process_payment_webhook_event
from apps.api.security.deps import (
    AppRuntime,
    AuthContext,
    decrypt_pii_profile,
    get_runtime,
    require_authenticated,
    require_rate_limit,
    require_roles,
)
from apps.api.security.rbac import check_admin_document_access, is_poa_currently_valid
from packages.database.models_core import (
    AcousticSetlist,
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
from packages.database.models_doc import Document, SignedDownloadToken
from packages.database.models_pii import PiiProfile
from packages.shared.constants import (
    CASE_STATUS_LABELS_VI,
    DOCUMENT_TYPES,
    INTERNAL_ROLES,
    LOCKED_DISCLAIMERS,
    MAX_UPLOAD_SIZE_BYTES,
    SIGNED_URL_MAX_TTL_SECONDS,
    AuditAction,
    CaseStatus,
    DocumentType,
    ErrorCode,
    InvoiceStatus,
    PoaStatus,
    Role,
)
from packages.shared.crypto import (
    EnvelopeCipher,
    SignedDownloadTokenSigner,
    build_rfc5987_content_disposition,
)
from packages.shared.dto import StoredBlobMeta

logger = logging.getLogger("tuneright.client_portal")
router = APIRouter(tags=["Client Portal M4"])

_DOC_TYPE_TO_CHECKLIST_CODES: dict[str, tuple[str, ...]] = {
    DocumentType.BUSINESS_LICENSE.value: ("DOC_DKKD", "DOC_BUSINESS_LICENSE"),
    DocumentType.FLOOR_PLAN.value: ("DOC_FLOOR", "DOC_FLOOR_PLAN"),
    DocumentType.POWER_OF_ATTORNEY.value: ("DOC_POA",),
    DocumentType.ACOUSTIC_SETLIST.value: ("DOC_SETLIST",),
}


class AddSetlistItemRequest(BaseModel):
    song_title: str = Field(min_length=1, max_length=200)
    composer_author: str = Field(min_length=1, max_length=200)
    duration_seconds: int | None = Field(default=None, ge=10, le=7200)
    performance_date: date | None = None

    @field_validator("song_title", "composer_author", mode="before")
    @classmethod
    def _strip_text(cls, v: Any) -> Any:
        return v.strip() if isinstance(v, str) else v


class RefundRequestBody(BaseModel):
    reason: str = Field(min_length=5, max_length=500)

    @field_validator("reason", mode="before")
    @classmethod
    def _strip_reason(cls, v: Any) -> Any:
        return v.strip() if isinstance(v, str) else v


class SimulatePaymentBody(BaseModel):
    provider: str = Field(default="vietqr", pattern="^(vietqr|vnpay)$")


def _load_owned_case(
    core_sess: Session,
    case_id: str,
    ctx: AuthContext,
    runtime: AppRuntime,
) -> Case:
    case_obj = core_sess.get(Case, case_id)
    if case_obj is None:
        raise ApiError(
            status_code=404,
            code=ErrorCode.RESOURCE_NOT_FOUND,
            message="Không tìm thấy hồ sơ yêu cầu.",
        )
    if case_obj.owner_user_id != ctx.user.id:
        with runtime.db.audit_session() as audit_sess:
            runtime.audit_writer.append(
                audit_sess,
                actor_id=ctx.user.id,
                actor_role=ctx.user.role,
                action=AuditAction.IDOR_ATTEMPT_DETECTED.value,
                resource_type="case",
                resource_id=case_id,
                case_id=case_id,
                outcome="DENIED",
                ip_hash=ctx.ip_hash,
            )
        raise ApiError(
            status_code=404,
            code=ErrorCode.RESOURCE_NOT_FOUND,
            message="Không tìm thấy hồ sơ yêu cầu.",
        )
    return case_obj


def _decrypt_doc_filename(doc: Document, runtime: AppRuntime) -> str:
    try:
        dek = runtime.kms.unwrap_key(doc.wrapped_dek, doc.id.encode("utf-8"), doc.key_version)
        return EnvelopeCipher.decrypt_field(
            dek,
            doc.original_filename_enc,
            EnvelopeCipher.build_aad("documents", doc.id, "original_filename"),
        )
    except Exception:
        return "document"


def issue_signed_download_url(
    *,
    runtime: AppRuntime,
    doc: Document,
    issued_to_user_id: str,
    actor_role: str,
    ip_hash: str,
    ttl_seconds: int = 240,
) -> dict[str, Any]:
    """Issue a short-lived single-use signed download URL strictly bounded to <= 300 seconds."""
    clamped_ttl = min(max(30, ttl_seconds), SIGNED_URL_MAX_TTL_SECONDS)
    now = datetime.now(UTC)
    expires_at = now + timedelta(seconds=clamped_ttl)
    expires_ts = int(expires_at.timestamp())

    raw_token = SignedDownloadTokenSigner.generate_raw_token()
    token_hash = SignedDownloadTokenSigner.hash_token(raw_token)
    signed_token = SignedDownloadTokenSigner.sign_token(
        runtime.settings.get_session_secret_str(), raw_token, doc.id, expires_ts
    )

    with runtime.db.doc_session() as doc_sess:
        doc_sess.add(
            SignedDownloadToken(
                token_hash=token_hash,
                document_id=doc.id,
                issued_to_user_id=issued_to_user_id,
                expires_at=expires_at,
            )
        )
        doc_sess.commit()

    with runtime.db.audit_session() as audit_sess:
        runtime.audit_writer.append(
            audit_sess,
            actor_id=issued_to_user_id,
            actor_role=actor_role,
            action=AuditAction.DOC_SIGNED_URL_ISSUED.value,
            resource_type="document",
            resource_id=doc.id,
            case_id=doc.case_id,
            outcome="SUCCESS",
            ip_hash=ip_hash,
            metadata={"doc_type": doc.doc_type, "ttl_seconds": clamped_ttl},
        )

    return {
        "document_id": doc.id,
        "download_url": f"/api/v1/documents/signed/{signed_token}",
        "expires_in_seconds": clamped_ttl,
        "expires_at": expires_at.isoformat(),
    }


def compute_refund_policy(step_number: int, amount_vnd: int) -> tuple[str, int]:
    """Guardrail 3 — Service Fee Refund Policy by 5-step milestone."""
    if step_number < 3:
        return "FULL_100", amount_vnd
    if step_number in (3, 4):
        return "PARTIAL_50_OR_OFFSET", amount_vnd // 2
    return "NO_REFUND_0", 0


@router.get(
    "/api/v1/client/cases",
    dependencies=[Depends(require_rate_limit("client_cases_list", 60, 60))],
)
def list_client_cases(
    ctx: AuthContext = Depends(require_roles(Role.CLIENT_OWNER.value)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    with runtime.db.core_session() as core_sess:
        cases = core_sess.execute(
            select(Case)
            .where(Case.owner_user_id == ctx.user.id)
            .order_by(Case.created_at.desc())
        ).scalars().all()
        pkgs = {
            p.code: p.name_vi
            for p in core_sess.execute(select(ServicePackage)).scalars().all()
        }
        leads = core_sess.execute(
            select(TriageLead)
            .where(
                TriageLead.owner_user_id == ctx.user.id,
                TriageLead.status == "SCREENING_SUBMITTED",
            )
            .order_by(TriageLead.created_at.desc())
        ).scalars().all()

    return {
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
                "license_expiry_date": c.license_expiry_date.isoformat() if c.license_expiry_date else None,
                "updated_at": c.updated_at.isoformat(),
            }
            for c in cases
        ],
        "screening_leads": [
            {
                "id": ld.id,
                "case_code": ld.case_code,
                "recommended_package_code": ld.recommended_package_code,
                "status": ld.status,
                "created_at": ld.created_at.isoformat(),
            }
            for ld in leads
        ],
    }


@router.get(
    "/api/v1/client/cases/{case_id}",
    dependencies=[Depends(require_rate_limit("client_case_detail", 60, 60))],
)
def get_client_case_detail(
    case_id: str,
    ctx: AuthContext = Depends(require_roles(Role.CLIENT_OWNER.value)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    with runtime.db.core_session() as core_sess:
        case_obj = _load_owned_case(core_sess, case_id, ctx, runtime)
        pkg = core_sess.get(ServicePackage, case_obj.package_code)
        events = core_sess.execute(
            select(CaseStepEvent)
            .where(CaseStepEvent.case_id == case_obj.id)
            .order_by(CaseStepEvent.created_at.asc())
        ).scalars().all()
        checklists = core_sess.execute(
            select(CaseChecklist)
            .where(CaseChecklist.case_id == case_obj.id)
            .order_by(CaseChecklist.created_at.asc())
        ).scalars().all()
        setlist = core_sess.execute(
            select(AcousticSetlist)
            .where(AcousticSetlist.case_id == case_obj.id)
            .order_by(AcousticSetlist.created_at.asc())
        ).scalars().all()
        poas = core_sess.execute(
            select(PowerOfAttorney)
            .where(PowerOfAttorney.case_id == case_obj.id)
            .order_by(PowerOfAttorney.created_at.desc())
        ).scalars().all()
        invoices = core_sess.execute(
            select(ServiceFeeInvoice)
            .where(ServiceFeeInvoice.case_id == case_obj.id)
            .order_by(ServiceFeeInvoice.created_at.desc())
        ).scalars().all()
        estimates = core_sess.execute(
            select(ReferenceRoyaltyEstimate)
            .where(ReferenceRoyaltyEstimate.case_id == case_obj.id)
            .order_by(ReferenceRoyaltyEstimate.created_at.desc())
        ).scalars().all()
        reminders = core_sess.execute(
            select(RenewalReminder)
            .where(RenewalReminder.case_id == case_obj.id)
            .order_by(RenewalReminder.remind_on_date.asc())
        ).scalars().all()

    with runtime.db.doc_session() as doc_sess:
        docs = doc_sess.execute(
            select(Document)
            .where(
                Document.case_id == case_obj.id,
                Document.owner_user_id == ctx.user.id,
                Document.deleted_at.is_(None),
            )
            .order_by(Document.created_at.desc())
        ).scalars().all()

    with runtime.db.pii_session() as pii_sess:
        prof = pii_sess.execute(
            select(PiiProfile).where(PiiProfile.case_id == case_obj.id).limit(1)
        ).scalar_one_or_none()

    return {
        "case": {
            "id": case_obj.id,
            "case_code": case_obj.case_code,
            "package_code": case_obj.package_code,
            "package_name": pkg.name_vi if pkg else case_obj.package_code,
            "current_status": case_obj.current_status,
            "current_status_label": CASE_STATUS_LABELS_VI.get(
                case_obj.current_status, case_obj.current_status
            ),
            "step_number": case_obj.step_number,
            "is_representative_submission": case_obj.is_representative_submission,
            "license_expiry_date": case_obj.license_expiry_date.isoformat()
            if case_obj.license_expiry_date
            else None,
            "created_at": case_obj.created_at.isoformat(),
            "updated_at": case_obj.updated_at.isoformat(),
        },
        "venue_contact_profile": decrypt_pii_profile(prof, runtime.kms, masked=False),
        "step_events": [
            {
                "id": ev.id,
                "from_status": ev.from_status,
                "to_status": ev.to_status,
                "public_note": ev.public_note,
                "created_at": ev.created_at.isoformat(),
            }
            for ev in events
        ],
        "checklists": [
            {
                "id": ch.id,
                "item_code": ch.item_code,
                "title_vi": ch.title_vi,
                "is_required": ch.is_required,
                "status": ch.status,
                "linked_document_id": ch.linked_document_id,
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
        "documents": [
            {
                "id": d.id,
                "doc_type": d.doc_type,
                "classification": d.classification,
                "original_filename": _decrypt_doc_filename(d, runtime),
                "mime_type": d.mime_type,
                "size_bytes": d.size_bytes,
                "created_at": d.created_at.isoformat(),
            }
            for d in docs
        ],
        "power_of_attorneys": [
            {
                "id": p.id,
                "document_id": p.document_id,
                "status": p.status,
                "scope_summary": p.scope_summary,
                "includes_royalty_payment": p.includes_royalty_payment,
                "valid_from": p.valid_from.isoformat() if p.valid_from else None,
                "valid_until": p.valid_until.isoformat() if p.valid_until else None,
                "revoked_at": p.revoked_at.isoformat() if p.revoked_at else None,
                "created_at": p.created_at.isoformat(),
            }
            for p in poas
        ],
        "poa_disclaimer": {
            "code": "DISC_POA",
            "locked": True,
            "text": LOCKED_DISCLAIMERS["DISC_POA"],
        },
        "service_fee_invoices": [
            {
                "id": inv.id,
                "invoice_code": inv.invoice_code,
                "package_code": inv.package_code,
                "amount_vnd": inv.amount_vnd,
                "status": inv.status,
                "payment_method": inv.payment_method,
                "refund_policy_tier": inv.refund_policy_tier,
                "refund_amount_vnd": inv.refund_amount_vnd,
                "paid_at": inv.paid_at.isoformat() if inv.paid_at else None,
                "disclaimer": {
                    "code": "DISC_INVOICE",
                    "locked": True,
                    "text": LOCKED_DISCLAIMERS["DISC_INVOICE"],
                },
            }
            for inv in invoices
        ],
        "reference_royalty_estimates": [
            {
                "id": est.id,
                "venue_type": est.venue_type,
                "region_code": est.region_code,
                "area_sqm": est.area_sqm,
                "raw_coeff": est.raw_coeff,
                "capped_coeff": est.capped_coeff,
                "region_factor": est.region_factor,
                "estimated_annual_vnd": est.estimated_annual_vnd,
                "disclaimer": {
                    "code": "DISC_ESTIMATOR",
                    "locked": True,
                    "text": LOCKED_DISCLAIMERS["DISC_ESTIMATOR"],
                },
            }
            for est in estimates
        ],
        "renewal_reminders": [
            {
                "id": rem.id,
                "remind_before_days": rem.remind_before_days,
                "remind_on_date": rem.remind_on_date.isoformat(),
                "status": rem.status,
            }
            for rem in reminders
        ],
    }


@router.get(
    "/api/v1/client/cases/{case_id}/setlist",
    dependencies=[Depends(require_rate_limit("client_setlist_get", 30, 60))],
)
def list_client_setlist(
    case_id: str,
    ctx: AuthContext = Depends(require_roles(Role.CLIENT_OWNER.value)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    with runtime.db.core_session() as core_sess:
        case_obj = _load_owned_case(core_sess, case_id, ctx, runtime)
        items = core_sess.execute(
            select(AcousticSetlist)
            .where(AcousticSetlist.case_id == case_obj.id)
            .order_by(AcousticSetlist.created_at.asc())
        ).scalars().all()
    return {
        "case_id": case_id,
        "items": [
            {
                "id": s.id,
                "song_title": s.song_title,
                "composer_author": s.composer_author,
                "duration_seconds": s.duration_seconds,
                "performance_date": s.performance_date.isoformat() if s.performance_date else None,
            }
            for s in items
        ],
    }


@router.post(
    "/api/v1/client/cases/{case_id}/setlist",
    status_code=201,
    dependencies=[Depends(require_rate_limit("client_setlist_post", 30, 60))],
)
def add_client_setlist_item(
    case_id: str,
    payload: AddSetlistItemRequest,
    ctx: AuthContext = Depends(require_roles(Role.CLIENT_OWNER.value, check_csrf=True)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    with runtime.db.core_session() as core_sess:
        case_obj = _load_owned_case(core_sess, case_id, ctx, runtime)
        item = AcousticSetlist(
            case_id=case_obj.id,
            song_title=payload.song_title,
            composer_author=payload.composer_author,
            duration_seconds=payload.duration_seconds,
            performance_date=payload.performance_date,
        )
        core_sess.add(item)
        core_sess.commit()
        core_sess.refresh(item)
    return {
        "id": item.id,
        "case_id": case_id,
        "song_title": item.song_title,
        "composer_author": item.composer_author,
        "duration_seconds": item.duration_seconds,
        "performance_date": item.performance_date.isoformat() if item.performance_date else None,
    }


def _persist_uploaded_document_sync(
    *,
    runtime: AppRuntime,
    ctx: AuthContext,
    case_id: str,
    doc_type: str,
    filename: str,
    declared_mime: str,
    content: bytes,
    scope_summary: str | None,
    valid_from: date | None,
    valid_until: date | None,
) -> dict[str, Any]:
    with runtime.db.core_session() as core_sess:
        case_obj = _load_owned_case(core_sess, case_id, ctx, runtime)
        owned_case_id = case_obj.id

    validated = runtime.vault_service.validate_file(filename, declared_mime, content)
    doc_uuid = uuid4()
    blob_meta: StoredBlobMeta = runtime.vault_service.encrypt_and_store(
        doc_uuid, UUID(owned_case_id), doc_type, content
    )

    doc_persisted = False
    try:
        dek = runtime.kms.unwrap_key(
            blob_meta.wrapped_dek, str(doc_uuid).encode("utf-8"), blob_meta.key_version
        )
        orig_name_enc = EnvelopeCipher.encrypt_field(
            dek,
            validated.safe_display_name,
            EnvelopeCipher.build_aad("documents", str(doc_uuid), "original_filename"),
            blob_meta.key_version,
        )

        with runtime.db.doc_session() as doc_sess:
            doc = Document(
                id=str(doc_uuid),
                case_id=owned_case_id,
                owner_user_id=ctx.user.id,
                uploaded_by_user_id=ctx.user.id,
                doc_type=doc_type,
                classification="C4",
                storage_provider=blob_meta.storage_provider,
                storage_object_key=blob_meta.storage_object_key,
                original_filename_enc=orig_name_enc,
                mime_type=validated.detected_mime,
                magic_bytes_verified=validated.magic_bytes_verified,
                size_bytes=validated.size_bytes,
                plaintext_sha256=validated.plaintext_sha256,
                key_version=blob_meta.key_version,
                wrapped_dek=blob_meta.wrapped_dek,
                retention_until=datetime.now(UTC) + timedelta(days=365),
            )
            doc_sess.add(doc)
            doc_sess.commit()
            doc_persisted = True

        poa_id: str | None = None
        with runtime.db.core_session() as core_sess:
            if doc_type == DocumentType.POWER_OF_ATTORNEY.value:
                poa = PowerOfAttorney(
                    case_id=owned_case_id,
                    document_id=str(doc_uuid),
                    status=PoaStatus.POA_PENDING_REVIEW.value,
                    scope_summary=(scope_summary or "").strip() or None,
                    includes_royalty_payment=False,
                    valid_from=valid_from,
                    valid_until=valid_until,
                )
                core_sess.add(poa)
                core_sess.flush()
                poa_id = poa.id
            elif doc_type == DocumentType.PAYMENT_RECEIPT.value:
                unpaid_inv = core_sess.execute(
                    select(ServiceFeeInvoice)
                    .where(
                        ServiceFeeInvoice.case_id == owned_case_id,
                        ServiceFeeInvoice.status == InvoiceStatus.UNPAID.value,
                    )
                    .order_by(ServiceFeeInvoice.created_at.desc())
                    .limit(1)
                ).scalar_one_or_none()
                if unpaid_inv is not None:
                    unpaid_inv.receipt_document_id = str(doc_uuid)
                    unpaid_inv.status = InvoiceStatus.PENDING_VERIFICATION.value
                    unpaid_inv.payment_method = "BANK_TRANSFER_MANUAL"
                    core_sess.add(unpaid_inv)

            # Sync matching CaseChecklist items (IF-12)
            target_codes = _DOC_TYPE_TO_CHECKLIST_CODES.get(doc_type, ())
            if target_codes:
                matching_items = core_sess.execute(
                    select(CaseChecklist).where(
                        CaseChecklist.case_id == owned_case_id,
                        CaseChecklist.item_code.in_(target_codes),
                    )
                ).scalars().all()
                for item in matching_items:
                    if item.status == "PENDING":
                        item.status = "UPLOADED"
                    item.linked_document_id = str(doc_uuid)
                    core_sess.add(item)

            core_sess.commit()
    except Exception:
        # Compensating cleanup so failed multi-store upload leaves zero orphaned blobs/rows (IF-07)
        try:
            runtime.vault_service.secure_delete(blob_meta.storage_object_key)
        except Exception:
            logger.exception("Compensating secure_delete failed for %s", blob_meta.storage_object_key)
        if doc_persisted:
            try:
                with runtime.db.doc_session() as cleanup_doc_sess:
                    cleanup_doc_sess.execute(delete(Document).where(Document.id == str(doc_uuid)))
                    cleanup_doc_sess.commit()
            except Exception:
                logger.exception("Compensating doc_meta delete failed for %s", doc_uuid)
        raise

    with runtime.db.audit_session() as audit_sess:
        runtime.audit_writer.append(
            audit_sess,
            actor_id=ctx.user.id,
            actor_role=ctx.user.role,
            action=(
                AuditAction.POA_UPLOADED.value
                if doc_type == DocumentType.POWER_OF_ATTORNEY.value
                else AuditAction.DOC_UPLOADED.value
            ),
            resource_type="document",
            resource_id=str(doc_uuid),
            case_id=owned_case_id,
            outcome="SUCCESS",
            ip_hash=ctx.ip_hash,
            metadata={"doc_type": doc_type, "size_bytes": validated.size_bytes, "poa_id": poa_id},
        )

    return {
        "document_id": str(doc_uuid),
        "case_id": owned_case_id,
        "doc_type": doc_type,
        "classification": "C4",
        "mime_type": validated.detected_mime,
        "size_bytes": validated.size_bytes,
        "poa_id": poa_id,
        "poa_status": PoaStatus.POA_PENDING_REVIEW.value if poa_id else None,
    }


@router.post(
    "/api/v1/client/cases/{case_id}/documents",
    status_code=201,
    dependencies=[Depends(require_rate_limit("client_doc_upload", 20, 3600, key_by_user=True))],
)
async def upload_client_document(
    case_id: str,
    file: UploadFile = File(...),
    doc_type: str = Form(...),
    poa_disclaimer_accepted: bool = Form(default=False),
    scope_summary: str | None = Form(default=None),
    valid_from: date | None = Form(default=None),
    valid_until: date | None = Form(default=None),
    ctx: AuthContext = Depends(require_roles(Role.CLIENT_OWNER.value, check_csrf=True)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    if doc_type not in DOCUMENT_TYPES:
        raise ApiError(
            status_code=400,
            code=ErrorCode.VALIDATION_ERROR,
            message=f"Loại tài liệu không hợp lệ. Chỉ chấp nhận: {', '.join(DOCUMENT_TYPES)}.",
        )
    if doc_type == DocumentType.POWER_OF_ATTORNEY.value:
        if not poa_disclaimer_accepted:
            raise ApiError(
                status_code=400,
                code=ErrorCode.CONSENT_REQUIRED,
                message="Vui lòng xác nhận Tuyên bố phạm vi ủy quyền theo Bộ luật Dân sự 2015 trước khi tải lên Giấy ủy quyền.",
            )
        if valid_from is not None and valid_until is not None and valid_from > valid_until:
            raise ApiError(
                status_code=400,
                code=ErrorCode.VALIDATION_ERROR,
                message="Ngày hiệu lực Giấy ủy quyền không được lớn hơn ngày hết hạn (valid_from <= valid_until).",
            )

    content = await file.read(MAX_UPLOAD_SIZE_BYTES + 1)
    if len(content) > MAX_UPLOAD_SIZE_BYTES:
        raise ApiError(
            status_code=413,
            code=ErrorCode.FILE_TOO_LARGE,
            message="Tệp tải lên vượt quá giới hạn tối đa 10 MB.",
        )

    return await run_in_threadpool(
        _persist_uploaded_document_sync,
        runtime=runtime,
        ctx=ctx,
        case_id=case_id,
        doc_type=doc_type,
        filename=file.filename or "document",
        declared_mime=file.content_type or "application/octet-stream",
        content=content,
        scope_summary=scope_summary,
        valid_from=valid_from,
        valid_until=valid_until,
    )


@router.get(
    "/api/v1/client/documents/{doc_id}/download-url",
    dependencies=[Depends(require_rate_limit("client_doc_signed_url", 30, 60))],
)
def get_client_document_download_url(
    doc_id: str,
    ctx: AuthContext = Depends(require_roles(Role.CLIENT_OWNER.value)),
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
        if doc.owner_user_id != ctx.user.id:
            with runtime.db.audit_session() as audit_sess:
                runtime.audit_writer.append(
                    audit_sess,
                    actor_id=ctx.user.id,
                    actor_role=ctx.user.role,
                    action=AuditAction.IDOR_ATTEMPT_DETECTED.value,
                    resource_type="document",
                    resource_id=doc_id,
                    case_id=doc.case_id,
                    outcome="DENIED",
                    ip_hash=ctx.ip_hash,
                )
            raise ApiError(
                status_code=404,
                code=ErrorCode.RESOURCE_NOT_FOUND,
                message="Không tìm thấy tài liệu yêu cầu.",
            )

    return issue_signed_download_url(
        runtime=runtime,
        doc=doc,
        issued_to_user_id=ctx.user.id,
        actor_role=ctx.user.role,
        ip_hash=ctx.ip_hash,
    )


@router.get(
    "/api/v1/documents/signed/{token}",
    dependencies=[Depends(require_rate_limit("doc_signed_download", 30, 60))],
)
def download_signed_document(
    token: str,
    request: Request,
    ctx: AuthContext = Depends(require_authenticated),
    runtime: AppRuntime = Depends(get_runtime),
) -> Response:
    """Single-use atomic C4 signed download bound to authenticated session + RFC 5987 Vietnamese header."""
    parts = token.split(".")
    if len(parts) != 3:
        raise ApiError(
            status_code=401,
            code=ErrorCode.AUTH_TOKEN_INVALID,
            message="Liên kết tải xuống không hợp lệ hoặc đã hết hạn.",
        )
    raw_token = parts[0]
    token_hash = SignedDownloadTokenSigner.hash_token(raw_token)
    now = datetime.now(UTC)

    with runtime.db.doc_session() as doc_sess:
        tok_row = doc_sess.execute(
            select(SignedDownloadToken).where(SignedDownloadToken.token_hash == token_hash)
        ).scalar_one_or_none()
        if tok_row is None:
            raise ApiError(
                status_code=401,
                code=ErrorCode.AUTH_TOKEN_INVALID,
                message="Liên kết tải xuống không hợp lệ hoặc đã hết hạn.",
            )

        # Bind signed download token strictly to the authenticated user it was issued to (AUTH-07)
        if tok_row.issued_to_user_id != ctx.user.id:
            with runtime.db.audit_session() as audit_sess:
                runtime.audit_writer.append(
                    audit_sess,
                    actor_id=ctx.user.id,
                    actor_role=ctx.user.role,
                    action=AuditAction.IDOR_ATTEMPT_DETECTED.value,
                    resource_type="signed_download_token",
                    resource_id=tok_row.document_id,
                    outcome="DENIED",
                    ip_hash=ctx.ip_hash,
                )
            raise ApiError(
                status_code=403,
                code=ErrorCode.OWNERSHIP_DENIED,
                message="Liên kết tải xuống không thuộc phiên đăng nhập hiện tại.",
            )

        exp = (
            tok_row.expires_at.replace(tzinfo=UTC)
            if tok_row.expires_at.tzinfo is None
            else tok_row.expires_at
        )
        if exp <= now or tok_row.used_at is not None:
            raise ApiError(
                status_code=401,
                code=ErrorCode.AUTH_TOKEN_INVALID,
                message="Liên kết tải xuống đã được sử dụng hoặc đã hết hạn (tối đa 5 phút). Vui lòng tạo liên kết mới.",
            )

        doc = doc_sess.get(Document, tok_row.document_id)
        if doc is None or doc.deleted_at is not None:
            raise ApiError(
                status_code=404,
                code=ErrorCode.RESOURCE_NOT_FOUND,
                message="Tài liệu không còn tồn tại.",
            )

        sig_ok, _ = SignedDownloadTokenSigner.verify_token(
            runtime.settings.get_session_secret_str(), token, doc.id
        )
        if not sig_ok:
            raise ApiError(
                status_code=401,
                code=ErrorCode.AUTH_TOKEN_INVALID,
                message="Liên kết tải xuống không hợp lệ hoặc đã hết hạn.",
            )

        # Re-verify current authorization at download time (handles POA revocation mid-TTL — AUTH-07)
        if ctx.user.role == Role.CLIENT_OWNER.value:
            if doc.owner_user_id != ctx.user.id:
                raise ApiError(
                    status_code=403,
                    code=ErrorCode.OWNERSHIP_DENIED,
                    message="Bạn không có quyền tải xuống tài liệu này.",
                )
        elif ctx.user.role in INTERNAL_ROLES:
            with runtime.db.core_session() as core_sess:
                case_obj = core_sess.get(Case, doc.case_id)
                poas = core_sess.execute(
                    select(PowerOfAttorney).where(PowerOfAttorney.case_id == doc.case_id)
                ).scalars().all()
                has_valid_poa = any(
                    is_poa_currently_valid(
                        status=p.status,
                        valid_from=p.valid_from,
                        valid_until=p.valid_until,
                        revoked_at=p.revoked_at,
                    )[0]
                    for p in poas
                )
                allowed, err_code, err_msg = check_admin_document_access(
                    actor_role=ctx.user.role,
                    actor_user_id=ctx.user.id,
                    doc_type=doc.doc_type,
                    case_assigned_operator_id=case_obj.assigned_operator_id if case_obj else None,
                    has_active_approved_poa=has_valid_poa,
                )
                if not allowed:
                    raise ApiError(
                        status_code=403,
                        code=err_code or ErrorCode.DOCUMENT_CLASSIFICATION_FORBIDDEN,
                        message=err_msg,
                    )

        # Decrypt BEFORE consuming token so transient vault errors don't burn tokens before header build
        blob_meta = StoredBlobMeta(
            storage_provider=doc.storage_provider,
            storage_object_key=doc.storage_object_key,
            key_version=doc.key_version,
            wrapped_dek=doc.wrapped_dek,
            plaintext_sha256=doc.plaintext_sha256,
            size_bytes=doc.size_bytes,
        )
        plaintext = runtime.vault_service.decrypt_stream(
            blob_meta, UUID(doc.id), UUID(doc.case_id), doc.doc_type
        )
        content_disposition = build_rfc5987_content_disposition(_decrypt_doc_filename(doc, runtime))

        # Atomic single-use token consumption (AUTH-07 / IF-04)
        upd = doc_sess.execute(
            update(SignedDownloadToken)
            .where(
                SignedDownloadToken.token_hash == token_hash,
                SignedDownloadToken.used_at.is_(None),
            )
            .values(used_at=now)
        )
        doc_sess.commit()
        if upd.rowcount != 1:
            raise ApiError(
                status_code=401,
                code=ErrorCode.AUTH_TOKEN_INVALID,
                message="Liên kết tải xuống chỉ dùng một lần và đã được sử dụng.",
            )

    with runtime.db.audit_session() as audit_sess:
        runtime.audit_writer.append(
            audit_sess,
            actor_id=ctx.user.id,
            actor_role=ctx.user.role,
            action=AuditAction.DOC_DOWNLOADED.value,
            resource_type="document",
            resource_id=doc.id,
            case_id=doc.case_id,
            outcome="SUCCESS",
            ip_hash=ctx.ip_hash,
            metadata={"doc_type": doc.doc_type, "path": request.url.path[:64]},
        )

    return Response(
        content=plaintext,
        media_type=doc.mime_type,
        headers={
            "Content-Disposition": content_disposition,
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store, private, max-age=0",
            "Pragma": "no-cache",
        },
    )


@router.post(
    "/api/v1/client/cases/{case_id}/poa/revoke",
    dependencies=[Depends(require_rate_limit("client_poa_revoke", 10, 60))],
)
def revoke_client_poa(
    case_id: str,
    ctx: AuthContext = Depends(require_roles(Role.CLIENT_OWNER.value, check_csrf=True)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    """Art. 569 BLDS 2015: Unilateral revocation immediately disables representative submission."""
    now = datetime.now(UTC)
    revoked_ids: list[str] = []

    with runtime.db.core_session() as core_sess:
        case_obj = _load_owned_case(core_sess, case_id, ctx, runtime)
        poas = core_sess.execute(
            select(PowerOfAttorney).where(
                PowerOfAttorney.case_id == case_obj.id,
                PowerOfAttorney.status.in_(
                    [
                        PoaStatus.POA_APPROVED.value,
                        PoaStatus.POA_PENDING_REVIEW.value,
                        PoaStatus.POA_REVISION_REQUIRED.value,
                    ]
                ),
            )
        ).scalars().all()

        for poa in poas:
            poa.status = PoaStatus.POA_REVOKED.value
            poa.revoked_at = now
            core_sess.add(poa)
            revoked_ids.append(poa.id)

        case_obj.is_representative_submission = False
        core_sess.add(case_obj)
        core_sess.add(
            CaseStepEvent(
                case_id=case_obj.id,
                from_status=case_obj.current_status,
                to_status=case_obj.current_status,
                actor_user_id=ctx.user.id,
                actor_role=ctx.user.role,
                public_note="Chủ quán đã thực hiện quyền đơn phương thu hồi Giấy ủy quyền theo Điều 569 BLDS 2015. Chế độ đại diện nộp thay đã tự động khóa.",
            )
        )
        core_sess.commit()

    # Keep resource_id strictly bounded within VARCHAR(128) (EV-11)
    audit_res_id = revoked_ids[0] if len(revoked_ids) == 1 else case_id
    with runtime.db.audit_session() as audit_sess:
        runtime.audit_writer.append(
            audit_sess,
            actor_id=ctx.user.id,
            actor_role=ctx.user.role,
            action=AuditAction.POA_REVOKED.value,
            resource_type="power_of_attorney",
            resource_id=audit_res_id,
            case_id=case_id,
            outcome="SUCCESS",
            ip_hash=ctx.ip_hash,
            metadata={
                "revoked_count": len(revoked_ids),
                "revoked_poa_ids": revoked_ids[:20],
                "is_representative_submission": False,
            },
        )

    return {
        "case_id": case_id,
        "revoked_poa_ids": revoked_ids,
        "poa_status": PoaStatus.POA_REVOKED.value,
        "is_representative_submission": False,
        "revoked_at": now.isoformat(),
    }


@router.get(
    "/api/v1/client/cases/{case_id}/invoices",
    dependencies=[Depends(require_rate_limit("client_invoices_list", 60, 60))],
)
def list_client_case_invoices(
    case_id: str,
    ctx: AuthContext = Depends(require_roles(Role.CLIENT_OWNER.value)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    with runtime.db.core_session() as core_sess:
        case_obj = _load_owned_case(core_sess, case_id, ctx, runtime)
        invoices = core_sess.execute(
            select(ServiceFeeInvoice)
            .where(ServiceFeeInvoice.case_id == case_obj.id)
            .order_by(ServiceFeeInvoice.created_at.desc())
        ).scalars().all()

    return {
        "case_id": case_id,
        "invoices": [
            {
                "id": inv.id,
                "invoice_code": inv.invoice_code,
                "package_code": inv.package_code,
                "amount_vnd": inv.amount_vnd,
                "status": inv.status,
                "payment_method": inv.payment_method,
                "refund_policy_tier": inv.refund_policy_tier,
                "refund_amount_vnd": inv.refund_amount_vnd,
                "paid_at": inv.paid_at.isoformat() if inv.paid_at else None,
                "bank_transfer_instructions": runtime.payment_adapter.get_bank_transfer_instructions(
                    inv.invoice_code, inv.amount_vnd
                ),
                "disclaimer": {
                    "code": "DISC_INVOICE",
                    "locked": True,
                    "text": LOCKED_DISCLAIMERS["DISC_INVOICE"],
                },
            }
            for inv in invoices
        ],
        "disclaimer": {
            "code": "DISC_INVOICE",
            "locked": True,
            "text": LOCKED_DISCLAIMERS["DISC_INVOICE"],
        },
    }


@router.post(
    "/api/v1/client/invoices/{invoice_id}/pay-simulate",
    dependencies=[Depends(require_rate_limit("client_pay_simulate", 10, 60))],
)
def simulate_client_invoice_payment(
    invoice_id: str,
    payload: SimulatePaymentBody,
    ctx: AuthContext = Depends(require_roles(Role.CLIENT_OWNER.value, check_csrf=True)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    # AUTH-05: Hard block in production regardless of PAYMENT_ADAPTER_MODE
    if runtime.settings.is_production or runtime.settings.payment_adapter_mode != "simulated":
        raise ApiError(
            status_code=403,
            code=ErrorCode.RBAC_FORBIDDEN,
            message="Chế độ thanh toán mô phỏng bị khóa hoàn toàn trên môi trường Production.",
        )

    with runtime.db.core_session() as core_sess:
        invoice = core_sess.get(ServiceFeeInvoice, invoice_id)
        if invoice is None:
            raise ApiError(
                status_code=404,
                code=ErrorCode.RESOURCE_NOT_FOUND,
                message="Không tìm thấy phiếu phí dịch vụ.",
            )
        _load_owned_case(core_sess, invoice.case_id, ctx, runtime)
        if invoice.status == InvoiceStatus.PAID.value:
            return {
                "status": "already_paid",
                "invoice_id": invoice.id,
                "invoice_code": invoice.invoice_code,
                "invoice_status": invoice.status,
            }
        # EV-03 / IF-03: Block simulated payment against refunded/cancelled/pending-refund invoices
        if invoice.status not in (
            InvoiceStatus.UNPAID.value,
            InvoiceStatus.PENDING_VERIFICATION.value,
        ):
            raise ApiError(
                status_code=409,
                code=ErrorCode.INVALID_STATE_TRANSITION,
                message=f"Không thể thanh toán phiếu đang ở trạng thái {invoice.status}.",
            )
        inv_code = invoice.invoice_code
        amount_vnd = invoice.amount_vnd

    raw_body, headers, _body_dict = runtime.payment_adapter.build_simulated_webhook_payload(
        provider=payload.provider,
        invoice_code=inv_code,
        amount_vnd=amount_vnd,
    )
    result = process_payment_webhook_event(
        runtime=runtime,
        provider=payload.provider,
        raw_body=raw_body,
        signature=headers["X-TuneRight-Signature"],
        timestamp_str=headers["X-Webhook-Timestamp"],
        idempotency_key=headers["X-Idempotency-Key"],
        ip_hash=ctx.ip_hash,
        actor_id=ctx.user.id,
        actor_role=ctx.user.role,
    )
    return {
        **result,
        "simulated": True,
        "disclaimer": {
            "code": "DISC_INVOICE",
            "locked": True,
            "text": LOCKED_DISCLAIMERS["DISC_INVOICE"],
        },
    }


@router.post(
    "/api/v1/client/invoices/{invoice_id}/refund-request",
    dependencies=[Depends(require_rate_limit("client_refund_request", 5, 3600))],
)
def request_client_refund(
    invoice_id: str,
    payload: RefundRequestBody,
    ctx: AuthContext = Depends(require_roles(Role.CLIENT_OWNER.value, check_csrf=True)),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    """Guardrail 3: 100% before Step 3 | 50% at Step 3-4 | 409 REFUND_NOT_ELIGIBLE at Step 5+."""
    with runtime.db.core_session() as core_sess:
        invoice = core_sess.get(ServiceFeeInvoice, invoice_id)
        if invoice is None:
            raise ApiError(
                status_code=404,
                code=ErrorCode.RESOURCE_NOT_FOUND,
                message="Không tìm thấy phiếu phí dịch vụ.",
            )
        case_obj = _load_owned_case(core_sess, invoice.case_id, ctx, runtime)

        if invoice.status != InvoiceStatus.PAID.value:
            raise ApiError(
                status_code=409,
                code=ErrorCode.REFUND_NOT_ELIGIBLE,
                message="Chỉ có thể gửi yêu cầu hoàn phí đối với phiếu phí dịch vụ đã thanh toán.",
            )

        tier, suggested_refund = compute_refund_policy(case_obj.step_number, invoice.amount_vnd)
        if tier == "NO_REFUND_0":
            raise ApiError(
                status_code=409,
                code=ErrorCode.REFUND_NOT_ELIGIBLE,
                message=(
                    "Hồ sơ đã hoàn tất bàn giao Bước 5 nên không thuộc diện áp dụng hoàn phí dịch vụ "
                    "theo Chính sách Phí dịch vụ & Hoàn/Hủy công khai."
                ),
            )

        invoice.status = InvoiceStatus.REFUND_PENDING.value
        invoice.refund_policy_tier = tier
        invoice.refund_amount_vnd = suggested_refund
        invoice.refund_reason = payload.reason
        old_status = case_obj.current_status
        case_obj.current_status = CaseStatus.CANCELLED_REFUND_PENDING.value
        core_sess.add(invoice)
        core_sess.add(case_obj)
        core_sess.add(
            CaseStepEvent(
                case_id=case_obj.id,
                from_status=old_status,
                to_status=CaseStatus.CANCELLED_REFUND_PENDING.value,
                actor_user_id=ctx.user.id,
                actor_role=ctx.user.role,
                public_note=f"Chủ quán đã gửi yêu cầu hủy dịch vụ & hoàn phí theo mốc chính sách ({tier}).",
            )
        )
        core_sess.commit()

    with runtime.db.audit_session() as audit_sess:
        runtime.audit_writer.append(
            audit_sess,
            actor_id=ctx.user.id,
            actor_role=ctx.user.role,
            action=AuditAction.REFUND_REQUESTED.value,
            resource_type="service_fee_invoice",
            resource_id=invoice_id,
            case_id=case_obj.id,
            outcome="SUCCESS",
            ip_hash=ctx.ip_hash,
            metadata={"refund_policy_tier": tier, "suggested_refund_vnd": suggested_refund},
        )

    return {
        "invoice_id": invoice_id,
        "status": InvoiceStatus.REFUND_PENDING.value,
        "refund_policy_tier": tier,
        "suggested_refund_amount_vnd": suggested_refund,
        "step_number_at_request": case_obj.step_number,
    }
