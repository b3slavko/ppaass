from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.ai.gateway import AIError, AIGateway, TaskModel
from app.auth.context import LocalProjectMembershipResolver, RequestContext, ResourceScopeGuard
from app.config import settings
from app.quality.service import QualityAnalysisService

router = APIRouter(prefix="/api/v1/projects/{project_id}/quality", tags=["quality-analysis"])
_membership = LocalProjectMembershipResolver(settings)
_scope = ResourceScopeGuard()


class AssessmentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    data_class: Literal["synthetic", "test", "real", "confidential"]
    facts: dict = Field(default_factory=dict)
    context_text: str = Field(min_length=1, max_length=12000)
    evidence_refs: list[dict] = Field(default_factory=list, max_length=20)


def get_context(
    project_id: str,
    x_analyst_id: str | None = Header(default=None),
    x_project_id: str | None = Header(default=None),
    x_correlation_id: str | None = Header(default="quality-local"),
) -> RequestContext:
    context = _membership.resolve(x_analyst_id, x_project_id, x_correlation_id or "quality-local")
    _scope.ensure_project_scope(context, project_id)
    return context


def service(data_class: str) -> QualityAnalysisService:
    if settings.ai_mode == "live":
        if (
            data_class not in {"synthetic", "test"}
            or settings.ai_data_class.lower() not in {"synthetic", "test"}
        ):
            raise HTTPException(
                403, "Live AI dispatch is restricted to synthetic/test data."
            )
        task = TaskModel(
            "QUALITY_REVIEW", "openai", settings.ai_model, settings.ai_base_url,
            settings.openai_api_key, settings.ai_temperature, settings.ai_reasoning_effort,
        )
        return QualityAnalysisService(AIGateway(), task)
    if settings.ai_mode != "mock":
        raise HTTPException(500, "PPAASS_AI_MODE must be 'mock' or 'live'.")
    return QualityAnalysisService()


@router.post("/assess")
def assess(
    body: AssessmentRequest,
    project_id: str,
    context: Annotated[RequestContext, Depends(get_context)],
):
    del context
    allowed = set()
    for ref in body.evidence_refs:
        if (
            not isinstance(ref, dict)
            or not isinstance(ref.get("source_id"), str)
            or not isinstance(ref.get("source_version"), str)
        ):
            raise HTTPException(422, "Evidence refs require source_id and source_version.")
        allowed.add((ref["source_id"], ref["source_version"]))
    try:
        result = service(body.data_class).assess(body.facts, body.context_text, allowed)
    except AIError as exc:
        status = (
            503
            if exc.code in {"AI_UNKNOWN_OUTCOME", "AI_PROVIDER_FAILURE", "AI_RATE_LIMITED"}
            else 502
        )
        raise HTTPException(status, detail={"code": exc.code, "message": str(exc)}) from exc
    return {
        "assessment_id": result.assessment_id,
        "project_id": project_id,
        "rule_set_id": result.rule_set_id,
        "rule_set_version": result.rule_set_version,
        "overall_status": result.overall_status,
        "rule_outcomes": [
            {"rule_id": item.rule_id, "status": item.status, "rationale": item.rationale}
            for item in result.rule_outcomes
        ],
        "findings": [
            {
                "finding_id": item.finding_id, "description": item.description,
                "category": item.category, "severity": item.severity,
                "rationale": item.rationale, "confidence": item.confidence,
                "evidence_refs": [
                    {
                        "source_id": ref.source_id,
                        "source_version": ref.source_version,
                        "location": ref.location,
                    }
                    for ref in item.evidence_refs
                ],
                "next_action": item.next_action, "origin": item.origin,
                "verification_status": item.verification_status,
            }
            for item in result.findings
        ],
        "provenance": {
            "provider": result.provider, "model": result.model,
            "prompt_version": result.prompt_version, "schema_version": result.schema_version,
        },
        "warnings": result.warnings,
    }
