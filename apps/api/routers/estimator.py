"""Group 2 — Reference Cost Estimator M2 (Decree 17/2023 Appendix II + Dynamic Base Salary)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select

from apps.api.errors import ApiError
from apps.api.security.deps import AppRuntime, get_runtime, require_rate_limit
from apps.api.services_bridge import invoke_cost_estimator
from packages.database.models_core import BaseSalaryConfig
from packages.shared.constants import ErrorCode
from packages.shared.dto import BaseSalaryDTO, EstimateInput, EstimateResult

router = APIRouter(prefix="/api/v1/estimator", tags=["Cost Estimator M2"])


@router.post(
    "/calculate",
    response_model=EstimateResult,
    dependencies=[Depends(require_rate_limit("estimator_calc", 60, 60))],
)
def calculate_estimator(
    payload: EstimateInput,
    runtime: AppRuntime = Depends(get_runtime),
) -> EstimateResult:
    """Guardrail 2: Returns strictly separated reference royalty & TuneRight service fee (NO combined total)."""
    with runtime.db.core_session() as sess:
        active_salary = sess.execute(
            select(BaseSalaryConfig)
            .where(BaseSalaryConfig.is_active.is_(True))
            .order_by(BaseSalaryConfig.effective_from.desc())
            .limit(1)
        ).scalar_one_or_none()

    if active_salary is None:
        raise ApiError(
            status_code=500,
            code=ErrorCode.RESOURCE_NOT_FOUND,
            message="Chưa có cấu hình mức lương cơ sở hiện hành trong hệ thống.",
        )

    salary_dto = BaseSalaryDTO.model_validate(active_salary)
    return invoke_cost_estimator(payload, salary_dto)
