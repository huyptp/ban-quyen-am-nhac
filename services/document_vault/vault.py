"""Secure Case Document Vault Engine — C4 Validation & AES-256-GCM Envelope Encryption.

Security Controls Implemented (Gate 2 Section 6.3 & Threat Model T-01, T-12, T-17, T-18):
- Strict size bounds: ``0 < size <= 10,485,760`` bytes (10 MB).
- Strict extension allow-list: ``{.pdf, .jpg, .jpeg, .png, .docx, .csv}``.
- Real Magic Bytes inspection (never trusts browser extension or declared MIME).
- DOCX structural verification (``[Content_Types].xml`` + ``word/document.xml``),
  Zip-Slip guard, and Zip Bomb defense (ratio > 50x or uncompressed total > 25 MB).
- CSV validation: UTF-8 decoding, null-byte & binary-signature blocking, HTML/Script blocking,
  and unescaped CSV/Excel Formula Injection defense (``=``, ``+``, ``-``, ``@``, ``\t``, ``\r``).
- AES-256-GCM Envelope Encryption with unique 256-bit DEK per file, contextual AAD
  ``documents:{doc_id}:{case_id}:{doc_type}`` preventing ciphertext swapping, KMS DEK wrapping,
  constant-time SHA-256 integrity verification on decrypt, and ``secure_delete`` via backend.
"""

from __future__ import annotations

import csv
import hmac
import io
import re
import unicodedata
import zipfile
from pathlib import Path
from uuid import UUID

from packages.shared.constants import (
    ALLOWED_UPLOAD_EXTENSIONS,
    MAX_UPLOAD_SIZE_BYTES,
    ErrorCode,
)
from packages.shared.crypto import EnvelopeCipher, KmsAdapter, sha256_hex
from packages.shared.dto import (
    StorageBackend,
    StoredBlobMeta,
    ValidatedFileInfo,
    VaultValidationError,
)

MAX_DOCX_UNCOMPRESSED_BYTES: int = 25 * 1024 * 1024  # 25 MB
MAX_DOCX_COMPRESSION_RATIO: float = 50.0
MAX_DOCX_ENTRIES: int = 1_000
_DOCX_READ_CHUNK_BYTES: int = 64 * 1024  # 64 KiB bounded streaming decompression chunks

CSV_FORMULA_PREFIXES: tuple[str, ...] = ("=", "+", "-", "@", "\t", "\r")
_CSV_FORMULA_LEAD_CHARS: frozenset[str] = frozenset({"=", "+", "-", "@"})
_CSV_INSPECTION_DELIMITERS: tuple[str, ...] = (",", ";", "\t")
_INVISIBLE_FORMAT_CHARS: frozenset[str] = frozenset(
    {
        "\ufeff",  # UTF-8 BOM / ZWNBSP
        "\u200b",  # Zero-width space
        "\u200c",  # Zero-width non-joiner
        "\u200d",  # Zero-width joiner
        "\u2060",  # Word joiner
    }
)

_EXT_TO_MIME: dict[str, str] = {
    ".pdf": "application/pdf",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".csv": "text/csv",
}

_BINARY_DISGUISED_PREFIXES: tuple[bytes, ...] = (
    b"MZ",  # Windows PE / EXE / DLL
    b"\x7fELF",  # Linux ELF binary
    b"%PDF-",
    b"\x89PNG\r\n\x1a\n",
    b"\xff\xd8\xff",
    b"PK\x03\x04",
)

_UNSAFE_FILENAME_RE = re.compile(
    r"[\x00-\x1f\x7f-\x9f\u2028\u2029\u202a-\u202e\u2066-\u2069<>:\"/\\|?*]+"
)
_CSV_HTML_SCRIPT_RE = re.compile(
    r"(?i)(<\s*script\b|<!doctype\s+html\b|<\s*html\b|<\s*svg\b|<\s*iframe\b|javascript\s*:)"
)


def _strip_leading_ws_and_controls(text: str) -> str:
    """Remove leading ASCII/Unicode whitespace (incl. NBSP), zero-width, and control chars."""
    idx = 0
    length = len(text)
    while idx < length:
        ch = text[idx]
        if (
            ch.isspace()
            or ch in _INVISIBLE_FORMAT_CHARS
            or unicodedata.category(ch).startswith("C")
        ):
            idx += 1
        else:
            break
    return text[idx:]


def _is_dangerous_csv_line(line: str) -> bool:
    """Return True if a CSV cell or multiline sub-line starts with an unescaped formula trigger."""
    if not line:
        return False
    if line[0] in CSV_FORMULA_PREFIXES:
        return True
    stripped = _strip_leading_ws_and_controls(line)
    return bool(stripped and stripped[0] in _CSV_FORMULA_LEAD_CHARS)


def _cell_has_formula_injection(cell: str) -> bool:
    """Inspect both the whole cell and every line inside multiline quoted cells (Threat T-18)."""
    if not cell:
        return False
    if _is_dangerous_csv_line(cell):
        return True
    for subline in cell.splitlines():
        if _is_dangerous_csv_line(subline):
            return True
    return False


def _extract_safe_filename(raw_filename: str) -> str:
    """Strip both Unix and Windows path segments and unsafe control characters."""
    if "\x00" in raw_filename:
        raise VaultValidationError(
            ErrorCode.FILE_TYPE_NOT_ALLOWED.value,
            "Tên tệp chứa ký tự null không hợp lệ.",
            400,
        )
    # Normalize Windows backslashes so cross-platform path traversal payloads are stripped cleanly
    normalized = raw_filename.replace("\\", "/")
    base = Path(normalized).name
    sanitized = _UNSAFE_FILENAME_RE.sub("_", base).strip("._ ")
    return sanitized or "document"


def _build_document_aad(doc_id: UUID, case_id: UUID, doc_type: str) -> bytes:
    cleaned_type = doc_type.strip()
    if not cleaned_type:
        raise ValueError("doc_type must not be empty")
    return f"documents:{doc_id}:{case_id}:{cleaned_type}".encode()


class DocumentVaultService:
    """C4 Case Document Validator, AES-256-GCM Envelope Encryptor & Storage Orchestrator."""

    def __init__(self, storage_backend: StorageBackend, kms: KmsAdapter) -> None:
        self.storage_backend = storage_backend
        self.kms = kms

    def validate_file(
        self,
        filename: str,
        declared_mime: str,
        content: bytes,
    ) -> ValidatedFileInfo:
        """Strictly validate uploaded file size, extension allow-list, magic bytes & safety."""
        _ = declared_mime  # Never trust client-declared MIME (OWASP ASVS V12)

        size = len(content)
        if size == 0:
            raise VaultValidationError(
                ErrorCode.VALIDATION_ERROR.value,
                "Tệp tải lên bị rỗng.",
                400,
            )
        if size > MAX_UPLOAD_SIZE_BYTES:
            raise VaultValidationError(
                ErrorCode.FILE_TOO_LARGE.value,
                "Tệp tải lên vượt quá giới hạn tối đa 10 MB.",
                413,
            )

        clean_name = _extract_safe_filename(filename or "document")
        ext = Path(clean_name).suffix.lower()
        if ext not in ALLOWED_UPLOAD_EXTENSIONS:
            raise VaultValidationError(
                ErrorCode.FILE_TYPE_NOT_ALLOWED.value,
                "Định dạng tệp không nằm trong danh sách cho phép (.pdf, .jpg, .jpeg, .png, .docx, .csv).",
                400,
            )

        if ext == ".pdf":
            self._validate_pdf(content)
        elif ext in (".jpg", ".jpeg"):
            self._validate_jpeg(content)
        elif ext == ".png":
            self._validate_png(content)
        elif ext == ".docx":
            self._validate_docx(content, compressed_size=size)
        elif ext == ".csv":
            self._validate_csv(content)

        return ValidatedFileInfo(
            sanitized_extension=ext,
            detected_mime=_EXT_TO_MIME[ext],
            size_bytes=size,
            plaintext_sha256=sha256_hex(content),
            magic_bytes_verified=True,
            safe_display_name=clean_name[:120],
        )

    @staticmethod
    def _validate_pdf(content: bytes) -> None:
        if not content.startswith(b"%PDF-"):
            raise VaultValidationError(
                ErrorCode.FILE_MAGIC_MISMATCH.value,
                "Nội dung tệp không khớp chữ ký định dạng PDF hợp lệ.",
                400,
            )

    @staticmethod
    def _validate_jpeg(content: bytes) -> None:
        if not content.startswith(b"\xff\xd8\xff"):
            raise VaultValidationError(
                ErrorCode.FILE_MAGIC_MISMATCH.value,
                "Nội dung tệp không khớp chữ ký ảnh JPEG hợp lệ.",
                400,
            )

    @staticmethod
    def _validate_png(content: bytes) -> None:
        if not content.startswith(b"\x89PNG\r\n\x1a\n"):
            raise VaultValidationError(
                ErrorCode.FILE_MAGIC_MISMATCH.value,
                "Nội dung tệp không khớp chữ ký ảnh PNG hợp lệ.",
                400,
            )

    @staticmethod
    def _validate_docx(content: bytes, *, compressed_size: int) -> None:
        if not content.startswith(b"PK\x03\x04"):
            raise VaultValidationError(
                ErrorCode.FILE_MAGIC_MISMATCH.value,
                "Nội dung tệp không khớp cấu trúc DOCX hợp lệ.",
                400,
            )

        try:
            with zipfile.ZipFile(io.BytesIO(content)) as zf:
                infos = zf.infolist()
                if len(infos) > MAX_DOCX_ENTRIES:
                    raise VaultValidationError(
                        ErrorCode.FILE_MAGIC_MISMATCH.value,
                        "Tệp DOCX chứa số lượng thành phần bất thường và đã bị từ chối.",
                        400,
                    )

                names: set[str] = set()
                declared_total = 0
                for info in infos:
                    entry_name = info.filename
                    if (
                        entry_name.startswith(("/", "\\"))
                        or ".." in entry_name.replace("\\", "/").split("/")
                    ):
                        raise VaultValidationError(
                            ErrorCode.FILE_MAGIC_MISMATCH.value,
                            "Tệp DOCX chứa đường dẫn nén không hợp lệ.",
                            400,
                        )
                    names.add(entry_name)
                    if info.file_size < 0:
                        raise VaultValidationError(
                            ErrorCode.FILE_MAGIC_MISMATCH.value,
                            "Tệp DOCX có thông số kích thước nén không hợp lệ.",
                            400,
                        )
                    declared_total += info.file_size
                    if declared_total > MAX_DOCX_UNCOMPRESSED_BYTES or (
                        compressed_size > 0
                        and (declared_total / compressed_size) > MAX_DOCX_COMPRESSION_RATIO
                    ):
                        raise VaultValidationError(
                            ErrorCode.FILE_MAGIC_MISMATCH.value,
                            "Tệp DOCX có tỷ lệ nén bất thường (nghi ngờ Zip Bomb) và đã bị từ chối.",
                            400,
                        )

                if "[Content_Types].xml" not in names or "word/document.xml" not in names:
                    raise VaultValidationError(
                        ErrorCode.FILE_MAGIC_MISMATCH.value,
                        "Tệp DOCX thiếu cấu trúc XML bắt buộc ([Content_Types].xml, word/document.xml).",
                        400,
                    )

                # Stream-decompress EVERY entry in bounded 64 KiB chunks — never trust ZIP header file_size
                max_ratio_bytes = (
                    int(compressed_size * MAX_DOCX_COMPRESSION_RATIO)
                    if compressed_size > 0
                    else MAX_DOCX_UNCOMPRESSED_BYTES
                )
                hard_byte_ceiling = min(MAX_DOCX_UNCOMPRESSED_BYTES, max_ratio_bytes)
                actual_read_total = 0

                for info in infos:
                    if info.is_dir():
                        continue
                    with zf.open(info, "r") as member_stream:
                        while True:
                            remaining = hard_byte_ceiling - actual_read_total
                            read_size = min(_DOCX_READ_CHUNK_BYTES, remaining + 1)
                            chunk = member_stream.read(read_size)
                            if not chunk:
                                break
                            actual_read_total += len(chunk)
                            if actual_read_total > MAX_DOCX_UNCOMPRESSED_BYTES or (
                                compressed_size > 0
                                and (actual_read_total / compressed_size) > MAX_DOCX_COMPRESSION_RATIO
                            ):
                                raise VaultValidationError(
                                    ErrorCode.FILE_MAGIC_MISMATCH.value,
                                    "Tệp DOCX vượt ngưỡng giải nén thực tế an toàn (nghi ngờ Zip Bomb) và đã bị từ chối.",
                                    400,
                                )
        except VaultValidationError:
            raise
        except Exception as exc:
            raise VaultValidationError(
                ErrorCode.FILE_MAGIC_MISMATCH.value,
                "Không thể xác thực cấu trúc tệp DOCX.",
                400,
            ) from exc

    @staticmethod
    def _validate_csv(content: bytes) -> None:
        if b"\x00" in content:
            raise VaultValidationError(
                ErrorCode.FILE_MAGIC_MISMATCH.value,
                "Tệp CSV chứa byte null/dữ liệu nhị phân không hợp lệ.",
                400,
            )

        for sig in _BINARY_DISGUISED_PREFIXES:
            if content.startswith(sig):
                raise VaultValidationError(
                    ErrorCode.FILE_MAGIC_MISMATCH.value,
                    "Nội dung tệp không phải văn bản CSV hợp lệ.",
                    400,
                )

        try:
            decoded = content.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise VaultValidationError(
                ErrorCode.FILE_MAGIC_MISMATCH.value,
                "Tệp CSV bắt buộc sử dụng bảng mã UTF-8 hợp lệ.",
                400,
            ) from exc

        cleaned_text = decoded.removeprefix("\ufeff")
        if not cleaned_text.strip():
            raise VaultValidationError(
                ErrorCode.VALIDATION_ERROR.value,
                "Tệp CSV không chứa dữ liệu.",
                400,
            )

        if _CSV_HTML_SCRIPT_RE.search(cleaned_text):
            raise VaultValidationError(
                ErrorCode.FILE_MAGIC_MISMATCH.value,
                "Phát hiện thẻ HTML/Script không hợp lệ trong tệp CSV.",
                400,
            )

        # Inspect every parsed CSV cell across comma, semicolon (VN/EU Excel) & tab delimiters,
        # covering leading whitespace/NBSP/control characters and multiline quoted cells (Threat T-18).
        try:
            for delimiter in _CSV_INSPECTION_DELIMITERS:
                reader = csv.reader(io.StringIO(cleaned_text, newline=""), delimiter=delimiter)
                for row in reader:
                    for cell in row:
                        if _cell_has_formula_injection(cell):
                            raise VaultValidationError(
                                ErrorCode.FILE_MAGIC_MISMATCH.value,
                                (
                                    "Phát hiện ô chứa công thức CSV/Excel tiềm ẩn rủi ro "
                                    "(CSV Formula Injection) chưa được thoát an toàn."
                                ),
                                400,
                            )
        except VaultValidationError:
            raise
        except csv.Error as exc:
            raise VaultValidationError(
                ErrorCode.FILE_MAGIC_MISMATCH.value,
                "Cấu trúc tệp CSV không hợp lệ.",
                400,
            ) from exc

    def encrypt_and_store(
        self,
        doc_id: UUID,
        case_id: UUID,
        doc_type: str,
        content: bytes,
    ) -> StoredBlobMeta:
        """Envelope-encrypt document bytes using AES-256-GCM + contextual AAD and store privately."""
        if not content:
            raise VaultValidationError(
                ErrorCode.VALIDATION_ERROR.value,
                "Không thể mã hóa và lưu trữ tệp rỗng.",
                400,
            )
        if len(content) > MAX_UPLOAD_SIZE_BYTES:
            raise VaultValidationError(
                ErrorCode.FILE_TOO_LARGE.value,
                "Tệp tải lên vượt quá giới hạn tối đa 10 MB.",
                413,
            )

        doc_str = str(doc_id)
        case_str = str(case_id)
        dek = EnvelopeCipher.generate_dek()
        aad = _build_document_aad(doc_id, case_id, doc_type)
        ciphertext = EnvelopeCipher.encrypt_bytes(dek, content, aad)
        key_version, wrapped_dek = self.kms.wrap_key(dek, doc_str.encode("utf-8"))

        object_key = f"{case_str}/{doc_str}.enc"
        self.storage_backend.put_bytes(object_key, ciphertext)

        return StoredBlobMeta(
            storage_provider=self.storage_backend.provider_name,
            storage_object_key=object_key,
            key_version=key_version,
            wrapped_dek=wrapped_dek,
            plaintext_sha256=sha256_hex(content),
            size_bytes=len(content),
            ciphertext_size_bytes=len(ciphertext),
        )

    def decrypt_stream(
        self,
        blob_meta: StoredBlobMeta,
        doc_id: UUID,
        case_id: UUID,
        doc_type: str,
    ) -> bytes:
        """Unwrap DEK via KMS, verify AES-256-GCM tag & contextual AAD, and verify SHA-256."""
        doc_str = str(doc_id)
        dek = self.kms.unwrap_key(
            blob_meta.wrapped_dek,
            doc_str.encode("utf-8"),
            blob_meta.key_version,
        )
        ciphertext = self.storage_backend.get_bytes(blob_meta.storage_object_key)
        aad = _build_document_aad(doc_id, case_id, doc_type)
        plaintext = EnvelopeCipher.decrypt_bytes(dek, ciphertext, aad)

        actual_sha256 = sha256_hex(plaintext)
        if not hmac.compare_digest(actual_sha256, blob_meta.plaintext_sha256):
            raise ValueError("Document integrity checksum mismatch after decryption")
        return plaintext

    def secure_delete(self, storage_object_key: str) -> None:
        """Securely delete the encrypted blob object from the active storage backend."""
        self.storage_backend.delete_object(storage_object_key)
