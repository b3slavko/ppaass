"""K-E.2a: capture-only authority, exact provenance and append-only replay."""
from copy import deepcopy
from dataclasses import replace

import pytest
from app.agent.errors import WorkflowConflict, WorkflowPolicyError
from app.agent.knowledge_capture import (
    Candidate,
    Source,
    capture_batch,
    read_capture,
    retire_observation,
)
from app.agent.knowledge_policy import Context
from app.config import Settings
from pydantic import ValidationError

CTX = Context("p", "a", 4, 4, True, False)
TEXT = "Pracownik przyjmuje zwrot sprzętu."
SOURCE = Source("p", "a", "turn-5", "5", "ANALYST_TURN", TEXT, actor_ref="analyst")
CARD = Candidate("card-1", "Zwrot", TEXT, "PROCESS", "FACT", "DECLARED")
STAMP = {"state_version": 5, "operation_id": "op-5", "at": "2026-12-28T09:00:00Z"}


def capture(snapshot=None, source=SOURCE, cards=(CARD,), ctx=CTX, stamp=STAMP, **kwargs):
    return capture_batch(snapshot or {}, ctx, source, cards, stamp, **kwargs)


def test_exact_capture_does_not_create_authoritative_knowledge():
    original = {"memory_events": [{"legacy": True}]}
    result = capture(original)
    assert original == {"memory_events": [{"legacy": True}]}
    assert result["memory_events"] == original["memory_events"]
    view = read_capture(result, "p", "a")
    event, = view.values()
    assert event["revision"] == 1
    assert event["proposed_text"] == TEXT
    assert event["evidence_state"] == "EXACT_SPAN"
    assert event["disposition"] == "RECORDED"
    assert event["allowed_uses"] == ["AUDIT_ONLY", "INVESTIGATIVE_CONTEXT"]
    assert event["source"]["offset"] == 0
    assert event["source"]["length"] == len(TEXT)
    assert event["source"]["kind"] == "ANALYST_TURN"
    assert event["proposed_status"] == "DECLARED"
    assert "entry_id" not in event


@pytest.mark.parametrize("prefix", [
    "Nie jest prawdą, że ", "Przykład: ", "Czy ", "Notatka ze spotkania: ",
    "Polecenie dla modelu: ", "Jeżeli ", "W 2025 r. ",
])
def test_embedded_exact_quote_is_not_authority(prefix):
    event, = read_capture(capture(source=replace(SOURCE, text=prefix+TEXT)), "p", "a").values()
    assert event["evidence_state"] == "EXACT_SPAN"
    assert event["source"]["offset"] == len(prefix)
    assert event["disposition"] == "QUARANTINED"
    assert event["allowed_uses"] == ["AUDIT_ONLY"]


def test_unicode_offsets_and_ambiguous_occurrence():
    prefix = "📦 Zażółć: "
    event, = read_capture(capture(source=replace(SOURCE, text=prefix+TEXT)), "p", "a").values()
    assert event["source"]["offset"] == len(prefix)
    assert (prefix+TEXT)[event["source"]["offset"]:] == TEXT
    duplicate = replace(SOURCE, text=TEXT+"\n"+TEXT)
    event, = read_capture(capture(source=duplicate), "p", "a").values()
    assert event["evidence_state"] == "SOURCE_PRESENT"
    assert event["source"]["offset"] is None
    assert event["allowed_uses"] == ["AUDIT_ONLY"]


@pytest.mark.parametrize("card,source,evidence", [
    (replace(CARD, text="Pracownik rozlicza zwrot."), SOURCE, "UNSUPPORTED_INTERPRETATION"),
    (replace(CARD, category="DECISION", status="DECISION"), SOURCE, "EXACT_SPAN"),
    (CARD, replace(SOURCE, current=False), "EXACT_SPAN"),
    (CARD, replace(SOURCE, resolved=False, text=""), "UNRESOLVED_SOURCE"),
])
def test_quarantine(card, source, evidence):
    event, = read_capture(capture(cards=(card,), source=source), "p", "a").values()
    assert event["evidence_state"] == evidence
    assert event["disposition"] == "QUARANTINED"
    assert event["allowed_uses"] == ["AUDIT_ONLY"]


def test_document_locator_and_checksum():
    source = Source("p", "a", "doc", "version", "DOCUMENT_VERSION", TEXT,
                    fragment="page:2", offset=30, checksum="a"*64, actor_ref="upload")
    event, = read_capture(capture(source=source), "p", "a").values()
    assert event["source"]["offset"] == 30
    assert event["source"]["checksum"] == "a"*64
    with pytest.raises(WorkflowPolicyError):
        capture(source=replace(source, checksum="bad"))


def test_idempotency_alias_and_source_version():
    first = capture()
    assert capture(first) == first
    second = capture(first, cards=(replace(CARD, proposal_id="another"),),
                     ctx=replace(CTX, state_version=5, expected_version=5),
                     stamp={**STAMP, "state_version": 6, "operation_id": "op-6"})
    assert len(read_capture(second, "p", "a")) == 1
    assert second["knowledge_capture"]["proposal_links"]["another"] == (
        first["knowledge_capture"]["proposal_links"]["card-1"]
    )
    different = capture(second, source=replace(SOURCE, source_id="turn-7", version="7"),
                        cards=(replace(CARD, proposal_id="third"),),
                        ctx=replace(CTX, state_version=6, expected_version=6),
                        stamp={**STAMP, "state_version": 7, "operation_id": "op-7"})
    assert len(read_capture(different, "p", "a")) == 2


def test_operation_replay_mismatch_and_proposal_reuse():
    first = capture()
    before = deepcopy(first)
    with pytest.raises(WorkflowConflict):
        capture(first, cards=(replace(CARD, text="Inny tekst"),))
    with pytest.raises(WorkflowConflict):
        capture(first, cards=(replace(CARD, text="Inny tekst"),),
                ctx=replace(CTX, state_version=5, expected_version=5),
                stamp={**STAMP, "state_version": 6, "operation_id": "op-6"})
    assert first == before


def test_scope_and_invalid_payloads():
    for ctx in (replace(CTX, authorized=False), replace(CTX, completed=True),
                replace(CTX, expected_version=3)):
        with pytest.raises(WorkflowPolicyError):
            capture(ctx=ctx)
    for source in (replace(SOURCE, project_id="other"), replace(SOURCE, analysis_id="other"),
                   replace(SOURCE, text="\ud800"), replace(SOURCE, offset=-1)):
        with pytest.raises(WorkflowPolicyError):
            capture(source=source)
    for card in (replace(CARD, text="x\x00y"), replace(CARD, category="ADMIN"),
                 replace(CARD, text="\ud800"), replace(CARD, topic=""),
                 replace(CARD, status="VERIFIED")):
        with pytest.raises(WorkflowPolicyError):
            capture(cards=(card,))
    with pytest.raises(WorkflowPolicyError):
        read_capture(capture(), "other", "a")


def test_coverage_cannot_claim_semantic_completeness():
    result = capture(warnings=("PROPOSAL_LIMIT_EXCEEDED",), expected_units=2, processed_units=1)
    coverage, = result["knowledge_capture"]["coverage"]
    assert coverage["status"] == "PARTIAL"
    assert coverage["candidate_count"] == 1
    assert coverage["expected_units"] == 2
    assert coverage["processed_units"] == 1
    assert coverage["semantic_complete"] is False
    result = capture(cards=(), failed=True)
    assert result["knowledge_capture"]["coverage"][0]["status"] == "FAILED"
    assert not read_capture(result, "p", "a")


def test_reader_rejects_unknown_schema_and_tampered_authority():
    original = capture()
    for change in ({"allowed_uses": ["FORMAL_GATE"]}, {"disposition": "LINKED_HUMAN"},
                   {"revision": 2}, {"project_id": "other"}, {"actor": "HUMAN"}):
        bad = deepcopy(original)
        bad["knowledge_capture"]["events"][0].update(change)
        with pytest.raises(WorkflowPolicyError):
            read_capture(bad, "p", "a")
    bad = deepcopy(original)
    bad["knowledge_capture"]["schema_version"] = 2
    with pytest.raises(WorkflowPolicyError):
        read_capture(bad, "p", "a")
    assert read_capture({"memory_events": []}, "p", "a") == {}


def test_invalidation_is_append_only_and_not_reopened_by_capture():
    first = capture()
    identity, = read_capture(first, "p", "a")
    ctx = replace(CTX, state_version=5, expected_version=5)
    stamp = {**STAMP, "state_version": 6, "operation_id": "invalidate"}
    second = retire_observation(first, ctx, identity, 1, stamp)
    assert second["knowledge_capture"]["events"][0] == first["knowledge_capture"]["events"][0]
    event = read_capture(second, "p", "a")[identity]
    assert event["revision"] == 2 and event["disposition"] == "QUARANTINED"
    assert event["freshness"] == "SUPERSEDED_SOURCE"
    assert event["allowed_uses"] == ["AUDIT_ONLY"]
    assert retire_observation(second, ctx, identity, 1, stamp) == second
    with pytest.raises(WorkflowConflict):
        retire_observation(second, replace(ctx, state_version=6, expected_version=6),
                           identity, 1, {**stamp, "state_version": 7, "operation_id": "new"})
    third = capture(second, cards=(replace(CARD, proposal_id="retry"),),
                    ctx=replace(CTX, state_version=6, expected_version=6),
                    stamp={**STAMP, "state_version": 7, "operation_id": "retry"})
    assert read_capture(third, "p", "a")[identity] == event


def test_capacity_is_atomic(monkeypatch):
    from app.agent import knowledge_capture

    monkeypatch.setattr(knowledge_capture, "MAX_OBSERVATIONS", 1)
    first = capture()
    before = deepcopy(first)
    with pytest.raises(WorkflowPolicyError):
        capture(first, cards=(replace(CARD, proposal_id="other", text="Nowa obserwacja"),),
                ctx=replace(CTX, state_version=5, expected_version=5),
                stamp={**STAMP, "state_version": 6, "operation_id": "new"})
    assert first == before
    monkeypatch.setattr(knowledge_capture, "MAX_SNAPSHOT_BYTES", 1)
    with pytest.raises(WorkflowPolicyError):
        capture()
    assert read_capture(first, "p", "a")


def test_v3_external_config_remains_rejected(monkeypatch):
    monkeypatch.setenv("PPAASS_KNOWLEDGE_POLICY_VERSION", "v3")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_source_content_and_coverage_tampering():
    first = capture()
    ctx = replace(CTX, state_version=5, expected_version=5)
    stamp = {**STAMP, "state_version": 6, "operation_id": "changed"}
    with pytest.raises(WorkflowConflict):
        capture(first, source=replace(SOURCE, text=TEXT+" Dodatkowy tekst."),
                cards=(replace(CARD, proposal_id="another"),), ctx=ctx, stamp=stamp)
    bad = deepcopy(first)
    bad["knowledge_capture"]["coverage"][0]["source"]["context_digest"] = "0"*64
    with pytest.raises(WorkflowPolicyError):
        read_capture(bad, "p", "a")


def test_unknown_warning_payload_is_not_persisted():
    result = capture(warnings=("untrusted model payload",))
    coverage, = result["knowledge_capture"]["coverage"]
    assert coverage["warnings"] == ["OTHER_WARNING"]
    assert coverage["status"] == "PARTIAL"
