"""TuneRight FastAPI Core Application Entrypoint (Local Uvicorn & Vercel Serverless)."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from apps.api.config import Settings, get_settings
from apps.api.errors import error_envelope, register_exception_handlers
from apps.api.routers import (
    admin_ops,
    auth,
    client_portal,
    estimator,
    privacy,
    public,
    triage,
    webhooks,
)
from apps.api.security.deps import AppRuntime
from packages.shared.constants import ErrorCode

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
_WEB_DIR = _PROJECT_ROOT / "apps" / "web"

_NO_STORE_PREFIXES = ("/api/", "/khach-hang/", "/quan-tri/")
_NO_STORE_EXACT = frozenset({"/api", "/khach-hang", "/quan-tri"})


def _build_csp_header(app_env: str) -> str:
    base = (
        "default-src 'self'; "
        "script-src 'self' https://challenges.cloudflare.com; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data: blob:; "
        "font-src 'self'; "
        "connect-src 'self' https://challenges.cloudflare.com; "
        "frame-src https://challenges.cloudflare.com; "
        "object-src 'none'; "
        "base-uri 'self'; "
        "form-action 'self'; "
        "frame-ancestors 'none'"
    )
    if app_env != "local":
        return base + "; upgrade-insecure-requests"
    return base


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or get_settings()
    runtime = AppRuntime(cfg)

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncGenerator[None, None]:
        application.state.runtime = runtime
        runtime.startup()
        try:
            yield
        finally:
            runtime.shutdown()

    application = FastAPI(
        title="TuneRight Vietnam API",
        version="1.0.0",
        description="Nền tảng Trung gian Hỗ trợ Quy trình Bản quyền Âm nhạc cho F&B & Acoustic tại Việt Nam",
        docs_url="/api/docs" if cfg.app_env == "local" else None,
        redoc_url=None,
        openapi_url="/api/openapi.json" if cfg.app_env == "local" else None,
        lifespan=lifespan,
    )
    application.state.runtime = runtime

    # CORS strictly bound to configured origins
    application.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.allowed_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "X-CSRF-Token", "X-TuneRight-Signature", "X-Webhook-Timestamp", "X-Idempotency-Key"],
    )

    csp_value = _build_csp_header(cfg.app_env)

    @application.middleware("http")
    async def security_headers_middleware(request: Request, call_next: object) -> Response:
        request_id = f"req_{uuid4().hex[:16]}"
        request.state.request_id = request_id
        response: Response = await call_next(request)  # type: ignore[misc]

        response.headers.setdefault("Content-Security-Policy", csp_value)
        response.headers.setdefault(
            "Strict-Transport-Security", "max-age=63072000; includeSubDomains; preload"
        )
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=(), payment=(), usb=()",
        )
        response.headers["X-Request-Id"] = request_id

        path = request.url.path
        if path in _NO_STORE_EXACT or any(path.startswith(prefix) for prefix in _NO_STORE_PREFIXES):
            response.headers["Cache-Control"] = "no-store, private, max-age=0"
            response.headers["Pragma"] = "no-cache"
            existing_vary = response.headers.get("Vary", "")
            if "Cookie" not in existing_vary:
                response.headers["Vary"] = f"{existing_vary}, Cookie".strip(", ")

        return response

    register_exception_handlers(application)

    # Register all 7 API router groups
    application.include_router(public.router)
    application.include_router(estimator.router)
    application.include_router(triage.router)
    application.include_router(auth.router)
    application.include_router(client_portal.router)
    application.include_router(privacy.router)
    application.include_router(webhooks.router)
    application.include_router(admin_ops.router)

    # Local Dev ONLY: serve static frontend apps/web/ + SPA fallback when APP_ENV == "local"
    # On Vercel Staging/Production, Vercel Edge CDN serves apps/web/ directly per vercel.json.
    if cfg.app_env == "local" and _WEB_DIR.is_dir():
        for subdir in ("assets", "css", "js"):
            sub_path = _WEB_DIR / subdir
            if sub_path.is_dir():
                application.mount(
                    f"/{subdir}",
                    StaticFiles(directory=str(sub_path)),
                    name=f"web_{subdir}",
                )

        index_html = _WEB_DIR / "index.html"

        @application.get("/", include_in_schema=False)
        def _serve_local_root() -> Response:
            if index_html.is_file():
                return FileResponse(str(index_html))
            return Response(
                content="TuneRight Local API đang chạy (apps/web/index.html chưa được Pha 4a khởi tạo).",
                media_type="text/plain; charset=utf-8",
            )

        @application.get("/{full_path:path}", include_in_schema=False)
        def _serve_local_spa_fallback(full_path: str, request: Request) -> Response:
            if full_path == "api" or full_path.startswith("api/"):
                rid = getattr(request.state, "request_id", f"req_{uuid4().hex[:16]}")
                return JSONResponse(
                    status_code=404,
                    content=error_envelope(
                        code=ErrorCode.RESOURCE_NOT_FOUND.value,
                        message="Không tìm thấy đường dẫn API yêu cầu.",
                        request_id=rid,
                    ),
                )
            web_root = _WEB_DIR.resolve()
            candidate = (web_root / full_path).resolve()
            if candidate.is_relative_to(web_root) and candidate.is_file():
                return FileResponse(str(candidate))
            if index_html.is_file():
                return FileResponse(str(index_html))
            return Response(status_code=404)

    return application


app = create_app()
