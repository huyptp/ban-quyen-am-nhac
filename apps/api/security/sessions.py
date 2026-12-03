"""Session Cookie & CSRF management (OWASP ASVS V3 & V13).

- Session cookie `tr_session`: HttpOnly, Secure (staging/prod), SameSite=Lax, Path=/
- TTL: 8h for internal roles, 24h for CLIENT_OWNER
- Tokens stored ONLY as SHA-256 hashes in DB (never raw)
- CSRF token deterministically bound to session id + raw session token via HMAC, verified against hash
- Session rotation on MFA upgrade to prevent Session Fixation
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta

from fastapi import Response
from sqlalchemy.orm import Session

from packages.database.models_pii import User, UserSession
from packages.shared.constants import INTERNAL_ROLES
from packages.shared.crypto import sha256_hex

SESSION_COOKIE_NAME = "tr_session"
INTERNAL_SESSION_TTL_SECONDS = 8 * 3600  # 8 hours
CLIENT_SESSION_TTL_SECONDS = 24 * 3600  # 24 hours


def session_ttl_seconds(role: str) -> int:
    return INTERNAL_SESSION_TTL_SECONDS if role in INTERNAL_ROLES else CLIENT_SESSION_TTL_SECONDS


def derive_csrf_token(session_secret: str, session_id: str, raw_session_token: str) -> str:
    msg = f"csrf:{session_id}:{raw_session_token}".encode()
    return hmac.new(session_secret.encode("utf-8"), msg, hashlib.sha256).hexdigest()


def create_user_session(
    pii_sess: Session,
    *,
    user: User,
    session_secret: str,
    mfa_verified: bool,
    ip_hash: str | None = None,
    user_agent: str | None = None,
) -> tuple[UserSession, str, str]:
    raw_session_token = secrets.token_urlsafe(32)
    ttl = session_ttl_seconds(user.role)
    now = datetime.now(UTC)
    session_obj = UserSession(
        user_id=user.id,
        session_token_hash=sha256_hex(raw_session_token),
        csrf_token_hash="",  # populated once id is assigned
        mfa_verified=mfa_verified,
        ip_hash=ip_hash,
        user_agent=(user_agent or "")[:255],
        expires_at=now + timedelta(seconds=ttl),
    )
    pii_sess.add(session_obj)
    pii_sess.flush()

    csrf_token = derive_csrf_token(session_secret, session_obj.id, raw_session_token)
    session_obj.csrf_token_hash = sha256_hex(csrf_token)
    pii_sess.commit()
    pii_sess.refresh(session_obj)
    return session_obj, raw_session_token, csrf_token


def rotate_session_for_mfa(
    pii_sess: Session,
    *,
    old_session: UserSession,
    user: User,
    session_secret: str,
    ip_hash: str | None = None,
    user_agent: str | None = None,
) -> tuple[UserSession, str, str]:
    """Revoke pre-MFA session and issue fresh post-MFA token (anti Session Fixation)."""
    old_session.revoked_at = datetime.now(UTC)
    pii_sess.add(old_session)
    return create_user_session(
        pii_sess,
        user=user,
        session_secret=session_secret,
        mfa_verified=True,
        ip_hash=ip_hash,
        user_agent=user_agent,
    )


def set_session_cookie(
    response: Response,
    *,
    raw_session_token: str,
    role: str,
    secure: bool,
) -> None:
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=raw_session_token,
        max_age=session_ttl_seconds(role),
        httponly=True,
        secure=secure,
        samesite="lax",
        path="/",
    )


def clear_session_cookie(response: Response, *, secure: bool) -> None:
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        httponly=True,
        secure=secure,
        samesite="lax",
        path="/",
    )


def verify_csrf_token(provided_token: str | None, stored_csrf_hash: str) -> bool:
    if not provided_token or not stored_csrf_hash:
        return False
    return hmac.compare_digest(sha256_hex(provided_token.strip()), stored_csrf_hash)
