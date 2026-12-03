"""Store 4 — WORM Immutable Audit Store (worm_audit, C3/C4 — ND 53/2022 Art. 26).

Dual-layer tamper protection:
1. Database triggers (SQLite & PostgreSQL) abort any UPDATE or DELETE with WORM_VIOLATION.
2. Cryptographic HMAC-SHA256 Hash-Chain linking prev_hash -> entry_hash (including case_id & ip_hash)
   on every row, verified in bounded memory batches.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import threading
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import DateTime, Integer, String, Text, func, select, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from packages.shared.crypto import canonical_json

GENESIS_HASH: str = "0" * 64

_FORBIDDEN_META_KEY_FRAGMENTS: tuple[str, ...] = (
    "password",
    "secret",
    "token",
    "cookie",
    "totp",
    "kek",
    "dek",
    "cccd",
    "phone",
    "email",
    "full_name",
    "address",
    "refund_reason",
)

_AUDIT_WRITE_LOCK = threading.Lock()
_VERIFY_BATCH_SIZE = 500


def utcnow() -> datetime:
    return datetime.now(UTC)


def new_uuid() -> str:
    return str(uuid4())


class AuditBase(DeclarativeBase):
    pass


class AuditLog(AuditBase):
    __tablename__ = "audit_logs"

    seq_no: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    id: Mapped[str] = mapped_column(String(36), unique=True, nullable=False, default=new_uuid)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    occurred_at_iso: Mapped[str] = mapped_column(String(40), nullable=False)
    actor_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    actor_role: Mapped[str] = mapped_column(String(40), nullable=False)
    action: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    resource_type: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_id: Mapped[str] = mapped_column(String(128), nullable=False)
    case_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    outcome: Mapped[str] = mapped_column(String(32), nullable=False, default="SUCCESS")
    ip_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    prev_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    entry_hash: Mapped[str] = mapped_column(String(64), nullable=False)


def sanitize_audit_metadata(metadata: dict[str, Any] | None) -> dict[str, Any]:
    """Strip any secret, free-text PII, or sensitive keys before persisting audit metadata."""
    if not metadata:
        return {}
    clean: dict[str, Any] = {}
    for key, val in metadata.items():
        lowered = str(key).lower()
        if any(frag in lowered for frag in _FORBIDDEN_META_KEY_FRAGMENTS):
            clean[key] = "[REDACTED]"
        elif isinstance(val, dict):
            clean[key] = sanitize_audit_metadata(val)
        elif isinstance(val, list):
            clean[key] = [
                sanitize_audit_metadata(item) if isinstance(item, dict) else item for item in val
            ]
        else:
            clean[key] = val
    return clean


def compute_audit_entry_hash(
    *,
    audit_hmac_key: bytes,
    prev_hash: str,
    seq_no: int,
    occurred_at_iso: str,
    actor_id: str | None,
    actor_role: str,
    action: str,
    resource_type: str,
    resource_id: str,
    outcome: str,
    metadata_canonical: str,
    case_id: str | None = None,
    ip_hash: str | None = None,
) -> str:
    canonical_input = (
        f"{prev_hash}|{seq_no}|{occurred_at_iso}|{actor_id or 'SYSTEM'}|"
        f"{actor_role}|{action}|{resource_type}|{resource_id}|"
        f"{case_id or ''}|{ip_hash or ''}|{outcome}|{metadata_canonical}"
    )
    return hmac.new(audit_hmac_key, canonical_input.encode("utf-8"), hashlib.sha256).hexdigest()


class AuditLogWriter:
    """Thread-safe, serialized WORM hash-chained audit log appender."""

    def __init__(self, audit_hmac_key: bytes) -> None:
        if len(audit_hmac_key) < 32:
            raise ValueError("audit_hmac_key must be at least 32 bytes")
        self._hmac_key = audit_hmac_key

    def append(
        self,
        session: Session,
        *,
        actor_id: str | None,
        actor_role: str,
        action: str,
        resource_type: str,
        resource_id: str,
        outcome: str = "SUCCESS",
        case_id: str | None = None,
        ip_hash: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> AuditLog:
        sanitized = sanitize_audit_metadata(metadata)
        meta_canonical = canonical_json(sanitized)
        now = utcnow()
        occurred_at_iso = now.isoformat(timespec="microseconds")

        # Bound VARCHAR column lengths safely for PostgreSQL (EV-11)
        bounded_actor_id = str(actor_id)[:36] if actor_id else None
        bounded_actor_role = str(actor_role)[:40]
        bounded_action = str(action)[:64]
        bounded_resource_type = str(resource_type)[:64]
        bounded_resource_id = str(resource_id)[:128]
        bounded_case_id = str(case_id)[:36] if case_id else None
        bounded_outcome = str(outcome)[:32]
        bounded_ip_hash = str(ip_hash)[:64] if ip_hash else None

        with _AUDIT_WRITE_LOCK:
            dialect_name = session.bind.dialect.name if session.bind is not None else "sqlite"
            if dialect_name == "postgresql":
                session.execute(text("SELECT pg_advisory_xact_lock(72026091)"))

            last_row = session.execute(
                select(AuditLog.seq_no, AuditLog.entry_hash)
                .order_by(AuditLog.seq_no.desc())
                .limit(1)
            ).first()

            if last_row is None:
                seq_no = 1
                prev_hash = GENESIS_HASH
            else:
                seq_no = int(last_row[0]) + 1
                prev_hash = str(last_row[1])

            entry_hash = compute_audit_entry_hash(
                audit_hmac_key=self._hmac_key,
                prev_hash=prev_hash,
                seq_no=seq_no,
                occurred_at_iso=occurred_at_iso,
                actor_id=bounded_actor_id,
                actor_role=bounded_actor_role,
                action=bounded_action,
                resource_type=bounded_resource_type,
                resource_id=bounded_resource_id,
                outcome=bounded_outcome,
                metadata_canonical=meta_canonical,
                case_id=bounded_case_id,
                ip_hash=bounded_ip_hash,
            )

            entry = AuditLog(
                seq_no=seq_no,
                id=new_uuid(),
                occurred_at=now,
                occurred_at_iso=occurred_at_iso,
                actor_id=bounded_actor_id,
                actor_role=bounded_actor_role,
                action=bounded_action,
                resource_type=bounded_resource_type,
                resource_id=bounded_resource_id,
                case_id=bounded_case_id,
                outcome=bounded_outcome,
                ip_hash=bounded_ip_hash,
                metadata_json=meta_canonical,
                prev_hash=prev_hash,
                entry_hash=entry_hash,
            )
            session.add(entry)
            session.commit()
            session.refresh(entry)
            return entry


def verify_audit_chain(session: Session, audit_hmac_key: bytes) -> dict[str, Any]:
    """Verify full SHA-256 HMAC Hash-Chain integrity in bounded memory batches (IF-09)."""
    total = int(session.execute(select(func.count(AuditLog.seq_no))).scalar_one())
    expected_prev = GENESIS_HASH
    expected_seq = 1
    last_seq = 0
    latest_hash = GENESIS_HASH

    while True:
        batch = (
            session.execute(
                select(AuditLog)
                .where(AuditLog.seq_no > last_seq)
                .order_by(AuditLog.seq_no.asc())
                .limit(_VERIFY_BATCH_SIZE)
            )
            .scalars()
            .all()
        )
        if not batch:
            break

        for row in batch:
            if row.seq_no != expected_seq:
                return {
                    "chain_valid": False,
                    "total_entries": total,
                    "first_broken_seq_no": row.seq_no,
                    "reason": f"sequence_gap_expected_{expected_seq}_got_{row.seq_no}",
                }
            if not hmac.compare_digest(row.prev_hash, expected_prev):
                return {
                    "chain_valid": False,
                    "total_entries": total,
                    "first_broken_seq_no": row.seq_no,
                    "reason": "prev_hash_mismatch",
                }
            try:
                meta_canonical = canonical_json(json.loads(row.metadata_json))
            except Exception:
                meta_canonical = row.metadata_json

            recomputed = compute_audit_entry_hash(
                audit_hmac_key=audit_hmac_key,
                prev_hash=row.prev_hash,
                seq_no=row.seq_no,
                occurred_at_iso=row.occurred_at_iso,
                actor_id=row.actor_id,
                actor_role=row.actor_role,
                action=row.action,
                resource_type=row.resource_type,
                resource_id=row.resource_id,
                outcome=row.outcome,
                metadata_canonical=meta_canonical,
                case_id=row.case_id,
                ip_hash=row.ip_hash,
            )
            if not hmac.compare_digest(row.entry_hash, recomputed):
                return {
                    "chain_valid": False,
                    "total_entries": total,
                    "first_broken_seq_no": row.seq_no,
                    "reason": "entry_hash_mismatch",
                }
            expected_prev = row.entry_hash
            latest_hash = row.entry_hash
            last_seq = row.seq_no
            expected_seq += 1

    return {
        "chain_valid": True,
        "total_entries": total,
        "latest_seq_no": last_seq,
        "latest_hash": latest_hash,
        "first_broken_seq_no": None,
        "reason": None,
    }
