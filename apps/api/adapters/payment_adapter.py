"""Payment Adapter for TuneRight Service Fee ONLY (VietQR / VNPay HMAC-SHA256).

Guardrail 2: Strictly processes TuneRight service fee invoices ONLY — never royalty payments.
"""

from __future__ import annotations

import json
import time
from typing import Any
from uuid import uuid4

from packages.shared.constants import LOCKED_DISCLAIMERS, OWNER_PLACEHOLDERS
from packages.shared.crypto import WebhookSignatureVerifier


class PaymentAdapter:
    def __init__(self, *, mode: str, webhook_secret: str) -> None:
        self.mode = mode  # "simulated" | "live"
        self._webhook_secret = webhook_secret

    def build_simulated_webhook_payload(
        self,
        *,
        provider: str,
        invoice_code: str,
        amount_vnd: int,
        idempotency_key: str | None = None,
        timestamp: int | None = None,
    ) -> tuple[bytes, dict[str, str], dict[str, Any]]:
        ts = int(time.time()) if timestamp is None else timestamp
        idem_key = idempotency_key or f"sim_{invoice_code}_{uuid4().hex[:12]}"
        event_id = f"evt_{provider}_{uuid4().hex[:16]}"
        body_dict = {
            "event_id": event_id,
            "provider": provider,
            "invoice_code": invoice_code,
            "amount_vnd": amount_vnd,
            "status": "PAID",
            "simulated": True,
            "service_fee_only": True,
        }
        raw_body = json.dumps(body_dict, separators=(",", ":"), sort_keys=True).encode("utf-8")
        sig = WebhookSignatureVerifier.sign(self._webhook_secret, ts, raw_body)
        headers = {
            "X-TuneRight-Signature": sig,
            "X-Webhook-Timestamp": str(ts),
            "X-Idempotency-Key": idem_key,
        }
        return raw_body, headers, body_dict

    def verify_webhook(
        self,
        *,
        timestamp_str: str | None,
        signature: str | None,
        raw_body: bytes,
        max_skew_seconds: int = 300,
    ) -> tuple[bool, str]:
        return WebhookSignatureVerifier.verify(
            self._webhook_secret,
            timestamp_str,
            signature,
            raw_body,
            max_skew_seconds=max_skew_seconds,
        )

    def get_bank_transfer_instructions(self, invoice_code: str, amount_vnd: int) -> dict[str, Any]:
        transfer_text = f"TR PHI DICH VU {invoice_code}"
        bank_info = OWNER_PLACEHOLDERS["bank_account_info"]
        return {
            "mode": self.mode,
            "bank_account_placeholder": bank_info,
            "bank_account_info": bank_info,
            "transfer_memo": transfer_text,
            "transfer_content": transfer_text,
            "amount_vnd": amount_vnd,
            "disclaimer": {
                "code": "DISC_INVOICE",
                "locked": True,
                "text": LOCKED_DISCLAIMERS["DISC_INVOICE"],
            },
        }
