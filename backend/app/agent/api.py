from dataclasses import asdict
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, Header, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.agent.artifacts import Activity, Finding, OpenQuestion, Recommendation, ToBe
from app.agent.conversation import apply_turn
from app.agent.knowledge_reasoning import observation_view
from app.agent.next_best_action import NextBestActionSelector
from app.agent.service import AgentWorkflowService
from app.agent.source_review import review_source
from app.agent.trial_coach import readiness
from app.agent.trial_proposals import Area, BusinessStatus, Category, Topic
from app.agent.trial_register import register_summary
from app.agent.trial_scope import ScopeField
from app.agent.versioned_quality import apply_quality
from app.auth.context import (
    LocalProjectMembershipResolver,
    RequestContext,
    ResourceScopeGuard,
)
from app.config import settings
from app.documents.api import _raise_document_error
from app.documents.errors import DocumentPipelineError

router = APIRouter(
    prefix="/api/v1/projects/{project_id}/analyses", tags=["agent-workflow"]
)
_engine = create_engine(settings.database_url, pool_pre_ping=True)
_Session = sessionmaker(bind=_engine, expire_on_commit=False)
_membership = LocalProjectMembershipResolver(settings)
_scope = ResourceScopeGuard()


class StartAnalysisRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    analysis_id: str = Field(min_length=1, max_length=36)


class EvidencePageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_id: str = Field(min_length=1, max_length=36)
    version_id: str = Field(min_length=1, max_length=36)
    page_number: int = Field(ge=1, strict=True)


class CheckpointResponseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_version: int = Field(ge=1)
    operation_id: str = Field(min_length=1, max_length=128)
    checkpoint_id: str = Field(min_length=1, max_length=64)
    response: str = Field(min_length=1, max_length=4000)
    decision: str
    evidence_pages: list[EvidencePageRequest] = Field(default_factory=list, max_length=19)


class ProcessFactUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_version: int = Field(ge=1)
    operation_id: str = Field(min_length=1, max_length=128)
    text: str = Field(min_length=1, max_length=4000)


class CompleteAnalysisRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_version: int = Field(ge=1)
    operation_id: str = Field(min_length=1, max_length=128)


def get_session():
    with _Session() as session:
        yield session


def get_context(
    project_id: str,
    x_analyst_id: str | None = Header(default=None),
    x_project_id: str | None = Header(default=None),
    x_correlation_id: str | None = Header(default=None),
) -> RequestContext:
    context = _membership.resolve(
        x_analyst_id, x_project_id, x_correlation_id or str(uuid4())
    )
    _scope.ensure_project_scope(context, project_id)
    return context


def serialize(record):
    snapshot = record.snapshot
    if "knowledge_capture" in snapshot:
        snapshot = {**snapshot, "observation_view": observation_view(
            snapshot, record.project_id, record.analysis_id,
        )}
    if "turns" in snapshot:
        summary = register_summary(snapshot.get("memory_events", []), snapshot.get("scope"))
        snapshot = {**snapshot, "register_summary": summary}
    if snapshot.get("schema_version") == 2:
        snapshot = {**snapshot, "next_action": asdict(
            NextBestActionSelector().select_v2(snapshot, record.status)
        )}
    return {
        "workflow_id": record.id,
        "analysis_id": record.analysis_id,
        "project_id": record.project_id,
        "status": record.status,
        "step": record.step,
        "state_version": record.state_version,
        "snapshot": snapshot,
    }


@router.post("")
def start_analysis(
    body: StartAnalysisRequest,
    project_id: str,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    return serialize(AgentWorkflowService(session).start(context, body.analysis_id))


@router.get("/{workflow_id}")
def get_analysis(
    workflow_id: str,
    project_id: str,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    return serialize(AgentWorkflowService(session).get(workflow_id, context))


@router.post("/{workflow_id}/responses")
def respond(
    workflow_id: str,
    body: CheckpointResponseRequest,
    project_id: str,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    try:
        record = AgentWorkflowService(session).respond(
            workflow_id,
            context,
            body.expected_version,
            body.operation_id,
            body.checkpoint_id,
            body.response,
            body.decision,
            [page.model_dump() for page in body.evidence_pages],
        )
    except DocumentPipelineError as exc:
        _raise_document_error(exc)
    return serialize(record)


@router.post("/{workflow_id}/complete")
def complete(
    workflow_id: str,
    body: CompleteAnalysisRequest,
    project_id: str,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    record = AgentWorkflowService(session).complete(
        workflow_id, context, body.expected_version, body.operation_id
    )
    return serialize(record)


@router.patch("/{workflow_id}/process-facts/{fact_id}")
def update_process_fact(
    workflow_id: str,
    fact_id: str,
    body: ProcessFactUpdateRequest,
    project_id: str,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    record = AgentWorkflowService(session).update_process_fact(
        workflow_id,
        context,
        body.expected_version,
        body.operation_id,
        fact_id,
        body.text,
    )
    return serialize(record)


@router.post("/{workflow_id}/findings/{finding_id}/{decision}")
def dispose_finding(
    workflow_id: str,
    finding_id: str,
    decision: str,
    body: CompleteAnalysisRequest,
    project_id: str,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    return serialize(AgentWorkflowService(session).dispose_finding(
        workflow_id, context, body.expected_version, body.operation_id,
        finding_id, decision,
    ))


class WorkflowResponse(BaseModel):
    workflow_id: str
    analysis_id: str
    project_id: str
    status: str
    step: str
    state_version: int
    snapshot: dict[str, object]


class ArtifactCommandRequest(CompleteAnalysisRequest):
    expected_version: int = Field(ge=1, strict=True)


class EvidenceAttachmentRequest(ArtifactCommandRequest):
    document_id: str = Field(min_length=1, max_length=36)
    version_id: str = Field(min_length=1, max_length=36)
    selected: bool = Field(strict=True)


class EvidenceTaskRequest(ArtifactCommandRequest):
    task: Literal["AS_IS_DRAFT", "FINDINGS_DRAFT", "RECOMMENDATIONS_DRAFT"]
    query: str = Field(default="", max_length=1000)


class EvidenceImportRequest(ArtifactCommandRequest):
    draft_id: str = Field(min_length=1, max_length=128)
    expected_revision: int = Field(ge=1, strict=True)
    keys: list[str] = Field(min_length=1, max_length=12)
    orders: dict[str, Annotated[int, Field(strict=True, ge=1, le=10000)]] = Field(
        default_factory=dict, max_length=12,
    )


@router.post("/{workflow_id}/evidence/sources", response_model=WorkflowResponse)
def select_evidence_source(
    workflow_id: str, body: EvidenceAttachmentRequest,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    from app.agent.evidence_first_service import attach_source

    try:
        return serialize(attach_source(
            AgentWorkflowService(session), context, workflow_id, body.expected_version,
            body.operation_id, body.document_id, body.version_id, body.selected,
        ))
    except DocumentPipelineError as exc:
        _raise_document_error(exc)


@router.post("/{workflow_id}/evidence/tasks", response_model=WorkflowResponse)
def run_evidence_task(
    workflow_id: str, body: EvidenceTaskRequest,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    from app.agent.evidence_synthesis_service import synthesize

    return serialize(synthesize(
        AgentWorkflowService(session), context, workflow_id, body.expected_version,
        body.operation_id, body.task, body.query,
    ))


@router.post("/{workflow_id}/evidence/drafts/import", response_model=WorkflowResponse)
def import_evidence_draft(
    workflow_id: str, body: EvidenceImportRequest,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    from app.agent.evidence_import import import_draft

    return serialize(import_draft(
        AgentWorkflowService(session), context, workflow_id, body.expected_version,
        body.operation_id, body.draft_id, body.expected_revision, body.keys, body.orders,
    ))


class EvidenceReviewRequest(ArtifactCommandRequest):
    draft_id: str = Field(min_length=1, max_length=128)
    expected_revision: int = Field(ge=1, strict=True)
    exception_index: int | None = Field(default=None, ge=0, strict=True)
    action: Literal["ANSWER", "DEFER", "REOPEN", "DISCARD"]
    reason: str = Field(min_length=1, max_length=4000)


@router.post("/{workflow_id}/evidence/review", response_model=WorkflowResponse)
def review_evidence_draft(
    workflow_id: str, body: EvidenceReviewRequest,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    from app.agent.evidence_review import review_draft

    return serialize(review_draft(
        AgentWorkflowService(session), context, workflow_id, body.expected_version,
        body.operation_id, body.draft_id, body.expected_revision, body.exception_index,
        body.action, body.reason,
    ))


@router.get("/{workflow_id}/evidence/freshness")
def evidence_freshness(
    workflow_id: str,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
) -> dict[str, object]:
    from app.agent.evidence_review import freshness

    return freshness(AgentWorkflowService(session), context, workflow_id)


class QualityDecisionRequest(ArtifactCommandRequest):
    assessment_id: str = Field(min_length=1, max_length=36)
    decision: Literal["CONFIRM", "DISMISS", "RESOLVE"]
    reason: str = Field(min_length=1, max_length=4000)


@router.post("/{workflow_id}/quality/review", response_model=WorkflowResponse)
def review_quality(
    workflow_id: str, body: ArtifactCommandRequest,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    return serialize(apply_quality(
        AgentWorkflowService(session), context, workflow_id, body.expected_version,
        body.operation_id, "quality_review",
    ))


@router.post("/{workflow_id}/quality/findings/{finding_id}/decision",
             response_model=WorkflowResponse)
def decide_quality_finding(
    workflow_id: str, finding_id: str, body: QualityDecisionRequest,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    return serialize(apply_quality(
        AgentWorkflowService(session), context, workflow_id, body.expected_version,
        body.operation_id, "quality_decision", {"finding_id": finding_id,
                                                "assessment_id": body.assessment_id,
                                                "decision": body.decision, "reason": body.reason},
    ))


class ScopeRequest(ArtifactCommandRequest):
    field: ScopeField
    text: str = Field(min_length=1, max_length=4000)
    expected_revision: int = Field(ge=0, strict=True)


class ArtifactCreateRequest(ArtifactCommandRequest):
    kind: Literal["AS_IS", "BUSINESS_FINDING", "RECOMMENDATION", "TO_BE", "OPEN_QUESTION"]
    data: Activity | Finding | Recommendation | ToBe | OpenQuestion


class ArtifactEditRequest(ArtifactCommandRequest):
    expected_revision: int = Field(ge=1, strict=True)
    data: Activity | Finding | Recommendation | ToBe | OpenQuestion


class ArtifactDecisionRequest(ArtifactCommandRequest):
    expected_revision: int = Field(ge=1, strict=True)
    reviewed_link_ids: list[str] = Field(default_factory=list, max_length=20)
    decision: Literal["CONFIRM", "REJECT", "DEFER"]
    reason: str | None = Field(default=None, max_length=4000)


def apply_artifact_command(session, context, workflow_id, body, command, data):
    return serialize(AgentWorkflowService(session).artifact_command(
        workflow_id, context, body.expected_version, body.operation_id, command, data
    ))


@router.put("/{workflow_id}/scope")
def put_scope(
    workflow_id: str, body: ScopeRequest,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    return apply_artifact_command(session, context, workflow_id, body, "scope", {
        "field": body.field, "text": body.text, "revision": body.expected_revision,
    })


@router.post("/{workflow_id}/artifacts")
def create_artifact(
    workflow_id: str, body: ArtifactCreateRequest,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    return apply_artifact_command(session, context, workflow_id, body, "create", {
        "kind": body.kind, "data": body.data.model_dump(exclude_unset=True),
    })


@router.patch("/{workflow_id}/artifacts/{kind}/{item_id}")
def edit_artifact(
    workflow_id: str, kind: str, item_id: str, body: ArtifactEditRequest,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    return apply_artifact_command(session, context, workflow_id, body, "edit", {
        "kind": kind, "id": item_id, "revision": body.expected_revision,
        "data": body.data.model_dump(exclude_unset=True),
    })


@router.post("/{workflow_id}/artifacts/{kind}/{item_id}/decision", response_model=WorkflowResponse)
def decide_artifact(
    workflow_id: str, kind: str, item_id: str, body: ArtifactDecisionRequest,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    return apply_artifact_command(session, context, workflow_id, body, "decide", {
        "kind": kind, "id": item_id, "revision": body.expected_revision,
        "decision": body.decision, "reason": body.reason,
        # Preserve fingerprints of decisions recorded before source review was introduced.
        **({"reviewed_link_ids": body.reviewed_link_ids} if body.reviewed_link_ids else {}),
    })


class ToBeDispositionRequest(ArtifactCommandRequest):
    decision: Literal["DEFER", "RESUME"]
    reason: str | None = Field(default=None, max_length=4000)


@router.post("/{workflow_id}/to-be/disposition")
def to_be_disposition(
    workflow_id: str, body: ToBeDispositionRequest,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    return apply_artifact_command(session, context, workflow_id, body, "to_be_disposition", {
        "decision": body.decision, "reason": body.reason,
    })


class SourceLinkRequest(ArtifactCommandRequest):
    expected_revision: int = Field(ge=1, strict=True)
    document_id: str = Field(min_length=1, max_length=36)
    version_id: str = Field(min_length=1, max_length=36)
    page_number: int = Field(ge=1, strict=True)


class SourceUnlinkRequest(ArtifactCommandRequest):
    expected_revision: int = Field(ge=1, strict=True)
    reason: str = Field(min_length=1, max_length=4000)


@router.post("/{workflow_id}/artifacts/{kind}/{item_id}/sources", response_model=WorkflowResponse)
def link_source(
    workflow_id: str, kind: str, item_id: str, body: SourceLinkRequest,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    return apply_artifact_command(session, context, workflow_id, body, "link_source", {
        "kind": kind, "id": item_id, "revision": body.expected_revision,
        "document_id": body.document_id, "version_id": body.version_id,
        "page_number": body.page_number,
    })


@router.delete(
    "/{workflow_id}/artifacts/{kind}/{item_id}/sources/{link_id}",
    response_model=WorkflowResponse,
)
def unlink_source(
    workflow_id: str, kind: str, item_id: str, link_id: str, body: SourceUnlinkRequest,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    return apply_artifact_command(session, context, workflow_id, body, "unlink_source", {
        "kind": kind, "id": item_id, "revision": body.expected_revision,
        "link_id": link_id, "reason": body.reason,
    })


class ConversationRequest(ArtifactCommandRequest):
    message: str = Field(min_length=1, max_length=4000)
    request_finding: bool = Field(default=False, strict=True)


class ReviewRequest(ArtifactCommandRequest):
    decision: Literal["ACCEPT", "REVISE", "REJECT"]
    note: str = Field(default="", max_length=1000)


@router.post("/{workflow_id}/conversation", response_model=WorkflowResponse)
def converse(
    workflow_id: str, body: ConversationRequest,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    return serialize(apply_turn(
        AgentWorkflowService(session), context, workflow_id, body.expected_version,
        body.operation_id, {"message": body.message,
                            **({"request_finding": True} if body.request_finding else {})},
    ))


@router.post("/{workflow_id}/conversation/{turn_id}/review", response_model=WorkflowResponse)
def review_turn(
    workflow_id: str, turn_id: str, body: ReviewRequest,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    return serialize(apply_turn(
        AgentWorkflowService(session), context, workflow_id, body.expected_version,
        body.operation_id, {"decision": body.decision, "note": body.note}, turn_id,
    ))


class SourceReviewRequest(ArtifactCommandRequest):
    document_id: str = Field(min_length=1, max_length=36)
    version_id: str = Field(min_length=1, max_length=36)
    part: int = Field(ge=1, strict=True)
    mode: Literal["mock", "live"]
    consent: bool = Field(default=False, strict=True)


@router.post("/{workflow_id}/conversation/source-reviews", response_model=WorkflowResponse)
def analyze_uploaded_source(
    workflow_id: str, body: SourceReviewRequest,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    try:
        return serialize(review_source(
            AgentWorkflowService(session), context, workflow_id, body.expected_version,
            body.operation_id, body.model_dump(exclude={"expected_version", "operation_id"}),
        ))
    except DocumentPipelineError as exc:
        _raise_document_error(exc)


class TrialMemoryRequest(ArtifactCommandRequest):
    topic: Topic
    area: Literal["ANALYSIS", "PROCESS", "LEGACY"] = "ANALYSIS"
    status: BusinessStatus | Literal["WITHDRAWN"]
    text: str = Field(max_length=500)


@router.post("/{workflow_id}/conversation/memory", response_model=WorkflowResponse)
def change_trial_memory(
    workflow_id: str, body: TrialMemoryRequest,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    return serialize(apply_turn(
        AgentWorkflowService(session), context, workflow_id, body.expected_version,
        body.operation_id, {"area": body.area, "topic": body.topic,
                            "status": body.status, "text": body.text},
    ))


class RestoreRequest(ArtifactCommandRequest):
    restore_version: int = Field(ge=1, strict=True)
    entry_id: int | None = Field(default=None, ge=1, strict=True)


@router.post("/{workflow_id}/conversation/memory/restore", response_model=WorkflowResponse)
def restore_trial_memory(
    workflow_id: str, body: RestoreRequest,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    return serialize(apply_turn(
        AgentWorkflowService(session), context, workflow_id, body.expected_version,
        body.operation_id, {"restore_version": body.restore_version,
                            **({"entry_id": body.entry_id} if body.entry_id is not None else {})},
    ))


class TrialActivityRequest(ArtifactCommandRequest):
    label: str = Field(min_length=1, max_length=120)


@router.post("/{workflow_id}/conversation/activities", response_model=WorkflowResponse)
def add_trial_activity(
    workflow_id: str, body: TrialActivityRequest,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    return serialize(apply_turn(
        AgentWorkflowService(session), context, workflow_id, body.expected_version,
        body.operation_id, {"activity_label": body.label},
    ))


class TrialSource(BaseModel):
    model_config = ConfigDict(extra="forbid")
    document_id: str = Field(min_length=1, max_length=36)
    version_id: str = Field(min_length=1, max_length=36)
    page_number: int = Field(ge=1, strict=True)


class TrialFindingRequest(ArtifactCommandRequest):
    problem: str = Field(min_length=1, max_length=4000)
    activity_id: str = Field(min_length=1, max_length=36)
    activity_revision: int = Field(ge=1, strict=True)
    source: TrialSource


@router.post("/{workflow_id}/conversation/proposals/{proposal_id}/finding",
             response_model=WorkflowResponse)
def create_trial_finding(
    workflow_id: str, proposal_id: str, body: TrialFindingRequest,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    return serialize(apply_turn(
        AgentWorkflowService(session), context, workflow_id, body.expected_version,
        body.operation_id, {"proposal_id": proposal_id, "finding": body.model_dump(
            exclude={"expected_version", "operation_id"}
        )},
    ))


class ScopeProposalTarget(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field: ScopeField
    text: str = Field(min_length=1, max_length=4000)
    expected_revision: int = Field(ge=0, strict=True)
    conflict_resolved: bool = Field(default=False, strict=True)


class ResolveProposalRequest(ArtifactCommandRequest):
    action: Literal["APPROVE", "REJECT"]
    target_id: int | None = Field(default=None, ge=0, strict=True)
    target_version: int | None = Field(default=None, ge=0, strict=True)
    category: Category | None = None
    area: Area | None = None
    topic: Topic | None = None
    status: BusinessStatus | None = None
    text: str | None = Field(default=None, min_length=1, max_length=500)
    scope: ScopeProposalTarget | None = None


@router.post("/{workflow_id}/conversation/proposals/{proposal_id}", response_model=WorkflowResponse)
def resolve_proposal(
    workflow_id: str, proposal_id: str, body: ResolveProposalRequest,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    return serialize(apply_turn(
        AgentWorkflowService(session), context, workflow_id, body.expected_version,
        body.operation_id, {"proposal_id": proposal_id, **body.model_dump(
            exclude={"expected_version", "operation_id"}, exclude_none=True
        ), "text": body.text},
    ))


class TrialExport(BaseModel):
    memory_events: list[dict[str, object]] = Field(default_factory=list)
    format: Literal["ppaass-trial-v1"] = "ppaass-trial-v1"
    workflow_id: str
    state_version: int
    turns: list[dict[str, object]]
    quality: dict[str, object] | None = None
    scope: dict[str, object] = Field(default_factory=dict)
    scope_history: list[dict[str, object]] = Field(default_factory=list)
    knowledge_capture: dict[str, object] | None = None
    observation_view: dict[str, object] | None = None
    evidence_first: dict[str, object] | None = None


@router.get("/{workflow_id}/conversation")
def export_trial(
    workflow_id: str, response: Response,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
) -> TrialExport:
    record = AgentWorkflowService(session).get(workflow_id, context)
    response.headers["Cache-Control"] = "no-store"
    snapshot = record.snapshot
    quality = {key: snapshot[key] for key in (
        "quality_assessment", "quality_assessments", "quality_gate",
        "quality_decisions", "quality_error",
    ) if snapshot.get(key)}
    return TrialExport(workflow_id=record.id, state_version=record.state_version,
                       memory_events=snapshot.get("memory_events", []),
                       turns=snapshot.get("turns", []), quality=quality or None,
                       scope=snapshot.get("scope", {}),
                       knowledge_capture=snapshot.get("knowledge_capture"),
                       evidence_first=snapshot.get("evidence_first"),
                       observation_view=observation_view(
                           snapshot, record.project_id, record.analysis_id,
                       ) if "knowledge_capture" in snapshot else None,
                       scope_history=[item for item in snapshot.get("artifact_history", [])
                                      if item["kind"] == "SCOPE"])


@router.get("/trial/mode")
def trial_mode(context: Annotated[RequestContext, Depends(get_context)]) -> dict[str, str]:
    return {"mode": settings.ai_mode, "configuration": readiness(),
            **({"knowledge_policy_version": "v4"}
               if settings.knowledge_policy_version == "v4" else {})}


@router.get("/trial/budget")
def trial_budget(context: Annotated[RequestContext, Depends(get_context)]):
    from app.ai.configuration import live_task
    from app.ai.gateway import automated_test_budget

    budget = automated_test_budget()

    return {
        "automated": budget is not None,
        "budget": budget.snapshot() if budget else None,
        "run_id": settings.ai_test_run_id if budget else None,
        "models": {task: live_task(settings, task).model
                   for task in ("COACH", "EXTRACTOR", "QUALITY_REVIEW")} if budget else {},
    }
