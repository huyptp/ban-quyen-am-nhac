"""Clean lazy-import bridge to Phase 4c Domain Services (services/*).

Per Gate 2 Section 6:
- services.cost_estimator.engine.calculate_reference_cost
- services.triage_engine.rules.evaluate_triage
- services.document_vault.vault.DocumentVaultService

When Phase 4c modules are present, this bridge delegates 100% directly to them.
If Phase 4c has not yet been written (e.g. standalone Phase 4b testing), a
spec-identical internal fallback executes so all API contracts remain verifiable.
"""

from __future__ import annotations

import io
import os
import re
import zipfile
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any
from uuid import UUID

from packages.shared.constants import (
    ALLOWED_UPLOAD_EXTENSIONS,
    DEFAULT_SERVICE_PACKAGES,
    LOCKED_DISCLAIMERS,
    MAX_UPLOAD_SIZE_BYTES,
    REGION_FACTORS,
    REGION_LABELS_VI,
    ROYALTY_STATUTORY_CAP_COEFF,
    ErrorCode,
)
from packages.shared.crypto import EnvelopeCipher, KmsAdapter, sha256_hex
from packages.shared.dto import (
    AuthorityHintDTO,
    BaseSalaryDTO,
    ChecklistItemDTO,
    DisclaimerDTO,
    EstimateInput,
    EstimateResult,
    ReferenceRoyaltyDTO,
    RightsLayerAnalysisDTO,
    ServiceFeeQuoteDTO,
    StorageBackend,
    StoredBlobMeta,
    TriageInput,
    TriageResult,
    TriageSummaryDTO,
    ValidatedFileInfo,
    VaultValidationError,
)


def invoke_cost_estimator(payload: EstimateInput, active_salary: BaseSalaryDTO) -> EstimateResult:
    try:
        from services.cost_estimator.engine import calculate_reference_cost  # type: ignore[import-not-found]

        return calculate_reference_cost(payload, active_salary)
    except ModuleNotFoundError:
        return _fallback_calculate_reference_cost(payload, active_salary)


def invoke_triage_engine(payload: TriageInput) -> TriageResult:
    try:
        from services.triage_engine.rules import evaluate_triage  # type: ignore[import-not-found]

        return evaluate_triage(payload)
    except ModuleNotFoundError:
        return _fallback_evaluate_triage(payload)


def build_document_vault_service(
    *,
    storage_backend_name: str,
    local_vault_dir: str,
    kms: KmsAdapter,
    blob_token: str = "",
    vn_s3_config: dict[str, str] | None = None,
) -> Any:
    """Return Phase 4c DocumentVaultService when installed, else spec-identical fallback."""
    storage = _build_storage_backend(
        storage_backend_name=storage_backend_name,
        local_vault_dir=local_vault_dir,
        blob_token=blob_token,
        vn_s3_config=vn_s3_config or {},
    )
    try:
        from services.document_vault.vault import DocumentVaultService  # type: ignore[import-not-found]

        return DocumentVaultService(storage_backend=storage, kms=kms)
    except ModuleNotFoundError:
        return _FallbackDocumentVaultService(storage_backend=storage, kms=kms)


def _build_storage_backend(
    *,
    storage_backend_name: str,
    local_vault_dir: str,
    blob_token: str,
    vn_s3_config: dict[str, str],
) -> StorageBackend:
    try:
        from services.document_vault import storage as svc_storage  # type: ignore[import-not-found]

        if storage_backend_name == "vercel_blob_private" and hasattr(svc_storage, "VercelBlobPrivateBackend"):
            return svc_storage.VercelBlobPrivateBackend(token=blob_token)
        if storage_backend_name == "vn_s3_private" and hasattr(svc_storage, "VnS3PrivateBackend"):
            return svc_storage.VnS3PrivateBackend(**vn_s3_config)
        if hasattr(svc_storage, "LocalDiskVaultBackend"):
            return svc_storage.LocalDiskVaultBackend(base_dir=local_vault_dir)
    except ModuleNotFoundError:
        pass
    return _FallbackLocalDiskStorage(base_dir=local_vault_dir)


# ------------------------------------------------------------------------------
# Spec-identical Fallbacks (used ONLY when services/* not yet present)
# ------------------------------------------------------------------------------


def _format_vnd(amount: int) -> str:
    return f"{amount:,}".replace(",", ".")


def _fallback_calculate_reference_cost(
    payload: EstimateInput, active_salary: BaseSalaryDTO
) -> EstimateResult:
    area = Decimal(str(payload.area_sqm))
    region_factor = REGION_FACTORS[payload.region_code]
    disclaimer = DisclaimerDTO(
        code="DISC_ESTIMATOR",
        locked=True,
        text=LOCKED_DISCLAIMERS["DISC_ESTIMATOR"],
    )

    if payload.usage_mode == "LIVE_ACOUSTIC":
        pkg = DEFAULT_SERVICE_PACKAGES["PKG_ACOUSTIC_SHOW"]
        return EstimateResult(
            usage_mode=payload.usage_mode,
            reference_royalty=ReferenceRoyaltyDTO(
                applicable=False,
                estimated_annual_vnd=None,
                base_salary_vnd=active_salary.amount_vnd,
                decree_ref=active_salary.decree_ref,
                effective_from=active_salary.effective_from,
                raw_coeff=0.0,
                capped_coeff=0.0,
                is_capped_at_8x=False,
                region_factor=float(region_factor),
                formula_steps=[],
                live_acoustic_note=(
                    "Tiền bản quyền biểu diễn trực tiếp (Live Acoustic) không áp dụng cố định theo bảng "
                    "diện tích nhạc nền mà phụ thuộc danh mục tác phẩm trình diễn (Setlist), thời lượng, "
                    "quy mô sức chứa/giá vé (nếu có) và cần xác nhận trực tiếp với VCPMC hoặc tác giả."
                ),
            ),
            tuneright_service_fee=ServiceFeeQuoteDTO(
                package_code=str(pkg["code"]),
                package_name=str(pkg["name_vi"]),
                fee_min_vnd=int(pkg["fee_min_vnd"]),
                fee_max_vnd=int(pkg["fee_max_vnd"]),
                billing_unit=str(pkg["billing_unit"]),
                excludes_royalty=True,
            ),
            disclaimer=disclaimer,
        )

    steps: list[str] = []
    if payload.venue_type == "CAFE_BEVERAGE":
        if area <= Decimal("15"):
            raw_coeff = Decimal("0.35")
            steps.append(f"Diện tích {payload.area_sqm:g} m² (≤ 15 m²): hệ số 0,35")
        elif area <= Decimal("50"):
            extra = area - Decimal("15")
            part = extra * Decimal("0.04")
            raw_coeff = Decimal("0.35") + part
            steps.append("15 m² đầu tiên: hệ số 0,35")
            steps.append(f"{float(extra):g} m² tiếp theo (15–{payload.area_sqm:g} m²): {float(extra):g} × 0,04 = {float(part):.2f}")
        else:
            extra = area - Decimal("50")
            part = extra * Decimal("0.02")
            raw_coeff = Decimal("1.75") + part
            steps.append("50 m² đầu tiên (0,35 + 35 × 0,04): hệ số 1,75")
            steps.append(f"{float(extra):g} m² trên 50 m²: {float(extra):g} × 0,02 = {float(part):.2f}")
    else:
        if area <= Decimal("50"):
            raw_coeff = Decimal("2.00")
            steps.append(f"Diện tích {payload.area_sqm:g} m² (≤ 50 m²): hệ số 2,00")
        elif area <= Decimal("100"):
            extra = area - Decimal("50")
            part = extra * Decimal("0.05")
            raw_coeff = Decimal("2.00") + part
            steps.append("50 m² đầu tiên: hệ số 2,00")
            steps.append(f"{float(extra):g} m² tiếp theo (50–{payload.area_sqm:g} m²): {float(extra):g} × 0,05 = {float(part):.2f}")
        else:
            extra = area - Decimal("100")
            part = extra * Decimal("0.03")
            raw_coeff = Decimal("4.50") + part
            steps.append("100 m² đầu tiên (2,00 + 50 × 0,05): hệ số 4,50")
            steps.append(f"{float(extra):g} m² trên 100 m²: {float(extra):g} × 0,03 = {float(part):.2f}")

    is_capped = raw_coeff > ROYALTY_STATUTORY_CAP_COEFF
    capped_coeff = min(raw_coeff, ROYALTY_STATUTORY_CAP_COEFF)
    if is_capped:
        steps.append(
            f"Tổng hệ số thô {float(raw_coeff):.2f} vượt trần pháp định → áp trần tối đa 8,00 (8 × Mức lương cơ sở/năm)"
        )
    else:
        steps.append(f"Tổng hệ số diện tích: {float(capped_coeff):.2f} (dưới trần 8,00)")

    annual = int(
        (capped_coeff * Decimal(active_salary.amount_vnd) * region_factor).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP
        )
    )
    steps.append(
        f"Áp hệ số khu vực {REGION_LABELS_VI[payload.region_code]}: "
        f"{float(capped_coeff):.2f} × {_format_vnd(active_salary.amount_vnd)} × {float(region_factor):.2f} "
        f"= {_format_vnd(annual)} VNĐ/năm"
    )

    pkg_code = "PKG_ACOUSTIC_SHOW" if payload.usage_mode == "BOTH" else "PKG_BGM_YEARLY"
    pkg = DEFAULT_SERVICE_PACKAGES[pkg_code]
    live_note = (
        "Lưu ý: Ngoài phần nhạc nền tính theo diện tích trên, các đêm nhạc Live Acoustic cần kê khai riêng "
        "theo danh mục tác phẩm trình diễn (Setlist) và xác nhận trực tiếp với VCPMC/tác giả."
        if payload.usage_mode == "BOTH"
        else None
    )

    return EstimateResult(
        usage_mode=payload.usage_mode,
        reference_royalty=ReferenceRoyaltyDTO(
            applicable=True,
            estimated_annual_vnd=annual,
            base_salary_vnd=active_salary.amount_vnd,
            decree_ref=active_salary.decree_ref,
            effective_from=active_salary.effective_from,
            raw_coeff=float(raw_coeff.quantize(Decimal("0.0001"))),
            capped_coeff=float(capped_coeff.quantize(Decimal("0.0001"))),
            is_capped_at_8x=is_capped,
            region_factor=float(region_factor),
            formula_steps=steps,
            live_acoustic_note=live_note,
        ),
        tuneright_service_fee=ServiceFeeQuoteDTO(
            package_code=str(pkg["code"]),
            package_name=str(pkg["name_vi"]),
            fee_min_vnd=int(pkg["fee_min_vnd"]),
            fee_max_vnd=int(pkg["fee_max_vnd"]),
            billing_unit=str(pkg["billing_unit"]),
            excludes_royalty=True,
        ),
        disclaimer=disclaimer,
    )


def _fallback_evaluate_triage(payload: TriageInput) -> TriageResult:
    modes = set(payload.usage_modes)
    sources = {s.upper() for s in payload.music_sources}
    case_code = payload.case_code or "TR-DRAFT"

    personal_sources = {"SPOTIFY_PERSONAL", "YOUTUBE_PERSONAL", "APPLE_MUSIC_PERSONAL"}
    personal_notice: str | None = None
    if sources & personal_sources:
        personal_notice = (
            "Lưu ý trung tính: Các tài khoản Spotify, YouTube hoặc Apple Music gói cá nhân chỉ cấp quyền "
            "nghe phi thương mại. Theo Điều 33 Luật Sở hữu trí tuệ 07/2022/QH15 và Điều 34 Nghị định "
            "17/2023/NĐ-CP, việc phát bản ghi âm phục vụ khách tại cơ sở kinh doanh không cần xin phép "
            "trước từng tác giả nhưng cần thực hiện nghĩa vụ trả tiền bản quyền tương ứng."
        )

    stock_notice: str | None = None
    if "COMMERCIAL_STOCK_CC" in modes:
        stock_notice = (
            "Lưu ý rà soát kho nhạc thương mại / Creative Commons: Cần kiểm tra chứng nhận giải tỏa "
            "quyền cho mục đích kinh doanh công cộng và tránh các giấy phép Creative Commons gắn ký hiệu "
            "CC-NC (Non-Commercial — phi thương mại)."
        )

    rights_layers: list[RightsLayerAnalysisDTO] = []
    checklist: list[ChecklistItemDTO] = [
        ChecklistItemDTO(
            item_code="DOC_DKKD",
            title_vi="Bản chụp Giấy ĐKKD / Giấy chứng nhận Hộ kinh doanh của cơ sở",
            is_required=True,
        ),
        ChecklistItemDTO(
            item_code="DOC_FLOOR",
            title_vi=f"Thông tin diện tích & mô tả không gian kinh doanh ({payload.area_sqm:g} m²)",
            is_required=True,
        ),
    ]
    authorities: list[AuthorityHintDTO] = []

    if "BGM_RECORDED" in modes:
        rights_layers.append(
            RightsLayerAnalysisDTO(
                layer_code="AUTHOR_RIGHTS",
                layer_name_vi="Quyền tác giả (Nhạc và lời bài hát)",
                applicable=True,
                explanation_vi="Phát nhạc nền tại cơ sở F&B làm phát sinh nghĩa vụ tiền bản quyền đối với chủ sở hữu quyền tác giả.",
            )
        )
        rights_layers.append(
            RightsLayerAnalysisDTO(
                layer_code="RELATED_RIGHTS",
                layer_name_vi="Quyền liên quan (Bản ghi âm & người biểu diễn)",
                applicable=True,
                explanation_vi="Phát bản ghi âm thương mại đã công bố làm phát sinh nghĩa vụ riêng đối với nhà sản xuất bản ghi âm / người biểu diễn.",
            )
        )
        authorities.append(
            AuthorityHintDTO(
                code="VCPMC",
                name_vi="VCPMC — Trung tâm Bảo vệ Quyền tác giả Âm nhạc Việt Nam",
                rights_layer="Quyền tác giả",
                reason_vi="Đầu mối tham khảo cho quyền tác giả của các nhạc sĩ thành viên.",
            )
        )
        authorities.append(
            AuthorityHintDTO(
                code="RIAV",
                name_vi="RIAV / Nhà sản xuất bản ghi âm (Hãng thu âm)",
                rights_layer="Quyền liên quan",
                reason_vi="Đầu mối tham khảo cho quyền liên quan đối với bản ghi âm thương mại.",
            )
        )

    if "LIVE_ACOUSTIC" in modes:
        rights_layers.append(
            RightsLayerAnalysisDTO(
                layer_code="PUBLIC_PERFORMANCE",
                layer_name_vi="Quyền biểu diễn tác phẩm trực tiếp trước công chúng (Live Acoustic)",
                applicable=True,
                explanation_vi="Cần kê khai trước danh mục tác phẩm dự kiến trình diễn, thời lượng và tần suất đêm nhạc.",
            )
        )
        checklist.append(
            ChecklistItemDTO(
                item_code="DOC_SETLIST",
                title_vi="Danh mục tác phẩm dự kiến trình diễn (Setlist: tên bài, tác giả, thời lượng, ngày diễn)",
                is_required=True,
            )
        )
        if not any(a.code == "VCPMC" for a in authorities):
            authorities.append(
                AuthorityHintDTO(
                    code="VCPMC",
                    name_vi="VCPMC / Chủ sở hữu quyền tác giả",
                    rights_layer="Quyền biểu diễn trực tiếp",
                    reason_vi="Đầu mối tiếp nhận kê khai danh mục tác phẩm biểu diễn Acoustic trực tiếp.",
                )
            )

    if "COMMERCIAL_STOCK_CC" in modes:
        checklist.append(
            ChecklistItemDTO(
                item_code="DOC_STOCK_CERT",
                title_vi="Chứng nhận quyền thương mại của kho nhạc Business Music / điều khoản giấy phép CC",
                is_required=True,
            )
        )
        authorities.append(
            AuthorityHintDTO(
                code="STOCK_PROVIDER",
                name_vi="Nhà cung cấp kho nhạc thương mại / Chủ sở hữu giấy phép",
                rights_layer="Xác minh hợp đồng thương mại",
                reason_vi="Xác nhận phạm vi cho phép phát công cộng tại địa điểm kinh doanh.",
            )
        )

    if payload.support_preference == "EXPLORE_POA_REPRESENTATIVE":
        checklist.append(
            ChecklistItemDTO(
                item_code="DOC_POA",
                title_vi="Giấy ủy quyền hợp lệ theo Bộ luật Dân sự 2015 (chỉ cần nếu nhờ TuneRight đại diện nộp thay)",
                is_required=False,
            )
        )
        support_note = (
            "Quý khách chọn tìm hiểu phương án đại diện nộp thay: TuneRight chỉ thực hiện nộp hồ sơ thay "
            "sau khi hai bên lập Giấy ủy quyền hợp lệ theo BLDS 2015 và Bộ phận Pháp lý TuneRight xác minh."
        )
    else:
        support_note = (
            "Quý khách chọn phương án Tự nộp có hướng dẫn: TuneRight sẽ chuẩn hóa checklist, biểu mẫu kê khai "
            "và hướng dẫn từng bước để chủ quán trực tiếp nộp tới đơn vị có thẩm quyền."
        )

    pkg_code = "PKG_ACOUSTIC_SHOW" if "LIVE_ACOUSTIC" in modes else "PKG_BGM_YEARLY"
    pkg = DEFAULT_SERVICE_PACKAGES[pkg_code]
    rec_pkg = ServiceFeeQuoteDTO(
        package_code=str(pkg["code"]),
        package_name=str(pkg["name_vi"]),
        fee_min_vnd=int(pkg["fee_min_vnd"]),
        fee_max_vnd=int(pkg["fee_max_vnd"]),
        billing_unit=str(pkg["billing_unit"]),
        excludes_royalty=True,
    )

    mode_label = " & ".join(
        part
        for flag, part in (
            ("BGM_RECORDED" in modes, "Nhạc nền"),
            ("LIVE_ACOUSTIC" in modes, "Acoustic"),
            ("COMMERCIAL_STOCK_CC" in modes, "Rà soát kho nhạc"),
        )
        if flag
    )
    copy_msg = f"Xin chào TuneRight, tôi cần tư vấn hồ sơ mã {case_code} ({mode_label or 'Sàng lọc'})."

    return TriageResult(
        case_code=case_code,
        triage_summary=TriageSummaryDTO(
            headline_vi=f"Tóm tắt nhu cầu sơ bộ cho cơ sở ({payload.area_sqm:g} m², {payload.district_city}): {mode_label}",
            rights_layers=rights_layers,
            personal_account_notice_vi=personal_notice,
            commercial_stock_notice_vi=stock_notice,
            support_mode_note_vi=support_note,
            next_steps_vi=[
                "Rà soát lại Checklist tài liệu phù hợp với tình huống của quán.",
                "Trao đổi nhanh qua Zalo với mã hồ sơ (không cần gửi ảnh CCCD qua tin nhắn công khai).",
                "Tạo tài khoản Cổng Khách hàng để theo dõi tiến độ 5 bước và tải tài liệu mã hóa an toàn.",
            ],
        ),
        checklist=checklist,
        recommended_authorities=authorities,
        recommended_package=rec_pkg,
        zalo_copy_message=copy_msg,
        disclaimer_code="DISC_TRIAGE",
        disclaimer=DisclaimerDTO(
            code="DISC_TRIAGE",
            locked=True,
            text=LOCKED_DISCLAIMERS["DISC_TRIAGE"],
        ),
    )


class _FallbackLocalDiskStorage:
    provider_name = "local_vault"

    def __init__(self, base_dir: str = "./.local_vault") -> None:
        self._base_dir = Path(base_dir).resolve()

    def _safe_path(self, object_key: str) -> Path:
        candidate = (self._base_dir / object_key).resolve()
        if not candidate.is_relative_to(self._base_dir):
            raise ValueError("Path traversal blocked in storage backend")
        return candidate

    def put_bytes(self, object_key: str, data: bytes) -> None:
        target = self._safe_path(object_key)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    def get_bytes(self, object_key: str) -> bytes:
        target = self._safe_path(object_key)
        return target.read_bytes()

    def delete_object(self, object_key: str) -> None:
        target = self._safe_path(object_key)
        if target.exists():
            # Overwrite before unlink for secure deletion
            try:
                size = target.stat().st_size
                target.write_bytes(os.urandom(min(size, 4096)))
            except OSError:
                pass
            target.unlink(missing_ok=True)


class _FallbackDocumentVaultService:
    """Spec-identical fallback for services.document_vault.vault.DocumentVaultService."""

    _EXT_TO_MIME = {
        ".pdf": "application/pdf",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".csv": "text/csv",
    }

    def __init__(self, storage_backend: StorageBackend, kms: KmsAdapter) -> None:
        self.storage_backend = storage_backend
        self.kms = kms

    def validate_file(
        self, filename: str, declared_mime: str, content: bytes
    ) -> ValidatedFileInfo:
        size = len(content)
        if size == 0:
            raise VaultValidationError(
                ErrorCode.VALIDATION_ERROR.value, "Tệp tải lên bị rỗng.", 400
            )
        if size > MAX_UPLOAD_SIZE_BYTES:
            raise VaultValidationError(
                ErrorCode.FILE_TOO_LARGE.value,
                "Tệp tải lên vượt quá giới hạn tối đa 10 MB.",
                413,
            )

        clean_name = Path(filename or "document").name
        clean_name = re.sub(r"[\x00-\x1f\x7f<>:\"/\\|?*]+", "_", clean_name).strip("._") or "document"
        ext = Path(clean_name).suffix.lower()
        if ext not in ALLOWED_UPLOAD_EXTENSIONS:
            raise VaultValidationError(
                ErrorCode.FILE_TYPE_NOT_ALLOWED.value,
                "Định dạng tệp không nằm trong danh sách cho phép (.pdf, .jpg, .jpeg, .png, .docx, .csv).",
                400,
            )

        # Magic bytes inspection
        if ext == ".pdf":
            if not content.startswith(b"%PDF-"):
                raise VaultValidationError(
                    ErrorCode.FILE_MAGIC_MISMATCH.value,
                    "Nội dung tệp không khớp chữ ký định dạng PDF hợp lệ.",
                    400,
                )
        elif ext in (".jpg", ".jpeg"):
            if not content.startswith(b"\xff\xd8\xff"):
                raise VaultValidationError(
                    ErrorCode.FILE_MAGIC_MISMATCH.value,
                    "Nội dung tệp không khớp chữ ký ảnh JPEG hợp lệ.",
                    400,
                )
        elif ext == ".png":
            if not content.startswith(b"\x89PNG\r\n\x1a\n"):
                raise VaultValidationError(
                    ErrorCode.FILE_MAGIC_MISMATCH.value,
                    "Nội dung tệp không khớp chữ ký ảnh PNG hợp lệ.",
                    400,
                )
        elif ext == ".docx":
            if not content.startswith(b"PK\x03\x04"):
                raise VaultValidationError(
                    ErrorCode.FILE_MAGIC_MISMATCH.value,
                    "Nội dung tệp không khớp cấu trúc DOCX hợp lệ.",
                    400,
                )
            try:
                with zipfile.ZipFile(io.BytesIO(content)) as zf:
                    names = set(zf.namelist())
                    if "[Content_Types].xml" not in names or "word/document.xml" not in names:
                        raise VaultValidationError(
                            ErrorCode.FILE_MAGIC_MISMATCH.value,
                            "Tệp DOCX thiếu cấu trúc XML hợp lệ.",
                            400,
                        )
                    total_uncompressed = sum(info.file_size for info in zf.infolist())
                    if total_uncompressed > 25 * 1024 * 1024 or (
                        size > 0 and total_uncompressed / size > 50
                    ):
                        raise VaultValidationError(
                            ErrorCode.FILE_MAGIC_MISMATCH.value,
                            "Tệp DOCX có tỷ lệ nén bất thường và đã bị từ chối vì lý do an toàn.",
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
        elif ext == ".csv":
            if b"\x00" in content:
                raise VaultValidationError(
                    ErrorCode.FILE_MAGIC_MISMATCH.value,
                    "Tệp CSV chứa dữ liệu nhị phân không hợp lệ.",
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
            if re.search(r"(?i)<script|<!doctype\s+html|<html|<svg", decoded):
                raise VaultValidationError(
                    ErrorCode.FILE_MAGIC_MISMATCH.value,
                    "Phát hiện thẻ HTML/Script không hợp lệ trong tệp CSV.",
                    400,
                )

        return ValidatedFileInfo(
            sanitized_extension=ext,
            detected_mime=self._EXT_TO_MIME[ext],
            size_bytes=size,
            plaintext_sha256=sha256_hex(content),
            magic_bytes_verified=True,
            safe_display_name=clean_name[:120],
        )

    def encrypt_and_store(
        self, doc_id: UUID, case_id: UUID, doc_type: str, content: bytes
    ) -> StoredBlobMeta:
        doc_str = str(doc_id)
        case_str = str(case_id)
        dek = EnvelopeCipher.generate_dek()
        aad = f"documents:{doc_str}:{case_str}:{doc_type}".encode()
        ciphertext = EnvelopeCipher.encrypt_bytes(dek, content, aad)
        key_ver, wrapped_dek = self.kms.wrap_key(dek, doc_str.encode("utf-8"))
        object_key = f"{case_str}/{doc_str}.enc"
        self.storage_backend.put_bytes(object_key, ciphertext)
        return StoredBlobMeta(
            storage_provider=self.storage_backend.provider_name,
            storage_object_key=object_key,
            key_version=key_ver,
            wrapped_dek=wrapped_dek,
            plaintext_sha256=sha256_hex(content),
            size_bytes=len(content),
            ciphertext_size_bytes=len(ciphertext),
        )

    def decrypt_stream(
        self, blob_meta: StoredBlobMeta, doc_id: UUID, case_id: UUID, doc_type: str
    ) -> bytes:
        doc_str = str(doc_id)
        case_str = str(case_id)
        dek = self.kms.unwrap_key(
            blob_meta.wrapped_dek, doc_str.encode("utf-8"), blob_meta.key_version
        )
        ciphertext = self.storage_backend.get_bytes(blob_meta.storage_object_key)
        aad = f"documents:{doc_str}:{case_str}:{doc_type}".encode()
        plaintext = EnvelopeCipher.decrypt_bytes(dek, ciphertext, aad)
        if sha256_hex(plaintext) != blob_meta.plaintext_sha256:
            raise ValueError("Document integrity checksum mismatch after decryption")
        return plaintext

    def secure_delete(self, storage_object_key: str) -> None:
        self.storage_backend.delete_object(storage_object_key)
