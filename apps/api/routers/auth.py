"""Group 4 — Authentication, Account Lockout (5 attempts/15m), Session Cookie, CSRF & TOTP MFA.

QA Round 1 Hardening:
- EV-01 / AUTH-01 / IF-01 / AUTH-03: Mandatory CSRF on /mfa/setup & /mfa/verify; block unverified-MFA
  sessions from overwriting an already-enabled TOTP secret (403); stage pending secrets in
  pending_mfa_secret_enc until verified.
- EV-06 / AUTH-02 / AUTH-08: Password-only sessions ALWAYS store mfa_verified=False; voluntary
  mfa_enabled users are also required to pass TOTP on login.
- AUTH-04 / AUTH-09 / IF-08: Reset failed_login_count after lockout expiry; atomic SQL increments
  & conditional SQL TOTP anti-replay; per-account 5-attempt TOTP lockout revoking pre-MFA session;
  dummy password verification to reduce login timing oracle.
- AUTH-06 / IF-07: Case linking requires BOTH email_hmac AND phone_last4_hmac match; ConsentRecord
  remains strictly append-only (zero in-place mutations).
- EV-08 / RBAC-02: Strict whitespace trimming, email/phone format checks, revoke prior session on re-login.
"""

from __future__ import annotations

import hmac
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import or_, select, update
from sqlalchemy.exc import IntegrityError

from apps.api.errors import ApiError
from apps.api.security.deps import (
    AppRuntime,
    AuthContext,
    decrypt_user_email,
    decrypt_user_mfa_secret,
    decrypt_user_pending_mfa_secret,
    get_client_ip,
    get_runtime,
    require_auth_allow_unverified_mfa,
    require_rate_limit,
    verify_csrf_for_context,
)
from apps.api.security.passwords import hash_password, validate_password_strength, verify_password
from apps.api.security.sessions import (
    SESSION_COOKIE_NAME,
    clear_session_cookie,
    create_user_session,
    rotate_session_for_mfa,
    set_session_cookie,
)
from apps.api.security.totp import build_otpauth_uri, generate_totp_secret, verify_totp_code
from packages.database.models_core import Case, TriageLead
from packages.database.models_pii import ConsentRecord, PiiProfile, User, UserSession
from packages.shared.constants import (
    AuditAction,
    ConsentPurpose,
    ErrorCode,
    Role,
)
from packages.shared.crypto import (
    EnvelopeCipher,
    extract_phone_digits,
    is_valid_email,
    mask_email,
    sha256_hex,
)

router = APIRouter(prefix="/api/v1/auth", tags=["Auth & MFA"])

MAX_FAILED_LOGINS = 5
MAX_FAILED_MFA = 5
LOCKOUT_MINUTES = 15

# Precomputed dummy Argon2id hash to equalize login response timing for unknown emails (AUTH-09)
_DUMMY_PASSWORD_HASH = hash_password("TuneRightDummyTimingEqualizer#2026")


class RegisterRequest(BaseModel):
    email: str = Field(min_length=5, max_length=160)
    password: str = Field(min_length=1, max_length=128)
    full_name: str = Field(min_length=2, max_length=120)
    phone: str | None = Field(default=None, max_length=24)
    consent_account: bool = False
    policy_version: str = Field(default="v1.0", max_length=20)
    link_case_code: str | None = Field(default=None, max_length=32)
    phone_last4: str | None = Field(default=None, max_length=16)

    @field_validator("email", "full_name", "policy_version", mode="before")
    @classmethod
    def _strip_required(cls, v: Any) -> Any:
        return v.strip() if isinstance(v, str) else v

    @field_validator("phone", "link_case_code", "phone_last4", mode="before")
    @classmethod
    def _strip_optional(cls, v: Any) -> Any:
        if isinstance(v, str):
            s = v.strip()
            return s or None
        return v


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=160)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email", mode="before")
    @classmethod
    def _strip_email(cls, v: Any) -> Any:
        return v.strip() if isinstance(v, str) else v


class MfaVerifyRequest(BaseModel):
    code: str = Field(min_length=6, max_length=10)

    @field_validator("code", mode="before")
    @classmethod
    def _strip_code(cls, v: Any) -> Any:
        return v.strip() if isinstance(v, str) else v


@router.post(
    "/register",
    status_code=201,
    dependencies=[Depends(require_rate_limit("auth_register", 5, 900))],
)
def register_client_owner(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    if payload.consent_account is not True:
        raise ApiError(
            status_code=400,
            code=ErrorCode.CONSENT_REQUIRED,
            message="Vui lòng đồng ý Chính sách Bảo vệ Dữ liệu Cá nhân trước khi tạo tài khoản.",
        )
    if not is_valid_email(payload.email):
        raise ApiError(
            status_code=400,
            code=ErrorCode.VALIDATION_ERROR,
            message="Địa chỉ email không đúng định dạng hợp lệ.",
        )
    if payload.phone is not None:
        digits = extract_phone_digits(payload.phone)
        if not (8 <= len(digits) <= 15):
            raise ApiError(
                status_code=400,
                code=ErrorCode.VALIDATION_ERROR,
                message="Số điện thoại phải chứa từ 8 đến 15 chữ số.",
            )

    ok_pwd, pwd_msg = validate_password_strength(payload.password)
    if not ok_pwd:
        raise ApiError(
            status_code=400,
            code=ErrorCode.VALIDATION_ERROR,
            message=pwd_msg,
        )

    email_norm = payload.email.strip().lower()
    email_hmac = runtime.blind_hasher.hash_email(email_norm)
    ip_hash = runtime.blind_hasher.hash_ip(get_client_ip(request, runtime.settings))
    user_agent = request.headers.get("user-agent", "")[:255]

    try:
        with runtime.db.pii_session() as pii_sess:
            exists = pii_sess.execute(
                select(User.id).where(User.email_hmac == email_hmac)
            ).scalar_one_or_none()
            if exists is not None:
                raise ApiError(
                    status_code=409,
                    code=ErrorCode.VALIDATION_ERROR,
                    message="Email này đã được đăng ký tài khoản trên hệ thống.",
                )

            user = User(
                email_enc="",
                email_hmac=email_hmac,
                password_hash=hash_password(payload.password),
                role=Role.CLIENT_OWNER.value,
                is_active=True,
                mfa_enabled=False,
                mfa_enforced=False,
                key_version=runtime.kms.active_key_version,
                wrapped_dek="",
            )
            pii_sess.add(user)
            pii_sess.flush()

            dek = EnvelopeCipher.generate_dek()
            key_ver, wrapped_dek = runtime.kms.wrap_key(dek, user.id.encode("utf-8"))
            user.key_version = key_ver
            user.wrapped_dek = wrapped_dek
            user.email_enc = EnvelopeCipher.encrypt_field(
                dek, email_norm, EnvelopeCipher.build_aad("users", user.id, "email"), key_ver
            )

            # Create primary PII profile for the client owner
            profile = PiiProfile(
                user_id=user.id,
                key_version=key_ver,
                wrapped_dek="",
            )
            pii_sess.add(profile)
            pii_sess.flush()
            p_dek = EnvelopeCipher.generate_dek()
            p_ver, p_wrapped = runtime.kms.wrap_key(p_dek, profile.id.encode("utf-8"))
            profile.key_version = p_ver
            profile.wrapped_dek = p_wrapped
            profile.full_name_enc = EnvelopeCipher.encrypt_field(
                p_dek,
                payload.full_name,
                EnvelopeCipher.build_aad("pii_profiles", profile.id, "full_name"),
                p_ver,
            )
            profile.email_enc = EnvelopeCipher.encrypt_field(
                p_dek,
                email_norm,
                EnvelopeCipher.build_aad("pii_profiles", profile.id, "email"),
                p_ver,
            )
            profile.email_hmac = email_hmac
            if payload.phone:
                profile.phone_enc = EnvelopeCipher.encrypt_field(
                    p_dek,
                    payload.phone,
                    EnvelopeCipher.build_aad("pii_profiles", profile.id, "phone"),
                    p_ver,
                )

            # Append-only ConsentRecord for account creation
            pii_sess.add(
                ConsentRecord(
                    subject_ref_id=user.id,
                    user_id=user.id,
                    purpose_code=ConsentPurpose.ACCOUNT_PORTAL.value,
                    policy_version=payload.policy_version,
                    action="GRANTED",
                    consent_text_sha256=sha256_hex(f"CONSENT_ACCOUNT_{payload.policy_version}"),
                    ip_hash=ip_hash,
                    user_agent=user_agent,
                )
            )

            # Password-only session ALWAYS records mfa_verified=False (AUTH-02 / EV-06)
            _sess_obj, raw_token, csrf_token = create_user_session(
                pii_sess,
                user=user,
                session_secret=runtime.settings.get_session_secret_str(),
                mfa_verified=False,
                ip_hash=ip_hash,
                user_agent=user_agent,
            )
            user_id = user.id
    except IntegrityError as exc:
        raise ApiError(
            status_code=409,
            code=ErrorCode.VALIDATION_ERROR,
            message="Email này đã được đăng ký tài khoản trên hệ thống.",
        ) from exc

    # AUTH-06: Link existing unowned screening lead ONLY when BOTH email_hmac AND phone_last4_hmac match!
    linked_code: str | None = None
    if payload.link_case_code and payload.phone_last4:
        digits_last4 = extract_phone_digits(payload.phone_last4)
        if len(digits_last4) >= 4:
            code_norm = payload.link_case_code.upper()
            expected_phone_hmac = runtime.blind_hasher.hash_phone_last4(code_norm, digits_last4)
            with runtime.db.core_session() as core_sess:
                lead = core_sess.execute(
                    select(TriageLead).where(TriageLead.case_code == code_norm)
                ).scalar_one_or_none()
                case_obj = core_sess.execute(
                    select(Case).where(Case.case_code == code_norm)
                ).scalar_one_or_none()
                if lead is not None and lead.owner_user_id is None:
                    with runtime.db.pii_session() as pii_sess:
                        lead_prof = pii_sess.execute(
                            select(PiiProfile).where(PiiProfile.lead_id == lead.id)
                        ).scalar_one_or_none()
                        if (
                            lead_prof is not None
                            and lead_prof.anonymized_at is None
                            and lead_prof.phone_last4_hmac is not None
                            and lead_prof.email_hmac is not None
                            and hmac.compare_digest(lead_prof.phone_last4_hmac, expected_phone_hmac)
                            and hmac.compare_digest(lead_prof.email_hmac, email_hmac)
                        ):
                            lead.owner_user_id = user_id
                            if case_obj is not None and case_obj.owner_user_id is None:
                                case_obj.owner_user_id = user_id
                            core_sess.commit()
                            try:
                                # Link profile without mutating append-only ConsentRecord rows (IF-07)
                                lead_prof.user_id = user_id
                                pii_sess.add(lead_prof)
                                pii_sess.commit()
                                linked_code = code_norm
                            except Exception:
                                # Compensating rollback on core_ops if pii_vault link fails
                                lead.owner_user_id = None
                                if case_obj is not None:
                                    case_obj.owner_user_id = None
                                core_sess.commit()
                                raise

    set_session_cookie(
        response,
        raw_session_token=raw_token,
        role=Role.CLIENT_OWNER.value,
        secure=runtime.settings.cookie_secure,
    )

    with runtime.db.audit_session() as audit_sess:
        runtime.audit_writer.append(
            audit_sess,
            actor_id=user_id,
            actor_role=Role.CLIENT_OWNER.value,
            action=AuditAction.AUTH_REGISTERED.value,
            resource_type="user",
            resource_id=user_id,
            outcome="SUCCESS",
            ip_hash=ip_hash,
            metadata={"linked_case_code": linked_code},
        )

    return {
        "user_id": user_id,
        "role": Role.CLIENT_OWNER.value,
        "email_masked": mask_email(email_norm),
        "mfa_verified": False,
        "mfa_enforced": False,
        "mfa_enabled": False,
        "csrf_token": csrf_token,
        "linked_case_code": linked_code,
    }


@router.post(
    "/login",
    dependencies=[Depends(require_rate_limit("auth_login", 10, 60))],
)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    email_norm = payload.email.strip().lower()
    email_hmac = runtime.blind_hasher.hash_email(email_norm)
    ip_hash = runtime.blind_hasher.hash_ip(get_client_ip(request, runtime.settings))
    user_agent = request.headers.get("user-agent", "")[:255]
    now = datetime.now(UTC)

    with runtime.db.pii_session() as pii_sess:
        # Revoke any prior cookie session presented on incoming request before re-login (RBAC-02)
        prior_cookie = request.cookies.get(SESSION_COOKIE_NAME)
        if prior_cookie:
            pii_sess.execute(
                update(UserSession)
                .where(
                    UserSession.session_token_hash == sha256_hex(prior_cookie),
                    UserSession.revoked_at.is_(None),
                )
                .values(revoked_at=now)
            )

        user = pii_sess.execute(
            select(User).where(User.email_hmac == email_hmac)
        ).scalar_one_or_none()

        if user is None or not user.is_active:
            # Equalize timing with Argon2id dummy verification (AUTH-09)
            verify_password(payload.password, _DUMMY_PASSWORD_HASH)
            pii_sess.commit()
            with runtime.db.audit_session() as audit_sess:
                runtime.audit_writer.append(
                    audit_sess,
                    actor_id=None,
                    actor_role=Role.GUEST.value,
                    action=AuditAction.AUTH_LOGIN_FAILED.value,
                    resource_type="auth",
                    resource_id="unknown_account",
                    outcome="DENIED",
                    ip_hash=ip_hash,
                    metadata={"reason": "invalid_credentials"},
                )
            raise ApiError(
                status_code=401,
                code=ErrorCode.AUTH_INVALID_CREDENTIALS,
                message="Email hoặc mật khẩu không chính xác.",
            )

        # Check temporary account lockout (15 min after 5 failures — SEC-07)
        if user.locked_until is not None:
            locked_until = (
                user.locked_until.replace(tzinfo=UTC)
                if user.locked_until.tzinfo is None
                else user.locked_until
            )
            if locked_until > now:
                remaining_sec = int((locked_until - now).total_seconds())
                pii_sess.commit()
                raise ApiError(
                    status_code=423,
                    code=ErrorCode.AUTH_ACCOUNT_LOCKED,
                    message=(
                        "Tài khoản đang tạm khóa 15 phút do nhập sai xác thực quá 5 lần liên tiếp. "
                        "Vui lòng thử lại sau."
                    ),
                    headers={"Retry-After": str(max(1, remaining_sec))},
                )
            # Lockout window has expired: reset failure counters cleanly (AUTH-09 / IF-08)
            pii_sess.execute(
                update(User)
                .where(User.id == user.id)
                .values(failed_login_count=0, failed_mfa_count=0, locked_until=None)
            )
            pii_sess.commit()
            pii_sess.refresh(user)

        if not verify_password(payload.password, user.password_hash):
            # Atomic SQL increment to eliminate read-modify-write race (IF-08)
            pii_sess.execute(
                update(User)
                .where(User.id == user.id)
                .values(failed_login_count=User.failed_login_count + 1)
            )
            pii_sess.flush()
            pii_sess.refresh(user)

            locked_now = False
            if int(user.failed_login_count) >= MAX_FAILED_LOGINS:
                user.locked_until = now + timedelta(minutes=LOCKOUT_MINUTES)
                locked_now = True
                pii_sess.add(user)
            pii_sess.commit()

            with runtime.db.audit_session() as audit_sess:
                runtime.audit_writer.append(
                    audit_sess,
                    actor_id=user.id,
                    actor_role=user.role,
                    action=(
                        AuditAction.AUTH_ACCOUNT_LOCKED.value
                        if locked_now
                        else AuditAction.AUTH_LOGIN_FAILED.value
                    ),
                    resource_type="user",
                    resource_id=user.id,
                    outcome="DENIED",
                    ip_hash=ip_hash,
                    metadata={"failed_count": int(user.failed_login_count), "locked": locked_now},
                )

            if locked_now:
                raise ApiError(
                    status_code=423,
                    code=ErrorCode.AUTH_ACCOUNT_LOCKED,
                    message="Tài khoản đã bị tạm khóa 15 phút do nhập sai mật khẩu 5 lần liên tiếp.",
                    headers={"Retry-After": str(LOCKOUT_MINUTES * 60)},
                )
            raise ApiError(
                status_code=401,
                code=ErrorCode.AUTH_INVALID_CREDENTIALS,
                message="Email hoặc mật khẩu không chính xác.",
            )

        # Successful password verification
        user.failed_login_count = 0
        user.failed_mfa_count = 0
        user.locked_until = None
        pii_sess.add(user)

        # Both enforced roles AND voluntary mfa_enabled users require TOTP verification (AUTH-08)
        mfa_required = bool(user.mfa_enforced or user.mfa_enabled)
        # Password-only sessions ALWAYS store mfa_verified=False (AUTH-02 / EV-06)
        _sess_obj, raw_token, csrf_token = create_user_session(
            pii_sess,
            user=user,
            session_secret=runtime.settings.get_session_secret_str(),
            mfa_verified=False,
            ip_hash=ip_hash,
            user_agent=user_agent,
        )
        email_plain = decrypt_user_email(user, runtime.kms)
        user_id = user.id
        role = user.role
        mfa_enabled = user.mfa_enabled
        mfa_enforced = user.mfa_enforced

    set_session_cookie(
        response,
        raw_session_token=raw_token,
        role=role,
        secure=runtime.settings.cookie_secure,
    )

    with runtime.db.audit_session() as audit_sess:
        runtime.audit_writer.append(
            audit_sess,
            actor_id=user_id,
            actor_role=role,
            action=AuditAction.AUTH_LOGIN_SUCCESS.value,
            resource_type="user",
            resource_id=user_id,
            outcome="SUCCESS",
            ip_hash=ip_hash,
            metadata={"mfa_required": mfa_required},
        )

    return {
        "user_id": user_id,
        "role": role,
        "email_masked": mask_email(email_plain),
        "mfa_required": mfa_required,
        "mfa_setup_required": mfa_enforced and not mfa_enabled,
        "mfa_verified": False,
        "mfa_enabled": mfa_enabled,
        "mfa_enforced": mfa_enforced,
        "csrf_token": csrf_token,
    }


@router.post(
    "/mfa/setup",
    dependencies=[Depends(require_rate_limit("auth_mfa_setup", 5, 900, key_by_user=True))],
)
def setup_mfa(
    request: Request,
    ctx: AuthContext = Depends(require_auth_allow_unverified_mfa),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    """Enroll or stage MFA TOTP secret (EV-01 / AUTH-01 / IF-01 / AUTH-03).

    - Enforces CSRF validation unconditionally.
    - Strictly blocks unverified-MFA sessions if user.mfa_enabled is already True (403 RBAC_FORBIDDEN).
    - Stages the new secret in pending_mfa_secret_enc without modifying active mfa_secret_enc until verified.
    """
    verify_csrf_for_context(request, ctx, runtime)

    with runtime.db.pii_session() as pii_sess:
        user = pii_sess.get(User, ctx.user.id)
        if user is None or not user.is_active:
            raise ApiError(status_code=401, code=ErrorCode.AUTH_REQUIRED, message="Phiên không hợp lệ.")

        if user.mfa_enabled and not ctx.session.mfa_verified:
            with runtime.db.audit_session() as audit_sess:
                runtime.audit_writer.append(
                    audit_sess,
                    actor_id=user.id,
                    actor_role=user.role,
                    action=AuditAction.AUTH_MFA_SETUP.value,
                    resource_type="user",
                    resource_id=user.id,
                    outcome="DENIED",
                    ip_hash=ctx.ip_hash,
                    metadata={"reason": "mfa_already_enabled_requires_verified_session"},
                )
            raise ApiError(
                status_code=403,
                code=ErrorCode.RBAC_FORBIDDEN,
                message=(
                    "Tài khoản đã kích hoạt MFA TOTP. Không thể khởi tạo lại khóa bí mật "
                    "trên phiên chưa hoàn tất xác thực 2 lớp."
                ),
            )

        secret = generate_totp_secret()
        dek = runtime.kms.unwrap_key(user.wrapped_dek, user.id.encode("utf-8"), user.key_version)
        # Stage in pending_mfa_secret_enc — active mfa_secret_enc and last_totp_step remain untouched!
        user.pending_mfa_secret_enc = EnvelopeCipher.encrypt_field(
            dek,
            secret,
            EnvelopeCipher.build_aad("users", user.id, "pending_mfa_secret"),
            user.key_version,
        )
        pii_sess.add(user)
        pii_sess.commit()

    with runtime.db.audit_session() as audit_sess:
        runtime.audit_writer.append(
            audit_sess,
            actor_id=ctx.user.id,
            actor_role=ctx.user.role,
            action=AuditAction.AUTH_MFA_SETUP.value,
            resource_type="user",
            resource_id=ctx.user.id,
            outcome="SUCCESS",
            ip_hash=ctx.ip_hash,
            metadata={"staged_pending": True},
        )

    return {
        "otpauth_uri": build_otpauth_uri(secret, ctx.email_plaintext),
        "manual_secret": secret,
        "note_vi": "Quét mã QR hoặc nhập khóa thủ công vào Google Authenticator / Authy, sau đó xác thực mã 6 số để kích hoạt.",
    }


@router.post(
    "/mfa/verify",
    dependencies=[Depends(require_rate_limit("auth_mfa_verify", 10, 60, key_by_user=True))],
)
def verify_mfa(
    payload: MfaVerifyRequest,
    request: Request,
    response: Response,
    ctx: AuthContext = Depends(require_auth_allow_unverified_mfa),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    """Verify TOTP code with CSRF, atomic anti-replay, pending promotion & per-account 5-attempt lockout."""
    verify_csrf_for_context(request, ctx, runtime)
    now = datetime.now(UTC)

    with runtime.db.pii_session() as pii_sess:
        user = pii_sess.get(User, ctx.user.id)
        old_session = pii_sess.get(UserSession, ctx.session.id)
        if user is None or old_session is None or not user.is_active:
            raise ApiError(status_code=401, code=ErrorCode.AUTH_REQUIRED, message="Phiên không hợp lệ.")

        # Check active account lockout before accepting TOTP
        if user.locked_until is not None:
            locked_until = (
                user.locked_until.replace(tzinfo=UTC)
                if user.locked_until.tzinfo is None
                else user.locked_until
            )
            if locked_until > now:
                remaining_sec = int((locked_until - now).total_seconds())
                raise ApiError(
                    status_code=423,
                    code=ErrorCode.AUTH_ACCOUNT_LOCKED,
                    message="Tài khoản đang tạm khóa 15 phút do vượt quá số lần xác thực sai.",
                    headers={"Retry-After": str(max(1, remaining_sec))},
                )

        # Determine whether verifying staged pending secret or active enrolled secret
        activating_pending = False
        pending_secret = decrypt_user_pending_mfa_secret(user, runtime.kms)
        active_secret = decrypt_user_mfa_secret(user, runtime.kms)

        if pending_secret and (not user.mfa_enabled or ctx.session.mfa_verified):
            secret_to_check = pending_secret
            activating_pending = True
            prev_step_guard = None  # fresh secret enrollment
        elif active_secret and user.mfa_enabled:
            secret_to_check = active_secret
            prev_step_guard = user.last_totp_step
        else:
            raise ApiError(
                status_code=400,
                code=ErrorCode.AUTH_MFA_INVALID,
                message="Tài khoản chưa khởi tạo khóa MFA TOTP. Vui lòng thiết lập MFA trước.",
            )

        ok, matched_step = verify_totp_code(
            secret_to_check,
            payload.code,
            last_totp_step=prev_step_guard,
            valid_window=1,
        )

        # Atomic conditional UPDATE to prevent concurrent same-code TOTP race (IF-08)
        accepted = False
        if ok and matched_step is not None:
            if activating_pending:
                dek = runtime.kms.unwrap_key(user.wrapped_dek, user.id.encode("utf-8"), user.key_version)
                new_active_enc = EnvelopeCipher.encrypt_field(
                    dek,
                    secret_to_check,
                    EnvelopeCipher.build_aad("users", user.id, "mfa_secret"),
                    user.key_version,
                )
                res = pii_sess.execute(
                    update(User)
                    .where(
                        User.id == user.id,
                        User.pending_mfa_secret_enc == user.pending_mfa_secret_enc,
                    )
                    .values(
                        mfa_secret_enc=new_active_enc,
                        pending_mfa_secret_enc=None,
                        mfa_enabled=True,
                        last_totp_step=matched_step,
                        failed_mfa_count=0,
                    )
                )
                accepted = res.rowcount == 1
            else:
                res = pii_sess.execute(
                    update(User)
                    .where(
                        User.id == user.id,
                        or_(User.last_totp_step.is_(None), User.last_totp_step < matched_step),
                    )
                    .values(
                        mfa_enabled=True,
                        last_totp_step=matched_step,
                        failed_mfa_count=0,
                    )
                )
                accepted = res.rowcount == 1

        if not accepted:
            # Per-account failed TOTP lockout after 5 failures (AUTH-04)
            pii_sess.execute(
                update(User)
                .where(User.id == user.id)
                .values(failed_mfa_count=User.failed_mfa_count + 1)
            )
            pii_sess.flush()
            pii_sess.refresh(user)
            locked_now = False
            if int(user.failed_mfa_count) >= MAX_FAILED_MFA:
                user.locked_until = now + timedelta(minutes=LOCKOUT_MINUTES)
                old_session.revoked_at = now
                pii_sess.add(user)
                pii_sess.add(old_session)
                locked_now = True
            pii_sess.commit()

            with runtime.db.audit_session() as audit_sess:
                runtime.audit_writer.append(
                    audit_sess,
                    actor_id=user.id,
                    actor_role=user.role,
                    action=(
                        AuditAction.AUTH_ACCOUNT_LOCKED.value
                        if locked_now
                        else AuditAction.AUTH_MFA_VERIFIED.value
                    ),
                    resource_type="user",
                    resource_id=user.id,
                    outcome="DENIED",
                    ip_hash=ctx.ip_hash,
                    metadata={
                        "reason": "mfa_lockout" if locked_now else "invalid_or_replayed_totp",
                        "failed_mfa_count": int(user.failed_mfa_count),
                    },
                )
            if locked_now:
                clear_session_cookie(response, secure=runtime.settings.cookie_secure)
                raise ApiError(
                    status_code=423,
                    code=ErrorCode.AUTH_ACCOUNT_LOCKED,
                    message="Tài khoản đã bị tạm khóa 15 phút do nhập sai mã MFA 5 lần liên tiếp.",
                    headers={"Retry-After": str(LOCKOUT_MINUTES * 60)},
                )
            raise ApiError(
                status_code=401,
                code=ErrorCode.AUTH_MFA_INVALID,
                message="Mã xác thực 6 số không chính xác, đã hết hạn hoặc đã được sử dụng.",
            )

        pii_sess.refresh(user)
        # Rotate session token to prevent Session Fixation (OWASP ASVS V3)
        _new_sess, new_raw_token, new_csrf = rotate_session_for_mfa(
            pii_sess,
            old_session=old_session,
            user=user,
            session_secret=runtime.settings.get_session_secret_str(),
            ip_hash=ctx.ip_hash,
            user_agent=ctx.user_agent,
        )

    set_session_cookie(
        response,
        raw_session_token=new_raw_token,
        role=ctx.user.role,
        secure=runtime.settings.cookie_secure,
    )

    with runtime.db.audit_session() as audit_sess:
        runtime.audit_writer.append(
            audit_sess,
            actor_id=ctx.user.id,
            actor_role=ctx.user.role,
            action=AuditAction.AUTH_MFA_VERIFIED.value,
            resource_type="user",
            resource_id=ctx.user.id,
            outcome="SUCCESS",
            ip_hash=ctx.ip_hash,
            metadata={"activated_pending": activating_pending},
        )

    return {
        "mfa_verified": True,
        "mfa_enabled": True,
        "mfa_enforced": ctx.user.mfa_enforced,
        "user_id": ctx.user.id,
        "role": ctx.user.role,
        "email_masked": mask_email(ctx.email_plaintext),
        "csrf_token": new_csrf,
    }


@router.post(
    "/logout",
    dependencies=[Depends(require_rate_limit("auth_logout", 30, 60))],
)
def logout(
    request: Request,
    response: Response,
    ctx: AuthContext = Depends(require_auth_allow_unverified_mfa),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, str]:
    verify_csrf_for_context(request, ctx, runtime)
    with runtime.db.pii_session() as pii_sess:
        sess_obj = pii_sess.get(UserSession, ctx.session.id)
        if sess_obj is not None:
            sess_obj.revoked_at = datetime.now(UTC)
            pii_sess.add(sess_obj)
            pii_sess.commit()

    clear_session_cookie(response, secure=runtime.settings.cookie_secure)

    with runtime.db.audit_session() as audit_sess:
        runtime.audit_writer.append(
            audit_sess,
            actor_id=ctx.user.id,
            actor_role=ctx.user.role,
            action=AuditAction.AUTH_LOGOUT.value,
            resource_type="session",
            resource_id=ctx.session.id,
            outcome="SUCCESS",
            ip_hash=ctx.ip_hash,
        )
    return {"status": "logged_out"}


@router.get(
    "/me",
    dependencies=[Depends(require_rate_limit("auth_me", 60, 60))],
)
def get_me(ctx: AuthContext = Depends(require_auth_allow_unverified_mfa)) -> dict[str, Any]:
    return {
        "user_id": ctx.user.id,
        "role": ctx.user.role,
        "email_masked": mask_email(ctx.email_plaintext),
        "mfa_verified": ctx.session.mfa_verified,
        "mfa_enforced": ctx.user.mfa_enforced,
        "mfa_enabled": ctx.user.mfa_enabled,
        "mfa_required": bool(ctx.user.mfa_enforced or ctx.user.mfa_enabled),
        "csrf_token": ctx.csrf_token,
    }
