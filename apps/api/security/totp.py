"""RFC 6238 TOTP MFA helper with anti-replay protection (Decision 3A)."""

from __future__ import annotations

import hmac
import re
import time

import pyotp


def generate_totp_secret() -> str:
    return pyotp.random_base32(length=32)


def build_otpauth_uri(secret: str, email: str, issuer: str = "TuneRight") -> str:
    return pyotp.TOTP(secret).provisioning_uri(name=email, issuer_name=issuer)


def verify_totp_code(
    secret: str,
    code: str,
    *,
    last_totp_step: int | None = None,
    valid_window: int = 1,
    now_ts: float | None = None,
) -> tuple[bool, int | None]:
    """Verify a 6-digit TOTP code within +/- valid_window (30s) and reject replayed codes."""
    cleaned = code.strip().replace(" ", "")
    if not re.fullmatch(r"\d{6}", cleaned):
        return False, None

    totp = pyotp.TOTP(secret)
    ts = time.time() if now_ts is None else now_ts
    current_step = int(ts // totp.interval)

    for offset in range(-valid_window, valid_window + 1):
        step = current_step + offset
        expected = totp.at(step * totp.interval)
        if hmac.compare_digest(expected, cleaned):
            # Anti-replay: reject if code is from the same or an earlier step already accepted
            if last_totp_step is not None and step <= last_totp_step:
                return False, None
            return True, step
    return False, None
