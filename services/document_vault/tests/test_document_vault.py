"""Unit tests for services.document_vault (Validation, AES-256-GCM + AAD & 3 Storage Backends)."""

from __future__ import annotations

import hashlib
import io
import json
import os
import struct
import zipfile
from pathlib import Path
from uuid import uuid4

import httpx
import pytest
from cryptography.exceptions import InvalidTag

from apps.api.services_bridge import build_document_vault_service
from packages.shared.constants import MAX_UPLOAD_SIZE_BYTES, ErrorCode
from packages.shared.crypto import EnvKmsAdapter, sha256_hex
from packages.shared.dto import StorageBackend, StoredBlobMeta, VaultValidationError
from services.document_vault.storage import (
    MAX_URL_CACHE_ENTRIES,
    LocalDiskVaultBackend,
    VercelBlobPrivateBackend,
    VnS3PrivateBackend,
    validate_object_key,
)
from services.document_vault.vault import DocumentVaultService


def _build_test_blob_token(store_id: str, suffix: str) -> str:
    """Assemble synthetic Vercel Blob token at runtime to satisfy static secret scanners."""
    return "_".join(("vercel", "blob", "rw", store_id, suffix))


def _make_valid_docx_bytes(body_text: str = "Hop dong uy quyen mau") -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"></Types>',
        )
        zf.writestr(
            "word/document.xml",
            f'<?xml version="1.0" encoding="UTF-8"?><w:document><w:body><w:p>{body_text}</w:p></w:body></w:document>',
        )
    return buf.getvalue()


def _make_docx_zip_bomb(uncompressed_size: int) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", "<Types/>")
        zf.writestr("word/document.xml", "<w:document/>")
        zf.writestr("word/padding.xml", b"0" * uncompressed_size)
    return buf.getvalue()


def _make_spoofed_header_docx_zip_bomb(
    payload_bytes: bytes,
    *,
    spoofed_header_size: int = 16,
    incompressible_pad_bytes: bytes = b"",
) -> bytes:
    """Build a DOCX whose non-required member lies about uncompressed_size in LFH & CDH."""
    target_member = "word/hidden_bomb.xml"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", "<Types/>")
        zf.writestr("word/document.xml", "<w:document/>")
        if incompressible_pad_bytes:
            zf.writestr("word/media/noise.bin", incompressible_pad_bytes, compress_type=zipfile.ZIP_STORED)
        zf.writestr(target_member, payload_bytes)

    raw = bytearray(buf.getvalue())
    with zipfile.ZipFile(io.BytesIO(raw), "r") as zf:
        info = zf.getinfo(target_member)
        lfh_offset = info.header_offset

    # Patch uncompressed_size (4 bytes LE) at offset +22 in Local File Header (PK\x03\x04)
    assert raw[lfh_offset : lfh_offset + 4] == b"PK\x03\x04"
    struct.pack_into("<I", raw, lfh_offset + 22, spoofed_header_size)

    # Patch uncompressed_size (4 bytes LE) at offset +24 in Central Directory Header (PK\x01\x02)
    cd_sig = b"PK\x01\x02"
    pos = 0
    patched_cd = False
    while True:
        idx = raw.find(cd_sig, pos)
        if idx == -1:
            break
        name_len, extra_len, comment_len = struct.unpack_from("<HHH", raw, idx + 28)
        entry_name = bytes(raw[idx + 46 : idx + 46 + name_len]).decode("utf-8", errors="ignore")
        if entry_name == target_member:
            struct.pack_into("<I", raw, idx + 24, spoofed_header_size)
            patched_cd = True
            break
        pos = idx + 46 + name_len + extra_len + comment_len

    assert patched_cd is True
    return bytes(raw)


@pytest.fixture
def kms_v1() -> EnvKmsAdapter:
    return EnvKmsAdapter(key_ring={1: os.urandom(32)}, active_version=1)


@pytest.fixture
def local_vault_service(tmp_path: Path, kms_v1: EnvKmsAdapter) -> DocumentVaultService:
    backend = LocalDiskVaultBackend(base_dir=tmp_path / "vault")
    return DocumentVaultService(storage_backend=backend, kms=kms_v1)


# ------------------------------------------------------------------------------
# 1. File Validation Tests (Size, Allow-list, Magic Bytes, Zip Bomb, CSV Injection)
# ------------------------------------------------------------------------------


def test_validate_all_six_allowed_formats_pass(local_vault_service: DocumentVaultService) -> None:
    valid_samples = [
        ("giay_dkkd.pdf", "application/pdf", b"%PDF-1.7\n%TuneRight demo\n%%EOF", ".pdf", "application/pdf"),
        ("mat_bang.jpg", "image/jpeg", b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01", ".jpg", "image/jpeg"),
        ("mat_bang.jpeg", "image/jpeg", b"\xff\xd8\xff\xe1\x00\x10Exif\x00\x00", ".jpeg", "image/jpeg"),
        ("bien_lai.png", "image/png", b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR", ".png", "image/png"),
        (
            "uy_quyen.docx",
            "application/octet-stream",  # intentionally generic declared MIME
            _make_valid_docx_bytes(),
            ".docx",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ),
        (
            "setlist.csv",
            "text/csv",
            b"song_title,composer_author,duration_seconds\nDi ve nha,Den Vau,210\n'=Escaped,Author,180\n",
            ".csv",
            "text/csv",
        ),
        (
            "setlist_vn_semicolon.csv",
            "text/csv",
            b'song_title;composer_author;notes\n"Di ve nha\nBan Acoustic";Den Vau;Hop le\n',
            ".csv",
            "text/csv",
        ),
    ]
    for fname, mime, payload, expected_ext, expected_mime in valid_samples:
        info = local_vault_service.validate_file(fname, mime, payload)
        assert info.sanitized_extension == expected_ext
        assert info.detected_mime == expected_mime
        assert info.size_bytes == len(payload)
        assert info.plaintext_sha256 == sha256_hex(payload)
        assert info.magic_bytes_verified is True


def test_validate_empty_file_and_oversize_file(local_vault_service: DocumentVaultService) -> None:
    with pytest.raises(VaultValidationError) as exc_empty:
        local_vault_service.validate_file("empty.pdf", "application/pdf", b"")
    assert exc_empty.value.code == ErrorCode.VALIDATION_ERROR.value
    assert exc_empty.value.http_status == 400

    oversized = b"%PDF-1.7\n" + (b"A" * MAX_UPLOAD_SIZE_BYTES)
    with pytest.raises(VaultValidationError) as exc_big:
        local_vault_service.validate_file("huge.pdf", "application/pdf", oversized)
    assert exc_big.value.code == ErrorCode.FILE_TOO_LARGE.value
    assert exc_big.value.http_status == 413

    # Exact 10 MB PDF boundary MUST pass
    exact_10mb = b"%PDF-1.7\n" + (b"A" * (MAX_UPLOAD_SIZE_BYTES - 9))
    assert len(exact_10mb) == MAX_UPLOAD_SIZE_BYTES
    ok_info = local_vault_service.validate_file("boundary.pdf", "application/pdf", exact_10mb)
    assert ok_info.size_bytes == MAX_UPLOAD_SIZE_BYTES


@pytest.mark.parametrize(
    "bad_filename",
    [
        "xss.svg",
        "phish.html",
        "phish.htm",
        "payload.js",
        "malware.exe",
        "shell.php",
        "script.sh",
        "run.bat",
        "archive.zip",
        "no_extension",
        "null\x00byte.pdf",
    ],
)
def test_validate_disallowed_extensions_rejected(
    local_vault_service: DocumentVaultService, bad_filename: str
) -> None:
    with pytest.raises(VaultValidationError) as exc_info:
        local_vault_service.validate_file(bad_filename, "application/octet-stream", b"%PDF-1.4\nbody")
    assert exc_info.value.code == ErrorCode.FILE_TYPE_NOT_ALLOWED.value
    assert exc_info.value.http_status == 400


@pytest.mark.parametrize(
    ("filename", "fake_content"),
    [
        ("disguised_exe.pdf", b"MZ\x90\x00\x03\x00\x00\x00PE_EXECUTABLE_PAYLOAD"),
        ("html_as_pdf.pdf", b"<!DOCTYPE html><html><script>alert(1)</script></html>"),
        ("svg_as_png.png", b'<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"/>'),
        ("png_as_jpg.jpg", b"\x89PNG\r\n\x1a\nfakejpeg"),
        ("jpg_as_png.png", b"\xff\xd8\xff\xe0fakepng"),
        ("txt_as_docx.docx", b"Not a zip archive at all"),
    ],
)
def test_validate_magic_bytes_spoofing_blocked(
    local_vault_service: DocumentVaultService, filename: str, fake_content: bytes
) -> None:
    with pytest.raises(VaultValidationError) as exc_info:
        local_vault_service.validate_file(filename, "application/pdf", fake_content)
    assert exc_info.value.code == ErrorCode.FILE_MAGIC_MISMATCH.value
    assert exc_info.value.http_status == 400


def test_validate_docx_missing_xml_zip_slip_and_zip_bomb(
    local_vault_service: DocumentVaultService,
) -> None:
    # Plain ZIP renamed to .docx (missing word/document.xml)
    plain_zip = io.BytesIO()
    with zipfile.ZipFile(plain_zip, "w") as zf:
        zf.writestr("hello.txt", "not a real docx")
    with pytest.raises(VaultValidationError) as exc_plain:
        local_vault_service.validate_file("fake.docx", "application/octet-stream", plain_zip.getvalue())
    assert exc_plain.value.code == ErrorCode.FILE_MAGIC_MISMATCH.value

    # Zip-Slip path traversal entry inside DOCX
    slip_zip = io.BytesIO()
    with zipfile.ZipFile(slip_zip, "w") as zf:
        zf.writestr("[Content_Types].xml", "<Types/>")
        zf.writestr("word/document.xml", "<w:document/>")
        zf.writestr("../../evil.txt", "escape")
    with pytest.raises(VaultValidationError) as exc_slip:
        local_vault_service.validate_file("slip.docx", "application/octet-stream", slip_zip.getvalue())
    assert exc_slip.value.code == ErrorCode.FILE_MAGIC_MISMATCH.value

    # Zip Bomb exceeding 50x compression ratio (2 MB zeros compresses to ~2 KB -> ~900x ratio)
    ratio_bomb = _make_docx_zip_bomb(2 * 1024 * 1024)
    assert len(ratio_bomb) < 50_000
    with pytest.raises(VaultValidationError) as exc_ratio:
        local_vault_service.validate_file("ratio_bomb.docx", "application/octet-stream", ratio_bomb)
    assert exc_ratio.value.code == ErrorCode.FILE_MAGIC_MISMATCH.value

    # Zip Bomb exceeding 25 MB total uncompressed size
    size_bomb = _make_docx_zip_bomb(26 * 1024 * 1024)
    with pytest.raises(VaultValidationError) as exc_size:
        local_vault_service.validate_file("size_bomb.docx", "application/octet-stream", size_bomb)
    assert exc_size.value.code == ErrorCode.FILE_MAGIC_MISMATCH.value


def test_validate_docx_spoofed_header_zip_bombs_blocked(
    local_vault_service: DocumentVaultService,
) -> None:
    """EV-13 & IF-10: Spoofed ZIP file_size headers MUST NOT bypass real streaming byte checks."""
    # Case 1: Spoofed header claims 16 bytes, real entry decompresses to 2 MB (> 50x ratio)
    spoofed_ratio_bomb = _make_spoofed_header_docx_zip_bomb(b"0" * (2 * 1024 * 1024), spoofed_header_size=16)
    with zipfile.ZipFile(io.BytesIO(spoofed_ratio_bomb), "r") as zf:
        assert zf.getinfo("word/hidden_bomb.xml").file_size == 16
    with pytest.raises(VaultValidationError) as exc_ratio:
        local_vault_service.validate_file("spoofed_ratio.docx", "application/octet-stream", spoofed_ratio_bomb)
    assert exc_ratio.value.code == ErrorCode.FILE_MAGIC_MISMATCH.value
    assert exc_ratio.value.http_status == 400

    # Case 2: Spoofed header claims 16 bytes, ratio kept < 50x via ~600 KB random padding,
    # yet total actual decompressed bytes exceed 25 MB ceiling (26 MB)
    spoofed_size_bomb = _make_spoofed_header_docx_zip_bomb(
        b"0" * (26 * 1024 * 1024),
        spoofed_header_size=16,
        incompressible_pad_bytes=os.urandom(600 * 1024),
    )
    assert len(spoofed_size_bomb) > 600 * 1024
    with zipfile.ZipFile(io.BytesIO(spoofed_size_bomb), "r") as zf:
        assert zf.getinfo("word/hidden_bomb.xml").file_size == 16
    with pytest.raises(VaultValidationError) as exc_size:
        local_vault_service.validate_file("spoofed_size.docx", "application/octet-stream", spoofed_size_bomb)
    assert exc_size.value.code == ErrorCode.FILE_MAGIC_MISMATCH.value
    assert exc_size.value.http_status == 400


@pytest.mark.parametrize(
    "malicious_csv",
    [
        b"song,author\n=CMD|'/C calc'!A0,Hacker\n",
        b"song,author\n+1+1,Author\n",
        b"song,author\n-2+3,Author\n",
        b"song,author\n@SUM(1+1),Author\n",
        b"song,author\n\t=1+1,Author\n",
        b'song,author\n  =HYPERLINK("http://evil.example"),Author\n',
        # EV-13: Semicolon-delimited CSV (VN/EU Excel locale) with formula in later column
        b'song;author\nNormal Song;=HYPERLINK("http://evil.example","Click")\n',
        b"song;author\nNormal Song;+CMD|'/C calc'!A0\n",
        b"song;author\nNormal Song;-2+3\n",
        b"song;author\nNormal Song;@SUM(1,2)\n",
        # EV-13: Tab-delimited CSV with formula in later column
        b"song\tauthor\nNormal Song\t=SUM(1,2)\n",
        # EV-13: Leading NBSP (\u00a0), zero-width space, C0/C1 control chars before formula
        "song,author\n\u00a0=SUM(1,2),Author\n".encode(),
        "song;author\nNormal;  \u00a0\t=HYPERLINK(\"http://evil.example\")\n".encode(),
        "song,author\n\u200b=CMD|'/C calc'!A0,Author\n".encode(),
        b"song,author\n\x01=SUM(1,2),Author\n",
        "song,author\n\x85+1+1,Author\n".encode(),
        # EV-13: Multiline quoted cells with formula on subsequent line (LF, CRLF, CR, NBSP)
        b'song,author\n"Safe first line\n=CMD|\'/C calc\'!A0",Author\n',
        b'song,author\n"Safe first line\r\n+HYPERLINK(\\"http://evil.example\\")",Author\n',
        b'song,author\n"Safe first line\r=SUM(1,2)",Author\n',
        'song,author\n"Safe first line\n \u00a0@SUM(1,2)",Author\n'.encode(),
        b"song,author\nNull\x00Byte,Author\n",
        b"MZ\x90\x00binary_as_csv",
        b"\xff\xfe\xfa\xfb_invalid_utf8",
        b"song,author\n<script>alert(1)</script>,Author\n",
        b"song,author\n<svg onload=alert(1)>,Author\n",
    ],
)
def test_validate_csv_formula_injection_null_byte_and_xss_blocked(
    local_vault_service: DocumentVaultService, malicious_csv: bytes
) -> None:
    with pytest.raises(VaultValidationError) as exc_info:
        local_vault_service.validate_file("setlist.csv", "text/csv", malicious_csv)
    assert exc_info.value.code == ErrorCode.FILE_MAGIC_MISMATCH.value
    assert exc_info.value.http_status == 400


def test_validate_filename_path_traversal_sanitized(local_vault_service: DocumentVaultService) -> None:
    info_unix = local_vault_service.validate_file(
        "../../etc/giay_dkkd.pdf", "application/pdf", b"%PDF-1.7\ncontent"
    )
    assert info_unix.safe_display_name == "giay_dkkd.pdf"
    assert ".." not in info_unix.safe_display_name

    info_win = local_vault_service.validate_file(
        "..\\..\\Windows\\System32\\poa.pdf", "application/pdf", b"%PDF-1.7\ncontent"
    )
    assert info_win.safe_display_name == "poa.pdf"


# ------------------------------------------------------------------------------
# 2. AES-256-GCM Encryption, Contextual AAD, Key Rotation & Secure Delete Tests
# ------------------------------------------------------------------------------


def test_encrypt_decrypt_roundtrip_and_aad_swap_defense(
    tmp_path: Path, kms_v1: EnvKmsAdapter
) -> None:
    backend = LocalDiskVaultBackend(base_dir=tmp_path / "vault")
    vault = DocumentVaultService(storage_backend=backend, kms=kms_v1)

    doc_id = uuid4()
    case_id = uuid4()
    doc_type = "POWER_OF_ATTORNEY"
    plaintext = b"%PDF-1.7\nSensitive Vietnamese POA Content - CCCD Demo\n%%EOF"

    meta = vault.encrypt_and_store(doc_id, case_id, doc_type, plaintext)
    assert meta.storage_provider == "local_vault"
    assert meta.storage_object_key == f"{case_id}/{doc_id}.enc"
    assert meta.key_version == 1
    assert meta.wrapped_dek.startswith("v1:")
    assert meta.plaintext_sha256 == sha256_hex(plaintext)
    assert meta.size_bytes == len(plaintext)
    assert meta.ciphertext_size_bytes == len(plaintext) + 12 + 16

    # Verify stored bytes on disk are encrypted ciphertext (plaintext is NOT present)
    raw_disk_bytes = backend.get_bytes(meta.storage_object_key)
    assert b"%PDF-1.7" not in raw_disk_bytes
    assert b"Sensitive Vietnamese POA" not in raw_disk_bytes

    # Verify KMS DEK unwrapping matches apps/api/routers/client_portal.py contract
    unwrapped_dek = kms_v1.unwrap_key(meta.wrapped_dek, str(doc_id).encode("utf-8"), meta.key_version)
    assert len(unwrapped_dek) == 32

    # Valid decrypt succeeds
    decrypted = vault.decrypt_stream(meta, doc_id, case_id, doc_type)
    assert decrypted == plaintext

    # Ciphertext Swapping Defense: tampering with case_id, doc_id, or doc_type MUST fail!
    with pytest.raises(InvalidTag):
        vault.decrypt_stream(meta, doc_id, uuid4(), doc_type)

    with pytest.raises(InvalidTag):
        vault.decrypt_stream(meta, uuid4(), case_id, doc_type)

    with pytest.raises(InvalidTag):
        vault.decrypt_stream(meta, doc_id, case_id, "BUSINESS_LICENSE")

    # SHA-256 metadata integrity mismatch check
    bad_meta = StoredBlobMeta(
        storage_provider=meta.storage_provider,
        storage_object_key=meta.storage_object_key,
        key_version=meta.key_version,
        wrapped_dek=meta.wrapped_dek,
        plaintext_sha256="0" * 64,
        size_bytes=meta.size_bytes,
    )
    with pytest.raises(ValueError, match="checksum mismatch"):
        vault.decrypt_stream(bad_meta, doc_id, case_id, doc_type)

    # Bit-flip tamper on stored ciphertext MUST fail GCM verification
    tampered = bytearray(raw_disk_bytes)
    tampered[-1] ^= 0xFF
    backend.put_bytes(meta.storage_object_key, bytes(tampered))
    with pytest.raises(InvalidTag):
        vault.decrypt_stream(meta, doc_id, case_id, doc_type)

    # Secure delete removes object and is idempotent
    vault.secure_delete(meta.storage_object_key)
    with pytest.raises(FileNotFoundError):
        backend.get_bytes(meta.storage_object_key)
    vault.secure_delete(meta.storage_object_key)  # idempotent


def test_zero_downtime_kek_key_rotation(tmp_path: Path) -> None:
    kek1 = os.urandom(32)
    kek2 = os.urandom(32)
    backend = LocalDiskVaultBackend(base_dir=tmp_path / "vault_rot")

    vault_v1 = DocumentVaultService(backend, EnvKmsAdapter({1: kek1}, active_version=1))
    doc1, case1 = uuid4(), uuid4()
    data1 = b"%PDF-1.7\nOld v1 document"
    meta1 = vault_v1.encrypt_and_store(doc1, case1, "BUSINESS_LICENSE", data1)
    assert meta1.key_version == 1

    # Rotate active KEK to v2 while keeping v1 in key ring
    vault_v2 = DocumentVaultService(backend, EnvKmsAdapter({1: kek1, 2: kek2}, active_version=2))
    doc2, case2 = uuid4(), uuid4()
    data2 = b"%PDF-1.7\nNew v2 document"
    meta2 = vault_v2.encrypt_and_store(doc2, case2, "BUSINESS_LICENSE", data2)
    assert meta2.key_version == 2

    # Both v1 and v2 decrypt seamlessly
    assert vault_v2.decrypt_stream(meta1, doc1, case1, "BUSINESS_LICENSE") == data1
    assert vault_v2.decrypt_stream(meta2, doc2, case2, "BUSINESS_LICENSE") == data2


# ------------------------------------------------------------------------------
# 3. Storage Backends Tests (LocalDisk, VercelBlobPrivate, VnS3Private + Bridge)
# ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "bad_key",
    ["", "../secret.enc", "a/../../secret.enc", "/etc/passwd", "a\\b.enc", "a//b.enc", "key\x00.enc"],
)
def test_object_key_path_traversal_blocked(bad_key: str) -> None:
    with pytest.raises(ValueError):
        validate_object_key(bad_key)


def test_vercel_blob_private_backend_full_roundtrip(kms_v1: EnvKmsAdapter) -> None:
    store: dict[str, bytes] = {}
    recorded_requests: list[tuple[str, str, dict[str, str]]] = []
    token = _build_test_blob_token("storeABC123", "secret999")

    def handler(request: httpx.Request) -> httpx.Response:
        recorded_requests.append((request.method, str(request.url), dict(request.headers)))
        assert request.headers.get("authorization") == f"Bearer {token}"

        if request.method == "PUT":
            assert request.url.host == "blob.vercel-storage.com"
            assert request.url.path in ("", "/")
            assert request.headers.get("x-api-version") == "12"
            assert request.headers.get("x-vercel-blob-access") == "private"
            assert request.headers.get("x-access") is None
            assert request.headers.get("x-add-random-suffix") == "0"
            assert request.headers.get("x-allow-overwrite") == "1"
            assert request.headers.get("x-content-type") == "application/octet-stream"
            assert request.headers.get("x-cache-control-max-age") == "60"
            pathname = request.url.params.get("pathname", "")
            assert pathname
            store[pathname] = request.content
            blob_url = f"https://storeabc123.private.blob.vercel-storage.com/{pathname}"
            return httpx.Response(200, json={"url": blob_url, "pathname": pathname})

        if request.method == "GET" and request.url.host == "blob.vercel-storage.com":
            prefix = request.url.params.get("prefix", "")
            matches = [
                {
                    "pathname": k,
                    "url": f"https://storeabc123.private.blob.vercel-storage.com/{k}",
                }
                for k in store
                if k.startswith(prefix)
            ]
            return httpx.Response(200, json={"blobs": matches})

        if request.method == "GET":
            assert request.url.host == "storeabc123.private.blob.vercel-storage.com"
            assert request.headers.get("cache-control") == "no-store"
            pathname = request.url.path.lstrip("/")
            if pathname not in store:
                return httpx.Response(404)
            return httpx.Response(200, content=store[pathname])

        if request.method == "POST" and request.url.path == "/delete":
            body = json.loads(request.content.decode("utf-8"))
            for url in body.get("urls", []):
                pathname = httpx.URL(url).path.lstrip("/")
                store.pop(pathname, None)
            return httpx.Response(200, json={"deleted": True})

        return httpx.Response(400)

    mock_client = httpx.Client(transport=httpx.MockTransport(handler))
    backend = VercelBlobPrivateBackend(token=token, client=mock_client)
    assert isinstance(backend, StorageBackend)
    assert backend.provider_name == "vercel_blob_private"

    vault = DocumentVaultService(storage_backend=backend, kms=kms_v1)
    doc_id, case_id = uuid4(), uuid4()
    plaintext = b"%PDF-1.7\nVercel Private Blob C4 Payload"

    meta = vault.encrypt_and_store(doc_id, case_id, "FLOOR_PLAN", plaintext)
    assert meta.storage_provider == "vercel_blob_private"
    assert store[meta.storage_object_key] != plaintext

    # Simulate cold serverless container (empty in-memory cache) reading back via derived store URL
    cold_backend = VercelBlobPrivateBackend(token=token, client=mock_client)
    cold_vault = DocumentVaultService(storage_backend=cold_backend, kms=kms_v1)
    assert cold_vault.decrypt_stream(meta, doc_id, case_id, "FLOOR_PLAN") == plaintext

    # Simulate opaque token (no store_id prefix) triggering list-prefix metadata lookup
    opaque_token = "opaque_vercel_blob_token_xyz"

    def opaque_handler(request: httpx.Request) -> httpx.Response:
        assert request.headers.get("authorization") == f"Bearer {opaque_token}"
        if request.method == "GET" and request.url.host == "blob.vercel-storage.com":
            prefix = request.url.params.get("prefix", "")
            matches = [
                {
                    "pathname": k,
                    "url": f"https://storeabc123.private.blob.vercel-storage.com/{k}",
                }
                for k in store
                if k.startswith(prefix)
            ]
            return httpx.Response(200, json={"blobs": matches})
        if request.method == "GET":
            pathname = request.url.path.lstrip("/")
            if pathname not in store:
                return httpx.Response(404)
            return httpx.Response(200, content=store[pathname])
        return httpx.Response(400)

    opaque_backend = VercelBlobPrivateBackend(
        token=opaque_token, client=httpx.Client(transport=httpx.MockTransport(opaque_handler))
    )
    opaque_vault = DocumentVaultService(storage_backend=opaque_backend, kms=kms_v1)
    assert opaque_vault.decrypt_stream(meta, doc_id, case_id, "FLOOR_PLAN") == plaintext

    # Secure delete removes from Vercel Blob
    vault.secure_delete(meta.storage_object_key)
    with pytest.raises(FileNotFoundError):
        backend.get_bytes(meta.storage_object_key)

    # HTTP error diagnostics include status + body snippet[:300] and NEVER leak token
    def error_handler(request: httpx.Request) -> httpx.Response:
        if request.method == "PUT":
            return httpx.Response(
                400,
                text=f"Bad request cacheControlMaxAge invalid echo={token} " + ("x" * 400),
            )
        if request.method == "GET":
            return httpx.Response(502, text="Upstream gateway timeout")
        if request.method == "POST":
            return httpx.Response(500, text="Internal delete error")
        return httpx.Response(400)

    err_backend = VercelBlobPrivateBackend(
        token=token, client=httpx.Client(transport=httpx.MockTransport(error_handler))
    )
    with pytest.raises(httpx.HTTPStatusError) as put_exc:
        err_backend.put_bytes("case/err.enc", b"ciphertext")
    assert "400" in str(put_exc.value)
    assert "cacheControlMaxAge" in str(put_exc.value)
    assert token not in str(put_exc.value)

    with pytest.raises(httpx.HTTPStatusError) as get_exc:
        err_backend.get_bytes("case/err.enc")
    assert "502" in str(get_exc.value)
    assert "Upstream gateway timeout" in str(get_exc.value)

    with pytest.raises(httpx.HTTPStatusError) as del_exc:
        err_backend.delete_object("case/err.enc")
    assert "500" in str(del_exc.value)
    assert "Internal delete error" in str(del_exc.value)

    # Empty token rejected
    with pytest.raises(ValueError):
        VercelBlobPrivateBackend(token="   ")


def test_vercel_blob_private_backend_lru_url_cache_bounded() -> None:
    """IF-10: VercelBlobPrivateBackend URL cache MUST enforce a bounded LRU limit."""
    assert MAX_URL_CACHE_ENTRIES == 1_000
    store: dict[str, bytes] = {}
    token = _build_test_blob_token("storeLRU99", "secret")

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "PUT":
            assert request.url.path in ("", "/")
            assert request.headers.get("x-vercel-blob-access") == "private"
            pathname = request.url.params.get("pathname", "")
            assert pathname
            store[pathname] = request.content
            return httpx.Response(
                200,
                json={"url": f"https://storelru99.private.blob.vercel-storage.com/{pathname}"},
            )
        if request.method == "GET":
            assert request.url.host == "storelru99.private.blob.vercel-storage.com"
            pathname = request.url.path.lstrip("/")
            if pathname not in store:
                return httpx.Response(404)
            return httpx.Response(200, content=store[pathname])
        return httpx.Response(400)

    mock_client = httpx.Client(transport=httpx.MockTransport(handler))
    backend = VercelBlobPrivateBackend(token=token, client=mock_client, max_url_cache_entries=3)

    backend.put_bytes("case/doc1.enc", b"one")
    backend.put_bytes("case/doc2.enc", b"two")
    backend.put_bytes("case/doc3.enc", b"three")
    assert list(backend._url_cache.keys()) == ["case/doc1.enc", "case/doc2.enc", "case/doc3.enc"]

    # Touch doc1 via get_bytes -> moves doc1 to MRU; doc2 becomes LRU
    assert backend.get_bytes("case/doc1.enc") == b"one"
    assert list(backend._url_cache.keys()) == ["case/doc2.enc", "case/doc3.enc", "case/doc1.enc"]

    # Inserting doc4 MUST evict LRU (doc2) and keep cache size strictly <= 3
    backend.put_bytes("case/doc4.enc", b"four")
    assert len(backend._url_cache) == 3
    assert "case/doc2.enc" not in backend._url_cache
    assert list(backend._url_cache.keys()) == ["case/doc3.enc", "case/doc1.enc", "case/doc4.enc"]

    # Stress-insert 50 more blobs -> cache size stays strictly capped at 3
    for i in range(50):
        backend.put_bytes(f"case/bulk_{i}.enc", f"payload-{i}".encode())
        assert len(backend._url_cache) <= 3
    assert len(backend._url_cache) == 3

    # Cache disabled (max_url_cache_entries=0) stores 0 entries
    no_cache_backend = VercelBlobPrivateBackend(token=token, client=mock_client, max_url_cache_entries=0)
    no_cache_backend.put_bytes("case/nocache.enc", b"data")
    assert len(no_cache_backend._url_cache) == 0

    # Negative cache bound rejected
    with pytest.raises(ValueError):
        VercelBlobPrivateBackend(token=token, max_url_cache_entries=-1)


def test_vn_s3_private_backend_sigv4_full_roundtrip(kms_v1: EnvKmsAdapter) -> None:
    s3_objects: dict[str, bytes] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        auth = request.headers.get("authorization", "")
        assert auth.startswith("AWS4-HMAC-SHA256 Credential=VN_ACCESS_KEY/")
        assert "/vn-hcm-1/s3/aws4_request" in auth
        assert "Signature=" in auth
        assert request.headers.get("x-amz-date")
        payload_hash = hashlib.sha256(request.content).hexdigest()
        assert request.headers.get("x-amz-content-sha256") == payload_hash

        path = request.url.path.lstrip("/")
        assert path.startswith("tuneright-c4-vault/")

        if request.method == "PUT":
            assert request.headers.get("x-amz-acl") == "private"
            s3_objects[path] = request.content
            return httpx.Response(200)
        if request.method == "GET":
            assert request.headers.get("cache-control") == "no-store"
            if path not in s3_objects:
                return httpx.Response(404)
            return httpx.Response(200, content=s3_objects[path])
        if request.method == "DELETE":
            s3_objects.pop(path, None)
            return httpx.Response(204)
        return httpx.Response(405)

    mock_client = httpx.Client(transport=httpx.MockTransport(handler))
    backend = VnS3PrivateBackend(
        endpoint_url="https://s3.viettelidc.vn",
        bucket="tuneright-c4-vault",
        access_key="VN_ACCESS_KEY",
        secret_key="VN_SECRET_KEY",
        region="vn-hcm-1",
        client=mock_client,
    )
    assert isinstance(backend, StorageBackend)
    assert backend.provider_name == "vn_s3_private"

    vault = DocumentVaultService(storage_backend=backend, kms=kms_v1)
    doc_id, case_id = uuid4(), uuid4()
    plaintext = b"%PDF-1.7\nVietnam IDC Hybrid Residency C4 Payload"

    meta = vault.encrypt_and_store(doc_id, case_id, "BUSINESS_LICENSE", plaintext)
    assert meta.storage_provider == "vn_s3_private"
    assert vault.decrypt_stream(meta, doc_id, case_id, "BUSINESS_LICENSE") == plaintext

    vault.secure_delete(meta.storage_object_key)
    with pytest.raises(FileNotFoundError):
        backend.get_bytes(meta.storage_object_key)

    # Validation checks on VnS3PrivateBackend constructor
    with pytest.raises(ValueError):
        VnS3PrivateBackend(endpoint_url="", bucket="valid-bucket", access_key="ak", secret_key="sk")
    with pytest.raises(ValueError):
        VnS3PrivateBackend(
            endpoint_url="ftp://invalid.vn", bucket="valid-bucket", access_key="ak", secret_key="sk"
        )
    with pytest.raises(ValueError):
        VnS3PrivateBackend(
            endpoint_url="https://s3.vnpt.vn", bucket="INVALID_BUCKET!", access_key="ak", secret_key="sk"
        )


def test_services_bridge_wires_phase_4c_vault_and_all_three_backends(
    tmp_path: Path, kms_v1: EnvKmsAdapter
) -> None:
    svc_local = build_document_vault_service(
        storage_backend_name="local_vault",
        local_vault_dir=str(tmp_path / "bridge_vault"),
        kms=kms_v1,
    )
    assert isinstance(svc_local, DocumentVaultService)
    assert isinstance(svc_local.storage_backend, LocalDiskVaultBackend)

    svc_blob = build_document_vault_service(
        storage_backend_name="vercel_blob_private",
        local_vault_dir=str(tmp_path / "unused"),
        kms=kms_v1,
        blob_token=_build_test_blob_token("demo123", "secret"),
    )
    assert isinstance(svc_blob, DocumentVaultService)
    assert isinstance(svc_blob.storage_backend, VercelBlobPrivateBackend)

    svc_s3 = build_document_vault_service(
        storage_backend_name="vn_s3_private",
        local_vault_dir=str(tmp_path / "unused"),
        kms=kms_v1,
        vn_s3_config={
            "endpoint_url": "https://s3.viettelidc.vn",
            "bucket": "tuneright-vault",
            "access_key": "ak-demo",
            "secret_key": "sk-demo",
        },
    )
    assert isinstance(svc_s3, DocumentVaultService)
    assert isinstance(svc_s3.storage_backend, VnS3PrivateBackend)
