"""System-locked constants for TuneRight Vietnam (Gate 1 & Gate 2).

WARNING: LOCKED_DISCLAIMERS are system-enforced legal compliance texts and MUST NOT
be editable or toggleable via any API endpoint.
"""

from __future__ import annotations

from decimal import Decimal
from enum import StrEnum
from types import MappingProxyType


class Role(StrEnum):
    GUEST = "GUEST"
    CLIENT_OWNER = "CLIENT_OWNER"
    ADMIN_COORDINATOR = "ADMIN_COORDINATOR"
    SALES_ADVISOR = "SALES_ADVISOR"
    LEGAL_RISK = "LEGAL_RISK"
    FINANCE_ACCOUNTING = "FINANCE_ACCOUNTING"
    CUSTOMER_CARE = "CUSTOMER_CARE"
    CASE_OPERATOR = "CASE_OPERATOR"


ACCOUNT_ROLES: frozenset[str] = frozenset(
    {
        Role.CLIENT_OWNER.value,
        Role.ADMIN_COORDINATOR.value,
        Role.SALES_ADVISOR.value,
        Role.LEGAL_RISK.value,
        Role.FINANCE_ACCOUNTING.value,
        Role.CUSTOMER_CARE.value,
        Role.CASE_OPERATOR.value,
    }
)

INTERNAL_ROLES: frozenset[str] = frozenset(
    {
        Role.ADMIN_COORDINATOR.value,
        Role.SALES_ADVISOR.value,
        Role.LEGAL_RISK.value,
        Role.FINANCE_ACCOUNTING.value,
        Role.CUSTOMER_CARE.value,
        Role.CASE_OPERATOR.value,
    }
)

MFA_ENFORCED_ROLES: frozenset[str] = frozenset(
    {
        Role.ADMIN_COORDINATOR.value,
        Role.LEGAL_RISK.value,
        Role.FINANCE_ACCOUNTING.value,
    }
)


class CaseStatus(StrEnum):
    SCREENING_SUBMITTED = "SCREENING_SUBMITTED"
    STEP_1_RECEIVED = "STEP_1_RECEIVED"
    STEP_2_CLASSIFIED = "STEP_2_CLASSIFIED"
    STEP_3_MAPPED = "STEP_3_MAPPED"
    STEP_4_SUPPORTING = "STEP_4_SUPPORTING"
    STEP_5_HANDOVER = "STEP_5_HANDOVER"
    RENEWAL_TRACKING = "RENEWAL_TRACKING"
    CANCELLED_BEFORE_PAYMENT = "CANCELLED_BEFORE_PAYMENT"
    CANCELLED_REFUND_PENDING = "CANCELLED_REFUND_PENDING"
    CANCELLED_REFUNDED = "CANCELLED_REFUNDED"
    ON_HOLD_MISSING_DOCS = "ON_HOLD_MISSING_DOCS"


CASE_STATUS_STEP_MAP: MappingProxyType[str, int] = MappingProxyType(
    {
        CaseStatus.SCREENING_SUBMITTED.value: 0,
        CaseStatus.STEP_1_RECEIVED.value: 1,
        CaseStatus.STEP_2_CLASSIFIED.value: 2,
        CaseStatus.STEP_3_MAPPED.value: 3,
        CaseStatus.STEP_4_SUPPORTING.value: 4,
        CaseStatus.STEP_5_HANDOVER.value: 5,
        CaseStatus.RENEWAL_TRACKING.value: 5,
        CaseStatus.CANCELLED_BEFORE_PAYMENT.value: 0,
        CaseStatus.CANCELLED_REFUND_PENDING.value: 0,
        CaseStatus.CANCELLED_REFUNDED.value: 0,
        CaseStatus.ON_HOLD_MISSING_DOCS.value: 0,
    }
)

STEP_NUMBER_TO_STATUS_MAP: MappingProxyType[int, str] = MappingProxyType(
    {
        1: CaseStatus.STEP_1_RECEIVED.value,
        2: CaseStatus.STEP_2_CLASSIFIED.value,
        3: CaseStatus.STEP_3_MAPPED.value,
        4: CaseStatus.STEP_4_SUPPORTING.value,
        5: CaseStatus.STEP_5_HANDOVER.value,
    }
)

CASE_STATUS_LABELS_VI: MappingProxyType[str, str] = MappingProxyType(
    {
        CaseStatus.SCREENING_SUBMITTED.value: "Đã tiếp nhận Sàng lọc nhu cầu ban đầu",
        CaseStatus.STEP_1_RECEIVED.value: "Bước 1/5: Tiếp nhận chính thức hồ sơ",
        CaseStatus.STEP_2_CLASSIFIED.value: "Bước 2/5: Xác định trường hợp sử dụng âm nhạc",
        CaseStatus.STEP_3_MAPPED.value: "Bước 3/5: Kết nối đầu mối có thẩm quyền",
        CaseStatus.STEP_4_SUPPORTING.value: "Bước 4/5: Hỗ trợ hồ sơ & theo dõi phản hồi",
        CaseStatus.STEP_5_HANDOVER.value: "Bước 5/5: Bàn giao kết quả & biên nhận",
        CaseStatus.RENEWAL_TRACKING.value: "Đồng hành sau bàn giao & nhắc lịch gia hạn",
        CaseStatus.CANCELLED_BEFORE_PAYMENT.value: "Đã hủy trước khi thanh toán phí dịch vụ",
        CaseStatus.CANCELLED_REFUND_PENDING.value: "Đã hủy — Đang xử lý hoàn phí dịch vụ",
        CaseStatus.CANCELLED_REFUNDED.value: "Đã hủy & hoàn tất hoàn phí dịch vụ",
        CaseStatus.ON_HOLD_MISSING_DOCS.value: "Tạm dừng — Đang chờ bổ sung hồ sơ",
    }
)

VALID_CASE_TRANSITIONS: MappingProxyType[str, frozenset[str]] = MappingProxyType(
    {
        CaseStatus.SCREENING_SUBMITTED.value: frozenset(
            {
                CaseStatus.STEP_1_RECEIVED.value,
                CaseStatus.CANCELLED_BEFORE_PAYMENT.value,
            }
        ),
        CaseStatus.STEP_1_RECEIVED.value: frozenset(
            {
                CaseStatus.STEP_2_CLASSIFIED.value,
                CaseStatus.ON_HOLD_MISSING_DOCS.value,
                CaseStatus.CANCELLED_BEFORE_PAYMENT.value,
                CaseStatus.CANCELLED_REFUND_PENDING.value,
            }
        ),
        CaseStatus.STEP_2_CLASSIFIED.value: frozenset(
            {
                CaseStatus.STEP_3_MAPPED.value,
                CaseStatus.ON_HOLD_MISSING_DOCS.value,
                CaseStatus.CANCELLED_BEFORE_PAYMENT.value,
                CaseStatus.CANCELLED_REFUND_PENDING.value,
            }
        ),
        CaseStatus.STEP_3_MAPPED.value: frozenset(
            {
                CaseStatus.STEP_4_SUPPORTING.value,
                CaseStatus.ON_HOLD_MISSING_DOCS.value,
                CaseStatus.CANCELLED_REFUND_PENDING.value,
            }
        ),
        CaseStatus.STEP_4_SUPPORTING.value: frozenset(
            {
                CaseStatus.STEP_5_HANDOVER.value,
                CaseStatus.ON_HOLD_MISSING_DOCS.value,
                CaseStatus.CANCELLED_REFUND_PENDING.value,
            }
        ),
        CaseStatus.STEP_5_HANDOVER.value: frozenset(
            {
                CaseStatus.RENEWAL_TRACKING.value,
            }
        ),
        CaseStatus.RENEWAL_TRACKING.value: frozenset(),
        CaseStatus.ON_HOLD_MISSING_DOCS.value: frozenset(
            {
                CaseStatus.STEP_1_RECEIVED.value,
                CaseStatus.STEP_2_CLASSIFIED.value,
                CaseStatus.STEP_3_MAPPED.value,
                CaseStatus.STEP_4_SUPPORTING.value,
                CaseStatus.CANCELLED_BEFORE_PAYMENT.value,
                CaseStatus.CANCELLED_REFUND_PENDING.value,
            }
        ),
        CaseStatus.CANCELLED_REFUND_PENDING.value: frozenset(
            {
                CaseStatus.CANCELLED_REFUNDED.value,
            }
        ),
        CaseStatus.CANCELLED_BEFORE_PAYMENT.value: frozenset(),
        CaseStatus.CANCELLED_REFUNDED.value: frozenset(),
    }
)


class DataClassification(StrEnum):
    C1_PUBLIC = "C1"
    C2_INTERNAL = "C2"
    C3_BASIC_PII = "C3"
    C4_SENSITIVE_LEGAL = "C4"


class DocumentType(StrEnum):
    BUSINESS_LICENSE = "BUSINESS_LICENSE"
    FLOOR_PLAN = "FLOOR_PLAN"
    POWER_OF_ATTORNEY = "POWER_OF_ATTORNEY"
    ACOUSTIC_SETLIST = "ACOUSTIC_SETLIST"
    PAYMENT_RECEIPT = "PAYMENT_RECEIPT"


DOCUMENT_TYPES: tuple[str, ...] = tuple(item.value for item in DocumentType)

C4_LEGAL_RESTRICTED_DOC_TYPES: frozenset[str] = frozenset(
    {
        DocumentType.BUSINESS_LICENSE.value,
        DocumentType.FLOOR_PLAN.value,
        DocumentType.POWER_OF_ATTORNEY.value,
    }
)

ALLOWED_UPLOAD_EXTENSIONS: frozenset[str] = frozenset(
    {".pdf", ".jpg", ".jpeg", ".png", ".docx", ".csv"}
)
MAX_UPLOAD_SIZE_BYTES: int = 10 * 1024 * 1024  # 10 MB
SIGNED_URL_MAX_TTL_SECONDS: int = 300  # <= 5 minutes


class PoaStatus(StrEnum):
    POA_PENDING_REVIEW = "POA_PENDING_REVIEW"
    POA_APPROVED = "POA_APPROVED"
    POA_REVISION_REQUIRED = "POA_REVISION_REQUIRED"
    POA_REVOKED = "POA_REVOKED"
    POA_EXPIRED = "POA_EXPIRED"


class InvoiceStatus(StrEnum):
    UNPAID = "UNPAID"
    PENDING_VERIFICATION = "PENDING_VERIFICATION"
    PAID = "PAID"
    REFUND_PENDING = "REFUND_PENDING"
    REFUNDED_100 = "REFUNDED_100"
    REFUNDED_PARTIAL = "REFUNDED_PARTIAL"
    CANCELLED = "CANCELLED"


class ConsentPurpose(StrEnum):
    CONSULTATION_TRIAGE = "CONSULTATION_TRIAGE"
    ACCOUNT_PORTAL = "ACCOUNT_PORTAL"
    MARKETING_UPDATES = "MARKETING_UPDATES"
    POA_REPRESENTATION = "POA_REPRESENTATION"


class DsarRequestType(StrEnum):
    ACCESS_EXPORT = "ACCESS_EXPORT"
    RECTIFY = "RECTIFY"
    DELETE_ERASE = "DELETE_ERASE"
    RESTRICT = "RESTRICT"


class DsarStatus(StrEnum):
    SUBMITTED = "SUBMITTED"
    LEGAL_APPROVED = "LEGAL_APPROVED"
    COMPLETED = "COMPLETED"
    PARTIALLY_COMPLETED_LEGAL_HOLD = "PARTIALLY_COMPLETED_LEGAL_HOLD"
    REJECTED = "REJECTED"


class ErrorCode(StrEnum):
    # 400
    VALIDATION_ERROR = "VALIDATION_ERROR"
    CONSENT_REQUIRED = "CONSENT_REQUIRED"
    FILE_TYPE_NOT_ALLOWED = "FILE_TYPE_NOT_ALLOWED"
    FILE_MAGIC_MISMATCH = "FILE_MAGIC_MISMATCH"
    BOT_CHECK_FAILED = "BOT_CHECK_FAILED"
    # 401
    AUTH_REQUIRED = "AUTH_REQUIRED"
    AUTH_INVALID_CREDENTIALS = "AUTH_INVALID_CREDENTIALS"
    AUTH_MFA_REQUIRED = "AUTH_MFA_REQUIRED"
    AUTH_MFA_INVALID = "AUTH_MFA_INVALID"
    AUTH_TOKEN_INVALID = "AUTH_TOKEN_INVALID"  # noqa: S105
    WEBHOOK_SIGNATURE_INVALID = "WEBHOOK_SIGNATURE_INVALID"
    # 403
    RBAC_FORBIDDEN = "RBAC_FORBIDDEN"
    OWNERSHIP_DENIED = "OWNERSHIP_DENIED"
    CSRF_INVALID = "CSRF_INVALID"
    DOCUMENT_CLASSIFICATION_FORBIDDEN = "DOCUMENT_CLASSIFICATION_FORBIDDEN"
    # 404
    RESOURCE_NOT_FOUND = "RESOURCE_NOT_FOUND"
    # 409
    POA_NOT_APPROVED = "POA_NOT_APPROVED"
    POA_EXPIRED = "POA_EXPIRED"
    INVALID_STATE_TRANSITION = "INVALID_STATE_TRANSITION"
    REFUND_NOT_ELIGIBLE = "REFUND_NOT_ELIGIBLE"
    DUPLICATE_IDEMPOTENCY_KEY = "DUPLICATE_IDEMPOTENCY_KEY"
    # 413
    FILE_TOO_LARGE = "FILE_TOO_LARGE"
    # 423
    AUTH_ACCOUNT_LOCKED = "AUTH_ACCOUNT_LOCKED"
    # 429
    RATE_LIMIT_EXCEEDED = "RATE_LIMIT_EXCEEDED"


class AuditAction(StrEnum):
    AUTH_LOGIN_SUCCESS = "AUTH_LOGIN_SUCCESS"
    AUTH_LOGIN_FAILED = "AUTH_LOGIN_FAILED"
    AUTH_ACCOUNT_LOCKED = "AUTH_ACCOUNT_LOCKED"
    AUTH_MFA_SETUP = "AUTH_MFA_SETUP"
    AUTH_MFA_VERIFIED = "AUTH_MFA_VERIFIED"
    AUTH_LOGOUT = "AUTH_LOGOUT"
    AUTH_REGISTERED = "AUTH_REGISTERED"
    RBAC_ACCESS_DENIED = "RBAC_ACCESS_DENIED"
    IDOR_ATTEMPT_DETECTED = "IDOR_ATTEMPT_DETECTED"
    TRIAGE_SUBMITTED = "TRIAGE_SUBMITTED"
    CASE_CREATED = "CASE_CREATED"
    CASE_STEP_CHANGED = "CASE_STEP_CHANGED"
    POA_UPLOADED = "POA_UPLOADED"
    POA_APPROVED = "POA_APPROVED"
    POA_REJECTED = "POA_REJECTED"
    POA_REVOKED = "POA_REVOKED"
    DOC_UPLOADED = "DOC_UPLOADED"
    DOC_SIGNED_URL_ISSUED = "DOC_SIGNED_URL_ISSUED"
    DOC_DOWNLOADED = "DOC_DOWNLOADED"
    DOC_DELETED = "DOC_DELETED"
    INVOICE_CREATED = "INVOICE_CREATED"
    PAYMENT_WEBHOOK_VERIFIED = "PAYMENT_WEBHOOK_VERIFIED"
    PAYMENT_WEBHOOK_REJECTED = "PAYMENT_WEBHOOK_REJECTED"
    PAYMENT_CONFIRMED = "PAYMENT_CONFIRMED"
    REFUND_REQUESTED = "REFUND_REQUESTED"
    REFUND_PROCESSED = "REFUND_PROCESSED"
    BASE_SALARY_UPDATED = "BASE_SALARY_UPDATED"
    CONSENT_GRANTED = "CONSENT_GRANTED"
    CONSENT_WITHDRAWN = "CONSENT_WITHDRAWN"
    DSAR_CREATED = "DSAR_CREATED"
    DSAR_LEGAL_REVIEWED = "DSAR_LEGAL_REVIEWED"
    DSAR_PROCESSED = "DSAR_PROCESSED"
    USER_ADMIN_UPDATED = "USER_ADMIN_UPDATED"
    AUDIT_CHAIN_VERIFIED = "AUDIT_CHAIN_VERIFIED"


# 7 Locked Compliance Disclaimers (Gate 1 — TUNERIGHT_LEGAL_COMPLIANCE.md Section 2.2)
LOCKED_DISCLAIMERS: MappingProxyType[str, str] = MappingProxyType(
    {
        "DISC_FOOTER": (
            "TuneRight là nền tảng trung gian hỗ trợ quy trình bản quyền âm nhạc cho cơ sở F&B "
            "và không gian Acoustic. TuneRight không phải chủ sở hữu quyền, không phải tổ chức đại diện "
            "tập thể quyền, không tự bán quyền hay tự cấp giấy phép sử dụng âm nhạc. Mọi thông tin "
            "trên website mang tính hỗ trợ quy trình, không thay thế tư vấn pháp lý chính thức."
        ),
        "DISC_ESTIMATOR": (
            "Lưu ý quan trọng: Kết quả tiền bản quyền hiển thị ở trên chỉ là mức dự kiến tham khảo "
            "được tính theo khung Phụ lục II Nghị định 17/2023/NĐ-CP và mức lương cơ sở hiện hành. "
            "Mức tiền bản quyền chính thức, phạm vi quyền áp dụng (quyền tác giả, quyền liên quan) "
            "và điều kiện cấp phép phải do chủ thể quyền hoặc tổ chức đại diện tập thể quyền có thẩm quyền "
            "(như VCPMC, RIAV...) xác nhận trực tiếp theo hồ sơ thực tế của cơ sở. Khoản tiền bản quyền "
            "này hoàn toàn tách biệt với phí dịch vụ hỗ trợ quy trình của TuneRight."
        ),
        "DISC_TRIAGE": (
            "Bản tóm tắt nhu cầu và danh mục tài liệu trên đây được tạo tự động dựa trên thông tin sơ bộ "
            "Quý khách cung cấp nhằm mục đích định hướng quy trình chuẩn bị hồ sơ, không phải là kết luận "
            "pháp lý chính thức hay văn bản xác nhận cấp phép."
        ),
        "DISC_INVOICE": (
            "Khoản thanh toán này CHỈ là phí dịch vụ hỗ trợ quy trình của TuneRight, KHÔNG bao gồm "
            "tiền bản quyền âm nhạc. Tiền bản quyền âm nhạc (nếu phát sinh theo xác nhận của đơn vị "
            "có thẩm quyền) sẽ do Quý khách thanh toán trực tiếp cho chủ thể quyền hoặc tổ chức đại diện "
            "tập thể quyền."
        ),
        "DISC_POA": (
            "TuneRight chỉ thực hiện nộp hồ sơ thay Quý khách trong đúng phạm vi, thời hạn ghi tại "
            "Giấy ủy quyền hợp lệ sau khi bộ phận Pháp lý của TuneRight xác minh. Quý khách có quyền "
            "đơn phương thu hồi ủy quyền theo quy định Bộ luật Dân sự 2015."
        ),
        "DISC_ARTICLE": (
            "Bài viết chỉ cung cấp thông tin tổng quan hỗ trợ quy trình tuân thủ bản quyền âm nhạc tại "
            "thời điểm biên soạn, không thay thế ý kiến tư vấn pháp lý chính thức của luật sư hay quyết định "
            "của cơ quan nhà nước/tổ chức quản lý quyền có thẩm quyền."
        ),
        "DISC_STAGING": (
            "Đang vận hành ở môi trường Thử nghiệm (Staging Demo). Vui lòng KHÔNG tải lên ảnh CCCD thật, "
            "Giấy ĐKKD thật hoặc dữ liệu cá nhân thật. Mọi thanh toán trên môi trường này đều là giao dịch mô phỏng."
        ),
    }
)

SURVEY_CITATION_TEXT: str = (
    "Nguồn: Khảo sát nội bộ của TuneRight thực hiện tháng 11/2026 "
    "(n=22 khách đến quán; n=30 chủ quán/ban tổ chức), không đại diện cho toàn thị trường."
)

# 12 Pre-Go-Live Legal Placeholders (Gate 1 & Gate 3 — NEVER invent fake legal entity data)
OWNER_PLACEHOLDERS: MappingProxyType[str, str] = MappingProxyType(
    {
        "legal_entity_name": "[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Tên đầy đủ Công ty / Hộ kinh doanh vận hành TuneRight]",
        "business_registration_no": "[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Số GCN ĐKKD/MST, Ngày cấp, Nơi cấp (Sở KH&ĐT TP.HCM / UBND Quận...)]",
        "legal_representative": "[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Họ và tên Người đại diện pháp luật]",
        "headquarters_address": "[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Số nhà, Đường, Phường/Xã, Quận/Huyện, TP. Hồ Chí Minh]",
        "hotline": "[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Số Hotline chính thức]",
        "zalo_url": "[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Đường dẫn Zalo OA / Zalo tư vấn]",
        "support_email": "[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Email hỗ trợ & tiếp nhận khiếu nại]",
        "dpo_email": "[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Email đầu mối Bảo vệ DLCN (DPO / Pháp lý)]",
        "official_domain": "[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — https://tuneright.vn hoặc tên miền xác nhận]",
        "bank_account_info": "[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Tên chủ tài khoản, Số tài khoản, Ngân hàng]",
        "vat_status_note": "[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Ghi rõ đã bao gồm hoặc chưa bao gồm thuế GTGT theo phương pháp tính thuế]",
        "moit_badge_status": "[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Gắn Logo & Liên kết xác nhận Đã Thông Báo tại online.gov.vn sau Pha 6]",
    }
)

# 6 Mandatory BLDS 2015 Legal Checklist Criteria for POA Approval
POA_CHECKLIST_6_KEYS: tuple[str, ...] = (
    "authorized_signatory_match",
    "clear_identity_unmodified",
    "scope_matches_case",
    "valid_dates_specified",
    "no_royalty_collection_clause",
    "wet_signature_and_stamp_present",
)

POA_CHECKLIST_6_LABELS_VI: MappingProxyType[str, str] = MappingProxyType(
    {
        "authorized_signatory_match": (
            "Đúng người có thẩm quyền ký ủy quyền (Chủ hộ kinh doanh / Người đại diện pháp luật khớp Giấy ĐKKD)"
        ),
        "clear_identity_unmodified": (
            "Thông tin định danh hai bên rõ ràng, không mờ nhòe, không chỉnh sửa cắt ghép"
        ),
        "scope_matches_case": (
            "Phạm vi ủy quyền cụ thể, khớp đúng loại hồ sơ (Nhạc nền / Acoustic) và đầu mối dự kiến nộp"
        ),
        "valid_dates_specified": (
            "Thời hạn ủy quyền ghi rõ ngày bắt đầu và ngày kết thúc còn hiệu lực"
        ),
        "no_royalty_collection_clause": (
            "Không chứa điều khoản gài gắm TuneRight thu hộ tiền bản quyền trái nguyên tắc tách bạch dòng tiền"
        ),
        "wet_signature_and_stamp_present": (
            "Bản tải lên có đầy đủ chữ ký (và con dấu nếu là doanh nghiệp), ngày tháng ký rõ ràng"
        ),
    }
)

# Decree 17/2023/ND-CP Appendix II Region Factors
REGION_FACTORS: MappingProxyType[str, Decimal] = MappingProxyType(
    {
        "HN_HCMC": Decimal("1.00"),
        "URBAN_1": Decimal("0.80"),
        "URBAN_2": Decimal("0.50"),
        "URBAN_3": Decimal("0.20"),
        "REMOTE": Decimal("0.10"),
    }
)

REGION_LABELS_VI: MappingProxyType[str, str] = MappingProxyType(
    {
        "HN_HCMC": "Hà Nội / TP. Hồ Chí Minh (100%)",
        "URBAN_1": "Đô thị loại I (80%)",
        "URBAN_2": "Đô thị loại II (50%)",
        "URBAN_3": "Đô thị loại III (20%)",
        "REMOTE": "Vùng sâu, vùng xa, đặc biệt khó khăn (10%)",
    }
)

# Service packages metadata (Service Fee ONLY, excludes royalty)
DEFAULT_SERVICE_PACKAGES: MappingProxyType[str, dict[str, object]] = MappingProxyType(
    {
        "PKG_SCREENING": {
            "code": "PKG_SCREENING",
            "name_vi": "Sàng lọc nhu cầu ban đầu",
            "fee_min_vnd": 0,
            "fee_max_vnd": 0,
            "billing_unit": "lượt (Miễn phí)",
            "description_vi": (
                "Tiếp nhận loại hình cơ sở, diện tích, nguồn phát nhạc → xuất Bản tóm tắt nhu cầu sơ bộ, "
                "checklist tài liệu & gợi ý đầu mối có thẩm quyền."
            ),
            "is_active": True,
        },
        "PKG_BGM_YEARLY": {
            "code": "PKG_BGM_YEARLY",
            "name_vi": "Hỗ trợ trường hợp sử dụng nhạc nền",
            "fee_min_vnd": 300_000,
            "fee_max_vnd": 500_000,
            "billing_unit": "quán/năm",
            "description_vi": (
                "Lập hồ sơ nhu cầu, xác định đầu mối có thẩm quyền (VCPMC/RIAV/chủ thể quyền), hướng dẫn "
                "chuẩn bị giấy tờ hoặc đại diện nộp thay (CHỈ khi có Giấy ủy quyền hợp lệ), theo dõi 5 bước & nhắc gia hạn."
            ),
            "is_active": True,
        },
        "PKG_ACOUSTIC_SHOW": {
            "code": "PKG_ACOUSTIC_SHOW",
            "name_vi": "Hỗ trợ chương trình Acoustic / đêm nhạc nhỏ",
            "fee_min_vnd": 500_000,
            "fee_max_vnd": 1_500_000,
            "billing_unit": "show",
            "description_vi": (
                "Sàng lọc hình thức biểu diễn trực tiếp, hỗ trợ tổng hợp danh mục tác phẩm (Setlist), "
                "lập checklist kê khai, kết nối đơn vị có thẩm quyền & theo dõi phản hồi trước/sau chương trình."
            ),
            "is_active": True,
        },
    }
)

# Legal Retention Rules (Luat 91/2025/QH15, ND 53/2022/ND-CP, Luat Ke toan)
RETENTION_RULES: MappingProxyType[str, int] = MappingProxyType(
    {
        "c4_legal_docs_months": 12,
        "worm_audit_min_months": 24,
        "worm_audit_recommended_months": 36,
        "consent_records_min_months": 36,
        "accounting_invoice_years_min": 5,
        "accounting_invoice_years_max": 10,
        "dsar_sla_hours": 72,
    }
)

# Decree 17/2023 statutory cap
ROYALTY_STATUTORY_CAP_COEFF: Decimal = Decimal("8.00")
