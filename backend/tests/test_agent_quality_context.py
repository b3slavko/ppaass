import pytest
from app.agent.context import ContextBuilder
from app.agent.errors import WorkflowPolicyError
from app.agent.next_best_action import NextBestActionSelector
from app.agent.quality import (
    CandidateFinding,
    MandatoryRuleOutcome,
    QualityGateCoordinator,
    QualityGateFacts,
)
from app.auth.context import RequestContext


def test_mandatory_fail_and_insufficient_evidence_block_but_candidate_does_not():
    gate = QualityGateCoordinator()
    candidate_only = gate.project(
        QualityGateFacts(
            (MandatoryRuleOutcome("R1", "PASS"),),
            candidate_findings=(CandidateFinding("F1", True),),
        )
    )
    assert candidate_only.allowed
    assert not gate.project(
        QualityGateFacts((MandatoryRuleOutcome("R1", "FAIL"),))
    ).allowed
    assert not gate.project(
        QualityGateFacts(
            (MandatoryRuleOutcome("R1", "INSUFFICIENT_EVIDENCE"),)
        )
    ).allowed
    assert not gate.project(
        QualityGateFacts(
            (MandatoryRuleOutcome("R1", "PASS"),),
            analyst_confirmed_blockers=frozenset({"F1"}),
        )
    ).allowed
    assert not gate.project(QualityGateFacts(())).allowed


def test_next_action_prioritizes_checkpoint_then_gate():
    selector = NextBestActionSelector()
    gate = QualityGateCoordinator().project(
        QualityGateFacts((MandatoryRuleOutcome("R1", "FAIL"),))
    )
    assert selector.select(True, gate).action == "ANSWER_ANALYST_CHECKPOINT"
    assert selector.select(False, gate).action == "RESOLVE_QUALITY_BLOCKER"


def test_context_builder_requires_project_scope_and_exact_source_version():
    actor = RequestContext("a1", "p1", "c1")
    builder = ContextBuilder()
    context = builder.build(
        actor,
        "PROCESS_DISCOVERY",
        [
            {
                "project_id": "p1",
                "source_id": "doc-1",
                "source_version": "v2",
                "content": "Untrusted source text",
            }
        ],
    )
    assert context.segments[0].trust == "UNTRUSTED_EVIDENCE"
    with pytest.raises(WorkflowPolicyError):
        builder.build(
            actor,
            "PROCESS_DISCOVERY",
            [
                {
                    "project_id": "p2",
                    "source_id": "doc-1",
                    "source_version": "v2",
                    "content": "x",
                }
            ],
        )
    with pytest.raises(WorkflowPolicyError):
        builder.build(
            actor,
            "PROCESS_DISCOVERY",
            [
                {"project_id": "p1", "source_id": "doc-1", "content": "x"}
            ],
        )


def test_pdf_context_preserves_page_and_checksum():
    actor = RequestContext("a1", "p1", "c1")
    segment = {
        "project_id": "p1",
        "source_id": "doc-1",
        "source_version": "v2",
        "content": "Synthetic source text",
        "page_number": 2,
        "checksum_sha256": "a" * 64,
    }
    result = ContextBuilder().build(actor, "PROCESS_DISCOVERY", [segment])
    assert result.segments[0].page_number == 2
    assert result.segments[0].checksum_sha256 == "a" * 64
    assert result.segments[0].trust == "UNTRUSTED_EVIDENCE"

    for invalid in (
        {"page_number": 0},
        {"page_number": True},
        {"checksum_sha256": "invalid"},
        {"checksum_sha256": None},
        {"page_number": None},
    ):
        with pytest.raises(WorkflowPolicyError):
            ContextBuilder().build(
                actor, "PROCESS_DISCOVERY", [segment | invalid]
            )
