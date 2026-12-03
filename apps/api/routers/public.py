"""Group 1 — Health, Bootstrap, Public Knowledge/FAQ & 5 Mandatory Legal Pages (C1)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select

from apps.api.errors import ApiError
from apps.api.security.deps import AppRuntime, get_runtime, require_rate_limit
from packages.database.models_core import BaseSalaryConfig, KnowledgeArticle, LegalPage, ServicePackage
from packages.shared.constants import (
    LOCKED_DISCLAIMERS,
    OWNER_PLACEHOLDERS,
    POA_CHECKLIST_6_KEYS,
    POA_CHECKLIST_6_LABELS_VI,
    REGION_FACTORS,
    REGION_LABELS_VI,
    SURVEY_CITATION_TEXT,
    ErrorCode,
)

router = APIRouter(tags=["Public & System"])


@router.get("/api/health", dependencies=[Depends(require_rate_limit("health", 60, 60))])
def health_check(runtime: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    db_status = runtime.db.check_health()
    overall = "ok" if all(v == "ok" for v in db_status.values()) else "degraded"
    return {
        "status": overall,
        "app_env": runtime.settings.app_env,
        "db_core": db_status["db_core"],
        "db_pii": db_status["db_pii"],
        "storage_backend": runtime.settings.storage_backend,
    }


@router.get(
    "/api/v1/public/bootstrap",
    dependencies=[Depends(require_rate_limit("public_bootstrap", 60, 60))],
)
def get_public_bootstrap(runtime: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    with runtime.db.core_session() as sess:
        active_salary = sess.execute(
            select(BaseSalaryConfig)
            .where(BaseSalaryConfig.is_active.is_(True))
            .order_by(BaseSalaryConfig.effective_from.desc())
            .limit(1)
        ).scalar_one_or_none()
        packages = sess.execute(
            select(ServicePackage).where(ServicePackage.is_active.is_(True))
        ).scalars().all()

    disclaimers_map = {
        code: {"code": code, "locked": True, "text": text}
        for code, text in LOCKED_DISCLAIMERS.items()
    }
    return {
        "app_env": runtime.settings.app_env,
        "staging_banner_enabled": runtime.settings.staging_banner_enabled,
        "disclaimers": disclaimers_map,
        "active_base_salary": (
            {
                "id": active_salary.id,
                "amount_vnd": active_salary.amount_vnd,
                "decree_ref": active_salary.decree_ref,
                "effective_from": active_salary.effective_from.isoformat(),
            }
            if active_salary
            else None
        ),
        "service_packages": [
            {
                "code": pkg.code,
                "name_vi": pkg.name_vi,
                "description_vi": pkg.description_vi,
                "fee_min_vnd": pkg.fee_min_vnd,
                "fee_max_vnd": pkg.fee_max_vnd,
                "billing_unit": pkg.billing_unit,
                "excludes_royalty": True,
            }
            for pkg in packages
        ],
        "region_options": [
            {"code": code, "label_vi": REGION_LABELS_VI[code], "factor": float(factor)}
            for code, factor in REGION_FACTORS.items()
        ],
        "poa_checklist_6_criteria": [
            {"key": k, "label_vi": POA_CHECKLIST_6_LABELS_VI[k]} for k in POA_CHECKLIST_6_KEYS
        ],
        "survey_citation_text": SURVEY_CITATION_TEXT,
        "turnstile_enabled": runtime.settings.turnstile_enabled,
        "turnstile_site_key": runtime.settings.turnstile_site_key if runtime.settings.turnstile_enabled else "",
        "payment_adapter_mode": runtime.settings.payment_adapter_mode,
        "zalo_adapter_mode": runtime.settings.zalo_adapter_mode,
        "signature_mode": runtime.signature_adapter.describe_mode(),
        "owner_placeholders": dict(OWNER_PLACEHOLDERS),
    }


@router.get(
    "/api/v1/public/knowledge",
    dependencies=[Depends(require_rate_limit("public_knowledge", 60, 60))],
)
def list_knowledge(
    topic: str | None = Query(default=None, max_length=80),
    q: str | None = Query(default=None, max_length=120),
    article_type: str | None = Query(default=None, pattern="^(ARTICLE|FAQ)$"),
    runtime: AppRuntime = Depends(get_runtime),
) -> dict[str, Any]:
    with runtime.db.core_session() as sess:
        stmt = (
            select(KnowledgeArticle)
            .where(KnowledgeArticle.is_published.is_(True))
            .order_by(KnowledgeArticle.article_type.asc(), KnowledgeArticle.display_order.asc())
        )
        if topic and topic.strip():
            stmt = stmt.where(KnowledgeArticle.topic == topic.strip())
        if article_type:
            stmt = stmt.where(KnowledgeArticle.article_type == article_type)
        if q and q.strip():
            escaped_q = (
                q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            )
            like_pattern = f"%{escaped_q}%"
            stmt = stmt.where(
                or_(
                    KnowledgeArticle.title_vi.ilike(like_pattern, escape="\\"),
                    KnowledgeArticle.summary_vi.ilike(like_pattern, escape="\\"),
                    KnowledgeArticle.content_md.ilike(like_pattern, escape="\\"),
                )
            )
        rows = sess.execute(stmt).scalars().all()

    def _serialize(row: KnowledgeArticle) -> dict[str, Any]:
        return {
            "id": row.id,
            "slug": row.slug,
            "article_type": row.article_type,
            "topic": row.topic,
            "title_vi": row.title_vi,
            "summary_vi": row.summary_vi,
            "content_md": row.content_md if row.article_type == "FAQ" else None,
            "disclaimer_code": "DISC_ARTICLE",
            "updated_at": row.updated_at.isoformat(),
        }

    items = [_serialize(r) for r in rows]
    return {
        "items": items,
        "articles": [i for i in items if i["article_type"] == "ARTICLE"],
        "faqs": [i for i in items if i["article_type"] == "FAQ"],
        "disclaimer": {
            "code": "DISC_ARTICLE",
            "locked": True,
            "text": LOCKED_DISCLAIMERS["DISC_ARTICLE"],
        },
    }


@router.get(
    "/api/v1/public/knowledge/{slug}",
    dependencies=[Depends(require_rate_limit("public_knowledge_detail", 60, 60))],
)
def get_knowledge_detail(
    slug: str, runtime: AppRuntime = Depends(get_runtime)
) -> dict[str, Any]:
    with runtime.db.core_session() as sess:
        row = sess.execute(
            select(KnowledgeArticle).where(
                KnowledgeArticle.slug == slug, KnowledgeArticle.is_published.is_(True)
            )
        ).scalar_one_or_none()
    if row is None:
        raise ApiError(
            status_code=404,
            code=ErrorCode.RESOURCE_NOT_FOUND,
            message="Không tìm thấy bài viết kiến thức yêu cầu.",
        )
    return {
        "id": row.id,
        "slug": row.slug,
        "article_type": row.article_type,
        "topic": row.topic,
        "title_vi": row.title_vi,
        "summary_vi": row.summary_vi,
        "content_md": row.content_md,
        "disclaimer_code": "DISC_ARTICLE",
        "disclaimer_text": LOCKED_DISCLAIMERS["DISC_ARTICLE"],
        "disclaimer": {
            "code": "DISC_ARTICLE",
            "locked": True,
            "text": LOCKED_DISCLAIMERS["DISC_ARTICLE"],
        },
        "updated_at": row.updated_at.isoformat(),
    }


@router.get(
    "/api/v1/public/legal/{slug}",
    dependencies=[Depends(require_rate_limit("public_legal", 60, 60))],
)
def get_legal_page(
    slug: str, runtime: AppRuntime = Depends(get_runtime)
) -> dict[str, Any]:
    with runtime.db.core_session() as sess:
        page = sess.execute(select(LegalPage).where(LegalPage.slug == slug)).scalar_one_or_none()
    if page is None:
        raise ApiError(
            status_code=404,
            code=ErrorCode.RESOURCE_NOT_FOUND,
            message="Không tìm thấy trang pháp lý yêu cầu.",
        )
    return {
        "slug": page.slug,
        "title_vi": page.title_vi,
        "version": page.version,
        "effective_date": page.effective_date.isoformat(),
        "content_md": page.content_md,
        "printable": page.printable,
        "disclaimer_footer": {
            "code": "DISC_FOOTER",
            "locked": True,
            "text": LOCKED_DISCLAIMERS["DISC_FOOTER"],
        },
        "updated_at": page.updated_at.isoformat(),
    }
