"""V4 source catalogue and bounded retrieval oracle."""
import json
from dataclasses import replace
from pathlib import Path

import pytest
from app.agent.errors import WorkflowPolicyError
from app.agent.evidence_first import (
    Fragment,
    build_pack,
    cite,
    read_manifest,
    set_attachment,
)

P, A = "p", "a"
DOC = {"document_id": "doc", "version_id": "v1", "checksum": "a"*64}
STAMP = {"actor": "analyst", "at": "now", "state_version": 2}


def test_attachment_history_is_not_a_source_approval():
    snapshot = set_attachment({}, P, A, DOC, True, STAMP)
    assert read_manifest(snapshot, P, A)["attachments"][0]["selected"]
    assert set_attachment(snapshot, P, A, DOC, True, STAMP) == snapshot
    detached = set_attachment(snapshot, P, A, DOC, False, {**STAMP, "state_version": 3})
    assert len(read_manifest(detached, P, A)["attachments"]) == 2
    assert not read_manifest(detached, P, A)["attachments"][-1]["selected"]
    assert not snapshot.get("memory_events")
    with pytest.raises(WorkflowPolicyError):
        read_manifest(snapshot, "foreign", A)


def test_dense_retrieval_oracle_and_determinism():
    fixture = json.loads(Path(
        "docs/evaluation/fixtures/evidence-f02-retrieval.json"
    ).read_text(encoding="utf-8"))
    fragments = [Fragment(P, A, "ANALYST_TURN", r["id"], "1", 1, "message", r["text"])
                 for r in fixture["sources"]]
    pack = build_pack(P, A, 3, "AS_IS_DRAFT", fixture["query"], fragments, [])
    assert pack == build_pack(P, A, 3, "AS_IS_DRAFT", fixture["query"], fragments[::-1], [])
    assert {e["source_id"] for e in pack["excerpts"]} >= set(fixture["expected"]["selected"])
    assert pack["coverage"]["omitted_units"] >= fixture["expected"]["omitted_min"]
    assert pack["coverage"]["semantic_complete"] is False
    assert pack["trust"] == "UNTRUSTED_EVIDENCE"
    assert len(json.dumps(pack["context"], ensure_ascii=False, separators=(",", ":"))) <= 12000
    assert len(pack["excerpts"]) <= 12


def test_exact_unicode_quote_and_forgery():
    fragment = Fragment(P, A, "ANALYST_TURN", "t", "1", 1, "message", "📦 Zażółć")
    pack = build_pack(P, A, 2, "AS_IS_DRAFT", "zwrot", [fragment], [])
    excerpt, = pack["excerpts"]
    assert cite(pack, excerpt["excerpt_id"], 2, 6)["quote"] == "Zażółć"
    for args in (("foreign", 0, 1), (excerpt["excerpt_id"], -1, 1),
                 (excerpt["excerpt_id"], 0, 100), (excerpt["excerpt_id"], True, 1)):
        with pytest.raises(WorkflowPolicyError):
            cite(pack, *args)
    pack["excerpts"][0]["text"] = "forged"
    with pytest.raises(WorkflowPolicyError):
        cite(pack, excerpt["excerpt_id"], 0, 1)


def test_scope_and_mandatory_context_fail_closed():
    fragment = Fragment(P, A, "ANALYST_TURN", "t", "1", 1, "message", "tekst")
    with pytest.raises(WorkflowPolicyError):
        build_pack(P, A, 2, "AS_IS_DRAFT", "", [replace(fragment, project_id="other")], [])
    with pytest.raises(WorkflowPolicyError):
        build_pack(P, A, 2, "AS_IS_DRAFT", "", [fragment], [{"text": "x"*12000}])
    with pytest.raises(WorkflowPolicyError):
        build_pack(P, A, 2, "AS_IS_DRAFT", "", [replace(fragment, text="\ud800")], [])


def test_unknown_schema_and_stale_sources():
    with pytest.raises(WorkflowPolicyError):
        read_manifest({"evidence_first": {"schema_version": 2}}, P, A)
    old = Fragment(P, A, "DOCUMENT_FRAGMENT", "d", "v1", 1, "page", "tekst",
                   checksum="a"*64, current=False)
    pack = build_pack(P, A, 2, "AS_IS_DRAFT", "", [old], [])
    assert pack["excerpts"] == []
    assert pack["coverage"]["unavailable_units"] == 1


def test_capacity_rejection_preserves_manifest(monkeypatch):
    from app.agent import evidence_first

    snapshot = set_attachment({}, P, A, DOC, True, STAMP)
    monkeypatch.setattr(evidence_first, "MAX_ATTACHMENTS", 1)
    with pytest.raises(WorkflowPolicyError):
        set_attachment(snapshot, P, A, {**DOC, "document_id": "other"}, True,
                       {**STAMP, "state_version": 3})
    assert len(read_manifest(snapshot, P, A)["attachments"]) == 1
    monkeypatch.setattr(evidence_first, "MAX_SNAPSHOT_BYTES", 1)
    with pytest.raises(WorkflowPolicyError):
        set_attachment({}, P, A, DOC, True, STAMP)


def test_partial_fragment_has_exact_omitted_ranges(monkeypatch):
    from app.agent import evidence_first

    monkeypatch.setattr(evidence_first, "MAX_EXCERPTS", 1)
    fragment = Fragment(P, A, "ANALYST_TURN", "t", "1", 1, "message",
                        "📦" + "x"*799 + "koniec")
    pack = build_pack(P, A, 2, "AS_IS_DRAFT", "", [fragment], [])
    excerpt, = pack["excerpts"]
    assert excerpt["excerpt_length"] == 800
    assert pack["omitted"] == [{"occurrence_id": excerpt["occurrence_id"],
                                "offset": 800, "length": 6}]
    assert pack["coverage"]["omitted_units"] == 1
    assert pack["context"]["coverage"]["semantic_complete"] is False


def test_full_catalogue_boundary_and_combining_offsets():
    from app.agent import evidence_first

    snapshot = {}
    for i in range(evidence_first.MAX_ATTACHMENTS):
        snapshot = set_attachment(
            snapshot, P, A, {**DOC, "document_id": f"doc-{i}"}, True,
            {**STAMP, "state_version": i+2},
        )
    assert len(evidence_first.active_attachments(read_manifest(snapshot, P, A))) == 32
    with pytest.raises(WorkflowPolicyError):
        set_attachment(snapshot, P, A, {**DOC, "document_id": "extra"}, True,
                       {**STAMP, "state_version": 34})
    fragments = [Fragment(P, A, "ANALYST_TURN", f"t{i}", "1", 1, "message", "x")
                 for i in range(evidence_first.MAX_FRAGMENTS)]
    pack = build_pack(P, A, 3, "AS_IS_DRAFT", "", fragments, [])
    assert pack["coverage"]["source_units"] == 5000
    assert pack["coverage"]["selected_excerpts"] <= 12
    assert pack["coverage"]["omitted_units"] >= 4988
    with pytest.raises(WorkflowPolicyError):
        build_pack(P, A, 3, "AS_IS_DRAFT", "", [*fragments, fragments[0]], [])
    with pytest.raises(WorkflowPolicyError):
        evidence_first.check_size({"blob": "x"*evidence_first.MAX_SNAPSHOT_BYTES})
    text = "📦 e\u0301, źródło"
    pack = build_pack(P, A, 3, "AS_IS_DRAFT", "", [
        Fragment(P, A, "ANALYST_TURN", "unicode", "1", 1, "message", text),
    ], [])
    assert cite(pack, pack["excerpts"][0]["excerpt_id"], 2, 2)["quote"] == "e\u0301"
