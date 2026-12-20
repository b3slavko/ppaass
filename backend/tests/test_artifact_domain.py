import pytest
from app.agent.artifacts import ArtifactSnapshot, confirmed_scope_facts
from app.agent.errors import WorkflowConflict, WorkflowPolicyError


def test_migration_preserves_legacy_without_confirming_scope():
    legacy = {"confirmed_facts": [{"text": "Legacy prose"}], "quality_assessment": {"id": "old"}}
    domain = ArtifactSnapshot(legacy, "analyst")
    assert domain.snapshot["schema_version"] == 2
    assert domain.snapshot["confirmed_facts"] == legacy["confirmed_facts"]
    assert domain.snapshot["scope"] == {}
    assert domain.snapshot["quality_assessments"][0]["stale"] is True
    assert "schema_version" not in legacy


def test_revision_history_and_stale_revision():
    domain = ArtifactSnapshot({}, "analyst")
    item = domain.create("AS_IS", {"label": "Receive request", "order": 1})
    domain.decide("AS_IS", item["id"], 1, "CONFIRM")
    updated = domain.edit("AS_IS", item["id"], 1, {"label": "Review request", "order": 1})
    assert updated["revision"] == 2
    assert updated["status"] == "DRAFT"
    assert domain.snapshot["artifact_history"][-1]["status"] == "CONFIRMED"
    with pytest.raises(WorkflowConflict):
        domain.edit("AS_IS", item["id"], 1, {"label": "Stale", "order": 1})


def test_recommendation_requires_confirmed_finding():
    domain = ArtifactSnapshot({}, "analyst")
    finding = domain.create("BUSINESS_FINDING", {"problem": "Delay"})
    recommendation = domain.create(
        "RECOMMENDATION", {"change": "Simplify", "finding_ids": [finding["id"]]}
    )
    with pytest.raises(WorkflowPolicyError):
        domain.decide("RECOMMENDATION", recommendation["id"], 1, "CONFIRM")
    domain.decide("BUSINESS_FINDING", finding["id"], 1, "CONFIRM")
    domain.decide("RECOMMENDATION", recommendation["id"], 1, "CONFIRM")
    assert recommendation["status"] == "CONFIRMED"


def test_unknown_link_and_unknown_schema_rejected():
    domain = ArtifactSnapshot({}, "analyst")
    with pytest.raises(WorkflowPolicyError):
        domain.create("RECOMMENDATION", {"change": "Simplify", "finding_ids": ["unknown"]})
    with pytest.raises(WorkflowConflict):
        ArtifactSnapshot({"schema_version": 99}, "analyst")


def test_scope_projection_requires_confirmation_and_no_na_bypass():
    domain = ArtifactSnapshot({}, "analyst")
    domain.put_scope("trigger", "Request received", 0)
    assert confirmed_scope_facts(domain.snapshot) == {}
    domain.decide("SCOPE", "trigger", 1, "CONFIRM")
    domain.put_scope("outcome", "N/A", 0)
    domain.decide("SCOPE", "outcome", 1, "CONFIRM")
    assert confirmed_scope_facts(domain.snapshot) == {"trigger": "Request received"}
