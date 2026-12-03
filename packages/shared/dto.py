"""Shared Pydantic DTOs & Domain Service Interfaces (Gate 2 Section 6).

Used identically by apps/api/ (Phase 4b) and services/ (Phase 4c) to guarantee
zero contract drift.
"""

from __future__ import annotations

from datetime import date
from typing import Literal, Protocol, runtime_checkable
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class VaultValidationError(Exception):
    """Structured file validation error raised by DocumentVaultService."""

    def __init__(self, code: str, message: str, http_status: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.http_status = http_status


class DisclaimerDTO(BaseModel):
    model_config = ConfigDict(frozen=True)

    code: str
    locked: bool = True
    text: str


# ------------------------------------------------------------------------------
# Domain Service 1: Cost Estimator DTOs (services/cost_estimator/engine.py)
# ------------------------------------------------------------------------------


class BaseSalaryDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID | None = None
    amount_vnd: int = Field(gt=0)
    decree_ref: str = Field(min_length=1, max_length=120)
    effective_from: date
    effective_to: date | None = None
    is_active: bool = True


class EstimateInput(BaseModel):
    venue_type: Literal["CAFE_BEVERAGE", "RESTAURANT_LOUNGE"]
    region_code: Literal["HN_HCMC", "URBAN_1", "URBAN_2", "URBAN_3", "REMOTE"]
    area_sqm: float = Field(ge=1.0, le=10_000.0)
    usage_mode: Literal["BGM_ONLY", "LIVE_ACOUSTIC", "BOTH"] = "BGM_ONLY"


class ReferenceRoyaltyDTO(BaseModel):
    applicable: bool
    estimated_annual_vnd: int | None = None
    base_salary_vnd: int
    decree_ref: str
    effective_from: date
    raw_coeff: float
    capped_coeff: float
    is_capped_at_8x: bool
    region_factor: float
    payable_to: str = (
        "Tổ chức đại diện tập thể quyền (VCPMC, RIAV...) hoặc Chủ thể quyền có thẩm quyền"
    )
    formula_steps: list[str] = Field(default_factory=list)
    live_acoustic_note: str | None = None


class ServiceFeeQuoteDTO(BaseModel):
    package_code: str
    package_name: str
    fee_min_vnd: int
    fee_max_vnd: int
    billing_unit: str
    excludes_royalty: bool = True


class EstimateResult(BaseModel):
    """Guardrail 2 enforced structurally: NO combined_total field allowed."""

    usage_mode: Literal["BGM_ONLY", "LIVE_ACOUSTIC", "BOTH"]
    reference_royalty: ReferenceRoyaltyDTO
    tuneright_service_fee: ServiceFeeQuoteDTO
    disclaimer: DisclaimerDTO


# ------------------------------------------------------------------------------
# Domain Service 2: Licensing Triage DTOs (services/triage_engine/rules.py)
# ------------------------------------------------------------------------------


class TriageInput(BaseModel):
    venue_name: str = Field(min_length=1, max_length=200)
    venue_type: Literal[
        "CAFE_BEVERAGE",
        "RESTAURANT_LOUNGE",
        "PUB_LOUNGE",
        "ACOUSTIC_SPACE",
        "SMALL_EVENT",
    ]
    region_code: Literal["HN_HCMC", "URBAN_1", "URBAN_2", "URBAN_3", "REMOTE"] = "HN_HCMC"
    district_city: str = Field(min_length=1, max_length=120)
    area_sqm: float = Field(ge=1.0, le=10_000.0)
    usage_modes: list[Literal["BGM_RECORDED", "LIVE_ACOUSTIC", "COMMERCIAL_STOCK_CC"]] = Field(
        min_length=1
    )
    music_sources: list[str] = Field(default_factory=list)
    acoustic_frequency: str | None = Field(default=None, max_length=120)
    support_preference: Literal["GUIDED_SELF_SUBMIT", "EXPLORE_POA_REPRESENTATIVE"] = (
        "GUIDED_SELF_SUBMIT"
    )
    case_code: str | None = None


class RightsLayerAnalysisDTO(BaseModel):
    layer_code: str
    layer_name_vi: str
    applicable: bool
    explanation_vi: str


class ChecklistItemDTO(BaseModel):
    item_code: str
    title_vi: str
    is_required: bool = True
    note_vi: str | None = None


class AuthorityHintDTO(BaseModel):
    code: str
    name_vi: str
    rights_layer: str
    reason_vi: str


class TriageSummaryDTO(BaseModel):
    headline_vi: str
    rights_layers: list[RightsLayerAnalysisDTO]
    personal_account_notice_vi: str | None = None
    commercial_stock_notice_vi: str | None = None
    support_mode_note_vi: str
    next_steps_vi: list[str]


class ZaloHandoffDTO(BaseModel):
    """Zero PII in URL or copy message — only contains case_code."""

    zalo_url_placeholder: str
    copy_message: str


class TriageResult(BaseModel):
    case_code: str | None = None
    triage_summary: TriageSummaryDTO
    checklist: list[ChecklistItemDTO]
    recommended_authorities: list[AuthorityHintDTO]
    recommended_package: ServiceFeeQuoteDTO
    zalo_copy_message: str
    disclaimer_code: str = "DISC_TRIAGE"
    disclaimer: DisclaimerDTO


# ------------------------------------------------------------------------------
# Domain Service 3: Document Vault DTOs (services/document_vault/vault.py)
# ------------------------------------------------------------------------------


class ValidatedFileInfo(BaseModel):
    sanitized_extension: str
    detected_mime: str
    size_bytes: int
    plaintext_sha256: str
    magic_bytes_verified: bool = True
    safe_display_name: str


class StoredBlobMeta(BaseModel):
    storage_provider: str
    storage_object_key: str
    key_version: int
    wrapped_dek: str
    plaintext_sha256: str
    size_bytes: int
    ciphertext_size_bytes: int | None = None


@runtime_checkable
class StorageBackend(Protocol):
    """Adapter interface for C4 encrypted object storage (Local / Vercel Blob / VN S3)."""

    provider_name: str

    def put_bytes(self, object_key: str, data: bytes) -> None: ...

    def get_bytes(self, object_key: str) -> bytes: ...

    def delete_object(self, object_key: str) -> None: ...
