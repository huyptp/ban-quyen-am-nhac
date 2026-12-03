"""Cloudflare Turnstile anti-bot adapter (gracefully disabled in local dev)."""

from __future__ import annotations

import httpx


class TurnstileAdapter:
    VERIFY_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"

    def __init__(self, *, enabled: bool, secret_key: str) -> None:
        self.enabled = enabled
        self._secret_key = secret_key.strip()

    def verify_token(self, token: str | None, remote_ip: str | None = None) -> bool:
        if not self.enabled:
            return True
        if not token or not self._secret_key:
            return False
        payload: dict[str, str] = {
            "secret": self._secret_key,
            "response": token.strip(),
        }
        if remote_ip:
            payload["remoteip"] = remote_ip
        try:
            resp = httpx.post(self.VERIFY_URL, data=payload, timeout=3.0)
            resp.raise_for_status()
            data = resp.json()
            return bool(data.get("success", False))
        except Exception:
            return False
