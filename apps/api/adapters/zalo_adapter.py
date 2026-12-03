"""Zalo OA Notification & Handoff Adapter (STRICT ZERO PII IN URL — Threat T-16 / SEC-26)."""

from __future__ import annotations

from packages.shared.constants import OWNER_PLACEHOLDERS
from packages.shared.dto import ZaloHandoffDTO


class ZaloAdapter:
    def __init__(self, *, mode: str = "simulated", zalo_url_placeholder: str | None = None) -> None:
        self.mode = mode
        self.zalo_url_placeholder = zalo_url_placeholder or OWNER_PLACEHOLDERS["zalo_url"]

    def build_handoff(self, *, case_code: str, usage_modes: list[str]) -> ZaloHandoffDTO:
        """Build Zero-PII Zalo handoff object. NEVER include phone, email, name, or address in URL or copy message."""
        labels = []
        if "BGM_RECORDED" in usage_modes:
            labels.append("Nhạc nền")
        if "LIVE_ACOUSTIC" in usage_modes:
            labels.append("Live Acoustic")
        if "COMMERCIAL_STOCK_CC" in usage_modes:
            labels.append("Rà soát kho nhạc thương mại")
        topic_text = " & ".join(labels) if labels else "Sàng lọc nhu cầu bản quyền"

        # Strictly case_code only — zero PII
        copy_message = f"Xin chào TuneRight, tôi cần tư vấn hồ sơ mã {case_code} ({topic_text})."
        return ZaloHandoffDTO(
            zalo_url_placeholder=self.zalo_url_placeholder,
            copy_message=copy_message,
        )
