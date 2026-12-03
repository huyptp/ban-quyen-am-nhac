"""Private Object Storage Backends for TuneRight C4 Document Vault (Gate 2 Section 2.3 & 6.3).

All three backends implement the ``StorageBackend`` protocol from ``packages.shared.dto``
and enforce Block Public Access / private-only storage plus strict object-key path validation:
1. ``LocalDiskVaultBackend`` — Local Dev encrypted disk with overwrite-before-unlink secure deletion.
2. ``VercelBlobPrivateBackend`` — Staging Vercel Blob Private Store via ``httpx`` (``x-vercel-blob-access: private``).
3. ``VnS3PrivateBackend`` — Production Vietnam IDC S3-compatible private bucket via ``httpx`` + AWS SigV4.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import re
import threading
from collections import OrderedDict
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import quote, urlparse

import httpx

if TYPE_CHECKING:
    from collections.abc import Iterator

MAX_URL_CACHE_ENTRIES: int = 1_000

_SAFE_KEY_SEGMENT_RE = re.compile(r"^[A-Za-z0-9._-]+$")
_VERCEL_TOKEN_STORE_RE = re.compile(r"^vercel_blob_rw_([A-Za-z0-9]+)_")
_S3_BUCKET_RE = re.compile(r"^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$")
_EMPTY_PAYLOAD_SHA256 = hashlib.sha256(b"").hexdigest()
_SECURE_OVERWRITE_CHUNK = 64 * 1024


def validate_object_key(object_key: str) -> str:
    """Validate and normalize a relative storage object key, blocking path traversal."""
    if not object_key or "\x00" in object_key or "\\" in object_key:
        raise ValueError("Invalid storage object key")
    if object_key.startswith("/") or object_key.endswith("/"):
        raise ValueError("Storage object key must be a clean relative path")
    segments = object_key.split("/")
    for seg in segments:
        if not seg or seg in (".", "..") or not _SAFE_KEY_SEGMENT_RE.fullmatch(seg):
            raise ValueError(f"Unsafe path segment in storage object key: {object_key!r}")
    return "/".join(segments)


class LocalDiskVaultBackend:
    """Local encrypted disk storage backend with path-traversal guard and overwrite secure delete."""

    provider_name: str = "local_vault"

    def __init__(self, base_dir: str | Path = "./.local_vault") -> None:
        self._base_dir = Path(base_dir).resolve()
        self._base_dir.mkdir(parents=True, exist_ok=True)

    @property
    def base_dir(self) -> Path:
        return self._base_dir

    def _safe_path(self, object_key: str) -> Path:
        clean_key = validate_object_key(object_key)
        candidate = (self._base_dir / clean_key).resolve()
        if not candidate.is_relative_to(self._base_dir):
            raise ValueError("Path traversal blocked in LocalDiskVaultBackend")
        return candidate

    def put_bytes(self, object_key: str, data: bytes) -> None:
        target = self._safe_path(object_key)
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = target.with_name(f".{target.name}.{os.urandom(6).hex()}.tmp")
        try:
            tmp_path.write_bytes(data)
            os.replace(tmp_path, target)
        finally:
            if tmp_path.exists():
                tmp_path.unlink(missing_ok=True)

    def get_bytes(self, object_key: str) -> bytes:
        target = self._safe_path(object_key)
        if not target.is_file():
            raise FileNotFoundError(f"Encrypted object not found in local vault: {object_key}")
        return target.read_bytes()

    def delete_object(self, object_key: str) -> None:
        target = self._safe_path(object_key)
        if not target.exists():
            return
        try:
            size = target.stat().st_size
            if size > 0:
                with target.open("r+b") as fh:
                    remaining = size
                    while remaining > 0:
                        chunk_size = min(remaining, _SECURE_OVERWRITE_CHUNK)
                        fh.write(os.urandom(chunk_size))
                        remaining -= chunk_size
                    fh.flush()
                    os.fsync(fh.fileno())
        except OSError:
            pass
        target.unlink(missing_ok=True)


class VercelBlobPrivateBackend:
    """Vercel Blob Private Storage REST adapter using ``httpx`` (strictly ``x-vercel-blob-access: private``).

    Never uploads public blobs. All reads include Bearer authorization and ``Cache-Control: no-store``.
    """

    provider_name: str = "vercel_blob_private"

    def __init__(
        self,
        token: str,
        *,
        api_base_url: str = "https://blob.vercel-storage.com",
        store_base_url: str | None = None,
        api_version: str = "12",
        timeout_seconds: float = 15.0,
        client: httpx.Client | None = None,
        max_url_cache_entries: int = MAX_URL_CACHE_ENTRIES,
    ) -> None:
        cleaned_token = (token or "").strip()
        if not cleaned_token:
            raise ValueError("BLOB_READ_WRITE_TOKEN is required for VercelBlobPrivateBackend")
        if max_url_cache_entries < 0:
            raise ValueError("max_url_cache_entries must be >= 0")
        self._token = cleaned_token
        self._api_base_url = api_base_url.rstrip("/")
        self._api_version = api_version
        self._timeout_seconds = timeout_seconds
        self._external_client = client
        self._max_url_cache_entries = max_url_cache_entries
        self._url_cache: OrderedDict[str, str] = OrderedDict()
        self._cache_lock = threading.Lock()

        if store_base_url:
            self._store_base_url: str | None = store_base_url.rstrip("/")
        else:
            match = _VERCEL_TOKEN_STORE_RE.match(cleaned_token)
            self._store_base_url = (
                f"https://{match.group(1).lower()}.private.blob.vercel-storage.com"
                if match
                else None
            )

    def _cache_get(self, clean_key: str) -> str | None:
        if self._max_url_cache_entries <= 0:
            return None
        with self._cache_lock:
            url = self._url_cache.get(clean_key)
            if url is not None:
                self._url_cache.move_to_end(clean_key)
            return url

    def _cache_set(self, clean_key: str, url: str) -> None:
        if self._max_url_cache_entries <= 0:
            return
        with self._cache_lock:
            self._url_cache[clean_key] = url
            self._url_cache.move_to_end(clean_key)
            while len(self._url_cache) > self._max_url_cache_entries:
                self._url_cache.popitem(last=False)

    def _cache_pop(self, clean_key: str) -> None:
        with self._cache_lock:
            self._url_cache.pop(clean_key, None)

    @contextmanager
    def _http_client(self) -> Iterator[httpx.Client]:
        if self._external_client is not None:
            yield self._external_client
            return
        with httpx.Client(timeout=self._timeout_seconds) as client:
            yield client

    def _auth_headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._token}",
            "x-api-version": self._api_version,
        }

    def _raise_for_status(self, resp: httpx.Response, *, operation: str) -> None:
        """Raise HTTPStatusError with status + sanitized body snippet (never leaking token)."""
        if resp.status_code < 400:
            return
        raw_text = (resp.text or "").strip()
        if self._token and self._token in raw_text:
            raw_text = raw_text.replace(self._token, "[REDACTED]")
        snippet = raw_text[:300]
        msg = (
            f"Vercel Blob {operation} failed with HTTP {resp.status_code}: "
            f"{snippet or resp.reason_phrase}"
        )
        raise httpx.HTTPStatusError(msg, request=resp.request, response=resp)

    def _lookup_blob_url(self, client: httpx.Client, clean_key: str) -> str | None:
        resp = client.get(
            self._api_base_url,
            params={"prefix": clean_key, "limit": "10"},
            headers={**self._auth_headers(), "Cache-Control": "no-store"},
        )
        if resp.status_code == 404:
            return None
        self._raise_for_status(resp, operation="LIST")
        payload = resp.json()
        for blob in payload.get("blobs", []):
            if blob.get("pathname") == clean_key:
                url = blob.get("url") or blob.get("downloadUrl")
                if isinstance(url, str) and url:
                    self._cache_set(clean_key, url)
                    return url
        return None

    def put_bytes(self, object_key: str, data: bytes) -> None:
        clean_key = validate_object_key(object_key)
        headers = {
            **self._auth_headers(),
            "x-vercel-blob-access": "private",
            "x-content-type": "application/octet-stream",
            "x-add-random-suffix": "0",
            "x-allow-overwrite": "1",
            "x-cache-control-max-age": "60",
        }
        with self._http_client() as client:
            resp = client.put(
                self._api_base_url,
                params={"pathname": clean_key},
                content=data,
                headers=headers,
            )
            self._raise_for_status(resp, operation="PUT")
            try:
                body = resp.json()
            except ValueError:
                body = {}
            if isinstance(body, dict) and isinstance(body.get("url"), str) and body["url"]:
                self._cache_set(clean_key, body["url"])

    def get_bytes(self, object_key: str) -> bytes:
        clean_key = validate_object_key(object_key)
        quoted_key = quote(clean_key, safe="/")
        read_headers = {**self._auth_headers(), "Cache-Control": "no-store"}

        with self._http_client() as client:
            candidate_url = self._cache_get(clean_key)
            used_lookup = False
            if not candidate_url and self._store_base_url:
                candidate_url = f"{self._store_base_url}/{quoted_key}"
            if not candidate_url:
                candidate_url = self._lookup_blob_url(client, clean_key)
                used_lookup = True
            if not candidate_url:
                raise FileNotFoundError(f"Encrypted blob not found in Vercel Blob: {clean_key}")

            resp = client.get(candidate_url, headers=read_headers)
            if resp.status_code == 404 and not used_lookup:
                self._cache_pop(clean_key)
                resolved_url = self._lookup_blob_url(client, clean_key)
                if not resolved_url:
                    raise FileNotFoundError(f"Encrypted blob not found in Vercel Blob: {clean_key}")
                resp = client.get(resolved_url, headers=read_headers)

            if resp.status_code == 404:
                raise FileNotFoundError(f"Encrypted blob not found in Vercel Blob: {clean_key}")
            self._raise_for_status(resp, operation="GET")
            return resp.content

    def delete_object(self, object_key: str) -> None:
        clean_key = validate_object_key(object_key)
        quoted_key = quote(clean_key, safe="/")

        with self._http_client() as client:
            target_url = self._cache_get(clean_key)
            if not target_url and self._store_base_url:
                target_url = f"{self._store_base_url}/{quoted_key}"
            if not target_url:
                target_url = self._lookup_blob_url(client, clean_key)
            if not target_url:
                return

            resp = client.post(
                f"{self._api_base_url}/delete",
                json={"urls": [target_url]},
                headers={**self._auth_headers(), "Content-Type": "application/json"},
            )
            self._cache_pop(clean_key)
            if resp.status_code not in (200, 204, 404):
                self._raise_for_status(resp, operation="DELETE")


def _hmac_sha256_bytes(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


class VnS3PrivateBackend:
    """S3-compatible Private Bucket backend for Vietnam IDC (Viettel / VNPT / FPT Cloud).

    Implements AWS Signature Version 4 (``AWS4-HMAC-SHA256``) directly over ``httpx``
    with path-style addressing and enforced ``x-amz-acl: private`` on writes.
    """

    provider_name: str = "vn_s3_private"

    def __init__(
        self,
        *,
        endpoint_url: str,
        bucket: str,
        access_key: str,
        secret_key: str,
        region: str = "vn-hcm-1",
        timeout_seconds: float = 15.0,
        client: httpx.Client | None = None,
    ) -> None:
        ep = (endpoint_url or "").strip().rstrip("/")
        bkt = (bucket or "").strip()
        ak = (access_key or "").strip()
        sk = (secret_key or "").strip()

        if not ep or not bkt or not ak or not sk:
            raise ValueError(
                "VnS3PrivateBackend requires non-empty endpoint_url, bucket, access_key, and secret_key"
            )
        parsed = urlparse(ep)
        if parsed.scheme not in ("https", "http") or not parsed.netloc:
            raise ValueError(f"Invalid S3 endpoint_url: {endpoint_url!r}")
        if not _S3_BUCKET_RE.fullmatch(bkt):
            raise ValueError(f"Invalid S3 bucket name: {bucket!r}")

        self._endpoint_url = ep
        self._host = parsed.netloc
        self._base_path = parsed.path.rstrip("/")
        self._bucket = bkt
        self._access_key = ak
        self._secret_key = sk
        self._region = (region or "vn-hcm-1").strip()
        self._timeout_seconds = timeout_seconds
        self._external_client = client

    @contextmanager
    def _http_client(self) -> Iterator[httpx.Client]:
        if self._external_client is not None:
            yield self._external_client
            return
        with httpx.Client(timeout=self._timeout_seconds) as client:
            yield client

    def _object_uri(self, clean_key: str) -> tuple[str, str]:
        canonical_uri = f"{self._base_path}/{quote(self._bucket, safe='')}/{quote(clean_key, safe='/')}"
        full_url = f"{self._endpoint_url}/{quote(self._bucket, safe='')}/{quote(clean_key, safe='/')}"
        return canonical_uri, full_url

    def _sign_headers(
        self,
        *,
        method: str,
        canonical_uri: str,
        payload_sha256: str,
        extra_signed_headers: dict[str, str] | None = None,
        now: datetime | None = None,
    ) -> dict[str, str]:
        ts = now or datetime.now(UTC)
        amz_date = ts.strftime("%Y%m%dT%H%M%SZ")
        date_stamp = ts.strftime("%Y%m%d")

        headers_to_sign: dict[str, str] = {
            "host": self._host,
            "x-amz-content-sha256": payload_sha256,
            "x-amz-date": amz_date,
        }
        if extra_signed_headers:
            for k, v in extra_signed_headers.items():
                headers_to_sign[k.lower().strip()] = v.strip()

        sorted_keys = sorted(headers_to_sign.keys())
        canonical_headers = "".join(f"{k}:{headers_to_sign[k]}\n" for k in sorted_keys)
        signed_headers_str = ";".join(sorted_keys)

        canonical_request = "\n".join(
            [
                method.upper(),
                canonical_uri,
                "",  # canonical query string
                canonical_headers,
                signed_headers_str,
                payload_sha256,
            ]
        )
        canonical_request_hash = hashlib.sha256(canonical_request.encode("utf-8")).hexdigest()
        credential_scope = f"{date_stamp}/{self._region}/s3/aws4_request"
        string_to_sign = "\n".join(
            [
                "AWS4-HMAC-SHA256",
                amz_date,
                credential_scope,
                canonical_request_hash,
            ]
        )

        k_date = _hmac_sha256_bytes(f"AWS4{self._secret_key}".encode(), date_stamp)
        k_region = _hmac_sha256_bytes(k_date, self._region)
        k_service = _hmac_sha256_bytes(k_region, "s3")
        k_signing = _hmac_sha256_bytes(k_service, "aws4_request")
        signature = hmac.new(
            k_signing, string_to_sign.encode("utf-8"), hashlib.sha256
        ).hexdigest()

        authorization = (
            f"AWS4-HMAC-SHA256 Credential={self._access_key}/{credential_scope}, "
            f"SignedHeaders={signed_headers_str}, Signature={signature}"
        )

        final_headers: dict[str, str] = {
            "x-amz-date": amz_date,
            "x-amz-content-sha256": payload_sha256,
            "Authorization": authorization,
        }
        if extra_signed_headers:
            final_headers.update(extra_signed_headers)
        return final_headers

    def put_bytes(self, object_key: str, data: bytes) -> None:
        clean_key = validate_object_key(object_key)
        canonical_uri, url = self._object_uri(clean_key)
        payload_hash = hashlib.sha256(data).hexdigest()
        headers = self._sign_headers(
            method="PUT",
            canonical_uri=canonical_uri,
            payload_sha256=payload_hash,
            extra_signed_headers={"x-amz-acl": "private"},
        )
        headers["Content-Type"] = "application/octet-stream"

        with self._http_client() as client:
            resp = client.put(url, content=data, headers=headers)
            resp.raise_for_status()

    def get_bytes(self, object_key: str) -> bytes:
        clean_key = validate_object_key(object_key)
        canonical_uri, url = self._object_uri(clean_key)
        headers = self._sign_headers(
            method="GET",
            canonical_uri=canonical_uri,
            payload_sha256=_EMPTY_PAYLOAD_SHA256,
        )
        headers["Cache-Control"] = "no-store"

        with self._http_client() as client:
            resp = client.get(url, headers=headers)
            if resp.status_code == 404:
                raise FileNotFoundError(f"Encrypted object not found in VN S3: {clean_key}")
            resp.raise_for_status()
            return resp.content

    def delete_object(self, object_key: str) -> None:
        clean_key = validate_object_key(object_key)
        canonical_uri, url = self._object_uri(clean_key)
        headers = self._sign_headers(
            method="DELETE",
            canonical_uri=canonical_uri,
            payload_sha256=_EMPTY_PAYLOAD_SHA256,
        )

        with self._http_client() as client:
            resp = client.delete(url, headers=headers)
            if resp.status_code not in (200, 204, 404):
                resp.raise_for_status()
