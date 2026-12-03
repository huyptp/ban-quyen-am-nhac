"""RBAC 8-Role Authorization Matrix & C4 Document Classification Guard (OWASP ASVS V4)."""

from __future__ import annotations

from datetime import date

from packages.shared.constants import (
    C4_LEGAL_RESTRICTED_DOC_TYPES,
    DocumentType,
    ErrorCode,
    PoaStatus,
    Role,
)

# Lead viewing roles (FINANCE_ACCOUNTING strictly excluded per Gate 1 & Gate 2)
LEAD_READ_ROLES: frozenset[str] = frozenset(
    {
        Role.ADMIN_COORDINATOR.value,
        Role.SALES_ADVISOR.value,
        Role.LEGAL_RISK.value,
        Role.CUSTOMER_CARE.value,
        Role.CASE_OPERATOR.value,
    }
)

LEAD_CONVERT_ROLES: frozenset[str] = frozenset(
    {
        Role.ADMIN_COORDINATOR.value,
        Role.SALES_ADVISOR.value,
    }
)

CASE_STEP_UPDATE_ROLES: frozenset[str] = frozenset(
    {
        Role.ADMIN_COORDINATOR.value,
        Role.CASE_OPERATOR.value,
    }
)

INVOICE_CREATE_ROLES: frozenset[str] = frozenset(
    {
        Role.FINANCE_ACCOUNTING.value,
        Role.SALES_ADVISOR.value,
    }
)

AUDIT_READ_ROLES: frozenset[str] = frozenset(
    {
        Role.ADMIN_COORDINATOR.value,
        Role.LEGAL_RISK.value,
        Role.FINANCE_ACCOUNTING.value,
    }
)

DSAR_REVIEW_ROLES: frozenset[str] = frozenset(
    {
        Role.ADMIN_COORDINATOR.value,
        Role.LEGAL_RISK.value,
        Role.FINANCE_ACCOUNTING.value,
    }
)

FINANCE_AUDIT_ACTIONS: frozenset[str] = frozenset(
    {
        "INVOICE_CREATED",
        "PAYMENT_WEBHOOK_VERIFIED",
        "PAYMENT_WEBHOOK_REJECTED",
        "PAYMENT_CONFIRMED",
        "REFUND_REQUESTED",
        "REFUND_PROCESSED",
    }
)


def check_admin_document_access(
    *,
    actor_role: str,
    actor_user_id: str,
    doc_type: str,
    case_assigned_operator_id: str | None,
    has_active_approved_poa: bool,
) -> tuple[bool, ErrorCode | None, str]:
    """Enforce C4 Document Classification & Least Privilege (Threat T-06, SEC-04, SEC-05)."""
    # SALES_ADVISOR & CUSTOMER_CARE are strictly forbidden from all C4 documents
    if actor_role in (Role.SALES_ADVISOR.value, Role.CUSTOMER_CARE.value):
        return (
            False,
            ErrorCode.DOCUMENT_CLASSIFICATION_FORBIDDEN,
            "Vai trò của bạn không được phép truy cập tài liệu mật C4 (CCCD, ĐKKD, Sơ đồ, Giấy ủy quyền).",
        )

    # FINANCE_ACCOUNTING can ONLY access PAYMENT_RECEIPT (never CCCD/DKKD/FloorPlan/POA)
    if actor_role == Role.FINANCE_ACCOUNTING.value:
        if doc_type == DocumentType.PAYMENT_RECEIPT.value:
            return True, None, "ok"
        return (
            False,
            ErrorCode.DOCUMENT_CLASSIFICATION_FORBIDDEN,
            "Vai trò Tài chính – Kế toán chỉ được xem biên lai thanh toán phí dịch vụ, không được xem CCCD/ĐKKD/Giấy ủy quyền.",
        )

    # LEGAL_RISK & ADMIN_COORDINATOR (already MFA-verified by dependency)
    if actor_role in (Role.LEGAL_RISK.value, Role.ADMIN_COORDINATOR.value):
        return True, None, "ok"

    # CASE_OPERATOR: only assigned cases, NEVER PAYMENT_RECEIPT, and C4 legal docs ONLY after active approved POA
    if actor_role == Role.CASE_OPERATOR.value:
        if case_assigned_operator_id != actor_user_id:
            return (
                False,
                ErrorCode.RBAC_FORBIDDEN,
                "Bạn chỉ được truy cập hồ sơ và tài liệu thuộc các hồ sơ được phân công trực tiếp.",
            )
        if doc_type == DocumentType.PAYMENT_RECEIPT.value:
            return (
                False,
                ErrorCode.DOCUMENT_CLASSIFICATION_FORBIDDEN,
                "Chuyên viên Vận hành chỉ xem trạng thái thanh toán, không được tải biên lai tài chính C4.",
            )
        if doc_type in C4_LEGAL_RESTRICTED_DOC_TYPES and not has_active_approved_poa:
            return (
                False,
                ErrorCode.DOCUMENT_CLASSIFICATION_FORBIDDEN,
                "Chuyên viên Vận hành chỉ được mở tài liệu C4 sau khi Bộ phận Pháp lý phê duyệt Giấy ủy quyền còn hiệu lực.",
            )
        return True, None, "ok"

    return False, ErrorCode.RBAC_FORBIDDEN, "Không có quyền truy cập tài liệu."


def is_poa_currently_valid(
    *,
    status: str,
    valid_from: date | None,
    valid_until: date | None,
    revoked_at: object | None,
    today: date | None = None,
) -> tuple[bool, ErrorCode | None]:
    """Check BLDS 2015 POA validity for Guardrail 1."""
    check_day = date.today() if today is None else today
    if revoked_at is not None or status != PoaStatus.POA_APPROVED.value:
        return False, ErrorCode.POA_NOT_APPROVED
    if valid_from is None or valid_until is None:
        return False, ErrorCode.POA_NOT_APPROVED
    if not (valid_from <= check_day <= valid_until):
        return False, ErrorCode.POA_EXPIRED
    return True, None
