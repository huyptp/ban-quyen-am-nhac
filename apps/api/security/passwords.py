"""Password policy and Argon2id hashing (with stdlib scrypt fallback — OWASP ASVS V2)."""

from __future__ import annotations

import hashlib
import hmac
import os
import re

try:
    from argon2 import PasswordHasher
    from argon2.exceptions import InvalidHashError, VerifyMismatchError

    _ARGON2_HASHER: PasswordHasher | None = PasswordHasher(
        time_cost=2,
        memory_cost=19456,
        parallelism=1,
    )
except Exception:  # pragma: no cover - fallback path
    _ARGON2_HASHER = None
    InvalidHashError = ValueError  # type: ignore[misc,assignment]
    VerifyMismatchError = ValueError  # type: ignore[misc,assignment]


def validate_password_strength(password: str) -> tuple[bool, str]:
    """Enforce >= 10 chars with at least 1 uppercase, 1 lowercase, and 1 digit."""
    if len(password) < 10:
        return False, "Mật khẩu phải có tối thiểu 10 ký tự."
    if len(password) > 128:
        return False, "Mật khẩu không được vượt quá 128 ký tự."
    if not re.search(r"[A-Z]", password):
        return False, "Mật khẩu phải chứa ít nhất 01 chữ cái viết hoa."
    if not re.search(r"[a-z]", password):
        return False, "Mật khẩu phải chứa ít nhất 01 chữ cái viết thường."
    if not re.search(r"[0-9]", password):
        return False, "Mật khẩu phải chứa ít nhất 01 chữ số."
    return True, "ok"


def hash_password(password: str) -> str:
    if _ARGON2_HASHER is not None:
        return _ARGON2_HASHER.hash(password)
    salt = os.urandom(16)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1, dklen=32)
    return f"scrypt$16384$8$1${salt.hex()}${dk.hex()}"


def verify_password(password: str, password_hash: str) -> bool:
    if not password or not password_hash:
        return False
    if password_hash.startswith("$argon2"):
        if _ARGON2_HASHER is None:
            return False
        try:
            return bool(_ARGON2_HASHER.verify(password_hash, password))
        except (VerifyMismatchError, InvalidHashError, ValueError):
            return False
    if password_hash.startswith("scrypt$"):
        parts = password_hash.split("$")
        if len(parts) != 6:
            return False
        try:
            n_val, r_val, p_val = int(parts[1]), int(parts[2]), int(parts[3])
            salt = bytes.fromhex(parts[4])
            expected = bytes.fromhex(parts[5])
        except ValueError:
            return False
        dk = hashlib.scrypt(
            password.encode("utf-8"), salt=salt, n=n_val, r=r_val, p=p_val, dklen=len(expected)
        )
        return hmac.compare_digest(dk, expected)
    return False
