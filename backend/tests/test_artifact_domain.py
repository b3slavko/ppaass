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


def test_assessment_history_preserves_confirmed_blocker():
    domain = ArtifactSnapshot({}, "analyst")
    domain.snapshot["quality_assessment"] = {
        "findings": [{"finding_id": "f", "severity": "BLOCKER", "disposition": "CONFIRM"}]
    }
    domain.put_scope("trigger", "Request", 0)
    assert "quality_assessment" not in domain.snapshot
    historical = domain.snapshot["quality_assessments"][-1]
    assert historical["stale"] is True
    assert historical["findings"][0]["disposition"] == "CONFIRM"


def test_to_be_disposition_and_question_reference():
    domain = ArtifactSnapshot({}, "analyst")
    with pytest.raises(WorkflowPolicyError):
        domain.disposition("DEFER")
    domain.disposition("DEFER", "Outside current scope")
    assert domain.snapshot["to_be_disposition"]["status"] == "DEFERRED"
    domain.disposition("RESUME")
    assert domain.snapshot["to_be_disposition"]["status"] == "DRAFT"
    item = domain.create("AS_IS", {"label": "Receive", "order": 1})
    data = {"question": "Who?", "reason": "Role unknown", "artifact_ref": {
        "kind": "AS_IS", "id": item["id"], "revision": 1,
    }}
    assert domain.create("OPEN_QUESTION", data)["artifact_ref"]["id"] == item["id"]
    data["artifact_ref"]["revision"] = 2
    with pytest.raises(WorkflowConflict):
        domain.create("OPEN_QUESTION", data)


def test_source_link_review_and_removal_preserve_history():
    domain = ArtifactSnapshot({}, "analyst")
    finding = domain.create("BUSINESS_FINDING", {"problem": "Delay"})
    item_id = finding["id"]
    source = {"document_id": "doc", "version_id": "v1", "page_number": 1,
              "checksum_sha256": "a" * 64}
    linked = domain.change_source("BUSINESS_FINDING", item_id, 1, source=source)
    assert linked["revision"] == 2
    assert linked["support_status"] == "LINKED"
    link_id = linked["source_refs"][0]["link_id"]
    with pytest.raises(WorkflowPolicyError):
        domain.change_source("BUSINESS_FINDING", item_id, 2, source=source)
    with pytest.raises(WorkflowConflict):
        domain.change_source("BUSINESS_FINDING", item_id, 1, link_id=link_id, reason="Wrong")
    domain.decide("BUSINESS_FINDING", item_id, 2, "CONFIRM")
    domain.review_sources("BUSINESS_FINDING", item_id, 2, [link_id])
    assert linked["support_status"] == "REVIEWED"
    removed = domain.change_source("BUSINESS_FINDING", item_id, 2,
                                   link_id=link_id, reason="Not relevant")
    assert removed["revision"] == 3
    assert removed["status"] == "DRAFT"
    assert removed["support_status"] == "UNSUPPORTED"
    assert domain.snapshot["artifact_history"][-1]["source_refs"][0]["link_id"] == link_id


@pytest.mark.parametrize("deferred", [False, True])
def test_changed_activity_requires_new_source_review(deferred):
    d = ArtifactSnapshot({}, "analyst")
    a = d.create("AS_IS", {"label": "Manual", "order": 1})
    kind = "BUSINESS_FINDING"
    f = d.create(kind, {"problem": "Delay", "activity_ids": [a["id"]]})
    d.change_source(kind, f["id"], 1, source={"document_id": "doc"})
    d.decide(kind, f["id"], 2, "CONFIRM")
    d.review_sources(kind, f["id"], 2, [f["source_refs"][0]["link_id"]])
    if deferred:
        d.decide(kind, f["id"], 2, "DEFER", "Check process")
    d.edit("AS_IS", a["id"], 1, {"label": "Automatic", "order": 1})
    status = "DEFERRED" if deferred else "DRAFT"
    assert (f["revision"], f["status"], f["support_status"]) == (3, status, "LINKED")
    assert "reviewed_by" not in f["source_refs"][0]
    assert d.snapshot["artifact_history"][-1]["source_refs"][0]["reviewed_by"] == "analyst"


def test_twenty_link_limit_and_partial_review():
    d = ArtifactSnapshot({}, "analyst")
    kind = "BUSINESS_FINDING"
    f = d.create(kind, {"problem": "Delay"})
    for n in range(1, 21):
        d.change_source(kind, f["id"], n, source={"page_number": n})
    with pytest.raises(WorkflowPolicyError):
        d.change_source(kind, f["id"], 21, source={"page_number": 21})
    d.decide(kind, f["id"], 21, "CONFIRM")
    ids = [link["link_id"] for link in f["source_refs"]]
    d.review_sources(kind, f["id"], 21, ids[:-1])
    assert f["support_status"] == "LINKED"
    d.review_sources(kind, f["id"], 21, ids[-1:])
    assert f["support_status"] == "REVIEWED"


def test_revised_finding_reopens_confirmed_recommendation():
    domain = ArtifactSnapshot({}, "analyst")
    finding = domain.create("BUSINESS_FINDING", {"problem": "Delay in correction"})
    domain.decide("BUSINESS_FINDING", finding["id"], 1, "CONFIRM")
    rec = domain.create("RECOMMENDATION", {
        "change": "Measure waiting separately", "finding_ids": [finding["id"]],
        "expected_benefit": "Clearer KPI", "tradeoff": "Requires tagged events",
    })
    domain.decide("RECOMMENDATION", rec["id"], 1, "CONFIRM")

    domain.edit("BUSINESS_FINDING", finding["id"], 1, {"problem": "Delay for one supplier"})
    assert rec["status"] == "DRAFT" and rec["revision"] == 2
    assert "confirmed_at" not in rec["provenance"]
    previous, = [e for e in domain.snapshot["artifact_history"] if e["id"] == rec["id"]]
    assert previous["status"] == "CONFIRMED" and previous["revision"] == 1
    assert rec["expected_benefit"] == "Clearer KPI"
    assert rec["tradeoff"] == "Requires tagged events"
    with pytest.raises(WorkflowConflict):
        domain.decide("RECOMMENDATION", rec["id"], 1, "CONFIRM")
    with pytest.raises(WorkflowPolicyError):
        domain.decide("RECOMMENDATION", rec["id"], 2, "CONFIRM")
    domain.decide("BUSINESS_FINDING", finding["id"], 2, "CONFIRM")
    assert rec["status"] == "DRAFT"
    domain.decide("RECOMMENDATION", rec["id"], 2, "CONFIRM")
    assert rec["status"] == "CONFIRMED"


def test_scope_proposal_requires_current_revision_and_keeps_source_history():
    from app.agent.trial_scope import save_scope_proposal

    domain = ArtifactSnapshot({}, "analyst")
    domain.put_scope("roles", "Operator registers the request.", 0)
    domain.decide("SCOPE", "roles", 1, "CONFIRM")
    card = {"id": "p1", "text": "Supervisor assigns the work.", "conflict": True,
            "resolution": None}
    turns = [{"id": "t1", "proposals": [card]}]
    stamp = {"state_version": 7}
    data = {"action": "APPROVE", "proposal_id": "p1", "text": None, "scope": {
        "field": "roles", "text": "Operator registers it. Supervisor assigns the work.",
        "expected_revision": 0, "conflict_resolved": True,
    }}
    with pytest.raises(WorkflowConflict):
        save_scope_proposal(domain, turns, data, stamp)
    assert card["resolution"] is None
    data["scope"].update(expected_revision=1, conflict_resolved=False)
    with pytest.raises(WorkflowPolicyError):
        save_scope_proposal(domain, turns, data, stamp)
    data["scope"]["conflict_resolved"] = True
    save_scope_proposal(domain, turns, data, stamp)
    current = domain.snapshot["scope"]["roles"]
    assert current["text"] == data["scope"]["text"]
    assert current["revision"] == 2 and current["status"] == "DRAFT"
    assert current["proposal_source"] == {"turn_id": "t1", "proposal_id": "p1"}
    assert domain.snapshot["artifact_history"][-1]["text"] == "Operator registers the request."
    assert card["resolution"]["scope_revision"] == 2
    assert "roles" not in confirmed_scope_facts(domain.snapshot)
