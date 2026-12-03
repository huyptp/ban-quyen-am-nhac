"""Store 1 — Core Ops DB (core_ops, Data Classification C1/C2).

NO plaintext PII is stored in this store. Cross-store references use loose UUID
strings so PII Vault and WORM Audit Store can be hosted on physically isolated
Vietnam IDC servers in Phase 6 without schema changes.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from uuid import uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from packages.shared.constants import CaseStatus


def utcnow() -> datetime:
    return datetime.now(UTC)


def new_uuid() -> str:
    return str(uuid4())


_CASE_STATUS_SQL = ", ".join(f"'{status.value}'" for status in CaseStatus)


class CoreBase(DeclarativeBase):
    pass


class BaseSalaryConfig(CoreBase):
    __tablename__ = "base_salary_configs"
    __table_args__ = (CheckConstraint("amount_vnd > 0", name="ck_base_salary_positive"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    amount_vnd: Mapped[int] = mapped_column(Integer, nullable=False)
    decree_ref: Mapped[str] = mapped_column(String(120), nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)
    created_by_user_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class ServicePackage(CoreBase):
    __tablename__ = "service_packages"

    code: Mapped[str] = mapped_column(String(40), primary_key=True)
    name_vi: Mapped[str] = mapped_column(String(160), nullable=False)
    description_vi: Mapped[str] = mapped_column(Text, nullable=False, default="")
    fee_min_vnd: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    fee_max_vnd: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    billing_unit: Mapped[str] = mapped_column(String(60), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class TriageLead(CoreBase):
    __tablename__ = "triage_leads"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    case_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    owner_user_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    venue_type: Mapped[str] = mapped_column(String(40), nullable=False)
    region_code: Mapped[str] = mapped_column(String(20), nullable=False)
    district_city: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    area_sqm: Mapped[float] = mapped_column(Float, nullable=False)
    usage_modes_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    music_sources_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    acoustic_frequency: Mapped[str | None] = mapped_column(String(120), nullable=True)
    support_preference: Mapped[str] = mapped_column(String(40), nullable=False, default="GUIDED_SELF_SUBMIT")
    preferred_channel: Mapped[str] = mapped_column(String(20), nullable=False, default="ZALO")
    triage_summary_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    checklist_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    recommended_authorities_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    recommended_package_code: Mapped[str] = mapped_column(
        String(40), ForeignKey("service_packages.code"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="SCREENING_SUBMITTED")
    assigned_sales_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    sales_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class Case(CoreBase):
    __tablename__ = "cases"
    __table_args__ = (
        CheckConstraint(f"current_status IN ({_CASE_STATUS_SQL})", name="ck_cases_valid_status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    case_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    lead_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("triage_leads.id"), nullable=True)
    owner_user_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    package_code: Mapped[str] = mapped_column(
        String(40), ForeignKey("service_packages.code"), nullable=False
    )
    current_status: Mapped[str] = mapped_column(
        String(40), nullable=False, default=CaseStatus.STEP_1_RECEIVED.value
    )
    step_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    is_representative_submission: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    assigned_sales_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    assigned_operator_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    license_expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    care_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class CaseStepEvent(CoreBase):
    __tablename__ = "case_step_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    case_id: Mapped[str] = mapped_column(String(36), ForeignKey("cases.id"), nullable=False, index=True)
    from_status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    to_status: Mapped[str] = mapped_column(String(40), nullable=False)
    actor_user_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    actor_role: Mapped[str] = mapped_column(String(40), nullable=False)
    public_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    internal_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class CaseChecklist(CoreBase):
    __tablename__ = "case_checklists"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    case_id: Mapped[str] = mapped_column(String(36), ForeignKey("cases.id"), nullable=False, index=True)
    item_code: Mapped[str] = mapped_column(String(64), nullable=False)
    title_vi: Mapped[str] = mapped_column(String(255), nullable=False)
    is_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="PENDING")
    linked_document_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    note_vi: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class AcousticSetlist(CoreBase):
    __tablename__ = "acoustic_setlists"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    case_id: Mapped[str] = mapped_column(String(36), ForeignKey("cases.id"), nullable=False, index=True)
    song_title: Mapped[str] = mapped_column(String(200), nullable=False)
    composer_author: Mapped[str] = mapped_column(String(200), nullable=False)
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    performance_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    source_document_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class ReferenceRoyaltyEstimate(CoreBase):
    """Guardrail 2: Strictly separated from ServiceFeeInvoice."""

    __tablename__ = "reference_royalty_estimates"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    lead_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("triage_leads.id"), nullable=True)
    case_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("cases.id"), nullable=True, index=True)
    base_salary_config_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("base_salary_configs.id"), nullable=False
    )
    venue_type: Mapped[str] = mapped_column(String(40), nullable=False)
    region_code: Mapped[str] = mapped_column(String(20), nullable=False)
    area_sqm: Mapped[float] = mapped_column(Float, nullable=False)
    raw_coeff: Mapped[float] = mapped_column(Float, nullable=False)
    capped_coeff: Mapped[float] = mapped_column(Float, nullable=False)
    region_factor: Mapped[float] = mapped_column(Float, nullable=False)
    estimated_annual_vnd: Mapped[int | None] = mapped_column(Integer, nullable=True)
    disclaimer_code: Mapped[str] = mapped_column(String(32), nullable=False, default="DISC_ESTIMATOR")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class ServiceFeeInvoice(CoreBase):
    """Guardrail 2 & 3: TuneRight service fee ONLY (never includes royalty)."""

    __tablename__ = "service_fee_invoices"
    __table_args__ = (CheckConstraint("amount_vnd > 0", name="ck_invoice_amount_positive"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    invoice_code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    case_id: Mapped[str] = mapped_column(String(36), ForeignKey("cases.id"), nullable=False, index=True)
    package_code: Mapped[str] = mapped_column(
        String(40), ForeignKey("service_packages.code"), nullable=False
    )
    amount_vnd: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="UNPAID")
    payment_method: Mapped[str | None] = mapped_column(String(40), nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True)
    receipt_document_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    refund_policy_tier: Mapped[str | None] = mapped_column(String(40), nullable=True)
    refund_amount_vnd: Mapped[int | None] = mapped_column(Integer, nullable=True)
    refund_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    approved_by_finance_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    disclaimer_code: Mapped[str] = mapped_column(String(32), nullable=False, default="DISC_INVOICE")
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class PaymentWebhookEvent(CoreBase):
    __tablename__ = "payment_webhook_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    event_id: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    signature_valid: Mapped[bool] = mapped_column(Boolean, nullable=False)
    payload_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    processed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class PowerOfAttorney(CoreBase):
    """Guardrail 1 (BLDS 2015 Art. 138, 139, 562-569) metadata pointing to C4 document UUID."""

    __tablename__ = "power_of_attorneys"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    case_id: Mapped[str] = mapped_column(String(36), ForeignKey("cases.id"), nullable=False, index=True)
    document_id: Mapped[str] = mapped_column(String(36), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="POA_PENDING_REVIEW")
    scope_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    includes_royalty_payment: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    valid_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    valid_until: Mapped[date | None] = mapped_column(Date, nullable=True)
    legal_checklist_6_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    review_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_by_legal_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class RenewalReminder(CoreBase):
    """Guardrail 4: Auto-created at expiry - 30 days and expiry - 7 days on Step 5 handover."""

    __tablename__ = "renewal_reminders"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    case_id: Mapped[str] = mapped_column(String(36), ForeignKey("cases.id"), nullable=False, index=True)
    remind_before_days: Mapped[int] = mapped_column(Integer, nullable=False)
    remind_on_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="SCHEDULED")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class KnowledgeArticle(CoreBase):
    """Module M5: Neutral educational articles and FAQ entries."""

    __tablename__ = "knowledge_articles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    article_type: Mapped[str] = mapped_column(String(20), nullable=False, default="ARTICLE", index=True)
    topic: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    title_vi: Mapped[str] = mapped_column(String(255), nullable=False)
    summary_vi: Mapped[str] = mapped_column(Text, nullable=False, default="")
    content_md: Mapped[str] = mapped_column(Text, nullable=False)
    disclaimer_code: Mapped[str] = mapped_column(String(32), nullable=False, default="DISC_ARTICLE")
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    is_published: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class LegalPage(CoreBase):
    """Module M5: Mandatory 5 public legal compliance pages (ND 52/2013, 85/2021, Luat 91/2025)."""

    __tablename__ = "legal_pages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    slug: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    title_vi: Mapped[str] = mapped_column(String(255), nullable=False)
    version: Mapped[str] = mapped_column(String(20), nullable=False, default="v1.0")
    effective_date: Mapped[date] = mapped_column(Date, nullable=False)
    content_md: Mapped[str] = mapped_column(Text, nullable=False)
    printable: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
