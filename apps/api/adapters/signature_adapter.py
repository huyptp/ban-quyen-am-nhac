"""Digital Signature Adapter Interface (Phase 2 CA + TSA per Luat GDDT 20/2023 & ND 23/2025).

MVP uses electronic confirmation + wet-signed PDF/image upload for Power of Attorney.
Phase 2 plugs in NEAC-accredited Public CA & Timestamp Authority (TSA) without core rewrite.
"""

from __future__ import annotations

from typing import Any


class SignatureAdapter:
    def __init__(self, *, provider: str = "mvp_wet_signature_upload") -> None:
        self.provider = provider

    def describe_mode(self) -> dict[str, Any]:
        return {
            "provider": self.provider,
            "ca_tsa_enabled": False,
            "legal_basis": "Luật Giao dịch điện tử 20/2023/QH15 & Nghị định 23/2025/NĐ-CP",
            "note_vi": (
                "Giai đoạn MVP sử dụng xác nhận điện tử kết hợp bản tải lên Giấy ủy quyền có chữ ký tươi "
                "(và con dấu nếu là doanh nghiệp). Sẵn sàng nâng cấp Chữ ký số công cộng CA + Dấu thời gian TSA ở Pha 2."
            ),
        }
