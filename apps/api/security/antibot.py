"""Anti-bot verification: Honeypot + Min-Time (2500ms) + Optional Cloudflare Turnstile."""

from __future__ import annotations

from apps.api.adapters.turnstile_adapter import TurnstileAdapter
from apps.api.errors import ApiError
from packages.shared.constants import ErrorCode

MIN_FORM_ELAPSED_MS = 2500


def verify_antibot(
    *,
    honeypot: str | None,
    form_elapsed_ms: int | None,
    turnstile_token: str | None,
    turnstile_adapter: TurnstileAdapter,
    client_ip: str | None = None,
) -> None:
    if honeypot is not None and honeypot.strip() != "":
        raise ApiError(
            status_code=400,
            code=ErrorCode.BOT_CHECK_FAILED,
            message="Không vượt qua bước xác minh chống gửi tự động. Vui lòng thử lại.",
        )
    if form_elapsed_ms is None or form_elapsed_ms < MIN_FORM_ELAPSED_MS:
        raise ApiError(
            status_code=400,
            code=ErrorCode.BOT_CHECK_FAILED,
            message="Biểu mẫu được gửi quá nhanh. Vui lòng rà soát thông tin trước khi gửi.",
        )
    if turnstile_adapter.enabled and not turnstile_adapter.verify_token(turnstile_token, client_ip):
        raise ApiError(
            status_code=400,
            code=ErrorCode.BOT_CHECK_FAILED,
            message="Xác minh bảo mật Turnstile không hợp lệ. Vui lòng thử lại.",
        )
