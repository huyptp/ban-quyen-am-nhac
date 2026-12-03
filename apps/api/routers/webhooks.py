"""Group 6 — Payment Webhooks (VietQR / VNPay HMAC-SHA256 + Anti-Replay <= 300s + Idempotency).

QA Round 1 Hardening (EV-03 / IF-03 / IF-10):
- Caps raw body at 64 KB before parsing.
- Validates JSON via strict Pydantic schema (rejects non-dict payloads, strings/bools/lists for amount_vnd).
- Verifies provider match (if supplied) and only marks PAID when payload.status == "PAID".
- Rejects webhooks targeting already REFUNDED/CANCELLED/REFUND_PENDING invoices with 409 INVALID_STATE_TRANSITION.
- Catches IntegrityError race on concurrent duplicate retries and returns 200 idempotent cleanly.
- Offloads sync DB/HMAC processing via run_in_threadpool so async event loop is never blocked.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any, Literal

from fastapi import APIRouter, Depends, Header, Request
from pydantic import BaseModel, Field, StrictInt, ValidationError, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool

from apps.api.errors import ApiError
from apps.api.security.deps import AppRuntime, get_client_ip, get_runtime, require_rate_limit
from packages.database.models_core import PaymentWebhookEvent, ServiceFeeInvoice
from packages.shared.constants import AuditAction, ErrorCode, InvoiceStatus, Role
from packages.shared.crypto import sha256_hex

router = APIRouter(prefix="/api/v1/webhooks", tags=["Payment Webhooks"])

MAX_WEBHOOK_BODY_BYTES = 65_536  # 64 KB
_NON_PAYABLE_INVOICE_STATES = frozenset(
    {
        InvoiceStatus.REFUND_PENDING.value,
        InvoiceStatus.REFUNDED_100.value,
        InvoiceStatus.REFUNDED_PARTIAL.value,
        InvoiceStatus.CANCELLED.value,
    }
)


class PaymentWebhookPayload(BaseModel):
    event_id: str | None = Field(default=None, max_length=128)
    provider: Literal["vietqr", "vnpay"] | None = None
    invoice_code: str = Field(min_length=3, max_length=64)
    amount_vnd: StrictInt = Field(gt=0, le=50_000_000)
    status: str = Field(default="PAID", min_length=2, max_length=32)

    @field_validator("event_id", mode="before")
    @classmethod
    def _clean_event_id(cls, v: Any) -> Any:
        if isinstance(v, str):
            s = v.strip()
            return s or None
        return v

    @field_validator("invoice_code", "status", mode="before")
    @classmethod
    def _clean_required(cls, v: Any) -> Any:
        return v.strip() if isinstance(v, str) else v

    @field_validator("provider", mode="before")
    @classmethod
    def _norm_provider(cls, v: Any) -> Any:
        return v.strip().lower() if isinstance(v, str) else v


def process_payment_webhook_event(
    *,
    runtime: AppRuntime,
    provider: str,
    raw_body: bytes,
    signature: str | None,
    timestamp_str: str | None,
    idempotency_key: str | None,
    ip_hash: str,
    actor_id: str | None = None,
    actor_role: str = Role.GUEST.value,
) -> dict[str, Any]:
    """Shared verification + anti-replay + strict validation + idempotent processor."""
    if len(raw_body) > MAX_WEBHOOK_BODY_BYTES:
        raise ApiError(
            status_code=413,
            code=ErrorCode.FILE_TOO_LARGE,
            message="Kích thước gói tin webhook vượt quá giới hạn 64 KB.",
        )

    valid_sig, reason = runtime.payment_adapter.verify_webhook(
        timestamp_str=timestamp_str,
        signature=signature,
        raw_body=raw_body,
        max_skew_seconds=300,
    )
    payload_hash = sha256_hex(raw_body)

    if not valid_sig:
        with runtime.db.audit_session() as audit_sess:
            runtime.audit_writer.append(
                audit_sess,
                actor_id=actor_id,
                actor_role=actor_role,
                action=AuditAction.PAYMENT_WEBHOOK_REJECTED.value,
                resource_type="payment_webhook",
                resource_id=provider,
                outcome="DENIED",
                ip_hash=ip_hash,
                metadata={"provider": provider, "reason": reason, "payload_sha256": payload_hash},
            )
        raise ApiError(
            status_code=401,
            code=ErrorCode.WEBHOOK_SIGNATURE_INVALID,
            message="Chữ ký xác thực webhook không hợp lệ hoặc dấu thời gian đã quá hạn (300 giây).",
        )

    if not idempotency_key or not idempotency_key.strip():
        raise ApiError(
            status_code=400,
            code=ErrorCode.VALIDATION_ERROR,
            message="Thiếu header X-Idempotency-Key bắt buộc.",
        )

    idem_clean = idempotency_key.strip()[:128]
    try:
        decoded = json.loads(raw_body.decode("utf-8"))
    except Exception as exc:
        raise ApiError(
            status_code=400,
            code=ErrorCode.VALIDATION_ERROR,
            message="Nội dung JSON webhook không hợp lệ.",
        ) from exc

    if not isinstance(decoded, dict):
        raise ApiError(
            status_code=400,
            code=ErrorCode.VALIDATION_ERROR,
            message="Nội dung webhook phải là đối tượng JSON hợp lệ.",
        )

    try:
        parsed = PaymentWebhookPayload.model_validate(decoded)
    except ValidationError as exc:
        raise ApiError(
            status_code=400,
            code=ErrorCode.VALIDATION_ERROR,
            message="Cấu trúc trường dữ liệu webhook không hợp lệ.",
            details=[{"field": str(e.get("loc")), "reason": str(e.get("msg"))} for e in exc.errors()],
        ) from exc

    if parsed.provider is not None and parsed.provider != provider.lower():
        raise ApiError(
            status_code=400,
            code=ErrorCode.VALIDATION_ERROR,
            message="Trường provider trong payload không khớp cổng thanh toán đích.",
        )

    event_id = (parsed.event_id or idem_clean)[:128]
    invoice_code = parsed.invoice_code
    paid_amount = int(parsed.amount_vnd)
    webhook_status = parsed.status.upper()

    with runtime.db.core_session() as core_sess:
        # 1. Idempotency check (Threat T-15 / SEC-23)
        existing_evt = core_sess.execute(
            select(PaymentWebhookEvent).where(
                (PaymentWebhookEvent.idempotency_key == idem_clean)
                | (PaymentWebhookEvent.event_id == event_id)
            )
        ).scalar_one_or_none()
        if existing_evt is not None:
            inv_existing = core_sess.execute(
                select(ServiceFeeInvoice).where(ServiceFeeInvoice.invoice_code == invoice_code)
            ).scalar_one_or_none()
            return {
                "status": "already_processed",
                "idempotent": True,
                "event_id": existing_evt.event_id,
                "invoice_code": invoice_code,
                "invoice_status": inv_existing.status if inv_existing else None,
            }

        invoice = core_sess.execute(
            select(ServiceFeeInvoice).where(ServiceFeeInvoice.invoice_code == invoice_code)
        ).scalar_one_or_none()
        if invoice is None:
            raise ApiError(
                status_code=404,
                code=ErrorCode.RESOURCE_NOT_FOUND,
                message="Không tìm thấy phiếu phí dịch vụ tương ứng với giao dịch.",
            )

        if paid_amount != invoice.amount_vnd:
            raise ApiError(
                status_code=400,
                code=ErrorCode.VALIDATION_ERROR,
                message="Số tiền trên webhook không khớp giá trị phiếu phí dịch vụ.",
            )

        # Reject payment confirmation against already refunded/cancelled invoices (EV-03 / IF-03)
        if invoice.status in _NON_PAYABLE_INVOICE_STATES:
            raise ApiError(
                status_code=409,
                code=ErrorCode.INVALID_STATE_TRANSITION,
                message=f"Không thể ghi nhận thanh toán cho phiếu đang ở trạng thái {invoice.status}.",
            )

        now = datetime.now(UTC)
        core_sess.add(
            PaymentWebhookEvent(
                provider=provider,
                event_id=event_id,
                idempotency_key=idem_clean,
                signature_valid=True,
                payload_sha256=payload_hash,
                processed_at=now,
            )
        )

        # Only mark PAID when webhook status is explicitly PAID and invoice is payable
        if webhook_status == "PAID" and invoice.status in (
            InvoiceStatus.UNPAID.value,
            InvoiceStatus.PENDING_VERIFICATION.value,
        ):
            invoice.status = InvoiceStatus.PAID.value
            invoice.payment_method = provider.upper()
            invoice.idempotency_key = idem_clean
            invoice.paid_at = now
            core_sess.add(invoice)

        try:
            core_sess.commit()
        except IntegrityError:
            # Concurrent duplicate delivery race resolved cleanly as idempotent 200 (IF-03)
            core_sess.rollback()
            inv_after = core_sess.execute(
                select(ServiceFeeInvoice).where(ServiceFeeInvoice.invoice_code == invoice_code)
            ).scalar_one_or_none()
            return {
                "status": "already_processed",
                "idempotent": True,
                "event_id": event_id,
                "invoice_code": invoice_code,
                "invoice_status": inv_after.status if inv_after else None,
            }

        invoice_id = invoice.id
        case_id = invoice.case_id
        actual_invoice_status = invoice.status

    with runtime.db.audit_session() as audit_sess:
        runtime.audit_writer.append(
            audit_sess,
            actor_id=actor_id,
            actor_role=actor_role,
            action=AuditAction.PAYMENT_WEBHOOK_VERIFIED.value,
            resource_type="service_fee_invoice",
            resource_id=invoice_id,
            case_id=case_id,
            outcome="SUCCESS",
            ip_hash=ip_hash,
            metadata={
                "provider": provider,
                "event_id": event_id,
                "invoice_code": invoice_code,
                "webhook_status": webhook_status,
                "invoice_status": actual_invoice_status,
                "amount_vnd": paid_amount,
            },
        )

    return {
        "status": "processed",
        "idempotent": False,
        "event_id": event_id,
        "invoice_id": invoice_id,
        "invoice_code": invoice_code,
        "invoice_status": actual_invoice_status,
    }


@router.post(
    "/payment/{provider}",
    dependencies=[Depends(require_rate_limit("payment_webhook", 30, 60))],
)
async def receive_payment_webhook(
    provider: Literal["vietqr", "vnpay"],
    request: Request,
    x_tuneright_signature: str | None = Header(default=None, alias="X-TuneRight-Signature"),
    x_webhook_timestamp: str | None = Header(default=None, alias="X-Webhook-Timestamp"),
    x_idempotency_key: str | None = Header(default=None, alias="X-Idempotency-Key"),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    content_len_hdr = request.headers.get("content-length")
    if content_len_hdr and content_len_hdr.isdigit() and int(content_len_hdr) > MAX_WEBHOOK_BODY_BYTES:
        raise ApiError(
            status_code=413,
            code=ErrorCode.FILE_TOO_LARGE,
            message="Kích thước gói tin webhook vượt quá giới hạn 64 KB.",
        )

    chunks: list[bytes] = []
    total = 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > MAX_WEBHOOK_BODY_BYTES:
            raise ApiError(
                status_code=413,
                code=ErrorCode.FILE_TOO_LARGE,
                message="Kích thước gói tin webhook vượt quá giới hạn 64 KB.",
            )
        chunks.append(chunk)
    raw_body = b"".join(chunks)

    ip_hash = runtime.blind_hasher.hash_ip(get_client_ip(request, runtime.settings))
    return await run_in_threadpool(
        process_payment_webhook_event,
        runtime=runtime,
        provider=provider,
        raw_body=raw_body,
        signature=x_tuneright_signature,
        timestamp_str=x_webhook_timestamp,
        idempotency_key=x_idempotency_key,
        ip_hash=ip_hash,
    )
