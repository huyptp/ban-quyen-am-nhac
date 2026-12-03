"""Store 2 — PII & Consent Vault (pii_vault, Data Classification C3 — Luat 91/2025/QH15).

All personally identifiable attributes are encrypted at rest with AES-256-GCM
Envelope Encryption + contextual AAD. Search uses HMAC-SHA256 Blind Indexes.
Consent records are strictly append-only.
"""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from packages.shared.constants import ACCOUNT_ROLES


def utcnow() -> datetime:
    return datetime.now(UTC)


def new_uuid() -> str:
    return str(uuid4())


_ACCOUNT_ROLES_SQL = ", ".join(f"'{role}'" for role in sorted(ACCOUNT_ROLES))


class PiiBase(DeclarativeBase):
    pass


class User(PiiBase):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(f"role IN ({_ACCOUNT_ROLES_SQL})", name="ck_users_valid_role"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    email_enc: Mapped[str] = mapped_column(Text, nullable=False)
    email_hmac: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    mfa_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    mfa_enforced: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    mfa_secret_enc: Mapped[str | None] = mapped_column(Text, nullable=True)
    pending_mfa_secret_enc: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_totp_step: Mapped[int | None] = mapped_column(Integer, nullable=True)
    failed_mfa_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    key_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    wrapped_dek: Mapped[str] = mapped_column(Text, nullable=False)
    failed_login_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class UserSession(PiiBase):
    __tablename__ = "user_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    session_token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    csrf_token_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    mfa_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    ip_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(255), nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class PiiProfile(PiiBase):
    __tablename__ = "pii_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    lead_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    case_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    full_name_enc: Mapped[str | None] = mapped_column(Text, nullable=True)
    phone_enc: Mapped[str | None] = mapped_column(Text, nullable=True)
    phone_last4_hmac: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    email_enc: Mapped[str | None] = mapped_column(Text, nullable=True)
    email_hmac: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    venue_name_enc: Mapped[str | None] = mapped_column(Text, nullable=True)
    venue_address_enc: Mapped[str | None] = mapped_column(Text, nullable=True)
    cccd_number_enc: Mapped[str | None] = mapped_column(Text, nullable=True)
    key_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    wrapped_dek: Mapped[str | None] = mapped_column(Text, nullable=True)
    anonymized_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class ConsentRecord(PiiBase):
    """Append-only Consent Registry (Luat 91/2025/QH15). Never update existing rows."""

    __tablename__ = "consent_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    subject_ref_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    user_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    lead_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    purpose_code: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    policy_version: Mapped[str] = mapped_column(String(20), nullable=False, default="v1.0")
    action: Mapped[str] = mapped_column(String(20), nullable=False)  # GRANTED | WITHDRAWN
    consent_text_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    ip_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    user_agent: Mapped[str | None] = mapped_column(String(255), nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class DsarRequest(PiiBase):
    """Data Subject Access / Rectify / Erase / Restrict Requests (Art. 4 Luat 91/2025)."""

    __tablename__ = "dsar_requests"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    request_type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="SUBMITTED", index=True)
    reason_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    legal_reviewer_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    legal_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    finance_reviewer_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    finance_has_accounting_hold: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    resolution_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
