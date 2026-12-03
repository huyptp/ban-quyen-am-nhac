"""FastAPI runtime container, Zero Trust auth/MFA/CSRF/RBAC dependencies & PII helpers.

Hardened for QA Round 1:
- Synchronized startup() with threading.Lock & StorageBackend injection into seed_all (IF-05)
- Startup invariants enforced in staging/production (AUTH-04, AUTH-05)
- Hardened get_client_ip() immune to spoofed leftmost X-Forwarded-For (EV-07, AUTH-04, IF-08)
- Voluntary + enforced MFA verification check in require_authenticated() (AUTH-02, AUTH-08)
- Scheme+host strict Origin validation (AUTH-11)
- Optional User+IP rate-limiting (AUTH-04) & bounded audit resource_id (EV-11)
"""

from __future__ import annotations

import os
import threading
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlparse

from fastapi import Depends, Request
from sqlalchemy import select

from apps.api.adapters.payment_adapter import PaymentAdapter
from apps.api.adapters.signature_adapter import SignatureAdapter
from apps.api.adapters.turnstile_adapter import TurnstileAdapter
from apps.api.adapters.zalo_adapter import ZaloAdapter
from apps.api.config import Settings, get_settings
from apps.api.errors import ApiError
from apps.api.security.rate_limit import RateLimiter
from apps.api.security.sessions import SESSION_COOKIE_NAME, derive_csrf_token, verify_csrf_token
from apps.api.services_bridge import build_document_vault_service
from packages.database.engine import DatabaseManager
from packages.database.models_audit import AuditLogWriter
from packages.database.models_pii import PiiProfile, User, UserSession
from packages.database.seed import seed_all
from packages.shared.constants import AuditAction, ErrorCode
from packages.shared.crypto import (
    BlindIndexHasher,
    EnvelopeCipher,
    KmsAdapter,
    mask_email,
    mask_phone,
    sha256_hex,
)


class AppRuntime:
    """Central dependency bundle attached to app.state.runtime."""

    def __init__(self, settings: Settings) -> None:
        settings.validate_startup_invariants()
        self.settings = settings
        self.db = DatabaseManager(
            core_url=settings.core_database_url,
            pii_url=settings.pii_database_url,
            audit_url=settings.effective_audit_database_url,
        )
        self.kms: KmsAdapter = settings.build_kms_adapter()
        self.blind_hasher: BlindIndexHasher = settings.build_blind_hasher()
        self.audit_hmac_key: bytes = settings.get_audit_hmac_key_bytes()
        self.audit_writer = AuditLogWriter(self.audit_hmac_key)
        self.rate_limiter = RateLimiter(
            upstash_url=settings.upstash_redis_rest_url,
            upstash_token=settings.upstash_redis_rest_token,
        )
        self.payment_adapter = PaymentAdapter(
            mode=settings.payment_adapter_mode,
            webhook_secret=settings.get_webhook_secret_str(),
        )
        self.zalo_adapter = ZaloAdapter(
            mode=settings.zalo_adapter_mode,
            zalo_url_placeholder=settings.zalo_oa_url_placeholder,
        )
        self.turnstile_adapter = TurnstileAdapter(
            enabled=settings.turnstile_enabled,
            secret_key=settings.turnstile_secret_key,
        )
        self.signature_adapter = SignatureAdapter()
        self.vault_service = build_document_vault_service(
            storage_backend_name=settings.storage_backend,
            local_vault_dir=settings.local_vault_dir,
            kms=self.kms,
            blob_token=settings.blob_read_write_token,
            vn_s3_config={
                "endpoint_url": settings.vn_s3_endpoint_url,
                "bucket": settings.vn_s3_bucket,
                "access_key": settings.vn_s3_access_key,
                "secret_key": settings.vn_s3_secret_key,
            },
        )
        self._startup_lock = threading.Lock()
        self._initialized = False

    def startup(self) -> None:
        if self._initialized:
            return
        with self._startup_lock:
            if self._initialized:
                return
            self.db.init_db()
            seed_all(
                self.db,
                kms=self.kms,
                blind_hasher=self.blind_hasher,
                audit_writer=self.audit_writer,
                app_env=self.settings.app_env,
                auto_seed_demo=self.settings.auto_seed_demo,
                local_vault_dir=self.settings.local_vault_dir,
                storage_backend=getattr(self.vault_service, "storage_backend", None),
            )
            self._initialized = True

    def shutdown(self) -> None:
        self.rate_limiter.close()
        self.db.dispose()


def get_runtime(request: Request) -> AppRuntime:
    runtime: AppRuntime | None = getattr(request.app.state, "runtime", None)
    if runtime is None:
        runtime = AppRuntime(get_settings())
        runtime.startup()
        request.app.state.runtime = runtime
    elif not runtime._initialized:
        runtime.startup()
    return runtime


def get_client_ip(request: Request, settings: Settings | None = None) -> str:
    """Extract client IP safely without trusting spoofable leftmost X-Forwarded-For (EV-07 / AUTH-04 / IF-08)."""
    if os.getenv("VERCEL") == "1":
        vff = request.headers.get("x-vercel-forwarded-for", "").strip()
        if vff:
            parts = [p.strip() for p in vff.split(",") if p.strip()]
            if parts:
                return parts[-1]
        x_real = request.headers.get("x-real-ip", "").strip()
        if x_real:
            return x_real

    proxy_count = settings.trusted_proxy_count if settings is not None else 0
    if proxy_count > 0:
        xff = request.headers.get("x-forwarded-for", "").strip()
        if xff:
            hops = [p.strip() for p in xff.split(",") if p.strip()]
            idx = len(hops) - proxy_count
            if 0 <= idx < len(hops):
                return hops[idx]

    if request.client and request.client.host:
        return request.client.host
    return "127.0.0.1"


def decrypt_user_email(user: User, kms: KmsAdapter) -> str:
    dek = kms.unwrap_key(user.wrapped_dek, user.id.encode("utf-8"), user.key_version)
    return EnvelopeCipher.decrypt_field(
        dek, user.email_enc, EnvelopeCipher.build_aad("users", user.id, "email")
    )


def decrypt_user_mfa_secret(user: User, kms: KmsAdapter) -> str | None:
    if not user.mfa_secret_enc:
        return None
    dek = kms.unwrap_key(user.wrapped_dek, user.id.encode("utf-8"), user.key_version)
    return EnvelopeCipher.decrypt_field(
        dek, user.mfa_secret_enc, EnvelopeCipher.build_aad("users", user.id, "mfa_secret")
    )


def decrypt_user_pending_mfa_secret(user: User, kms: KmsAdapter) -> str | None:
    if not user.pending_mfa_secret_enc:
        return None
    dek = kms.unwrap_key(user.wrapped_dek, user.id.encode("utf-8"), user.key_version)
    return EnvelopeCipher.decrypt_field(
        dek,
        user.pending_mfa_secret_enc,
        EnvelopeCipher.build_aad("users", user.id, "pending_mfa_secret"),
    )


def decrypt_pii_profile(
    profile: PiiProfile | None, kms: KmsAdapter, *, masked: bool = False
) -> dict[str, Any] | None:
    if profile is None:
        return None
    if profile.anonymized_at is not None or not profile.wrapped_dek:
        return {
            "anonymized": True,
            "anonymized_at": profile.anonymized_at.isoformat() if profile.anonymized_at else None,
            "full_name": "[ĐÃ ẨN DANH THEO DSAR]",
            "phone": None,
            "email": None,
            "venue_name": "[ĐÃ ẨN DANH]",
            "venue_address": None,
        }
    dek = kms.unwrap_key(profile.wrapped_dek, profile.id.encode("utf-8"), profile.key_version)

    def _dec(enc_val: str | None, field: str) -> str | None:
        if not enc_val:
            return None
        return EnvelopeCipher.decrypt_field(
            dek, enc_val, EnvelopeCipher.build_aad("pii_profiles", profile.id, field)
        )

    full_name = _dec(profile.full_name_enc, "full_name")
    phone = _dec(profile.phone_enc, "phone")
    email = _dec(profile.email_enc, "email")
    venue_name = _dec(profile.venue_name_enc, "venue_name")
    venue_address = _dec(profile.venue_address_enc, "venue_address")

    if masked:
        return {
            "anonymized": False,
            "full_name": (full_name[:3] + "***") if full_name else None,
            "phone": mask_phone(phone) if phone else None,
            "email": mask_email(email) if email else None,
            "venue_name": venue_name,
            "venue_address": "[CHE MỜ THEO QUYỀN R-MASK]" if venue_address else None,
        }
    return {
        "anonymized": False,
        "full_name": full_name,
        "phone": phone,
        "email": email,
        "venue_name": venue_name,
        "venue_address": venue_address,
    }


@dataclass
class AuthContext:
    user: User
    session: UserSession
    raw_session_token: str
    csrf_token: str
    email_plaintext: str
    ip_hash: str
    user_agent: str


def _resolve_session(request: Request, runtime: AppRuntime) -> AuthContext | None:
    raw_token = request.cookies.get(SESSION_COOKIE_NAME)
    if not raw_token:
        return None
    token_hash = sha256_hex(raw_token)
    now = datetime.now(UTC)

    with runtime.db.pii_session() as pii_sess:
        sess_obj = pii_sess.execute(
            select(UserSession).where(UserSession.session_token_hash == token_hash)
        ).scalar_one_or_none()
        if sess_obj is None or sess_obj.revoked_at is not None:
            return None
        exp = sess_obj.expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=UTC)
        if exp <= now:
            return None

        user = pii_sess.get(User, sess_obj.user_id)
        if user is None or not user.is_active:
            return None

        email_plain = decrypt_user_email(user, runtime.kms)
        csrf_token = derive_csrf_token(
            runtime.settings.get_session_secret_str(), sess_obj.id, raw_token
        )
        return AuthContext(
            user=user,
            session=sess_obj,
            raw_session_token=raw_token,
            csrf_token=csrf_token,
            email_plaintext=email_plain,
            ip_hash=runtime.blind_hasher.hash_ip(get_client_ip(request, runtime.settings)),
            user_agent=request.headers.get("user-agent", "")[:255],
        )


def get_optional_auth(
    request: Request, runtime: AppRuntime = Depends(get_runtime)
) -> AuthContext | None:
    return _resolve_session(request, runtime)


def require_auth_allow_unverified_mfa(
    request: Request, runtime: AppRuntime = Depends(get_runtime)
) -> AuthContext:
    ctx = _resolve_session(request, runtime)
    if ctx is None:
        raise ApiError(
            status_code=401,
            code=ErrorCode.AUTH_REQUIRED,
            message="Vui lòng đăng nhập để tiếp tục.",
        )
    return ctx


def require_authenticated(
    request: Request, runtime: AppRuntime = Depends(get_runtime)
) -> AuthContext:
    """Enforce both mandatory-role MFA and voluntary user-enrolled MFA (AUTH-02 / AUTH-08)."""
    ctx = require_auth_allow_unverified_mfa(request, runtime)
    if (ctx.user.mfa_enforced or ctx.user.mfa_enabled) and not (
        ctx.session.mfa_verified and ctx.user.mfa_enabled
    ):
        raise ApiError(
            status_code=401,
            code=ErrorCode.AUTH_MFA_REQUIRED,
            message="Tài khoản yêu cầu hoàn tất xác thực hai yếu tố (MFA TOTP) trước khi thao tác.",
        )
    return ctx


def _normalize_origin(raw: str) -> tuple[str, str] | None:
    parsed = urlparse(raw.strip().rstrip("/"))
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return None
    return (parsed.scheme.lower(), parsed.netloc.lower())


def _verify_origin_if_present(request: Request, settings: Settings) -> bool:
    """Strict scheme + host origin allow-list check (AUTH-11)."""
    origin = request.headers.get("origin", "").strip()
    if not origin:
        return True
    parsed_origin = _normalize_origin(origin)
    if parsed_origin is None:
        return False

    allowed_pairs: set[tuple[str, str]] = set()
    for raw_allowed in settings.allowed_origins_list:
        norm = _normalize_origin(raw_allowed)
        if norm is not None:
            allowed_pairs.add(norm)

    if settings.is_local:
        req_norm = _normalize_origin(f"{request.url.scheme}://{request.url.netloc}")
        if req_norm is not None:
            allowed_pairs.add(req_norm)

    return parsed_origin in allowed_pairs


def verify_csrf_for_context(request: Request, ctx: AuthContext, runtime: AppRuntime) -> None:
    header_token = request.headers.get("x-csrf-token")
    if not verify_csrf_token(header_token, ctx.session.csrf_token_hash):
        raise ApiError(
            status_code=403,
            code=ErrorCode.CSRF_INVALID,
            message="Mã bảo vệ CSRF (X-CSRF-Token) thiếu hoặc không hợp lệ.",
        )
    if not _verify_origin_if_present(request, runtime.settings):
        raise ApiError(
            status_code=403,
            code=ErrorCode.CSRF_INVALID,
            message="Nguồn yêu cầu (Origin) không được phép.",
        )


def require_csrf(
    request: Request,
    ctx: AuthContext = Depends(require_authenticated),
    runtime: AppRuntime = Depends(get_runtime),
) -> AuthContext:
    verify_csrf_for_context(request, ctx, runtime)
    return ctx


def require_roles(
    *allowed_roles: str,
    check_csrf: bool = False,
) -> Callable[..., AuthContext]:
    allowed_set = frozenset(allowed_roles)

    def _dependency(
        request: Request,
        ctx: AuthContext = Depends(require_authenticated),
        runtime: AppRuntime = Depends(get_runtime),
    ) -> AuthContext:
        if ctx.user.role not in allowed_set:
            with runtime.db.audit_session() as audit_sess:
                runtime.audit_writer.append(
                    audit_sess,
                    actor_id=ctx.user.id,
                    actor_role=ctx.user.role,
                    action=AuditAction.RBAC_ACCESS_DENIED.value,
                    resource_type="endpoint",
                    resource_id=request.url.path[:128],
                    outcome="DENIED",
                    ip_hash=ctx.ip_hash,
                    metadata={"method": request.method},
                )
            raise ApiError(
                status_code=403,
                code=ErrorCode.RBAC_FORBIDDEN,
                message="Vai trò hiện tại không có quyền thực hiện thao tác này.",
            )
        if check_csrf:
            verify_csrf_for_context(request, ctx, runtime)
        return ctx

    return _dependency


def require_rate_limit(
    bucket: str,
    max_requests: int,
    window_seconds: int,
    *,
    key_by_user: bool = False,
) -> Callable[..., None]:
    def _dependency(
        request: Request, runtime: AppRuntime = Depends(get_runtime)
    ) -> None:
        ip = get_client_ip(request, runtime.settings)
        allowed_ip, retry_ip = runtime.rate_limiter.check(
            f"{bucket}:ip:{ip}", max_requests, window_seconds
        )
        if not allowed_ip:
            raise ApiError(
                status_code=429,
                code=ErrorCode.RATE_LIMIT_EXCEEDED,
                message="Bạn đã gửi quá nhiều yêu cầu trong thời gian ngắn. Vui lòng thử lại sau.",
                headers={"Retry-After": str(retry_ip)},
            )
        if key_by_user:
            auth_ctx = _resolve_session(request, runtime)
            if auth_ctx is not None:
                allowed_u, retry_u = runtime.rate_limiter.check(
                    f"{bucket}:uid:{auth_ctx.user.id}", max_requests, window_seconds
                )
                if not allowed_u:
                    raise ApiError(
                        status_code=429,
                        code=ErrorCode.RATE_LIMIT_EXCEEDED,
                        message="Tài khoản đã vượt giới hạn tần suất yêu cầu. Vui lòng thử lại sau.",
                        headers={"Retry-After": str(retry_u)},
                    )

    return _dependency
