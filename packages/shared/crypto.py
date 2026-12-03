"""Cryptography primitives for TuneRight (Decision 3A — OWASP ASVS V6).

Implements:
- AES-256-GCM Envelope Encryption with contextual AAD and KEK Key Ring Rotation.
- KmsAdapter interface + EnvKmsAdapter (for Local/Staging; replaceable by VN Cloud KMS).
- HMAC-SHA256 Blind Index (email_hmac, phone_last4_hmac bound to case_code, ip_hash).
- HMAC-SHA256 Payment Webhook signer/verifier with 300s anti-replay window.
- Short-lived Signed Download Token (<= 300s) cryptographic helper.
- CSV formula injection escaping and R-Mask helpers.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import time
import unicodedata
from abc import ABC, abstractmethod
from typing import Any
from urllib.parse import quote

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

_EMAIL_RE = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$")


def is_valid_email(value: str) -> bool:
    """Strict email format validation (no whitespace, valid local@domain.tld)."""
    if not isinstance(value, str):
        return False
    cleaned = value.strip()
    if not cleaned or len(cleaned) > 160 or any(ch.isspace() for ch in cleaned):
        return False
    return bool(_EMAIL_RE.fullmatch(cleaned))


def extract_phone_digits(value: str) -> str:
    """Return digits-only representation of a phone number."""
    return "".join(ch for ch in (value or "") if ch.isdigit())


def build_rfc5987_content_disposition(filename: str) -> str:
    """Build an RFC 6266 / RFC 5987 Latin-1-safe Content-Disposition header supporting Vietnamese names."""
    # Strip CR/LF and all control chars to prevent header injection
    clean_utf8 = re.sub(r"[\x00-\x1f\x7f\"\\;]+", "_", (filename or "document")).strip() or "document"
    clean_utf8 = clean_utf8[:140]

    # Build strict ASCII fallback for filename="..."
    normalized = unicodedata.normalize("NFKD", clean_utf8).replace("đ", "d").replace("Đ", "D")
    ascii_only = normalized.encode("ascii", "ignore").decode("ascii")
    ascii_safe = re.sub(r"[^A-Za-z0-9._-]+", "_", ascii_only).strip("._")
    if not ascii_safe:
        ext = ""
        if "." in clean_utf8:
            cand_ext = re.sub(r"[^A-Za-z0-9]+", "", clean_utf8.rsplit(".", 1)[-1])
            if cand_ext:
                ext = f".{cand_ext[:10]}"
        ascii_safe = f"document{ext}"

    encoded_utf8 = quote(clean_utf8, safe="")
    return f"attachment; filename=\"{ascii_safe}\"; filename*=UTF-8''{encoded_utf8}"


def b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def b64url_decode(text: str) -> bytes:
    padding = "=" * ((4 - len(text) % 4) % 4)
    return base64.urlsafe_b64decode(text + padding)


def parse_key_bytes(raw: str, *, label: str = "key", expected_length: int = 32) -> bytes:
    """Parse a 256-bit secret key from 64-char hex or base64url/base64 string."""
    cleaned = raw.strip()
    if not cleaned:
        raise ValueError(f"{label} must not be empty")
    if re.fullmatch(r"[0-9a-fA-F]+", cleaned) and len(cleaned) == expected_length * 2:
        key = bytes.fromhex(cleaned)
    else:
        try:
            key = b64url_decode(cleaned)
        except Exception as exc:
            raise ValueError(f"{label} is neither valid hex nor base64url") from exc
    if len(key) != expected_length:
        raise ValueError(f"{label} must decode to {expected_length} bytes (got {len(key)})")
    return key


def sha256_hex(data: bytes | str) -> str:
    raw = data.encode("utf-8") if isinstance(data, str) else data
    return hashlib.sha256(raw).hexdigest()


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


class KmsAdapter(ABC):
    """Abstract Key Management Service adapter for DEK wrapping/unwrapping."""

    @property
    @abstractmethod
    def active_key_version(self) -> int:
        raise NotImplementedError

    @abstractmethod
    def wrap_key(self, dek: bytes, aad: bytes, key_version: int | None = None) -> tuple[int, str]:
        """Wrap a 32-byte DEK using KEK[key_version] and return (key_version, wrapped_str)."""
        raise NotImplementedError

    @abstractmethod
    def unwrap_key(self, wrapped_dek: str, aad: bytes, key_version: int) -> bytes:
        """Unwrap a DEK string using KEK[key_version] with contextual AAD verification."""
        raise NotImplementedError


class EnvKmsAdapter(KmsAdapter):
    """Environment-backed KEK Key Ring supporting zero-downtime key rotation."""

    def __init__(self, key_ring: dict[int, bytes], active_version: int) -> None:
        if not key_ring:
            raise ValueError("KMS key ring must contain at least one KEK version")
        if active_version not in key_ring:
            raise ValueError(f"Active key version {active_version} not found in key ring")
        for ver, key in key_ring.items():
            if len(key) != 32:
                raise ValueError(f"KEK v{ver} must be exactly 32 bytes")
        self._key_ring = dict(key_ring)
        self._active_version = active_version

    @property
    def active_key_version(self) -> int:
        return self._active_version

    def available_versions(self) -> list[int]:
        return sorted(self._key_ring.keys())

    def wrap_key(self, dek: bytes, aad: bytes, key_version: int | None = None) -> tuple[int, str]:
        if len(dek) != 32:
            raise ValueError("DEK must be 32 bytes for AES-256-GCM")
        ver = self._active_version if key_version is None else key_version
        kek = self._key_ring.get(ver)
        if kek is None:
            raise KeyError(f"KEK version {ver} is not available")
        nonce = os.urandom(12)
        ct_and_tag = AESGCM(kek).encrypt(nonce, dek, aad)
        return ver, f"v{ver}:{b64url_encode(nonce + ct_and_tag)}"

    def unwrap_key(self, wrapped_dek: str, aad: bytes, key_version: int) -> bytes:
        kek = self._key_ring.get(key_version)
        if kek is None:
            raise KeyError(f"KEK version {key_version} is not available")
        if ":" not in wrapped_dek:
            raise ValueError("Invalid wrapped DEK format")
        prefix, b64_payload = wrapped_dek.split(":", 1)
        expected_prefix = f"v{key_version}"
        if prefix != expected_prefix:
            raise ValueError(f"Wrapped DEK version mismatch: expected {expected_prefix}, got {prefix}")
        raw = b64url_decode(b64_payload)
        if len(raw) < 28:  # 12B nonce + 16B tag minimum
            raise ValueError("Wrapped DEK payload too short")
        nonce, ct_and_tag = raw[:12], raw[12:]
        return AESGCM(kek).decrypt(nonce, ct_and_tag, aad)

    @classmethod
    def from_env(
        cls,
        *,
        active_version: int = 1,
        kek_ring_json: str | None = None,
        kek_v1: str | None = None,
        fallback_ephemeral: bool = False,
    ) -> EnvKmsAdapter:
        ring: dict[int, bytes] = {}
        if kek_ring_json:
            parsed = json.loads(kek_ring_json)
            for k, v in parsed.items():
                ring[int(k)] = parse_key_bytes(str(v), label=f"TUNERIGHT_KEK_RING[{k}]")
        if kek_v1:
            ring.setdefault(1, parse_key_bytes(kek_v1, label="TUNERIGHT_KEK_V1"))
        # Also scan env for TUNERIGHT_KEK_V2, V3...
        for env_key, env_val in os.environ.items():
            match = re.fullmatch(r"TUNERIGHT_KEK_V(\d+)", env_key)
            if match and env_val.strip():
                ver = int(match.group(1))
                ring.setdefault(ver, parse_key_bytes(env_val, label=env_key))
        if not ring:
            if not fallback_ephemeral:
                raise RuntimeError("No KEK configured (TUNERIGHT_KEK_V1 or TUNERIGHT_KEK_RING_JSON required)")
            # Deterministic dev-only derivation ONLY when explicitly allowed in local dev
            dev_seed = hashlib.sha256(b"tuneright-local-dev-ephemeral-kek-v1").digest()
            ring[1] = dev_seed
            active_version = 1
        return cls(ring, active_version=active_version)


class EnvelopeCipher:
    """AES-256-GCM payload and field cipher with mandatory contextual AAD."""

    @staticmethod
    def generate_dek() -> bytes:
        return os.urandom(32)

    @staticmethod
    def build_aad(table_name: str, record_uuid: str, field_or_doc_type: str) -> bytes:
        return f"{table_name}:{record_uuid}:{field_or_doc_type}".encode()

    @staticmethod
    def encrypt_bytes(dek: bytes, plaintext: bytes, aad: bytes) -> bytes:
        nonce = os.urandom(12)
        ciphertext = AESGCM(dek).encrypt(nonce, plaintext, aad)
        return nonce + ciphertext

    @staticmethod
    def decrypt_bytes(dek: bytes, payload: bytes, aad: bytes) -> bytes:
        if len(payload) < 28:
            raise ValueError("Encrypted payload too short")
        nonce, ciphertext = payload[:12], payload[12:]
        return AESGCM(dek).decrypt(nonce, ciphertext, aad)

    @classmethod
    def encrypt_field(
        cls,
        dek: bytes,
        plaintext: str,
        aad: bytes,
        key_version: int = 1,
    ) -> str:
        raw = cls.encrypt_bytes(dek, plaintext.encode("utf-8"), aad)
        return f"v{key_version}:{b64url_encode(raw)}"

    @classmethod
    def decrypt_field(cls, dek: bytes, encoded: str, aad: bytes) -> str:
        if ":" not in encoded:
            raise ValueError("Invalid encrypted field format")
        _, b64_payload = encoded.split(":", 1)
        raw = b64url_decode(b64_payload)
        return cls.decrypt_bytes(dek, raw, aad).decode("utf-8")


class BlindIndexHasher:
    """Keyed HMAC-SHA256 blind indexes for searchable encrypted PII without plaintext exposure."""

    def __init__(self, key: bytes) -> None:
        if len(key) < 32:
            raise ValueError("Blind index key must be at least 32 bytes")
        self._key = key

    def _hmac(self, msg: str) -> str:
        return hmac.new(self._key, msg.encode("utf-8"), hashlib.sha256).hexdigest()

    def hash_email(self, email: str) -> str:
        return self._hmac(f"email:{email.strip().lower()}")

    def hash_phone_last4(self, case_code: str, phone_or_last4: str) -> str:
        digits = extract_phone_digits(phone_or_last4)
        if len(digits) < 4:
            raise ValueError("Phone verification requires at least 4 numeric digits")
        last4 = digits[-4:]
        return self._hmac(f"phone_last4:{case_code.strip().upper()}:{last4}")

    def hash_ip(self, ip_address: str) -> str:
        return self._hmac(f"ip:{ip_address.strip()}")


class WebhookSignatureVerifier:
    """HMAC-SHA256 webhook signature & <= 300s anti-replay timestamp check."""

    @staticmethod
    def sign(secret: str, timestamp: int, raw_body: bytes) -> str:
        message = f"{timestamp}.".encode() + raw_body
        return hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()

    @classmethod
    def verify(
        cls,
        secret: str,
        timestamp_str: str | None,
        signature: str | None,
        raw_body: bytes,
        *,
        max_skew_seconds: int = 300,
        now_ts: int | None = None,
    ) -> tuple[bool, str]:
        if not secret:
            return False, "webhook_secret_unconfigured"
        if not timestamp_str or not signature:
            return False, "missing_signature_headers"
        try:
            ts = int(timestamp_str.strip())
        except ValueError:
            return False, "invalid_timestamp_format"
        now = int(time.time()) if now_ts is None else now_ts
        if abs(now - ts) > max_skew_seconds:
            return False, "timestamp_out_of_window"
        expected = cls.sign(secret, ts, raw_body)
        provided = signature.strip()
        if provided.lower().startswith("sha256="):
            provided = provided.split("=", 1)[1].strip()
        if not hmac.compare_digest(expected, provided):
            return False, "signature_mismatch"
        return True, "ok"


class SignedDownloadTokenSigner:
    """Cryptographically binds short-lived document download tokens (<= 300s)."""

    @staticmethod
    def generate_raw_token() -> str:
        return secrets.token_urlsafe(32)

    @staticmethod
    def hash_token(raw_token: str) -> str:
        return sha256_hex(raw_token)

    @staticmethod
    def sign_token(secret: str, raw_token: str, doc_id: str, expires_ts: int) -> str:
        payload = f"{raw_token}.{doc_id}.{expires_ts}"
        sig = hmac.new(secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()[:32]
        return f"{raw_token}.{expires_ts}.{sig}"

    @staticmethod
    def verify_token(
        secret: str,
        signed_token: str,
        doc_id: str,
        *,
        now_ts: int | None = None,
    ) -> tuple[bool, str]:
        parts = signed_token.split(".")
        if len(parts) != 3:
            return False, ""
        raw_token, exp_str, sig = parts
        try:
            expires_ts = int(exp_str)
        except ValueError:
            return False, ""
        now = int(time.time()) if now_ts is None else now_ts
        if now > expires_ts:
            return False, ""
        payload = f"{raw_token}.{doc_id}.{expires_ts}"
        expected_sig = hmac.new(
            secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256
        ).hexdigest()[:32]
        if not hmac.compare_digest(expected_sig, sig):
            return False, ""
        return True, raw_token


def escape_csv_cell(value: str) -> str:
    """Mitigate CSV / Excel Formula Injection (Threat T-18)."""
    if value and value[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


def mask_email(email: str) -> str:
    """Mask email for R-Mask roles and /auth/me (e.g. de***@example.vn)."""
    cleaned = email.strip()
    if "@" not in cleaned:
        return "***"
    local, domain = cleaned.split("@", 1)
    prefix = local[:2] if len(local) >= 2 else local[:1]
    return f"{prefix}***@{domain}"


def mask_phone(phone: str) -> str:
    """Mask phone for R-Mask roles (e.g. 090***456)."""
    digits = "".join(ch for ch in phone if ch.isdigit())
    if len(digits) < 6:
        return "***"
    return f"{digits[:3]}***{digits[-3:]}"
