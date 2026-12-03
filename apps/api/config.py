"""Application configuration via Pydantic Settings (Local / Staging / Production).

Security invariants (AUTH-04, AUTH-05):
- Deterministic fallback secrets are strictly limited to APP_ENV == "local".
- Staging and Production fail fast if cryptographic keys are missing or under-entropy (< 32 chars).
- Production fails fast if PAYMENT_ADAPTER_MODE == "simulated" or distributed Redis is missing.
"""

from __future__ import annotations

import hashlib
from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from packages.shared.crypto import BlindIndexHasher, EnvKmsAdapter, KmsAdapter, parse_key_bytes


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", ".env.local"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: Literal["local", "staging", "production"] = Field(default="local", alias="APP_ENV")
    app_base_url: str = Field(default="http://127.0.0.1:8000", alias="APP_BASE_URL")
    cors_allowed_origins: str = Field(
        default="http://127.0.0.1:8000,http://localhost:8000",
        alias="CORS_ALLOWED_ORIGINS",
    )
    trusted_proxy_count: int = Field(default=0, ge=0, le=5, alias="TRUSTED_PROXY_COUNT")

    # 4-Store Database URLs
    core_database_url: str = Field(
        default="sqlite:///./.local_db/core_ops.db", alias="CORE_DATABASE_URL"
    )
    pii_database_url: str = Field(
        default="sqlite:///./.local_db/pii_audit_vault.db", alias="PII_DATABASE_URL"
    )
    audit_database_url: str = Field(default="", alias="AUDIT_DATABASE_URL")

    # Document Vault Storage Backend
    storage_backend: Literal["local_vault", "vercel_blob_private", "vn_s3_private"] = Field(
        default="local_vault", alias="STORAGE_BACKEND"
    )
    local_vault_dir: str = Field(default="./.local_vault", alias="LOCAL_VAULT_DIR")
    blob_read_write_token: str = Field(default="", alias="BLOB_READ_WRITE_TOKEN")
    vn_s3_endpoint_url: str = Field(default="", alias="VN_S3_ENDPOINT_URL")
    vn_s3_bucket: str = Field(default="", alias="VN_S3_BUCKET")
    vn_s3_access_key: str = Field(default="", alias="VN_S3_ACCESS_KEY")
    vn_s3_secret_key: str = Field(default="", alias="VN_S3_SECRET_KEY")

    # Upstash Redis (required in production; falls back to bounded in-memory locally)
    upstash_redis_rest_url: str = Field(default="", alias="UPSTASH_REDIS_REST_URL")
    upstash_redis_rest_token: str = Field(default="", alias="UPSTASH_REDIS_REST_TOKEN")

    # KMS & Cryptographic Keys
    kms_provider: Literal["env_local", "vn_cloud_kms"] = Field(
        default="env_local", alias="KMS_PROVIDER"
    )
    active_key_version: int = Field(default=1, alias="TUNERIGHT_ACTIVE_KEY_VERSION")
    kek_v1: str = Field(default="", alias="TUNERIGHT_KEK_V1")
    kek_ring_json: str = Field(default="", alias="TUNERIGHT_KEK_RING_JSON")
    blind_index_key: str = Field(default="", alias="TUNERIGHT_BLIND_INDEX_KEY")
    audit_hmac_key: str = Field(default="", alias="TUNERIGHT_AUDIT_HMAC_KEY")
    session_secret: str = Field(default="", alias="TUNERIGHT_SESSION_SECRET")

    # External Adapters
    payment_adapter_mode: Literal["simulated", "live"] = Field(
        default="simulated", alias="PAYMENT_ADAPTER_MODE"
    )
    payment_webhook_hmac_secret: str = Field(default="", alias="PAYMENT_WEBHOOK_HMAC_SECRET")
    zalo_adapter_mode: Literal["simulated", "oa_live"] = Field(
        default="simulated", alias="ZALO_ADAPTER_MODE"
    )
    zalo_oa_url_placeholder: str = Field(
        default="[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Đường dẫn Zalo OA / Zalo tư vấn]",
        alias="ZALO_OA_URL_PLACEHOLDER",
    )

    # Anti-bot Turnstile
    turnstile_enabled: bool = Field(default=False, alias="TURNSTILE_ENABLED")
    turnstile_site_key: str = Field(default="", alias="TURNSTILE_SITE_KEY")
    turnstile_secret_key: str = Field(default="", alias="TURNSTILE_SECRET_KEY")

    # Demo seeding (strictly ignored in production)
    auto_seed_demo: bool = Field(default=True, alias="AUTO_SEED_DEMO")

    @property
    def is_local(self) -> bool:
        return self.app_env == "local"

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def staging_banner_enabled(self) -> bool:
        """Locked compliance rule: staging banner is ALWAYS active when app_env != production."""
        return self.app_env != "production"

    @property
    def cookie_secure(self) -> bool:
        return self.app_env != "local"

    @property
    def effective_audit_database_url(self) -> str:
        return self.audit_database_url or self.pii_database_url

    @property
    def allowed_origins_list(self) -> list[str]:
        origins = [o.strip().rstrip("/") for o in self.cors_allowed_origins.split(",") if o.strip()]
        base = self.app_base_url.strip().rstrip("/")
        if base and base not in origins:
            origins.append(base)
        return origins

    def validate_startup_invariants(self) -> None:
        """Fail fast on unsafe staging/production configuration (AUTH-04, AUTH-05)."""
        if self.is_production:
            if self.payment_adapter_mode == "simulated":
                raise RuntimeError(
                    "PAYMENT_ADAPTER_MODE='simulated' is strictly forbidden when APP_ENV='production'."
                )
            if not (self.upstash_redis_rest_url.strip() and self.upstash_redis_rest_token.strip()):
                raise RuntimeError(
                    "UPSTASH_REDIS_REST_URL and UPSTASH_REDIS_REST_TOKEN are mandatory in production."
                )
        if not self.is_local:
            # Force strict secret presence & entropy validation on staging & production
            self.build_kms_adapter()
            self.get_blind_index_key_bytes()
            self.get_audit_hmac_key_bytes()
            self.get_session_secret_str()
            self.get_webhook_secret_str()

    def _local_fallback_32(self, purpose: str) -> bytes:
        if not self.is_local:
            raise RuntimeError(
                f"Missing mandatory secret for {purpose} in APP_ENV='{self.app_env}'. "
                "Deterministic fallbacks are permitted ONLY in APP_ENV='local'."
            )
        return hashlib.sha256(f"tuneright-local-dev-fallback:{purpose}".encode()).digest()

    def build_kms_adapter(self) -> KmsAdapter:
        return EnvKmsAdapter.from_env(
            active_version=self.active_key_version,
            kek_ring_json=self.kek_ring_json or None,
            kek_v1=self.kek_v1 or None,
            fallback_ephemeral=self.is_local,
        )

    def get_blind_index_key_bytes(self) -> bytes:
        if self.blind_index_key.strip():
            return parse_key_bytes(self.blind_index_key, label="TUNERIGHT_BLIND_INDEX_KEY")
        return self._local_fallback_32("blind_index_key")

    def build_blind_hasher(self) -> BlindIndexHasher:
        return BlindIndexHasher(self.get_blind_index_key_bytes())

    def get_audit_hmac_key_bytes(self) -> bytes:
        if self.audit_hmac_key.strip():
            return parse_key_bytes(self.audit_hmac_key, label="TUNERIGHT_AUDIT_HMAC_KEY")
        return self._local_fallback_32("audit_hmac_key")

    def get_session_secret_str(self) -> str:
        val = self.session_secret.strip()
        if val:
            if not self.is_local and len(val.encode("utf-8")) < 32:
                raise RuntimeError("TUNERIGHT_SESSION_SECRET must be at least 32 bytes in non-local environments.")
            return val
        return self._local_fallback_32("session_secret").hex()

    def get_webhook_secret_str(self) -> str:
        val = self.payment_webhook_hmac_secret.strip()
        if val:
            if not self.is_local and len(val.encode("utf-8")) < 32:
                raise RuntimeError(
                    "PAYMENT_WEBHOOK_HMAC_SECRET must be at least 32 bytes in non-local environments."
                )
            return val
        return self._local_fallback_32("payment_webhook_hmac_secret").hex()


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


def reset_settings() -> None:
    get_settings.cache_clear()
