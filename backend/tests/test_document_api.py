import json
import os
from dataclasses import replace
from io import BytesIO

import pytest
from app.agent.api import get_session as agent_session
from app.agent.errors import WorkflowPolicyError
from app.agent.ports import FakeQualityGatewayAdapter
from app.agent.tools import ToolDescriptor, ToolRegistry
from app.ai.gateway import AIError, AIResult, OpenAICompatibleAdapter
from app.auth.context import RequestContext
from app.config import settings
from app.documents.api import get_session
from app.documents.models import DocumentBase
from app.main import app
from app.quality.rules import DeterministicRuleEvaluator
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

client = TestClient(app)
HEADERS = {"X-Analyst-ID": "analyst-local", "X-Project-ID": "project-local"}


def make_pdf(text: str = "Synthetic evidence") -> bytes:
    writer = PdfWriter()
    page = writer.add_blank_page(width=612, height=792)
    font = DictionaryObject({
        NameObject("/Type"): NameObject("/Font"),
        NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica"),
    })
    page[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})
    })
    stream = DecodedStreamObject()
    stream.set_data(f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode())
    page[NameObject("/Contents")] = writer._add_object(stream)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


@pytest.fixture
def document_api(tmp_path, monkeypatch):
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "manifest.json").write_text(
        json.dumps({"files": ["approved.pdf"]}), encoding="utf-8"
    )
    (corpus / "approved.pdf").write_bytes(make_pdf())
    monkeypatch.setenv("PPAASS_PDF_CORPUS_DIR", str(corpus))
    monkeypatch.setenv("PPAASS_DOCUMENT_STORAGE_DIR", str(tmp_path / "storage"))

    from app.config import settings

    monkeypatch.setattr(settings, "pdf_corpus_dir", str(corpus))
    monkeypatch.setattr(settings, "document_storage_dir", str(tmp_path / "storage"))

    postgres_url = os.getenv("PPAASS_TEST_POSTGRES_URL")
    if postgres_url:
        engine = create_engine(postgres_url, poolclass=StaticPool)
        # The CI database is disposable and already migrated by Alembic.
        assert engine.dialect.name == "postgresql"
        assert engine.url.database == "ppaass_test"
        with engine.begin() as connection:
            connection.exec_driver_sql(
                "TRUNCATE agent_workflow_operations, agent_workflows, "
                "document_versions, documents"
            )
    else:
        engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        DocumentBase.metadata.create_all(engine)

    def override_session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[agent_session] = override_session
    yield
    app.dependency_overrides.pop(agent_session, None)
    app.dependency_overrides.pop(get_session, None)
    engine.dispose()


def test_ingest_and_resolve_approved_pdf_page(document_api):
    ingested = client.post(
        "/api/v1/projects/project-local/documents/ingest",
        headers=HEADERS,
        json={"filename": "approved.pdf"},
    )
    assert ingested.status_code == 200
    payload = ingested.json()
    assert payload["project_id"] == "project-local"
    assert payload["page_count"] == 1
    assert payload["evidence_refs"][0]["page_number"] == 1

    resolved = client.get(
        f"/api/v1/projects/project-local/documents/{payload['document_id']}"
        f"/versions/{payload['version_id']}/pages/1",
        headers=HEADERS,
    )
    assert resolved.status_code == 200
    assert resolved.json()["trust"] == "UNTRUSTED_EVIDENCE"
    assert "Synthetic evidence" in resolved.json()["text"]
    assert resolved.json()["checksum_sha256"] == payload["checksum_sha256"]


def test_ingest_is_idempotent_for_same_project_and_pdf(document_api):
    url = "/api/v1/projects/project-local/documents/ingest"
    first = client.post(url, headers=HEADERS, json={"filename": "approved.pdf"})
    second = client.post(url, headers=HEADERS, json={"filename": "approved.pdf"})
    assert first.status_code == second.status_code == 200
    assert first.json()["document_id"] == second.json()["document_id"]
    assert first.json()["version_id"] == second.json()["version_id"]
    assert second.json()["idempotent"] is True


def test_ingest_rejects_files_not_in_approved_manifest(document_api):
    response = client.post(
        "/api/v1/projects/project-local/documents/ingest",
        headers=HEADERS,
        json={"filename": "../secret.pdf"},
    )
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "INVALID_DOCUMENT"


def test_document_api_enforces_project_scope(document_api):
    response = client.post(
        "/api/v1/projects/other-project/documents/ingest",
        headers=HEADERS,
        json={"filename": "approved.pdf"},
    )
    assert response.status_code == 403


def test_document_api_requires_analyst_context(document_api):
    response = client.post(
        "/api/v1/projects/project-local/documents/ingest",
        json={"filename": "approved.pdf"},
    )
    assert response.status_code == 401


def test_document_api_openapi_declares_ingestion_contract():
    schema = app.openapi()
    operation = schema["paths"][
        "/api/v1/projects/{project_id}/documents/ingest"
    ]["post"]
    assert operation["requestBody"]["content"]["application/json"]["schema"][
        "$ref"
    ].endswith("/IngestCorpusDocumentRequest")


ANALYSES = "/api/v1/projects/project-local/analyses"


def submit_checkpoint(url, record, operation, text, **extra):
    checkpoint = next(
        c for c in record["snapshot"]["checkpoints"] if c["status"] == "PENDING"
    )
    return client.post(
        url + "/responses", headers=HEADERS,
        json={
            "expected_version": record["state_version"],
            "operation_id": operation,
            "checkpoint_id": checkpoint["id"],
            "response": text,
            "decision": "ACCEPT",
            **extra,
        },
    )


def start_workflow():
    response = client.post(ANALYSES, headers=HEADERS, json={"analysis_id": "integration"})
    assert response.status_code == 200
    record = response.json()
    return ANALYSES + "/" + record["workflow_id"], record


def test_pdf_to_quality_workflow(document_api):
    response = client.post(
        "/api/v1/projects/project-local/documents/ingest",
        headers=HEADERS, json={"filename": "approved.pdf"},
    )
    assert response.status_code == 200
    pdf = response.json()
    url, initial = start_workflow()
    page = {
        "document_id": pdf["document_id"],
        "version_id": pdf["version_id"],
        "page_number": 1,
    }
    invalid = submit_checkpoint(
        url, initial, "bad-page", "Scope",
        evidence_pages=[{**page, "page_number": 999}],
    )
    assert invalid.status_code in {404, 422}
    assert client.get(url, headers=HEADERS).json() == initial
    response = submit_checkpoint(
        url, initial, "scope", "Synthetic process scope", evidence_pages=[page],
    )
    assert response.status_code == 200
    review = response.json()
    snapshot = review["snapshot"]
    assert snapshot["confirmed_facts"] == []
    assert snapshot["candidate_suggestions"]
    assert snapshot["ai_provenance"]["trusted"] is False
    assert snapshot["evidence_refs"] == [{
        "source_id": pdf["document_id"],
        "source_version": pdf["version_id"],
        "page_number": 1,
        "checksum_sha256": pdf["checksum_sha256"],
        "location": "Page 1",
        "trust": "UNTRUSTED_EVIDENCE",
    }]
    response = submit_checkpoint(url, review, "confirm", "Analyst confirmed scope")
    assert response.status_code == 200
    ready = response.json()
    assessment = ready["snapshot"]["quality_assessment"]
    assert assessment["provider"] == "fake"
    assert assessment["model"] == "fixture-v1"
    assert assessment["prompt_version"] == "quality-review-v2"
    assert assessment["schema_version"] == "quality-findings-v1"
    assert assessment["findings"][0]["verification_status"] == "UNVERIFIED_CANDIDATE"
    assert assessment["findings"][0]["description"] == (
        "Sprawdź, kto odpowiada za zatwierdzenie procesu."
    )
    assert assessment["findings"][0]["rationale"] == (
        "Przykładowa uwaga do weryfikacji przez analityka."
    )
    assert ready["snapshot"]["quality_gate"]["reason"] == "INSUFFICIENT_EVIDENCE"
    fact = ready["snapshot"]["confirmed_facts"][0]
    edit_url = url + "/process-facts/" + fact["fact_id"]
    edit = {
        "expected_version": ready["state_version"],
        "operation_id": "edit",
        "text": "Revised scope",
    }
    response = client.patch(edit_url, headers=HEADERS, json=edit)
    assert response.status_code == 200
    edited = response.json()
    revised = edited["snapshot"]["confirmed_facts"][0]
    assert revised["text"] == "Revised scope"
    assert revised["revision_history"][0]["text"] == fact["text"]
    assert client.patch(edit_url, headers=HEADERS, json=edit).json() == edited
    assert client.patch(
        edit_url, headers=HEADERS, json={**edit, "operation_id": "stale"},
    ).status_code == 409
    finding = edited["snapshot"]["quality_assessment"]["findings"][0]
    response = client.post(
        url + "/findings/" + finding["finding_id"] + "/CONFIRM",
        headers=HEADERS,
        json={"expected_version": edited["state_version"], "operation_id": "finding"},
    )
    assert response.status_code == 200
    confirmed = response.json()
    assert confirmed["snapshot"]["quality_assessment"]["findings"][0]["disposition"] == (
        "CONFIRM"
    )
    assert confirmed["snapshot"]["quality_gate"]["reason"] == "INSUFFICIENT_EVIDENCE"
    assert client.post(
        url + "/complete", headers=HEADERS,
        json={"expected_version": confirmed["state_version"], "operation_id": "complete"},
    ).status_code == 422
    assert client.get(url, headers=HEADERS).json() == confirmed
    assert client.get(url).status_code == 401
    assert client.get(url.replace("project-local", "other-project"), headers=HEADERS
                      ).status_code == 403


def test_invalid_model_output_does_not_commit_checkpoint(document_api, monkeypatch):
    url, initial = start_workflow()
    response = submit_checkpoint(url, initial, "scope", "Synthetic scope")
    assert response.status_code == 200
    review = response.json()
    original = FakeQualityGatewayAdapter.complete

    def malformed(self, task, system, user):
        return replace(original(self, task, system, user), content="not JSON")

    monkeypatch.setattr(FakeQualityGatewayAdapter, "complete", malformed)
    failed = submit_checkpoint(url, review, "confirm", "Confirmed scope")
    assert failed.status_code == 502
    assert failed.json()["error"]["code"] == "AI_INVALID_PROVIDER_OUTPUT"
    assert client.get(url, headers=HEADERS).json() == review
    monkeypatch.setattr(FakeQualityGatewayAdapter, "complete", original)
    assert submit_checkpoint(url, review, "confirm", "Confirmed scope").status_code == 200


@pytest.mark.parametrize(
    ("facts", "reason", "allowed"),
    [
        ({"trigger": "request", "outcome": "closed", "roles": ["agent"],
          "scope": "support"}, "NO_FORMAL_BLOCKERS", True),
        ({"trigger": False}, "MANDATORY_RULE_FAILED", False),
        ({}, "INSUFFICIENT_EVIDENCE", False),
    ],
)
def test_formal_gate_matrix(document_api, monkeypatch, facts, reason, allowed):
    # Supply validated structured facts at the evaluator boundary only.
    # The prototype prose workflow intentionally supplies no structured facts.
    original = DeterministicRuleEvaluator.evaluate

    def evaluate(self, ignored, rules):
        return original(self, facts, rules)

    monkeypatch.setattr(DeterministicRuleEvaluator, "evaluate", evaluate)
    url, initial = start_workflow()
    review = submit_checkpoint(url, initial, "scope", "Scope").json()
    response = submit_checkpoint(url, review, "confirm", "Confirmed")
    assert response.status_code == 200
    ready = response.json()
    gate = ready["snapshot"]["quality_gate"]
    assert gate["reason"] == reason
    assert gate["allowed"] is allowed
    finding = ready["snapshot"]["quality_assessment"]["findings"][0]
    if allowed:
        response = client.post(
            url + "/findings/" + finding["finding_id"] + "/CONFIRM",
            headers=HEADERS,
            json={"expected_version": ready["state_version"], "operation_id": "block"},
        )
        assert response.status_code == 200
        blocked = response.json()
        assert blocked["snapshot"]["quality_gate"]["reason"] == "ANALYST_CONFIRMED_BLOCKER"
        assert client.post(
            url + "/complete", headers=HEADERS,
            json={"expected_version": blocked["state_version"], "operation_id": "deny"},
        ).status_code == 422
        response = client.post(
            url + "/findings/" + finding["finding_id"] + "/DISMISS",
            headers=HEADERS,
            json={"expected_version": blocked["state_version"], "operation_id": "dismiss"},
        )
        assert response.status_code == 200
        ready = response.json()
    response = client.post(
        url + "/complete", headers=HEADERS,
        json={"expected_version": ready["state_version"], "operation_id": "finish"},
    )
    assert response.status_code == (200 if allowed else 422)
    persisted = client.get(url, headers=HEADERS).json()
    if allowed:
        assert persisted["status"] == "COMPLETED"
        assert persisted == response.json()
    else:
        assert persisted == ready


def test_tool_denial_never_invokes_handler():
    registry = ToolRegistry()
    calls = []
    registry.register(ToolDescriptor("write", "v1", True, True), calls.append)
    context = RequestContext("analyst-local", "project-local", "integration")
    for tool, project, approved in [
        ("unknown", "project-local", True),
        ("write", "other-project", True),
        ("write", "project-local", False),
    ]:
        with pytest.raises(WorkflowPolicyError):
            registry.execute(tool, {"value": "synthetic"}, context, project, approved)
    assert calls == []
    registry.execute("write", {"value": "synthetic"}, context, "project-local", True)
    assert calls == [{"value": "synthetic"}]


def test_live_workflow_routes_both_tasks(document_api, monkeypatch):
    for key, value in {"ai_mode": "live", "ai_live_authorized": True,
                       "ai_data_class": "synthetic", "openai_api_key": "test",
                       "ai_coach_model": "gpt-4.1-mini",
                       "ai_quality_model": "gpt-4.1"}.items():
        monkeypatch.setattr(settings, key, value)
    calls = []

    def complete(self, task, system, user):
        calls.append(task.task_type)
        coach = task.task_type == "COACH"
        content = '{"question":"Who approves?","proposals":[]}' if coach else '{"findings":[]}'
        return AIResult(content, task.provider, task.model,
                        "coach-v1" if coach else "quality-review-v1",
                        "coach-output-v1" if coach else "quality-findings-v1",
                        "test-request", 1, {})

    monkeypatch.setattr(OpenAICompatibleAdapter, "complete", complete)
    url, initial = start_workflow()
    review = submit_checkpoint(url, initial, "scope", "Synthetic scope").json()
    assert review["snapshot"]["ai_provenance"]["provider"] == "openai"
    response = submit_checkpoint(url, review, "confirm", "Confirmed scope")
    assert response.status_code == 200
    assert response.json()["snapshot"]["quality_assessment"]["model"] == "gpt-4.1"
    assert calls == ["COACH", "QUALITY_REVIEW"]


def test_live_failure_does_not_fallback(document_api, monkeypatch):
    for key, value in {"ai_mode": "live", "ai_live_authorized": True,
                       "ai_data_class": "synthetic", "openai_api_key": "test"}.items():
        monkeypatch.setattr(settings, key, value)

    def fail(self, task, system, user):
        raise AIError("AI_UNKNOWN_OUTCOME", "Provider timeout")

    monkeypatch.setattr(OpenAICompatibleAdapter, "complete", fail)
    url, initial = start_workflow()
    response = submit_checkpoint(url, initial, "scope", "Synthetic scope")
    assert response.status_code == 504
    assert client.get(url, headers=HEADERS).json() == initial


def test_catalogue_and_source_link_integrity(document_api):
    documents = "/api/v1/projects/project-local/documents"
    pdf = client.post(documents + "/ingest", headers=HEADERS,
                      json={"filename": "approved.pdf"}).json()
    catalogue = client.get(documents, headers=HEADERS)
    assert catalogue.status_code == 200
    assert catalogue.json()[0]["filename"] == "approved.pdf"
    assert catalogue.json()[0]["versions"][0]["version_id"] == pdf["version_id"]
    denied = client.get(documents.replace("project-local", "other"), headers=HEADERS)
    assert denied.status_code == 403
    url, _ = start_workflow()
    created = client.post(url + "/artifacts", headers=HEADERS, json={
        "expected_version": 1, "operation_id": "finding", "kind": "BUSINESS_FINDING",
        "data": {"problem": "Delay"},
    })
    assert created.status_code == 200
    record = created.json()
    finding = record["snapshot"]["business_findings"][0]
    endpoint = url + "/artifacts/BUSINESS_FINDING/" + finding["id"] + "/sources"
    payload = {"expected_version": 2, "expected_revision": 1, "operation_id": "link",
               "document_id": pdf["document_id"], "version_id": pdf["version_id"],
               "page_number": 1}
    invalid = client.post(endpoint, headers=HEADERS, json={**payload, "page_number": 999})
    assert invalid.status_code in {404, 422}
    assert client.get(url, headers=HEADERS).json() == record
    linked = client.post(endpoint, headers=HEADERS, json=payload)
    assert linked.status_code == 200
    link = linked.json()["snapshot"]["business_findings"][0]["source_refs"][0]
    assert link["checksum_sha256"] == pdf["checksum_sha256"]
    assert client.post(endpoint, headers=HEADERS, json=payload).json() == linked.json()
    assert client.post(endpoint, headers=HEADERS, json={
        **payload, "page_number": 2,
    }).status_code == 409
    decision = {"expected_version": 3, "expected_revision": 2, "operation_id": "review",
                "decision": "CONFIRM", "reviewed_link_ids": [link["link_id"]]}
    decision_url = endpoint.removesuffix("/sources") + "/decision"
    for ids in [["bogus"], [link["link_id"]] * 2]:
        assert client.post(decision_url, headers=HEADERS, json={
            **decision, "reviewed_link_ids": ids,
        }).status_code == 422
    reviewed = client.post(decision_url, headers=HEADERS, json=decision)
    assert reviewed.json()["snapshot"]["business_findings"][0]["support_status"] == "REVIEWED"
    delete = {"operation_id": "remove", "expected_version": 4,
              "expected_revision": 2, "reason": "Not relevant"}
    target = endpoint + "/" + link["link_id"]
    removed = client.request("DELETE", target, headers=HEADERS, json=delete)
    assert removed.status_code == 200
    assert client.request("DELETE", target, headers=HEADERS, json=delete).json() == removed.json()
    snapshot = client.get(url, headers=HEADERS).json()["snapshot"]
    assert snapshot["business_findings"][0]["support_status"] == "UNSUPPORTED"
    assert snapshot["artifact_history"][-1]["support_status"] == "REVIEWED"


def test_withdrawal_preserves_history_and_blocks_new_links(document_api, tmp_path):
    docs = "/api/v1/projects/project-local/documents"
    pdf = client.post(docs + "/ingest", headers=HEADERS, json={"filename": "approved.pdf"}).json()
    url, _ = start_workflow()
    kind = "BUSINESS_FINDING"
    for i in range(2):
        result = client.post(url + "/artifacts", headers=HEADERS, json={
            "expected_version": i + 1, "operation_id": f"create{i}", "kind": kind,
            "data": {"problem": f"Delay {i}"},
        }).json()
    first, second = [url + "/artifacts/" + kind + "/" + f["id"] + "/sources"
                     for f in result["snapshot"]["business_findings"]]
    body = {"operation_id": "link", "expected_version": 3, "expected_revision": 1,
            "document_id": pdf["document_id"], "version_id": pdf["version_id"], "page_number": 1}
    saved = client.post(first, headers=HEADERS, json=body)
    assert saved.status_code == 200
    (tmp_path / "corpus" / "manifest.json").write_text('{"files":[]}')
    assert client.get(docs, headers=HEADERS).json() == []
    assert client.post(first, headers=HEADERS, json=body).json() == saved.json()
    denied = client.post(second, headers=HEADERS, json={
        **body, "operation_id": "new", "expected_version": 4,
    })
    assert denied.status_code == 404
    assert client.get(url, headers=HEADERS).json() == saved.json()


def test_source_commands_return_typed_workflow():
    for path, methods in app.openapi()["paths"].items():
        if "/sources" in path or path.endswith("/{item_id}/decision"):
            for op in methods.values():
                schema = op["responses"]["200"]["content"]["application/json"]["schema"]
                assert schema["$ref"].endswith("/WorkflowResponse")


def test_legacy_decision_fingerprint(document_api):
    from app.agent.repository import WorkflowRepository

    url, record = start_workflow()
    kind = "BUSINESS_FINDING"
    created = client.post(url + "/artifacts", headers=HEADERS, json={
        "expected_version": 1, "operation_id": "create", "kind": kind,
        "data": {"problem": "Delay"},
    }).json()
    item = created["snapshot"]["business_findings"][0]["id"]
    endpoint = f"{url}/artifacts/{kind}/{item}/decision"
    body = {"operation_id": "confirm", "expected_version": 2, "expected_revision": 1,
            "decision": "CONFIRM"}
    confirmed = client.post(endpoint, headers=HEADERS, json=body)
    assert confirmed.status_code == 200
    legacy = {"command": "decide", "expected_version": 2, "data": {
        "kind": kind, "id": item, "revision": 1, "decision": "CONFIRM", "reason": None,
    }}
    sessions = app.dependency_overrides[agent_session]()
    with next(sessions) as session:
        repo = WorkflowRepository(session)
        op = repo.find_operation(record["workflow_id"], "confirm")
        assert op.request_fingerprint == repo.fingerprint(legacy)
    assert client.post(endpoint, headers=HEADERS, json={
        **body, "reviewed_link_ids": [],
    }).json() == confirmed.json()


def test_link_scope_and_integrity(document_api, tmp_path):
    from app.documents.service import PdfDocumentService

    docs = "/api/v1/projects/project-local/documents"
    sessions = app.dependency_overrides[get_session]()
    with next(sessions) as session:
        other = PdfDocumentService.from_config(session).ingest_corpus_file("other", "approved.pdf")
    assert client.get(docs, headers=HEADERS).json() == []
    pdf = client.post(docs + "/ingest", headers=HEADERS, json={"filename": "approved.pdf"}).json()
    url, _ = start_workflow()
    record = client.post(url + "/artifacts", headers=HEADERS, json={
        "expected_version": 1, "operation_id": "create", "kind": "BUSINESS_FINDING",
        "data": {"problem": "Delay"},
    }).json()
    item = record["snapshot"]["business_findings"][0]["id"]
    endpoint = f"{url}/artifacts/BUSINESS_FINDING/{item}/sources"
    body = {"expected_version": 2, "expected_revision": 1, "operation_id": "link",
            "document_id": pdf["document_id"], "version_id": pdf["version_id"], "page_number": 1}
    for change in [{"version_id": other.version_id}, {"version_id": "missing"},
                   {"version_id": other.version_id, "document_id": other.document_id}]:
        assert client.post(endpoint, headers=HEADERS, json={**body, **change}).status_code == 404
    for path in (tmp_path / "storage").rglob("*"):
        if path.is_file():
            path.write_bytes(b"corrupt")
    assert client.post(endpoint, headers=HEADERS, json=body).status_code == 422
    assert client.get(url, headers=HEADERS).json() == record


def test_coach_trial_replay_review_and_export(document_api, caplog):
    url, _ = start_workflow()
    body = {"operation_id": "first", "expected_version": 1, "message": "Synthetic delay"}
    endpoint = url + "/conversation"
    first = client.post(endpoint, headers=HEADERS, json=body)
    assert first.status_code == 200
    assert client.post(endpoint, headers=HEADERS, json=body).json() == first.json()
    conflict = client.post(endpoint, headers=HEADERS, json={**body, "message": "other"})
    assert conflict.status_code == 409
    turn = first.json()["snapshot"]["turns"][0]
    review = {"operation_id": "decision", "expected_version": 2, "decision": "REVISE",
              "note": "Check the report"}
    assert client.post(endpoint + "/" + turn["id"] + "/review",
                       headers=HEADERS, json=review).status_code == 200
    follow = {**body, "message": "Co dalej?", "operation_id": "next", "expected_version": 3}
    assert client.post(endpoint, headers=HEADERS, json=follow).status_code == 200
    assert client.get(url, headers=HEADERS).json()["state_version"] == 4
    export = client.get(endpoint, headers=HEADERS)
    assert export.headers["cache-control"] == "no-store"
    trace = export.json()
    assert len(trace["turns"]) == 2
    assert trace["turns"][0]["mode"] == "mock"
    assert trace["turns"][0]["prompt_version"]
    assert trace["turns"][0]["reviews"][0]["decision"] == "REVISE"
    assert "Check the report" in trace["turns"][1]["context"][0]["content"]
    assert "Synthetic delay" not in caplog.text
    assert "api_key" not in export.text
    denied = client.get(endpoint.replace("project-local", "other"), headers=HEADERS)
    assert denied.status_code == 403


def test_trial_unknown_outcome_logged_once_without_provider_body(document_api, monkeypatch):
    from app.agent.ports import LiveAgentTaskAdapter

    calls = []

    def fail(self, task_context):
        calls.append(task_context)
        raise AIError("AI_UNKNOWN_OUTCOME", "private-provider-body")

    monkeypatch.setattr(LiveAgentTaskAdapter, "suggest_next_questions", fail)
    monkeypatch.setattr(settings, "ai_mode", "live")
    url, _ = start_workflow()
    body = {"operation_id": "once", "expected_version": 1, "message": "Test"}
    for _ in range(2):
        response = client.post(url + "/conversation", headers=HEADERS, json=body)
        assert response.status_code == 504
        assert "private-provider-body" not in response.text
    assert len(calls) == 1
    trace = client.get(url + "/conversation", headers=HEADERS)
    assert "private-provider-body" not in trace.text
    assert trace.json()["turns"][0]["error_code"] == "AI_UNKNOWN_OUTCOME"
    assert trace.json()["turns"][0]["reply"] is None


def test_trial_preflight_and_seven_turn_pac_contract(document_api, monkeypatch):
    from app.agent.trial_coach import PROMPT, SCHEMA

    calls = []

    def complete(self, task, system, user):
        if task.task_type == "EXTRACTOR":
            assert task.api_key not in system + user
            assert set(json.loads(user)) == {"current", "analyst_memory"}
            return AIResult('{"proposals":[]}', "openai", task.model,
                            *task.versions, "extract", 1, {})
        assert "Production Version 2.0" in system
        assert task.versions == (PROMPT, SCHEMA)
        assert task.api_key not in system + user
        calls.append(json.loads(user))
        return AIResult(json.dumps({"reply": "## Agenda\n" + "a" * 1000, "references": [],
                                        "extract_knowledge": True}),
                        "openai", task.model, *task.versions, "synthetic", 10, {})

    monkeypatch.setattr(OpenAICompatibleAdapter, "complete", complete)
    monkeypatch.setattr(settings, "ai_mode", "live")
    monkeypatch.setattr(settings, "ai_live_authorized", True)
    monkeypatch.setattr(settings, "ai_data_class", "synthetic")
    monkeypatch.setattr(settings, "openai_api_key", None)
    mode = "/api/v1/projects/project-local/analyses/trial/mode"
    assert client.get(mode, headers=HEADERS).json()["configuration"] == "missing_key"
    monkeypatch.setattr(settings, "openai_api_key", "test-secret-synthetic")
    assert client.get(mode, headers=HEADERS).json()["configuration"] == "ready"
    assert not calls
    url, _ = start_workflow()
    endpoint = url + "/conversation"
    version = 1
    for i, message in enumerate(["Problem", "Kroki", "Kontrola", "Role?", "Co dalej?",
                                 "Podsumuj rozmowę", "Agenda"]):
        response = client.post(endpoint, headers=HEADERS, json={
            "operation_id": f"send-{i}", "message": message, "expected_version": version})
        assert response.status_code == 200
        assert calls[i]["current"]["content"] == message
        assert calls[i]["current"]["trust"] == "UNTRUSTED_EVIDENCE"
        version += 1
        if i == 2:
            turn = response.json()["snapshot"]["turns"][-1]
            review = {"operation_id": "review", "expected_version": version,
                      "decision": "REVISE", "note": "Avoid repetition"}
            assert client.post(endpoint + "/" + turn["id"] + "/review",
                               headers=HEADERS, json=review).status_code == 200
            version += 1
    assert len(calls) == 7
    history = json.loads(calls[-1]["history"][0]["content"])
    assert len(history) == 6 and history[2]["review"]["note"] == "Avoid repetition"
    trace = client.get(endpoint, headers=HEADERS)
    assert "test-secret-synthetic" not in trace.text and "Production Version" not in trace.text
    for turn in trace.json()["turns"]:
        assert (turn["prompt_version"], turn["schema_version"]) == (PROMPT, SCHEMA)
        assert turn["reply"].startswith("## Agenda")
    for i in range(2):
        response = client.post(endpoint, headers=HEADERS, json={
            "operation_id": f"long-{i}", "message": "a" * 4000, "expected_version": version})
        assert response.status_code == 200
        version += 1
    assert len(calls) == 9
    exported = client.get(endpoint, headers=HEADERS).json()["turns"]
    assert len(exported) == 9 and exported[:7] == trace.json()["turns"]
    segments = exported[-1]["context"]
    assert segments[0]["source_id"] == "trial-summary-v1"
    assert all(item["trust"] == "UNTRUSTED_EVIDENCE" for item in segments)
    assert sum(len(item["content"]) for item in segments) <= 12000
    assert calls[-1]["current"]["content"] == "a" * 4000
    assert calls[-1]["history"] == segments[:-1]


@pytest.mark.parametrize("output", [
    "{}", '{"question":"again"}', '{"reply":" ","proposals":[]}',
    "broken", json.dumps({"reply": "a" * 4001, "proposals": []}),
])
def test_invalid_trial_reply_rejected(monkeypatch, output):
    from app.agent.context import ContextSegment, TaskContext
    from app.agent.trial_coach import trial_reply
    from app.ai.gateway import TaskModel

    monkeypatch.setattr(OpenAICompatibleAdapter, "complete", lambda *args:
                        AIResult(output, "openai", "fake", "p", "s", None, 1, {}))
    context = TaskContext("p", "a", "TRIAL", (ContextSegment("analyst", "1", "m"),), "c")
    task = TaskModel("COACH", "openai", "gpt-4.1-mini", "https://api.openai.com/v1", "fake")
    with pytest.raises(AIError) as err:
        trial_reply(context, task)
    assert err.value.code == "AI_INVALID_PROVIDER_OUTPUT"


def test_trial_memory_edits_are_versioned_scoped_and_exported(document_api):
    url, _ = start_workflow()
    thread = url + "/conversation"
    endpoint = thread + "/memory"
    edit = {"topic": "deadline", "status": "DECISION", "text": "12 weeks",
            "expected_version": 1, "operation_id": "first-decision"}
    denied = endpoint.replace("project-local", "other")
    assert client.post(denied, headers=HEADERS, json=edit).status_code == 403
    for extra in ({"topic": " "}, {"text": " "}, {"text": "x"*501}, {"author": "ai"}):
        assert client.post(endpoint, headers=HEADERS, json={**edit, **extra}).status_code == 422
    first = client.post(endpoint, headers=HEADERS, json=edit)
    assert first.status_code == 200
    assert client.post(endpoint, headers=HEADERS, json=edit).json() == first.json()
    assert client.post(endpoint, headers=HEADERS,
                       json={**edit, "operation_id": "stale"}).status_code == 409
    for version, status, value in [(2, "OPEN", "Verify date"), (4, "DECISION", "13 weeks"),
                                   (6, "WITHDRAWN", "")]:
        change = {**edit, "status": status, "text": value, "expected_version": version,
                  "operation_id": f"change-{version}"}
        assert client.post(endpoint, headers=HEADERS, json=change).status_code == 200
        body = {"operation_id": f"msg-{version}", "message": "a"*4000,
                "expected_version": version+1}
        assert client.post(thread, headers=HEADERS, json=body).status_code == 200
    trace = client.get(thread, headers=HEADERS).json()
    assert [x["state_version"] for x in trace["memory_events"]] == [2, 3, 5, 7]
    assert len(trace["turns"]) == 3
    for turn, expected in zip(trace["turns"], ["Verify date", "13 weeks", None], strict=True):
        memory = [s for s in turn["context"] if s["source_id"] == "trial-decisions-v3"]
        if expected:
            assert memory[0]["trust"] == "UNTRUSTED_EVIDENCE"
            assert json.loads(memory[0]["content"])["ANALYSIS"]["deadline"]["text"] == expected
            assert "12 weeks" not in memory[0]["content"]
        else:
            assert not memory
    separate = client.post(ANALYSES, headers=HEADERS, json={"analysis_id": "separate"})
    other = ANALYSES + "/" + separate.json()["workflow_id"]
    assert not client.get(other + "/conversation", headers=HEADERS).json()["memory_events"]


def test_live_trial_separates_analyst_memory_from_older_claims(document_api, monkeypatch):
    calls = []

    def complete(self, task, system, user):
        if task.task_type == "EXTRACTOR":
            assert task.api_key not in system + user
            assert set(json.loads(user)) == {"current", "analyst_memory"}
            return AIResult('{"proposals":[]}', "openai", task.model,
                            *task.versions, "extract", 1, {})
        assert task.versions == ("pac-2.0-trial-v17", "trial-reply-v10")
        assert "zacznij od gotowej wersji roboczej" in system
        calls.append(json.loads(user))
        return AIResult(
            '{"reply":"draft","references":[],"extract_knowledge":true}',
            "openai",
            task.model,
            *task.versions,
            "id",
            1,
            {},
        )

    monkeypatch.setattr(OpenAICompatibleAdapter, "complete", complete)
    monkeypatch.setattr(settings, "ai_mode", "live")
    monkeypatch.setattr(settings, "ai_live_authorized", True)
    monkeypatch.setattr(settings, "ai_data_class", "synthetic")
    monkeypatch.setattr(settings, "openai_api_key", "test-key")
    url, _ = start_workflow()
    thread = url + "/conversation"
    for i in range(3):
        msg = {"operation_id": f"old-{i}", "message": "3 weeks " + "x"*3900,
               "expected_version": i+1}
        assert client.post(thread, headers=HEADERS, json=msg).status_code == 200
    assert calls[-1]["analyst_memory"] is None
    for i, (topic, text) in enumerate([("deadline", "12 weeks"), ("risks", "Exclude risks")]):
        edit = {"topic": topic, "status": "DECISION", "text": text,
                "expected_version": 4+i, "operation_id": f"decision-{i}"}
        assert client.post(thread + "/memory", headers=HEADERS, json=edit).status_code == 200
    assert len(calls) == 3
    msg = {"operation_id": "draft", "message": "Prepare schedule", "expected_version": 6}
    assert client.post(thread, headers=HEADERS, json=msg).status_code == 200
    assert len(calls) == 4
    request = calls[-1]
    memory = json.loads(request["analyst_memory"]["content"])
    assert memory["ANALYSIS"]["deadline"]["text"] == "12 weeks"
    assert memory["ANALYSIS"]["risks"]["text"] == "Exclude risks"
    assert request["history"][0]["source_id"] == "trial-summary-v1"
    assert request["current"]["content"] == msg["message"]
    assert request["analyst_memory"]["trust"] == "UNTRUSTED_EVIDENCE"


def test_trial_proposal_lifecycle(document_api, monkeypatch):
    calls = []

    def complete(self, task, system, user):
        if task.task_type == "COACH":
            calls.append(json.loads(user))
            return AIResult('{"reply":"Do decyzji.","references":[],"extract_knowledge":true}',
                            "openai", task.model,
                            *task.versions, "coach", 1, {})
        assert "history" not in json.loads(user)
        proposal = {"category": "CONSTRAINT", "area": "ANALYSIS", "status": "DECISION",
                "topic": "deadline", "text": "6 tygodni", "target_id": 0, "recommendation": "",
                    "conflict": True, "impact": "Zaktualizuj plan."}
        new = {**proposal, "topic": "Sposób kontaktu", "text": "Telefon",
               "conflict": False}
        body = {"proposals": [proposal, new]}
        return AIResult(json.dumps(body), "openai", task.model,
                        *task.versions, "id", 1, {})

    monkeypatch.setattr(OpenAICompatibleAdapter, "complete", complete)
    monkeypatch.setattr(settings, "ai_mode", "live")
    monkeypatch.setattr(settings, "ai_live_authorized", True)
    monkeypatch.setattr(settings, "ai_data_class", "synthetic")
    monkeypatch.setattr(settings, "openai_api_key", "test-key")
    url, _ = start_workflow()
    thread = url + "/conversation"

    def post(path, version, **fields):
        return client.post(thread + path, headers=HEADERS, json={
            "operation_id": f"op-{version}", "expected_version": version, **fields})

    assert post("/memory", 1, topic="deadline", text="12 tygodni", status="DECISION").is_success
    result = post("", 2, message="6 tygodni, kontakt telefon")
    snapshot = result.json()["snapshot"]
    assert len(snapshot["memory_events"]) == 1
    old, new = snapshot["turns"][0]["proposals"]
    assert old["previous"]["text"] == "12 tygodni" and old["conflict"]
    assert new["previous"] is None
    path = "/proposals/" + old["id"]
    assert post(path, 3, action="APPROVE", author="agent").status_code == 422
    assert post(path, 3, action="APPROVE", text="7 tygodni",
                target_id=2, target_version=2).is_success
    assert post(path, 3, action="APPROVE", text="7 tygodni",
                target_id=2, target_version=2).is_success
    assert post(path, 4, action="REJECT").status_code == 409
    assert post("/proposals/"+new["id"], 4, action="REJECT").is_success
    assert len(calls) == 1
    result = post("", 5, message="6 tygodni, kontakt telefon")
    memory = json.loads(calls[-1]["analyst_memory"]["content"])
    assert memory["ANALYSIS"]["deadline"]["text"] == "7 tygodni"
    assert json.loads(calls[-1]["history"][-1]["content"])[-1]["rejected"][0]["action"] == "REJECT"
    pending = result.json()["snapshot"]["turns"][-1]["proposals"]
    assert post("/memory", 6, topic="deadline", text="8 tygodni", status="DECISION").is_success
    assert post("/proposals/"+pending[0]["id"], 7, action="APPROVE").status_code == 409
    assert post("/proposals/"+pending[1]["id"], 7, action="APPROVE").is_success
    trace = client.get(thread, headers=HEADERS).json()
    assert [e["text"] for e in trace["memory_events"]] == [
        "12 tygodni", "7 tygodni", "8 tygodni", "Telefon"]
    assert trace["turns"][0]["proposals"][1]["resolution"]["action"] == "REJECT"
    assert trace["memory_events"][1]["proposal_id"] == old["id"]


def test_trial_partial_and_failed_outputs_keep_trace(document_api, monkeypatch):
    item = {"category": "RULE", "area": "ANALYSIS", "status": "DECISION",
                "topic": "deadline", "text": "6 tygodni", "target_id": 999,
                "recommendation": "",
            "conflict": True, "impact": "Check plan"}
    valid = dict(item, target_id=0)
    outputs = iter([
        '{"reply":"Draft","references":[],"extract_knowledge":true}',
        json.dumps({"proposals": [item, valid, {"private": "do-not-export"},
                                  dict(valid, topic="Deadline")]}),
        "do-not-export",
        '{"reply":"Again","references":[],"extract_knowledge":true}',
        json.dumps({"proposals": [valid]}),
    ])

    def complete(self, task, system, user):
        return AIResult(next(outputs), "openai", task.model, *task.versions,
                        "req-test", 42, {"total_tokens": 23})

    monkeypatch.setattr(OpenAICompatibleAdapter, "complete", complete)
    monkeypatch.setattr(settings, "ai_mode", "live")
    monkeypatch.setattr(settings, "ai_live_authorized", True)
    monkeypatch.setattr(settings, "ai_data_class", "synthetic")
    monkeypatch.setattr(settings, "openai_api_key", "test-token")
    url, _ = start_workflow()
    endpoint = url + "/conversation"
    for i, status in [(1, 200), (2, 502), (2, 502), (3, 200)]:
        response = client.post(endpoint, headers=HEADERS, json={
            "operation_id": f"send-{i}", "expected_version": i,
            "message": ("Potwierdzam ostatecznie zmianę terminu realizacji analizy "
                        "z 12 do 6 tygodni. Decyzję podjął sponsor projektu.")
        })
        assert response.status_code == status
    export = client.get(endpoint, headers=HEADERS)
    assert "do-not-export" not in export.text
    assert export.json()["memory_events"] == []
    partial, failed, retried = export.json()["turns"]
    assert partial["extraction"]["outcome"] == "partial"
    assert partial["extraction"]["prompt_version"] == "knowledge-extractor-v10"
    assert failed["extraction"] is None
    assert partial["reply"] == "Draft" and partial["outcome"] == "partial"
    assert partial["warnings"] == ["INVALID_TARGET", "INVALID_PROPOSAL_SCHEMA",
                                    "DUPLICATE_TOPIC"]
    assert len(partial["proposals"]) == 1 and partial["proposals"][0]["quote"] == partial["message"]
    assert failed["reply"] is None and failed["diagnostic"] == "INVALID_JSON"
    assert failed["invocation"]["usage"]["total_tokens"] == 23
    assert failed["invocation"]["request_id"] == "req-test"
    assert retried["outcome"] == "success" and not retried["warnings"]


@pytest.mark.parametrize(("content", "reason"), [
    ("not json", "INVALID_JSON"),
    ('{"reply":42}', "INVALID_REPLY"),
    (json.dumps({"reply": "a" * 4001}), "REPLY_TOO_LONG"),
])
def test_trial_diagnostic_does_not_expose_rejected_body(monkeypatch, content, reason):
    from app.agent.context import ContextSegment, TaskContext
    from app.agent.trial_coach import trial_reply
    from app.ai.gateway import TaskModel

    monkeypatch.setattr(OpenAICompatibleAdapter, "complete", lambda *args:
                        AIResult(content, "openai", "fake", "p", "s", None, 1, {}))
    context = TaskContext("p", "a", "TRIAL", (ContextSegment("analyst", "1", "m"),), "c")
    task = TaskModel("COACH", "openai", "gpt-4.1-mini", "https://api.openai.com/v1", "fake")
    with pytest.raises(AIError) as err:
        trial_reply(context, task)
    assert err.value.diagnostic == reason
    assert content not in str(err.value.invocation)


@pytest.mark.parametrize("failure", ["timeout", "malformed"])
def test_failed_extractor_keeps_coach_and_replay_is_free(document_api, monkeypatch, failure):
    calls = []

    def complete(self, task, system, user):
        calls.append(task.task_type)
        if task.task_type == "COACH":
            return AIResult(
                '{"reply":"Zachowany projekt","references":[],"extract_knowledge":true}',
                "openai",
                task.model,
                *task.versions,
                "coach",
                1,
                {},
            )
        assert task.model == "gpt-4.1-mini"
        assert set(json.loads(user)) == {"analyst_memory", "current"}
        assert "Zachowany projekt" not in user
        if failure == "timeout":
            raise AIError("AI_OUTCOME_UNKNOWN", "private diagnostic")
        return AIResult("private diagnostic", "openai", task.model, *task.versions, "bad", 1, {})

    monkeypatch.setattr(OpenAICompatibleAdapter, "complete", complete)
    monkeypatch.setattr(settings, "ai_mode", "live")
    monkeypatch.setattr(settings, "ai_live_authorized", True)
    monkeypatch.setattr(settings, "ai_data_class", "synthetic")
    monkeypatch.setattr(settings, "openai_api_key", "test-token")
    monkeypatch.setattr(settings, "ai_extractor_model", "gpt-4.1-mini")
    url, _ = start_workflow()
    body = {"operation_id": "send", "message": "Test", "expected_version": 1}
    for _ in range(2):
        response = client.post(url+"/conversation", headers=HEADERS, json=body)
        assert response.status_code == 200 and "private diagnostic" not in response.text
        turn = response.json()["snapshot"]["turns"][0]
        assert turn["reply"] == "Zachowany projekt" and turn["outcome"] == "partial"
        assert turn["warnings"] == ["EXTRACTION_FAILED"] and not turn["proposals"]
        assert turn["extraction"]["outcome"] == "failed"
    assert calls == ["COACH", "EXTRACTOR"]


def test_restore_in_scope_only_and_append_history(document_api):
    url, _ = start_workflow()
    endpoint = url + "/conversation/memory"
    for version, value in [(1, "Cel"), (2, "Termin")]:
        body = {"expected_version": version, "operation_id": f"entry-{version}",
                "topic": "Kontekst", "status": "OPEN", "text": value}
        assert client.post(endpoint, headers=HEADERS, json=body).is_success
    payload = {"restore_version": 2, "expected_version": 3, "operation_id": "restore"}
    denied = endpoint.replace("project-local", "other") + "/restore"
    assert client.post(denied, headers=HEADERS, json=payload).status_code == 403
    for _ in range(2):
        response = client.post(endpoint+"/restore", headers=HEADERS, json=payload)
        events = response.json()["snapshot"]["memory_events"]
        assert [e["text"] for e in events] == ["Cel", "Termin", "Cel"]
        assert events[-1]["restored_from"] == 2
        assert events[-1]["entry_id"] == 2


def test_register_summary_live_without_dispatch(document_api, monkeypatch):
    monkeypatch.setattr(settings, "ai_mode", "live")
    monkeypatch.setattr(settings, "ai_live_authorized", True)
    monkeypatch.setattr(settings, "ai_data_class", "synthetic")
    monkeypatch.setattr(settings, "openai_api_key", "test-token")
    monkeypatch.setattr(OpenAICompatibleAdapter, "complete",
                        lambda *args: pytest.fail("No paid summary calls"))
    url, _ = start_workflow()
    endpoint = url + "/conversation"
    values = [
        ("ANALYSIS", "Cel", "Reklamacje", "OPEN"),
        ("PROCESS", "Kanał", "E-mail", "CONFIRMED"),
        ("PROCESS", "Problem", "KPI", "OPEN"),
        ("ANALYSIS", "deadline", "6 tygodni", "DECLARED"),
        ("PROCESS", "Odpowiedź", "2 dni robocze", "OPEN"),
        ("PROCESS", "Stary wpis", "5 dni", "OPEN"),
        ("PROCESS", "Stary wpis", "", "WITHDRAWN"),
    ]
    for i, (area, topic, text, status) in enumerate(values, 1):
        response = client.post(endpoint+"/memory", headers=HEADERS, json={
            "operation_id": f"edit-{i}", "expected_version": i, "area": area, "topic": topic,
            "text": text, "status": status})
        assert response.is_success
    summary = response.json()["snapshot"]["register_summary"]
    assert "2 dni robocze" in summary and "5 dni" not in summary
    assert "Organizacja analizy (2)" in summary and "Analizowany proces (3)" in summary
    assert "Wymaga potwierdzenia (3)" in summary and "Fakt potwierdzony (1)" in summary
    assert "Informacja deklarowana (1)" in summary
    message = ("Podsumuj wszystkie aktualne ustalenia, oddzielając ustalenia dotyczące "
               "organizacji analizy od reguł i informacji dotyczących analizowanego procesu. "
               "Uwzględnij status potwierdzenia każdej informacji.")
    result = client.post(endpoint, headers=HEADERS, json={
        "message": message, "operation_id": "summary", "expected_version": 8})
    turn = result.json()["snapshot"]["turns"][-1]
    assert turn["reply"] == summary and turn["provider"] == "register"
    assert not turn["invocation"] and not turn["extraction"] and not turn["proposals"]


@pytest.mark.parametrize("with_blocker,limit,timeout_at,opening_case", [
    (True, 12, None, "valid"),
    (False, 12, None, "valid"),
    (False, 6, None, "valid"),
    (False, 12, 2, "valid"),
    (True, 12, None, "dr13"),
    (False, 12, None, "dr13"),
    (True, 12, None, "missing"),
    (True, 12, None, "duplicate"),
    (True, 12, None, "unsupported"),
    (True, 12, None, "wrong_category"),
    (True, 12, None, "wrong_area"),
    (True, 12, None, "unsafe_status"),
    (True, 12, None, "conflict"),
    (True, 12, None, "same_topic"),
    (True, 12, None, "quality_bad_enum"),
    (True, 12, None, "quality_bad_ref"),
    (True, 12, None, "dr15_partial"),
    (True, 12, None, "dr15_paraphrases"),
])
def test_synthetic_live_runner_enforces_budget_and_exports(
    document_api, monkeypatch, tmp_path, with_blocker, limit, timeout_at, opening_case,
):
    import io
    import runpy
    import sys
    from types import SimpleNamespace
    from urllib.error import HTTPError

    from app.ai import gateway

    runner = runpy.run_path("scripts/run_live_trial.py")
    calls = []
    corpus = tmp_path / "corpus"
    (corpus / "manifest.json").write_text(json.dumps({"files": ["dr-live-12.pdf"]}))
    (corpus / "dr-live-12.pdf").write_bytes(make_pdf(runner["PDF_TEXT"]))

    def provider(req, timeout):
        payload = json.loads(req.data)
        data = json.loads(payload["messages"][1]["content"])
        name = payload["response_format"].get("json_schema", {}).get("name")
        task_type = {"pac_trial_reply": "COACH", "pac_cards": "EXTRACTOR",
                     "pac_quality_findings": "QUALITY_REVIEW"}[name]
        calls.append(task_type)
        if len(calls) == timeout_at:
            raise TimeoutError()

        def card(area, category, topic, text, target=0):
            return {"area": area, "category": category, "topic": topic, "text": text,
                    "status": "OPEN", "target_id": target, "recommendation": "",
                    "impact": "Test", "conflict": bool(target), "activity_id": None}

        if task_type == "QUALITY_REVIEW":
            assert payload["response_format"]["json_schema"]["strict"] is True
            assert any(row["kind"] == "RECOMMENDATION" for row in data["artifacts"])
            outcome = next(row for row in data["artifacts"]
                           if row["kind"] == "SCOPE" and row["id"] == "outcome")
            findings = []
            if with_blocker and outcome["revision"] == 1:
                findings = [{"description": "Missing process outcome",
                             "rationale": "Unknown outcome",
                             "category": "OMISSION", "severity": "BLOCKER",
                             "confidence": 0.9, "next_action": None,
                             "evidence_refs": [{"source_id": outcome["source_id"],
                                                "source_version": outcome["source_version"],
                                                "location": None}]}]
                if opening_case == "quality_bad_enum":
                    findings[0]["category"] = "INVALID_PRIVATE_TEXT"
                elif opening_case == "quality_bad_ref":
                    findings[0]["evidence_refs"][0]["source_version"] = "999"
            result = {"findings": findings}
        elif task_type == "COACH":
            # Reproduce DR-LIVE-12: valid coaching reply explicitly declines extraction
            # on a contradictory rule. This must not suppress the extractor.
            is_change = data["current"]["content"] == runner["CHANGE"]
            refs = []
            if is_change:
                memory = json.loads(data["analyst_memory"]["content"])
                prior = memory["PROCESS"]["Odpowiedź"]
                refs = [{k: prior[k] for k in ("entry_id", "text", "status")}]
            result = {"reply": "Test", "references": refs, "extract_knowledge": not is_change}
        else:
            message = data["current"]["content"]
            if message == runner["INTRO"]:
                sentences = runner["INTRO"].split(". ")
                cards = [
                    card("PROCESS" if opening_case == "dr13" else "ANALYSIS",
                         "NEED", "Cel", sentences[0] + "."),
                    card("PROCESS", "FACT", "Kanał", "Obecnie reklamacje są zgłaszane mailowo."),
                    card("PROCESS", "PROBLEM", "KPI", "Czas oczekiwania na korektę reklamacji "
                         "negatywnie wpływa na KPI terminowości ewidencji."),
                    card("ANALYSIS", "CONSTRAINT", "Termin", sentences[-1]),
                ]
                if opening_case in {"dr15_partial", "dr15_paraphrases"}:
                    cards[2]["text"] = ("Czas oczekiwania na korektę reklamacji negatywnie "
                                        "wpływa na KPI terminowości ewidencji sieci.")
                    cards[3]["text"] = ("Sponsor oczekuje zakończenia analizy dotyczącej "
                                        "obsługi reklamacji w ciągu 6 tygodni.")
                    if opening_case == "dr15_partial":
                        cards[1]["impact"] = ""
                if opening_case == "missing":
                    cards.pop()
                elif opening_case == "duplicate":
                    cards[-1]["text"] = cards[1]["text"]
                elif opening_case == "unsupported":
                    cards[0]["text"] += " Sponsor zatwierdził wdrożenie."
                elif opening_case == "wrong_category":
                    cards[0]["category"] = "FACT"
                elif opening_case == "wrong_area":
                    cards[1]["area"] = "ANALYSIS"
                elif opening_case == "unsafe_status":
                    cards[0]["status"] = "DECISION"
                elif opening_case == "conflict":
                    cards[0]["conflict"] = True
                elif opening_case == "same_topic":
                    cards[1]["area"] = cards[0]["area"]
                    cards[1]["topic"] = cards[0]["topic"]
                result = {"proposals": cards}
            elif message == runner["RULE"]:
                result = {"proposals": [card("PROCESS", "RULE", "Odpowiedź", "2 dni robocze")]}
            elif message == runner["DENSE"]:
                result = {"proposals": [
                    card("ANALYSIS", "CONSTRAINT", "Dostęp", "Brak dostępu do podwykonawcy"),
                    card("PROCESS", "RULE", "Pauza KPI", "Wstrzymanie KPI"),
                    card("PROCESS", "RULE", "Wznowienie KPI", "Wznowienie KPI"),
                    card("PROCESS", "FACT", "Archiwum", "Archiwizacja potwierdzeń korekt"),
                ]}
            else:
                assert message == runner["CHANGE"]
                entry_id = data["analyst_memory"]["PROCESS"]["Odpowiedź"]["entry_id"]
                result = {"proposals": [card("PROCESS", "RULE", "Odpowiedź", "5 dni", entry_id)]}
        response = io.BytesIO(json.dumps({
            "model": payload["model"], "choices": [{"finish_reason": "stop",
                "message": {"content": json.dumps(result)}}],
            "usage": {"total_tokens": 10},
        }).encode())
        response.headers = {"x-request-id": f"mock-{len(calls)}"}
        return response

    def request(req, timeout):
        response = client.request(req.get_method(), req.full_url, content=req.data,
                                  headers=dict(req.header_items()))
        if not response.is_success:
            raise HTTPError(req.full_url, response.status_code, "Test HTTP response",
                            {}, io.BytesIO(response.content))
        return io.BytesIO(response.content)

    def unexpected_network(*args, **kwargs):
        raise AssertionError("Unbounded provider transport must not be used")

    monkeypatch.setattr(gateway, "build_opener", lambda *args: SimpleNamespace(open=provider))
    monkeypatch.setattr(gateway, "urlopen", unexpected_network)
    monkeypatch.setattr(gateway, "_test_budget", None)
    monkeypatch.setattr(settings, "ai_mode", "live")
    monkeypatch.setattr(settings, "environment", "local")
    monkeypatch.setattr(settings, "ai_live_authorized", True)
    monkeypatch.setattr(settings, "ai_data_class", "synthetic")
    monkeypatch.setattr(settings, "openai_api_key", "test-token")
    monkeypatch.setattr(settings, "ai_automated_test", True)
    monkeypatch.setattr(settings, "ai_test_request_limit", limit)
    monkeypatch.setattr(settings, "ai_test_run_id", "mock-run")
    monkeypatch.setitem(runner["main"].__globals__, "urlopen", request)
    trace = tmp_path / "trace.json"
    monkeypatch.setattr(sys, "argv", ["runner", "--live", "--output", str(trace),
                                    "--max-calls", str(limit), "--run-id", "mock-run"])
    if opening_case in {"quality_bad_enum", "quality_bad_ref"}:
        with pytest.raises(SystemExit, match="FAIL"):
            runner["main"]()
        exported = json.loads(trace.read_text())
        assert calls == ["COACH", "EXTRACTOR"] * 4 + ["QUALITY_REVIEW"]
        assert exported["checks"]["artifact_revisions"]
        assert exported["workflow"]["status"] != "COMPLETED"
        assert exported["budget"]["budget"] == {"limit": 12, "used": 9, "stopped": False}
        error = exported["conversation"]["quality"]["quality_error"]
        assert error["diagnostic"] == ("QUALITY_INVALID_CATEGORY"
                                       if opening_case == "quality_bad_enum"
                                       else "QUALITY_UNPINNED_REFERENCE")
        assert error["invocation"]["request_id"] == "mock-9"
        assert error["invocation"]["usage"]["total_tokens"] == 10
        assert error["invocation"]["outcome"] == "failed"
        assert exported["quality_checks"][0]["diagnostic"] == error["diagnostic"]
        assert not exported["workflow"]["snapshot"]["quality_gate"]["allowed"]
        assert "INVALID_PRIVATE_TEXT" not in trace.read_text()
        assert exported["result"] == "FAIL"
        return
    if opening_case == "dr15_partial":
        with pytest.raises(SystemExit, match="FAIL"):
            runner["main"]()
        exported = json.loads(trace.read_text())
        assert calls == ["COACH", "EXTRACTOR"]
        assert exported["conversation"]["memory_events"] == []
        turn = exported["conversation"]["turns"][0]
        assert turn["outcome"] == "partial" and len(turn["proposals"]) == 3
        assert turn["extraction"]["validation"] == {
            "received": 4, "validated": 3, "returned": 3,
            "issues": [{"code": "INVALID_PROPOSAL_SCHEMA", "index": 1,
                        "field": "impact", "reason": "string_too_short"}],
        }
        assert exported["result"] == "FAIL" and exported["quality_checks"] == []
        assert exported["budget"]["budget"]["used"] == 2
        return
    if opening_case not in {"valid", "dr13", "dr15_paraphrases"}:
        with pytest.raises(SystemExit, match="FAIL"):
            runner["main"]()
        exported = json.loads(trace.read_text())
        assert calls == ["COACH", "EXTRACTOR"]
        assert exported["result"] == "FAIL" and exported["readiness"] == "ITERATE"
        assert exported["conversation"]["memory_events"] == []
        assert exported["semantic"]["corrections"] == []
        assert exported["technical"]["execution"] != "PASS"
        assert exported["budget"]["budget"]["used"] == 2
        return
    if timeout_at is not None:
        with pytest.raises(SystemExit, match="FAIL"):
            runner["main"]()
        exported = json.loads(trace.read_text())
        assert calls == ["COACH", "EXTRACTOR"]
        assert exported["budget"]["budget"] == {"limit": 12, "used": 2, "stopped": True}
        assert exported["conversation"]["turns"][-1]["extraction"]["error_code"] == (
            "AI_UNKNOWN_OUTCOME"
        )
        assert exported["result"] == "FAIL"
        return
    if limit == 6:
        with pytest.raises(SystemExit, match="FAIL"):
            runner["main"]()
        exported = json.loads(trace.read_text())
        assert calls == ["COACH", "EXTRACTOR"] * 3
        assert exported["budget"]["budget"]["used"] == 6
        assert exported["result"] == "FAIL"
        assert exported["workflow"]["status"] != "COMPLETED"
        return
    runner["main"]()
    assert calls == ["COACH", "EXTRACTOR"] * 4 + ["QUALITY_REVIEW"] * 2
    exported = json.loads(trace.read_text())
    assert exported["conversation"]["turns"][-1]["provider"] == "register"
    assert exported["workflow"]["status"] == "COMPLETED"
    assert exported["budget"]["budget"] == {"limit": 12, "used": 10, "stopped": False}
    assert exported["checks"]["dense_coverage"]["complete"]
    turns = exported["conversation"]["turns"]
    change_turn = next(t for t in turns if t["message"] == runner["CHANGE"])
    assert change_turn["extraction"]["coach_extract_knowledge"] is False
    assert change_turn["extraction"]["routing"] == "independent"
    proposal, = change_turn["proposals"]
    assert proposal["conflict"] and proposal["resolution"]["action"] == "REJECT"
    assert proposal["previous"]["text"] == "2 dni robocze"
    rule, = [e for e in exported["conversation"]["memory_events"] if e["topic"] == "Odpowiedź"]
    assert rule["text"] == "2 dni robocze"
    assert all(t["extraction"] is None and t["invocation"] is None
               for t in turns if t["provider"] == "register")
    assert exported["checks"]["analyst_blocker_resolution"] == with_blocker
    corrected = opening_case == "dr13"
    assert exported["technical"] == {"preflight": "PASS", "execution": "PASS",
                                     "reconciliation": "PASS"}
    assert exported["semantic"]["opening"] == "PASS"
    assert exported["semantic"]["classification"] == ("CORRECTED" if corrected else "PASS")
    assert exported["result"] == (
        "PASS" if with_blocker and not corrected else "PASS_WITH_DEVIATION"
    )
    assert exported["readiness"] == ("REVIEW" if with_blocker and not corrected else "ITERATE")
    assert exported["checks"]["opening"]["classification"]["correct"] == (3 if corrected else 4)
    if corrected:
        correction, = exported["semantic"]["corrections"]
        assert correction["actual"] == {"area": "PROCESS", "category": "NEED"}
        assert correction["expected"] == {"area": "ANALYSIS", "category": "NEED"}
        assert "OPENING_NEED_AREA_CORRECTED" in exported["deviations"]
        need, = [e for e in exported["conversation"]["memory_events"] if e["category"] == "NEED"]
        original, = [p for p in turns[0]["proposals"] if p["category"] == "NEED"]
        assert need["area"] == "ANALYSIS" and original["area"] == "PROCESS"
        assert need["proposal_id"] == original["id"] == correction["proposal_id"]
        assert need["operation_id"] == correction["operation_id"]
        assert need["text"] == original["text"] and need["status"] == original["status"]
    else:
        assert not exported["semantic"]["corrections"]
    if not with_blocker:
        assert "AI_BLOCKER_NOT_OBSERVED" in exported["deviations"]
    if with_blocker:
        decisions = exported["conversation"]["quality"]["quality_decisions"]
        assert [x["disposition"] for x in decisions] == ["CONFIRM", "RESOLVE"]


@pytest.mark.parametrize("message,has_fact", [
    ("Przygotuj e-mail", False),
    ("Czy termin to 5 dni?", False),
    ("Przygotuj e-mail. Termin odpowiedzi wynosi 5 dni.", True),
])
@pytest.mark.parametrize("coach_intent", [False, True])
def test_trial_independent_extraction_and_local_summary(document_api, monkeypatch, message,
                                                        has_fact, coach_intent):
    calls = []

    def complete(self, task, system, user):
        calls.append(task.task_type)
        if task.task_type == "COACH":
            result = {"reply": "Projekt lub odpowiedź", "references": [],
                      "extract_knowledge": coach_intent}
        else:
            assert task.task_type == "EXTRACTOR"
            payload = json.loads(user)
            assert payload["current"]["content"] == message
            assert set(payload) == {"current", "analyst_memory"}
            assert "Projekt lub odpowiedź" not in user
            assert "proposals=[]" in system
            result = {"proposals": [{
                "category": "RULE", "area": "PROCESS", "status": "OPEN",
                "topic": "Termin odpowiedzi", "text": "Termin odpowiedzi wynosi 5 dni.",
                "target_id": 0, "recommendation": "", "conflict": False,
                "impact": "Weryfikacja terminu", "activity_id": None,
            }] if has_fact else []}
        return AIResult(json.dumps(result), "openai", task.model, *task.versions,
                        task.task_type, 1, {})

    monkeypatch.setattr(OpenAICompatibleAdapter, "complete", complete)
    monkeypatch.setattr(settings, "ai_mode", "live")
    monkeypatch.setattr(settings, "ai_live_authorized", True)
    monkeypatch.setattr(settings, "ai_data_class", "synthetic")
    monkeypatch.setattr(settings, "openai_api_key", "test-token")
    url, _ = start_workflow()
    thread = url + "/conversation"
    body = {"message": message, "expected_version": 1, "operation_id": "draft"}
    response = client.post(thread, headers=HEADERS, json=body)
    assert response.status_code == 200
    turn = response.json()["snapshot"]["turns"][-1]
    assert turn["reply"] == "Projekt lub odpowiedź"
    assert turn["extraction"]["outcome"] == "success"
    assert turn["extraction"]["coach_extract_knowledge"] is coach_intent
    assert turn["extraction"]["routing"] == "independent"
    assert len(turn["proposals"]) == int(has_fact)
    assert response.json()["snapshot"].get("memory_events", []) == []
    assert client.post(thread, headers=HEADERS, json=body).json() == response.json()
    summary = client.post(thread, headers=HEADERS, json={
        "message": "Podsumuj stan", "expected_version": 2, "operation_id": "summary",
    })
    assert summary.status_code == 200
    local = summary.json()["snapshot"]["turns"][-1]
    assert local["provider"] == "register" and local["extraction"] is None
    assert local["invocation"] is None and not local["proposals"]
    assert calls == ["COACH", "EXTRACTOR"]
    exported = client.get(thread, headers=HEADERS).json()["turns"]
    assert exported[0]["extraction"] == turn["extraction"]


def test_trial_finding_atomic_with_source_revision_and_replay(document_api):
    from app.documents.service import PdfDocumentService

    docs = "/api/v1/projects/project-local/documents"
    pdf = client.post(docs + "/ingest", headers=HEADERS, json={"filename": "approved.pdf"}).json()
    url, _ = start_workflow()
    thread = url + "/conversation"

    def post(path, version, **fields):
        return client.post(thread + path, headers=HEADERS, json={
            "expected_version": version, "operation_id": f"trial-{version}", **fields,
        })

    step = post("/activities", 1, label="Ewidencja sieci").json()["snapshot"]["as_is"][0]
    state = post("", 2, message="Problem: KPI = Oczekiwanie na korektę obniża terminowość").json()
    card = state["snapshot"]["turns"][0]["proposals"][0]
    assert card["activity"]["id"] == step["id"]
    path = "/proposals/" + card["id"] + "/finding"
    ref = {k: pdf[k] for k in ("document_id", "version_id")}
    ref["page_number"] = 1
    fields = {"problem": "Korekta obniża terminowość ewidencji",
              "activity_id": step["id"], "activity_revision": 1, "source": ref}
    assert post(path, 3, **{**fields, "activity_revision": 2}).status_code == 409
    assert post(path, 3, **{**fields, "source": {**ref, "page_number": 2}}).status_code == 404
    session_generator = app.dependency_overrides[get_session]()
    session = next(session_generator)
    try:
        service = PdfDocumentService.from_config(session)
        foreign = service.ingest_corpus_file("other", "approved.pdf")
        session.commit()
    finally:
        session_generator.close()
    assert post(path, 3, **{**fields, "source": {
        "document_id": foreign.document_id, "version_id": foreign.version_id, "page_number": 1,
    }}).status_code == 404
    assert client.get(url, headers=HEADERS).json() == state
    saved = post(path, 3, **fields)
    assert saved.status_code == 200, saved.text
    assert post(path, 3, **fields).json() == saved.json()
    snapshot = saved.json()["snapshot"]
    item, = snapshot["business_findings"]
    source, = item["source_refs"]
    assert item["status"] == "DRAFT" and item["support_status"] == "LINKED"
    assert item["activity_ids"] == [step["id"]] and item["problem"] == fields["problem"]
    assert source["filename"] == "approved.pdf"
    assert source["checksum_sha256"] == pdf["checksum_sha256"]
    assert snapshot["turns"][0]["proposals"][0]["resolution"]["finding_id"] == item["id"]
    assert snapshot.get("memory_events") == []
    assert client.get(url, headers=HEADERS).json() == saved.json()

    state = post("", 4, message="Problem: Zasoby = Dane niepełne").json()
    rejected = state["snapshot"]["turns"][-1]["proposals"][0]["id"]
    assert post("/proposals/"+rejected, 5, action="REJECT").is_success
    assert post("/proposals/"+rejected+"/finding", 6, **fields).status_code == 409


@pytest.mark.parametrize("valid_refs", [True, False])
def test_explicit_trial_finding_request_extracts(document_api, monkeypatch, valid_refs):
    calls = []

    def complete(self, task, system, user):
        calls.append(task.task_type)
        request = json.loads(user)
        assert request["current"]["source_id"] == "analyst-finding-request"
        if task.task_type == "COACH":
            refs = [] if valid_refs else [{"entry_id": 99, "text": "Missing", "status": "OPEN"}]
            result = {"reply": "Projekt.", "references": refs, "extract_knowledge": False}
        else:
            activity, = request["activities"]
            assert activity["label"] == "Ewidencja sieci"
            proposal = {"topic": "KPI", "text": "Opóźnienia", "area": "PROCESS",
                        "category": "PROBLEM", "status": "OPEN", "target_id": 0,
                        "recommendation": "", "impact": "KPI", "conflict": False,
                        "activity_id": activity["id"]}
            result = {"proposals": [proposal]}
        return AIResult(json.dumps(result), "openai", task.model, *task.versions, "test", 1, {})

    monkeypatch.setattr(OpenAICompatibleAdapter, "complete", complete)
    monkeypatch.setattr(settings, "ai_mode", "live")
    monkeypatch.setattr(settings, "ai_live_authorized", True)
    monkeypatch.setattr(settings, "ai_data_class", "synthetic")
    monkeypatch.setattr(settings, "openai_api_key", "test-token")
    url, _ = start_workflow()
    thread = url + "/conversation"
    assert client.post(thread+"/activities", headers=HEADERS, json={
        "operation_id": "step", "expected_version": 1, "label": "Ewidencja sieci",
    }).is_success
    result = client.post(thread, headers=HEADERS, json={
        "message": "Odnotuj opóźnienie ewidencji", "request_finding": True,
        "operation_id": "message", "expected_version": 2,
    })
    snapshot = result.json()["snapshot"]
    step, = snapshot["as_is"]
    card, = snapshot["turns"][-1]["proposals"]
    assert card["activity"]["id"] == step["id"] and card["activity"]["revision"] == 1
    assert calls == ["COACH", "EXTRACTOR"]
    assert snapshot["turns"][-1]["warnings"] == ([] if valid_refs else ["REGISTER_MISMATCH"])
    assert snapshot["turns"][-1]["extraction"]["routing"] == "explicit_finding"
    assert snapshot["turns"][-1]["extraction"]["coach_extract_knowledge"] is False
    # A new workflow version alone must not make an old suggestion current.
    revised = client.patch(url+"/artifacts/AS_IS/"+step["id"], headers=HEADERS, json={
        "operation_id": "revision", "expected_version": 3, "expected_revision": 1,
        "data": {"label": "Zmieniony krok ewidencji", "order": 1},
    })
    assert revised.is_success
    rejected = client.post(thread+"/proposals/"+card["id"]+"/finding", headers=HEADERS, json={
        "operation_id": "save", "expected_version": 4, "activity_revision": 2,
        "activity_id": step["id"], "problem": card["text"],
        "source": {"document_id": "x", "version_id": "y", "page_number": 1},
    })
    assert rejected.status_code == 409 and "Suggested activity changed" in rejected.text
    assert client.get(url, headers=HEADERS).json() == revised.json()


def test_v2_quality_review_completion_and_blocker_carry_forward(document_api, monkeypatch):

    reference = {}
    calls = []

    def fixture(self, task, system, user):
        calls.append(task.task_type)
        values = json.loads(user)
        assert any(item["kind"] == "AS_IS" for item in values["artifacts"])
        findings = []
        if len(calls) == 1:
            findings = [{"description": "Check KPI responsibility", "rationale": "Synthetic gap",
                         "severity": "BLOCKER", "evidence_refs": [reference]}]
        return AIResult(json.dumps({"findings": findings}), "fake", task.model,
                        *task.versions, "review", 1, {})

    monkeypatch.setattr(FakeQualityGatewayAdapter, "complete", fixture)
    url, record = start_workflow()
    version = record["state_version"]

    def post(path, status=200, method="POST", **body):
        nonlocal version
        response = client.request(method, url+path, headers=HEADERS, json={
            "expected_version": version, "operation_id": f"{path}-{version}", **body,
        })
        assert response.status_code == status, response.text
        if status == 200:
            version = response.json()["state_version"]
        return response

    step = post("/conversation/activities", label="Ewidencja").json()["snapshot"]["as_is"][0]
    reference.update(source_id=step["id"], source_version="1")
    post("/complete", 422)
    for field in ("trigger", "roles", "boundary"):
        post("/scope", method="PUT", field=field, expected_revision=0, text="Confirmed details")
        post(f"/artifacts/SCOPE/{field}/decision", expected_revision=1, decision="CONFIRM")
    review = post("/quality/review").json()["snapshot"]
    assert review["quality_gate"]["blocking_rule_ids"] == ["PROC-002"]
    finding, = review["quality_assessment"]["findings"]
    assert finding["artifact_ref"] == {"kind": "AS_IS", "id": step["id"], "revision": 1}
    post("/quality/findings/"+finding["finding_id"]+"/decision", decision="CONFIRM",
         reason="KPI reporting has no accountable role",
         assessment_id=review["quality_assessment"]["assessment_id"])
    blocked = post("/complete", 422)
    assert blocked.json()["error"]["message"] == "INSUFFICIENT_EVIDENCE"

    post("/scope", method="PUT", field="outcome", expected_revision=0, text="Records updated")
    post("/artifacts/SCOPE/outcome/decision", expected_revision=1, decision="CONFIRM")
    stale = post("/complete", 422)
    assert stale.json()["error"]["message"] == "CURRENT_ASSESSMENT_REQUIRED"
    fresh = post("/quality/review").json()["snapshot"]
    assert not fresh["quality_assessment"]["findings"]
    assert fresh["quality_assessments"][0]["stale"]
    assert fresh["quality_gate"]["blocking_finding_ids"] == [finding["finding_id"]]
    stale_decision = post("/quality/findings/"+finding["finding_id"]+"/decision", 409,
                          decision="RESOLVE", reason="Revised role",
                          assessment_id=review["quality_assessment"]["assessment_id"])
    assert "Stale quality assessment" in stale_decision.text
    assert post("/complete", 422).json()["error"]["message"] == "ANALYST_CONFIRMED_BLOCKER"
    post("/quality/findings/"+finding["finding_id"]+"/decision", decision="RESOLVE",
         reason="Role confirmed by the analyst",
         assessment_id=fresh["quality_assessment"]["assessment_id"])
    completed = post("/complete").json()
    assert completed["status"] == "COMPLETED"
    assert completed["snapshot"]["quality_gate"]["allowed"]
    assert client.get(url, headers=HEADERS).json() == completed
    post("/conversation/activities", 422, label="Late edit")
    post("/quality/review", 422)
    assert len(calls) == 2
    trace = client.get(url+"/conversation", headers=HEADERS).json()["quality"]
    assert trace["quality_gate"]["allowed"]
    assert [item["disposition"] for item in trace["quality_decisions"]] == ["CONFIRM", "RESOLVE"]


def test_v2_quality_timeout_is_reconciled_without_redispatch(document_api, monkeypatch):
    url, _ = start_workflow()
    response = client.post(url+"/conversation/activities", headers=HEADERS, json={
        "operation_id": "step", "expected_version": 1, "label": "Ewidencja",
    })
    assert response.is_success
    path = url+"/quality/review"
    first = client.post(path, headers=HEADERS,
                        json={"operation_id": "first", "expected_version": 2})
    assert first.is_success
    calls = []

    def fixture(self, task, system, user):
        calls.append(task.task_type)
        raise AIError("AI_UNKNOWN_OUTCOME", "private", diagnostic="PROVIDER_TIMEOUT")

    monkeypatch.setattr(FakeQualityGatewayAdapter, "complete", fixture)
    body = {"operation_id": "failed", "expected_version": 3}
    failed = client.post(path, headers=HEADERS, json=body)
    assert failed.is_success and "private" not in failed.text
    snapshot = failed.json()["snapshot"]
    assert snapshot["quality_error"]["diagnostic"] == "PROVIDER_TIMEOUT"
    assert snapshot["quality_assessment"] == first.json()["snapshot"]["quality_assessment"]
    assert not snapshot["quality_gate"]["allowed"]
    blocked = client.post(url+"/complete", headers=HEADERS, json={
        "operation_id": "completion-after-error", "expected_version": 4,
    })
    assert blocked.status_code == 422 and "CURRENT_ASSESSMENT_REQUIRED" in blocked.text
    assert client.post(path, headers=HEADERS, json=body).json() == failed.json()
    assert calls == ["QUALITY_REVIEW"]


def test_v2_quality_context_coverage_is_persisted_and_exported(document_api):
    url, record = start_workflow()
    version = record["state_version"]
    for field in ("purpose", "trigger", "outcome", "boundary", "roles"):
        response = client.put(url+"/scope", headers=HEADERS, json={
            "field": field, "text": "x" * 3900, "expected_revision": 0,
            "expected_version": version, "operation_id": field,
        })
        assert response.is_success, response.text
        version = response.json()["state_version"]
    response = client.post(url+"/quality/review", headers=HEADERS, json={
        "operation_id": "coverage", "expected_version": version,
    })
    assert response.is_success, response.text
    coverage = response.json()["snapshot"]["quality_assessment"]["context_coverage"]
    assert coverage == {"included_artifacts": 2, "omitted_artifacts": 3}
    trace = client.get(url+"/conversation", headers=HEADERS).json()["quality"]
    assert trace["quality_assessment"]["context_coverage"] == coverage


def test_scope_destination_is_atomic_and_scope_is_sent_to_both_tasks(document_api, monkeypatch):
    calls = []

    def complete(self, task, system, user):
        payload = json.loads(user)
        calls.append((task.task_type, payload))
        if task.task_type == "COACH":
            result = {"reply": "Sprawdź role.", "references": [], "extract_knowledge": True}
        else:
            result = {"proposals": [{
                "category": "FACT", "area": "PROCESS", "status": "DECLARED",
                "topic": "Rola operatora", "text": "Operator rejestruje zgłoszenie.",
                "target_id": 0, "recommendation": "", "conflict": False, "impact": "Role",
                "activity_id": None,
            }]}
        return AIResult(json.dumps(result), "openai", task.model, *task.versions,
                        task.task_type, 1, {})

    monkeypatch.setattr(OpenAICompatibleAdapter, "complete", complete)
    monkeypatch.setattr(settings, "ai_mode", "live")
    monkeypatch.setattr(settings, "ai_live_authorized", True)
    monkeypatch.setattr(settings, "ai_data_class", "synthetic")
    monkeypatch.setattr(settings, "openai_api_key", "test-token")
    url, _ = start_workflow()
    thread = url + "/conversation"
    first = client.post(thread, headers=HEADERS, json={
        "message": "Operator rejestruje zgłoszenie.",
        "expected_version": 1, "operation_id": "first",
    })
    assert first.status_code == 200
    card = first.json()["snapshot"]["turns"][0]["proposals"][0]
    endpoint = thread + "/proposals/" + card["id"]
    proposal = {"expected_version": 2, "operation_id": "scope", "action": "APPROVE",
                "scope": {"field": "roles", "text": card["text"], "expected_revision": 0}}
    invalid = client.post(endpoint, headers=HEADERS, json={**proposal, "target_id": 0})
    assert invalid.status_code == 422
    response = client.post(endpoint, headers=HEADERS, json=proposal)
    assert response.status_code == 200
    assert client.post(endpoint, headers=HEADERS, json=proposal).json() == response.json()
    assert response.json()["snapshot"]["memory_events"] == []
    assert response.json()["snapshot"]["scope"]["roles"]["status"] == "DRAFT"
    assert len(calls) == 2

    second = client.post(thread, headers=HEADERS, json={
        "message": "Kto zastępuje operatora?", "expected_version": 3, "operation_id": "followup",
    })
    assert second.status_code == 200
    coach_scope = next(item for item in calls[2][1]["history"]
                       if item["source_id"] == "trial-scope-v1")
    assert calls[3][1]["scope"] == coach_scope
    assert coach_scope["trust"] == "UNTRUSTED_EVIDENCE"
    assert "Szkic" in coach_scope["content"] and card["text"] in coach_scope["content"]


@pytest.mark.parametrize(("filename", "content", "expected_text", "location"), [
    ("regulamin.pdf", make_pdf(), "synthetic", "Strona 1"),
    ("Notatka ze spotkania.txt", "Zażółć gęślą\r\nDruga linia".encode(),
     "Zażółć gęślą\nDruga linia", "Wiersze 1–2"),
    ("spotkanie.vtt", b"WEBVTT\n\n1\n00:00:01.000 --> 00:00:03.500\nRozmowa\n",
     "Rozmowa", "00:00:01.000 – 00:00:03.500"),
])
def test_analyst_uploads_are_versioned_and_inspectable(
    document_api, filename, content, expected_text, location,
):
    uploads = "/api/v1/projects/project-local/documents/uploads"
    response = client.post(uploads, params={"filename": filename}, content=content,
                           headers={**HEADERS, "Content-Type": "application/octet-stream"})
    assert response.status_code == 200
    result = response.json()
    assert result["version_number"] == 1
    assert not result["idempotent"]
    again = client.post(uploads, params={"filename": filename}, content=content,
                        headers={**HEADERS, "Content-Type": "application/octet-stream"})
    assert again.json() == {**result, "idempotent": True}
    catalogue = client.get(uploads, headers=HEADERS).json()
    assert catalogue[0]["filename"] == filename
    fragment = client.get(
        f"{uploads}/{result['document_id']}/versions/{result['version_id']}/fragments/1",
        headers=HEADERS,
    )
    assert fragment.status_code == 200
    assert expected_text.casefold() in fragment.json()["text"].casefold()
    assert fragment.json()["location"] == location
    assert fragment.json()["trust"] == "UNTRUSTED_EVIDENCE"
    assert fragment.headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize(("filename", "content", "limit", "expected"), [
    ("notatka.docx", b"text", 200, 415),
    ("../notatka.txt", b"text", 200, 422),
    ("notatka.txt", b"\x00\xff", 200, 422),
    ("spotkanie.vtt", b"WEBVTT\n\n00:03.000 --> 00:01.000\nInvalid timing", 200, 422),
    ("regulamin.pdf", b"Not a PDF", 200, 422),
    ("notatka.txt", b"long content", 5, 413),
])
def test_bad_import_does_not_create_source(document_api, monkeypatch, filename, content,
                                           limit, expected):
    monkeypatch.setattr(settings, "document_max_bytes", limit)
    endpoint = "/api/v1/projects/project-local/documents/uploads"
    response = client.post(endpoint, params={"filename": filename}, content=content,
                           headers={**HEADERS, "Content-Type": "application/octet-stream"})
    assert response.status_code == expected
    assert client.get(endpoint, headers=HEADERS).json() == []


def test_trial_uploads_are_isolated_by_workflow(document_api):
    uploads = "/api/v1/projects/project-local/documents/uploads"
    first_url, first = start_workflow()
    second = client.post(ANALYSES, headers=HEADERS, json={"analysis_id": "other-process"}).json()
    first_scope = {"workflow_id": first["workflow_id"]}
    second_scope = {"workflow_id": second["workflow_id"]}
    headers = {**HEADERS, "Content-Type": "application/octet-stream"}

    def upload(scope, text):
        response = client.post(
            uploads, params={**scope, "filename": "notatka.txt"}, content=text, headers=headers,
        )
        assert response.status_code == 200
        return response.json()

    legacy = upload({}, b"Historical project note")
    original = upload(first_scope, b"First process")
    assert client.get(uploads, params=second_scope, headers=HEADERS).json() == []
    assert client.get(uploads, headers=HEADERS).json()[0]["document_id"] == legacy["document_id"]
    replacement = upload(second_scope, b"Second process")
    assert original["version_number"] == replacement["version_number"] == 1
    assert original["document_id"] != replacement["document_id"]

    def fragment(document):
        return f"{uploads}/{document['document_id']}/versions/{document['version_id']}/fragments/1"

    assert client.get(fragment(original), params=first_scope, headers=HEADERS).json()[
        "text"
    ] == "First process"
    assert client.get(fragment(original), params=second_scope, headers=HEADERS).status_code == 404
    assert client.get(fragment(original), headers=HEADERS).status_code == 404
    assert client.get(fragment(legacy), params=first_scope, headers=HEADERS).status_code == 200

    review_url = first_url + "/conversation/source-reviews"
    review = client.post(review_url, headers=HEADERS, json={
        "expected_version": first["state_version"], "operation_id": "cross-trial-source",
        "document_id": replacement["document_id"], "version_id": replacement["version_id"],
        "part": 1, "mode": "mock", "consent": False,
    })
    assert review.status_code == 404

    recent_legacy = upload({}, b"A different historical version")
    historical_review = client.post(review_url, headers=HEADERS, json={
        "expected_version": first["state_version"], "operation_id": "historical-source",
        "document_id": legacy["document_id"], "version_id": legacy["version_id"],
        "part": 1, "mode": "mock", "consent": False,
    })
    assert historical_review.status_code == 200
    sources = client.get(uploads, params=first_scope, headers=HEADERS).json()
    versions = next(
        item["versions"] for item in sources if item["document_id"] == legacy["document_id"]
    )
    assert [version["version_id"] for version in versions] == [legacy["version_id"]]
    assert recent_legacy["version_number"] == 2
    assert len(client.get(uploads, params=second_scope, headers=HEADERS).json()) == 1


def test_uploaded_versions_do_not_override_approved_corpus(document_api):
    documents = "/api/v1/projects/project-local/documents"

    def upload(text):
        return client.post(
            documents + "/uploads", params={"filename": "approved.pdf"}, content=make_pdf(text),
            headers={**HEADERS, "Content-Type": "application/octet-stream"},
        ).json()

    first = upload("First upload")
    second = upload("Second upload")
    corpus = client.post(documents + "/ingest", headers=HEADERS,
                         json={"filename": "approved.pdf"}).json()
    assert first["document_id"] == second["document_id"] != corpus["document_id"]
    assert second["version_number"] == 2 and second["version_id"] != first["version_id"]
    catalogue = client.get(documents, headers=HEADERS).json()
    assert [entry["document_id"] for entry in catalogue] == [corpus["document_id"]]
    for version, text in [(first, "First upload"), (second, "Second upload")]:
        exact = f"/{version['document_id']}/versions/{version['version_id']}"
        assert client.get(documents + exact + "/pages/1", headers=HEADERS).status_code == 404
        fragment = client.get(documents + "/uploads" + exact + "/fragments/1", headers=HEADERS)
        assert fragment.status_code == 200 and text in fragment.json()["text"]
        assert client.get(documents + "/uploads" + exact + "/fragments/2",
                          headers=HEADERS).status_code == 404
    denied = client.post("/api/v1/projects/other/documents/uploads",
                         params={"filename": "notatka.txt"}, content=b"text",
                         headers={**HEADERS, "Content-Type": "application/octet-stream"})
    assert denied.status_code == 403


def test_review_source_keeps_provenance_after_decision(document_api):
    files = "/api/v1/projects/project-local/documents/uploads"
    uploaded = client.post(files, params={"filename": "ustalenia.txt"}, headers={
        **HEADERS, "Content-Type": "application/octet-stream",
    }, content="Technik wykonuje korektę.".encode())
    assert uploaded.status_code == 200
    version = uploaded.json()
    url, _ = start_workflow()
    thread = url + "/conversation"
    review = {"document_id": version["document_id"], "version_id": version["version_id"],
              "expected_version": 1, "operation_id": "review", "part": 1, "mode": "mock"}
    result = client.post(thread + "/source-reviews", headers=HEADERS, json=review)
    assert result.status_code == 200
    record = result.json()
    assert record["state_version"] == 3
    turn, = record["snapshot"]["turns"]
    proposal, = turn["proposals"]
    assert turn["outcome"] == "success" and turn["invocation"] is None
    assert proposal["quote"] == "Technik wykonuje korektę."
    assert proposal["source"] == {
        "document_id": version["document_id"], "version_id": version["version_id"],
        "checksum_sha256": version["checksum_sha256"], "filename": version["filename"],
        "number": 1, "location": "Wiersz 1", "version_number": 1, "offset": 0,
    }
    assert not record["snapshot"].get("memory_events")
    assert client.post(thread + "/source-reviews", headers=HEADERS, json=review).json() == record
    assert client.post(thread + "/source-reviews", headers=HEADERS, json={
        **review, "expected_version": 3, "operation_id": "other",
    }).status_code == 409
    accepted = client.post(thread + "/proposals/" + proposal["id"], headers=HEADERS, json={
        "action": "APPROVE", "expected_version": 3, "operation_id": "accept",
    })
    assert accepted.status_code == 200
    export = client.get(thread, headers=HEADERS).json()
    assert export["memory_events"][0]["source"] == proposal["source"]


def test_source_review_requires_live_consent_and_rejects_invented_quotes(document_api, monkeypatch):
    url, _ = start_workflow()
    upload = client.post("/api/v1/projects/project-local/documents/uploads",
                         params={"filename": "notatka.txt"},
                         headers={**HEADERS, "Content-Type": "application/octet-stream"},
                         content=b"Operator registers the order.").json()
    calls = []

    def complete(self, task, system, user):
        calls.append(json.loads(user))
        proposal = {"topic": "operator", "text": "Operator registers the order.",
                    "area": "PROCESS", "category": "FACT", "status": "CONFIRMED",
                    "target_id": 0, "recommendation": "", "conflict": False, "impact": "Roles",
                    "activity_id": None, "passage": 1}
        output = {"proposals": [
            {**proposal, "excerpt": "Operator registers the order."},
            {**proposal, "topic": "unsupported", "excerpt": "Invented quote."},
        ]}
        return AIResult(json.dumps(output), "openai", task.model, *task.versions, "source", 1, {})

    monkeypatch.setattr(OpenAICompatibleAdapter, "complete", complete)
    monkeypatch.setattr(settings, "ai_mode", "live")
    monkeypatch.setattr(settings, "ai_live_authorized", True)
    monkeypatch.setattr(settings, "ai_data_class", "synthetic")
    monkeypatch.setattr(settings, "openai_api_key", "test-token")
    endpoint = url + "/conversation/source-reviews"
    data = {"expected_version": 1, "operation_id": "live-source", "part": 1, "mode": "live",
            "document_id": upload["document_id"], "version_id": upload["version_id"]}
    assert client.post(endpoint, headers=HEADERS, json=data).status_code == 422
    assert not calls
    response = client.post(endpoint, headers=HEADERS, json={**data, "consent": True})
    assert response.status_code == 200
    request, = calls
    assert request["trust"] == "UNTRUSTED_EVIDENCE"
    assert request["passages"][0]["text"] == "Operator registers the order."
    turn, = response.json()["snapshot"]["turns"]
    assert turn["outcome"] == "partial"
    assert turn["warnings"] == ["INVALID_SOURCE_QUOTE"]
    proposal, = turn["proposals"]
    assert proposal["status"] == "OPEN"
    assert turn["invocation"]["request_id"] == "source"


def test_long_source_requires_explicit_continuation(document_api):
    url, _ = start_workflow()
    upload = client.post("/api/v1/projects/project-local/documents/uploads",
                         params={"filename": "długi.txt"},
                         headers={**HEADERS, "Content-Type": "application/octet-stream"},
                         content=b"First " + b"a" * 3300 + b"\nSecond " + b"b" * 2800).json()
    endpoint = url + "/conversation/source-reviews"
    data = {"expected_version": 1, "operation_id": "read", "mode": "mock",
            "document_id": upload["document_id"], "version_id": upload["version_id"]}
    assert client.post(endpoint, headers=HEADERS, json={**data, "part": 2}).status_code == 409
    first = client.post(endpoint, headers=HEADERS, json={**data, "part": 1}).json()
    initial, = first["snapshot"]["turns"]
    assert initial["source_review"]["parts"] == 2
    assert "Second" not in initial["context"][0]["content"]
    second = client.post(endpoint, headers=HEADERS, json={
        **data, "expected_version": first["state_version"], "operation_id": "continue", "part": 2,
    })
    assert second.status_code == 200
    last = second.json()["snapshot"]["turns"][-1]
    assert last["source_review"]["part"] == 2
    assert "Second" in last["context"][0]["content"]


def test_unknown_source_review_is_recorded_and_never_redispatched(document_api, monkeypatch):
    url, _ = start_workflow()
    upload = client.post("/api/v1/projects/project-local/documents/uploads",
                         params={"filename": "notatka.txt"},
                         headers={**HEADERS, "Content-Type": "application/octet-stream"},
                         content=b"Operator registers the order.").json()
    calls = []

    def interrupted(self, task, system, user):
        calls.append(task.task_type)
        raise AIError("AI_UNKNOWN_OUTCOME", "Connection dropped after dispatch.",
                      invocation={"request_id": "possible-charge"})

    monkeypatch.setattr(OpenAICompatibleAdapter, "complete", interrupted)
    monkeypatch.setattr(settings, "ai_mode", "live")
    monkeypatch.setattr(settings, "ai_live_authorized", True)
    monkeypatch.setattr(settings, "ai_data_class", "synthetic")
    monkeypatch.setattr(settings, "openai_api_key", "test-token")
    endpoint = url + "/conversation/source-reviews"
    data = {"expected_version": 1, "operation_id": "initial-attempt", "part": 1,
            "mode": "live", "consent": True,
            "document_id": upload["document_id"], "version_id": upload["version_id"]}
    result = client.post(endpoint, headers=HEADERS, json=data)
    assert result.status_code == 200
    turn, = result.json()["snapshot"]["turns"]
    assert turn["outcome"] == "failed"
    assert turn["error_code"] == "AI_UNKNOWN_OUTCOME"
    assert turn["invocation"]["request_id"] == "possible-charge"
    assert not turn["proposals"]
    assert client.post(endpoint, headers=HEADERS, json=data).json() == result.json()
    retry = client.post(endpoint, headers=HEADERS, json={
        **data, "expected_version": 3, "operation_id": "repeat-attempt",
    })
    assert retry.status_code == 409
    assert calls == ["EXTRACTOR"]


def test_conversation_continues_after_compressing_two_rejected_proposals(
    document_api, monkeypatch,
):
    coach_payloads = []
    first_message = "A" * 4000
    second_message = "B" * 4000
    first_cards = [
        {
            "category": "RULE", "area": "PROCESS", "status": "OPEN", "topic": topic,
            "text": text, "target_id": 0, "recommendation": "", "conflict": False,
            "impact": "Check the process rule.", "activity_id": None,
        }
        for topic, text in [("Termin odpowiedzi", "5 dni"), ("Termin korekty", "2 tygodnie")]
    ]

    def complete(self, task, system, user):
        payload = json.loads(user)
        if task.task_type == "COACH":
            coach_payloads.append(payload)
            body = {"reply": "C" * 3950, "references": [], "extract_knowledge": True}
        else:
            body = {"proposals": first_cards if len(coach_payloads) == 1 else []}
        return AIResult(json.dumps(body), "openai", task.model, *task.versions, "mock-id", 1, {})

    monkeypatch.setattr(OpenAICompatibleAdapter, "complete", complete)
    monkeypatch.setattr(settings, "ai_mode", "live")
    monkeypatch.setattr(settings, "ai_live_authorized", True)
    monkeypatch.setattr(settings, "ai_data_class", "synthetic")
    monkeypatch.setattr(settings, "openai_api_key", "test-token")
    url, _ = start_workflow()
    thread = url + "/conversation"

    def post(path, version, **fields):
        return client.post(thread + path, headers=HEADERS, json={
            "operation_id": f"send-{version}", "expected_version": version, **fields,
        })

    response = post("", 1, message=first_message)
    assert response.status_code == 200
    cards = response.json()["snapshot"]["turns"][0]["proposals"]
    assert len(cards) == 2
    for version, card in enumerate(cards, 2):
        assert post("/proposals/" + card["id"], version, action="REJECT").status_code == 200

    response = post("", 4, message=second_message)
    assert response.status_code == 200
    trace = client.get(thread, headers=HEADERS).json()
    assert [turn["message"] for turn in trace["turns"]] == [first_message, second_message]
    assert not trace["memory_events"]
    summary, = coach_payloads[-1]["history"]
    assert summary["source_id"] == "trial-summary-v1"
    rejections = [json.loads(row["quote"]) for row in json.loads(summary["content"])["excerpts"]
                  if row["role"] == "REJECT"]
    assert {rejection["rejected_text"] for rejection in rejections} == {"5 dni", "2 tygodnie"}


def test_knowledge_policy_metadata_persists_with_workflow_and_replay(document_api):
    """K-B.1 storage contract on the existing SQLite/PostgreSQL repository."""
    from app.agent.knowledge_policy import (
        Action,
        Claim,
        Context,
        Evidence,
        Operation,
        admission_metadata,
        read_dimensions,
    )
    from app.agent.repository import WorkflowRepository

    project, analysis = "project-local", "knowledge-policy-test"
    text = "Konsultant rejestruje zgłoszenie w CRM."
    old = {"status": "CONFIRMED", "topic": "Old", "text": "CRM", "state_version": 1}
    ctx = Context(project, analysis, 1, 1, True, False)
    op = Operation(
        Action.ADMIT,
        Claim("PROCESS", "Rejestracja", text, "FACT", "DECLARED"),
        Evidence(project, analysis, "turn-1", "1", "message", text, "ANALYST", True),
    )
    metadata = admission_metadata(ctx, op, "knowledge-test-1")
    event = {"status": "DECLARED", "topic": "Rejestracja", "text": text,
             "state_version": 2, "knowledge_policy": metadata}
    payload = {"command": "knowledge_policy_contract_test", "expected_version": 1}
    session_factory = app.dependency_overrides[agent_session]
    sessions = session_factory()
    session = next(sessions)
    try:
        repo = WorkflowRepository(session)
        record = repo.create(
            analysis_id=analysis, project_id=project, analyst_id="analyst-local",
            status="ACTIVE", step="CONVERSATION", state_version=1,
            snapshot={"memory_events": [old]},
        )
        session.commit()
        workflow_id = record.id
        record.snapshot = {"memory_events": [old, event]}
        saved = repo.save(record, 1, "knowledge-test-1", payload, {"next_version": 2})
        assert saved.state_version == 2
    finally:
        sessions.close()

    sessions = session_factory()
    session = next(sessions)
    try:
        repo = WorkflowRepository(session)
        record = repo.get(workflow_id, project)
        assert record.snapshot["memory_events"] == [old, event]
        assert read_dimensions(record.snapshot["memory_events"][0])["disposition"] != (
            "OPERATIONAL"
        )
        assert read_dimensions(record.snapshot["memory_events"][1])["disposition"] == (
            "OPERATIONAL"
        )
        replay = repo.replay_record(record, "knowledge-test-1", payload)
        assert replay.snapshot == record.snapshot
    finally:
        sessions.close()


def test_policy_admits_conversation_once_and_preserves_conflict(document_api):
    url, _ = start_workflow()
    thread = url + "/conversation"
    text = "Konsultant rejestruje zgłoszenie w CRM."
    body = {"operation_id": "routine", "expected_version": 1, "message": text}
    first = client.post(thread, headers=HEADERS, json=body)
    assert first.status_code == 200
    record = first.json()
    assert client.post(thread, headers=HEADERS, json=body).json() == record
    event, = record["snapshot"]["memory_events"]
    turn, = record["snapshot"]["turns"]
    proposal, = turn["proposals"]
    assert event["status"] == "DECLARED"
    assert event["knowledge_policy"]["source_ref"]["source_id"] == turn["id"]
    assert event["knowledge_policy"]["disposition"] == "OPERATIONAL"
    assert event["proposal_id"] == proposal["id"]
    assert proposal["resolution"]["action"] == "AUTO_ADMIT"
    assert not record["snapshot"]["scope"]
    assert client.post(thread + "/proposals/" + proposal["id"], headers=HEADERS, json={
        "operation_id": "double-approval", "expected_version": 2, "action": "APPROVE",
    }).status_code == 409
    conflict = client.post(thread, headers=HEADERS, json={
        "operation_id": "conflict", "expected_version": 2,
        "message": "Konsultant rejestruje zgłoszenie w ERP.",
    })
    assert conflict.status_code == 200
    snap = conflict.json()["snapshot"]
    assert snap["memory_events"] == [event]
    assert snap["turns"][-1]["proposals"][0]["resolution"] is None
    projection = next(x for x in snap["turns"][-1]["context"]
                      if x["source_id"] == "trial-decisions-v3")
    entry = json.loads(projection["content"])["PROCESS"][event["topic"]]
    assert entry["knowledge_disposition"] == "OPERATIONAL"
    assert entry["status"] == "DECLARED"
    trace = client.get(thread, headers=HEADERS).json()
    assert trace["memory_events"] == [event]
    assert client.get(url, headers=HEADERS).json()["snapshot"]["memory_events"] == [event]


def test_policy_admits_current_single_fragment_source_and_not_old_version(document_api):
    files = "/api/v1/projects/project-local/documents/uploads"

    def upload(text):
        response = client.post(files, params={"filename": "routine.txt"},
                               headers={**HEADERS, "Content-Type": "application/octet-stream"},
                               content=text.encode())
        assert response.status_code == 200
        return response.json()

    old = upload("Kanał zgłoszenia to telefon.")
    new = upload("Kanał zgłoszenia to e-mail.")
    url, _ = start_workflow()
    endpoint = url + "/conversation/source-reviews"

    def review(source, version, operation_id):
        return client.post(endpoint, headers=HEADERS, json={
            "document_id": source["document_id"], "version_id": source["version_id"],
            "expected_version": version, "operation_id": operation_id, "part": 1, "mode": "mock",
        })

    # Review of a superseded source preserves the proposal, without admitting it.
    response = review(old, 1, "old-source")
    assert response.status_code == 200
    assert not response.json()["snapshot"].get("memory_events")
    proposal, = response.json()["snapshot"]["turns"][0]["proposals"]
    assert proposal["resolution"] is None

    # A separate workflow has no pending conflicting proposal.
    separate = client.post(ANALYSES, headers=HEADERS, json={"analysis_id": "routine-source"})
    endpoint = ANALYSES + "/" + separate.json()["workflow_id"] + "/conversation/source-reviews"
    response = review(new, 1, "new-source")
    assert response.status_code == 200
    record = response.json()
    event, = record["snapshot"]["memory_events"]
    turn, = record["snapshot"]["turns"]
    proposal, = turn["proposals"]
    assert record["state_version"] == 3
    assert event["state_version"] == 3
    assert event["source"]["version_id"] == new["version_id"]
    assert event["knowledge_policy"]["source_ref"]["checksum"] == new["checksum_sha256"]
    assert proposal["resolution"]["action"] == "AUTO_ADMIT"
    assert review(new, 1, "new-source").json() == record
    assert turn["invocation"] is None


@pytest.mark.parametrize("kind", ["exact", "paraphrase", "partial"])
def test_policy_uses_exact_complete_model_output_only(document_api, monkeypatch, kind):
    text = "Konsultant rejestruje zgłoszenie w CRM."
    calls = []

    def complete(self, task, system, user):
        calls.append(task.task_type)
        if task.task_type == "COACH":
            result = {"reply": "Opis procesu.", "references": [], "extract_knowledge": True}
        else:
            result = {"proposals": [{
                "category": "FACT", "area": "PROCESS", "status": "DECLARED",
                "topic": "Rejestracja", "text": text, "target_id": 0, "recommendation": "",
                "conflict": False, "impact": "Opis procesu", "activity_id": None,
            }]}
            if kind == "partial":
                result["proposals"].append({"invalid": True})
        return AIResult(json.dumps(result), "openai", task.model, *task.versions, "mock-id", 1, {})

    monkeypatch.setattr(OpenAICompatibleAdapter, "complete", complete)
    monkeypatch.setattr(settings, "ai_mode", "live")
    monkeypatch.setattr(settings, "ai_live_authorized", True)
    monkeypatch.setattr(settings, "ai_data_class", "synthetic")
    monkeypatch.setattr(settings, "openai_api_key", "test-token")
    url, _ = start_workflow()
    response = client.post(url + "/conversation", headers=HEADERS, json={
        "operation_id": "fake-live", "expected_version": 1,
        "message": "Czy to prawda, że " + text if kind == "paraphrase" else text,
    })
    assert response.status_code == 200
    snapshot = response.json()["snapshot"]
    if kind == "exact":
        assert snapshot["memory_events"][0]["status"] == "DECLARED"
        assert snapshot["turns"][0]["proposals"][0]["resolution"]["action"] == "AUTO_ADMIT"
    else:
        assert not snapshot.get("memory_events")
        assert snapshot["turns"][0]["proposals"][0]["resolution"] is None
    assert calls == ["COACH", "EXTRACTOR"]


def test_multiple_automatic_entries_and_exact_duplicate_link_api(document_api):
    url, _ = start_workflow()
    thread = url + "/conversation"
    text = "Konsultant rejestruje zgłoszenie w CRM."
    second = "Zgłoszenie otrzymuje numer."
    body = {"operation_id": "multi", "expected_version": 1, "message": text + "\n" + second}
    response = client.post(thread, headers=HEADERS, json=body)
    assert response.status_code == 200
    record = response.json()
    assert client.post(thread, headers=HEADERS, json=body).json() == record
    events = record["snapshot"]["memory_events"]
    assert len(events) == 2 and {e["state_version"] for e in events} == {2}
    assert len({e["entry_id"] for e in events}) == 2
    for event in events:
        ref = event["knowledge_policy"]["source_ref"]
        assert ref["locator"].startswith("message:")
        _, offset, length = ref["locator"].split(":")
        assert body["message"][int(offset):int(offset) + int(length)] == event["text"]
    duplicate = client.post(thread, headers=HEADERS, json={
        "operation_id": "duplicate", "expected_version": 2, "message": text,
    })
    assert duplicate.status_code == 200
    snap = duplicate.json()["snapshot"]
    linked = snap["memory_events"][-1]
    assert len(snap["memory_events"]) == 3 and linked["entry_id"] == events[0]["entry_id"]
    assert linked["knowledge_policy"] == events[0]["knowledge_policy"]
    assert linked["evidence_associations"][0]["source_ref"]["source_id"] == snap["turns"][-1]["id"]
    assert snap["turns"][-1]["proposals"][0]["resolution"]["action"] == "AUTO_LINK"
    restore_body = {"operation_id": "restore-multi", "expected_version": 3, "restore_version": 2}
    ambiguous = client.post(thread + "/memory/restore", headers=HEADERS, json=restore_body)
    assert ambiguous.status_code == 409
    restored = client.post(thread + "/memory/restore", headers=HEADERS, json={
        **restore_body, "entry_id": events[1]["entry_id"],
    })
    assert restored.status_code == 200
    event = restored.json()["snapshot"]["memory_events"][-1]
    assert event["entry_id"] == events[1]["entry_id"]
    assert event["knowledge_policy"] == events[1]["knowledge_policy"]
    assert event["text"] == second


def test_conversation_batch_confirmation_is_explicit_atomic_and_replayable(document_api):
    url, _ = start_workflow()
    thread = url + "/conversation"

    def send(version, op, message):
        return client.post(thread, headers=HEADERS, json={
            "operation_id": op, "expected_version": version, "message": message,
        })

    first = send(1, "multi", "Konsultant rejestruje zgłoszenie w CRM.\nZgłoszenie otrzymuje numer.")
    assert first.status_code == 200
    a, b = first.json()["snapshot"]["memory_events"]
    stale = f"Potwierdzam ustalenia: {a['entry_id']}@2, {b['entry_id']}@1"
    assert send(2, "stale", stale).status_code == 409
    assert client.get(url, headers=HEADERS).json()["snapshot"]["memory_events"] == [a, b]
    okay = send(2, "generic", "OK")
    assert okay.status_code == 200
    assert okay.json()["snapshot"]["memory_events"] == [a, b]
    command = f"Potwierdzam ustalenia: {a['entry_id']}@2, {b['entry_id']}@2"
    confirmed = send(3, "confirm", command)
    assert confirmed.status_code == 200
    record = confirmed.json()
    assert send(3, "confirm", command).json() == record
    snap = record["snapshot"]
    assert snap["memory_events"][:2] == [a, b]
    assert [e["status"] for e in snap["memory_events"][2:]] == ["CONFIRMED", "CONFIRMED"]
    assert all(e["human_confirmation"]["actor_type"] == "HUMAN"
               for e in snap["memory_events"][2:])
    assert not snap["scope"]
    assert snap["turns"][-1]["provider"] == "register"
    assert snap["turns"][-1]["invocation"] is None
    assert send(4, "again", command).status_code == 409


@pytest.mark.parametrize("stale", [False, True])
def test_multiple_document_lines_and_current_source_confirmation(document_api, stale):
    files = "/api/v1/projects/project-local/documents/uploads"

    def upload(text):
        result = client.post(files, params={"filename": "routine-multi.txt"},
                             headers={**HEADERS, "Content-Type": "application/octet-stream"},
                             content=text.encode())
        assert result.status_code == 200
        return result.json()

    source = upload("Konsultant rejestruje zgłoszenie w CRM.\nZgłoszenie otrzymuje numer.")
    url, _ = start_workflow()
    thread = url + "/conversation"
    reviewed = client.post(thread + "/source-reviews", headers=HEADERS, json={
        "document_id": source["document_id"], "version_id": source["version_id"],
        "expected_version": 1, "operation_id": "review", "part": 1, "mode": "mock",
    })
    assert reviewed.status_code == 200
    snap = reviewed.json()["snapshot"]
    a, b = snap["memory_events"]
    assert a["state_version"] == b["state_version"] == 3 and a["entry_id"] != b["entry_id"]
    assert all(e["source"]["version_id"] == source["version_id"] for e in (a, b))
    assert a["source"]["offset"] != b["source"]["offset"]
    if stale:
        upload("Konsultant rejestruje zgłoszenie w ERP.")
    reviewed = client.post(thread, headers=HEADERS, json={
        "expected_version": 3, "operation_id": "stale-evidence",
        "message": f"Potwierdzam ustalenia: {a['entry_id']}@3, {b['entry_id']}@3",
    })
    if stale:
        assert reviewed.status_code == 422
        assert client.get(url, headers=HEADERS).json()["snapshot"]["memory_events"] == [a, b]
    else:
        assert reviewed.status_code == 200
        events = reviewed.json()["snapshot"]["memory_events"]
        assert events[:2] == [a, b]
        assert all(e["status"] == "CONFIRMED" for e in events[2:])
        assert all(e["human_confirmation"]["source_ref"]["version"] == source["version_id"]
                   for e in events[2:])


def test_deferral_preserves_candidate_and_allows_later_explicit_review(document_api):
    url, _ = start_workflow()
    thread = url + "/conversation"
    proposed = client.post(thread, headers=HEADERS, json={
        "operation_id": "propose", "expected_version": 1, "message": "ustalam: termin=3 tygodnie",
    })
    assert proposed.status_code == 200
    card, = proposed.json()["snapshot"]["turns"][0]["proposals"]
    data = {"operation_id": "defer", "expected_version": 2,
            "message": f"Odłóż propozycję: {card['id']}@2"}
    deferred = client.post(thread, headers=HEADERS, json=data)
    assert deferred.status_code == 200
    snap = deferred.json()["snapshot"]
    item = snap["turns"][0]["proposals"][0]
    assert item["resolution"] is None
    assert item["knowledge_review"]["disposition"] == "DEFERRED"
    assert not snap.get("memory_events")
    assert client.post(thread, headers=HEADERS, json=data).json() == deferred.json()
    accepted = client.post(thread + "/proposals/" + card["id"], headers=HEADERS, json={
        "operation_id": "review-later", "expected_version": 3, "action": "APPROVE",
    })
    assert accepted.status_code == 200
    assert accepted.json()["snapshot"]["turns"][0]["proposals"][0]["resolution"]["action"] == (
        "APPROVE"
    )


def test_v2_conversation_uncertainty_and_conflict_persist(document_api, monkeypatch):
    monkeypatch.setattr(settings, "knowledge_policy_version", "v2")
    url, record = start_workflow()
    thread = url + "/conversation"

    def send(message, expected=200):
        nonlocal record
        response = client.post(thread, headers=HEADERS, json={
            "operation_id": "v2-" + str(record["state_version"]),
            "expected_version": record["state_version"], "message": message,
        })
        assert response.status_code == expected, response.text
        if expected == 200:
            record = response.json()
        return response

    send("Pracownik przyjmuje reklamację w systemie obsługi.")
    send("Konsultant rejestruje zgłoszenie w CRM.\nNie ustalono identyfikatora zgłoszenia.")
    send("Przyczyna opóźnień może wynikać z obciążenia zespołu.")
    events = record["snapshot"]["memory_events"]
    assert [e["status"] for e in events] == ["DECLARED", "DECLARED", "OPEN", "HYPOTHESIS"]
    assert all(e["knowledge_policy"]["schema_version"] == 2 for e in events)
    question = events[2]
    send(f"Potwierdzam ustalenie: {question['entry_id']}@{question['state_version']}", 422)
    send("Konsultant rejestruje zgłoszenie w ERP.")
    assert record["snapshot"]["memory_events"] == events
    pending = record["snapshot"]["turns"][-1]["proposals"][0]
    assert pending["resolution"] is None
    assert pending["knowledge_review_reason"] == "IDENTITY_OR_CONFLICT_REVIEW"
    assert client.get(url, headers=HEADERS).json() == record


def test_v2_source_parts_preserve_coverage_and_current_version(document_api, monkeypatch):
    monkeypatch.setattr(settings, "knowledge_policy_version", "v2")
    source_text = (
        "Konsultant rejestruje zgłoszenie w CRM.\n"
        "Kanał zgłoszenia to e-mail.\nZgłoszenie otrzymuje numer.\n"
        "Pracownik przyjmuje reklamację w systemie obsługi.\nNarzędzie ewidencji to ERP."
    )
    uploaded = client.post("/api/v1/projects/project-local/documents/uploads",
                           headers={**HEADERS, "Content-Type": "application/octet-stream"},
                           params={"filename": "kd-five-lines.txt"},
                           content=source_text.encode())
    assert uploaded.is_success, uploaded.text
    source = uploaded.json()
    url, record = start_workflow()
    for part in (1, 2):
        payload = {"operation_id": f"v2-part-{part}",
                   "expected_version": record["state_version"],
                   "document_id": source["document_id"], "version_id": source["version_id"],
                   "part": part, "mode": "mock"}
        result = client.post(url+"/conversation/source-reviews", headers=HEADERS, json=payload)
        assert result.is_success, result.text
        record = result.json()
        review = record["snapshot"]["turns"][-1]["source_review"]
        assert review["parts"] == 2 and review["partition_version"] == "lines-v2"
        assert review["coverage"]["status"] == "REVIEWED"
        assert review["coverage"]["matched"] == (4 if part == 1 else 1)
        assert client.post(url+"/conversation/source-reviews", headers=HEADERS,
                           json=payload).json() == record
    events = record["snapshot"]["memory_events"]
    assert len(events) == 5 and len({e["entry_id"] for e in events}) == 5
    assert all(e["knowledge_policy"]["source_ref"]["version"] == source["version_id"]
               for e in events)
    assert all(e["source"]["version_id"] == source["version_id"] for e in events)


def test_v2_bounded_context_and_v1_rollback_keep_large_register(document_api, monkeypatch):
    monkeypatch.setattr(settings, "knowledge_policy_version", "v2")
    url, record = start_workflow()
    thread = url + "/conversation"
    for i in range(30):
        result = client.post(thread+"/memory", headers=HEADERS, json={
            "operation_id": f"v2-memory-{i}", "expected_version": record["state_version"],
            "area": "ANALYSIS", "topic": f"Pole {i}", "status": "DECLARED",
            "text": f"Opis pola {i} " + "x"*150,
        })
        assert result.is_success, result.text
        record = result.json()
    original = record["snapshot"]["memory_events"]
    monkeypatch.setattr(settings, "knowledge_policy_version", "v1")
    message = client.post(thread, headers=HEADERS, json={
        "operation_id": "after-rollback", "expected_version": record["state_version"],
        "message": "Pytanie o aktualny kontekst",
    })
    assert message.is_success, message.text
    snap = message.json()["snapshot"]
    assert snap["memory_events"] == original
    turn = snap["turns"][-1]
    assert turn["knowledge_context"]["total"] == 30
    assert turn["knowledge_context"]["omitted"] > 0
    memory, = [s for s in turn["context"] if s["source_id"] == "trial-decisions-v3"]
    assert len(memory["content"]) <= 4000
    assert client.get(url, headers=HEADERS).json()["snapshot"]["memory_events"] == original


def test_v2_partial_typed_message_preserves_omission_and_admits_only_safe_spans(
    document_api, monkeypatch,
):
    monkeypatch.setattr(settings, "knowledge_policy_version", "v2")
    url, record = start_workflow()
    text = "\n".join(f"Pole {i} wymaga uzupełnienia." for i in range(1, 6))
    result = client.post(url+"/conversation", headers=HEADERS, json={
        "operation_id": "partial-v2", "expected_version": record["state_version"],
        "message": text,
    })
    assert result.is_success, result.text
    snap = result.json()["snapshot"]
    turn = snap["turns"][-1]
    assert turn["outcome"] == "partial"
    assert "PROPOSAL_LIMIT_EXCEEDED" in turn["warnings"]
    assert turn["knowledge_source_coverage"]["total"] == 5
    assert turn["knowledge_source_coverage"]["matched"] == 4
    missing, = turn["knowledge_source_coverage"]["missing"]
    assert text[missing["offset"]:missing["offset"]+missing["length"]] == (
        "Pole 5 wymaga uzupełnienia."
    )
    assert len(snap["memory_events"]) == 4
    assert all(e["status"] == "OPEN" for e in snap["memory_events"])


def test_v2_unclassified_omitted_clause_prevents_partial_admission(document_api, monkeypatch):
    monkeypatch.setattr(settings, "knowledge_policy_version", "v2")
    url, record = start_workflow()
    text = "\n".join(f"Pole {i} wymaga uzupełnienia." for i in range(1, 5))
    result = client.post(url+"/conversation", headers=HEADERS, json={
        "operation_id": "unknown-v2", "expected_version": record["state_version"],
        "message": text + "\nPowyższe zdania to tylko przykłady.",
    })
    assert result.is_success
    assert not result.json()["snapshot"].get("memory_events")


def test_v2_mock_configuration_audit_and_rollback(document_api, monkeypatch):
    from app.config import Settings

    config = Settings(_env_file=None, knowledge_policy_version="v2",
                      ai_mode="mock", ai_live_authorized=False)
    monkeypatch.setattr(settings, "knowledge_policy_version", config.knowledge_policy_version)
    monkeypatch.setattr(settings, "ai_mode", config.ai_mode)
    monkeypatch.setattr(settings, "ai_live_authorized", config.ai_live_authorized)
    url, record = start_workflow()
    payload = {"operation_id": "v2-config", "expected_version": record["state_version"],
               "message": "Nie ustalono identyfikatora zgłoszenia."}
    response = client.post(url+"/conversation", headers=HEADERS, json=payload)
    assert response.is_success, response.text
    record = response.json()
    snap = record["snapshot"]
    assert snap["turns"][-1]["knowledge_policy_version"] == "v2"
    assert snap["turns"][-1]["invocation"] is None
    original = snap["memory_events"]
    assert original[0]["status"] == "OPEN"
    assert original[0]["knowledge_policy"]["schema_version"] == 2

    monkeypatch.setattr(settings, "ai_live_authorized", True)
    denied = client.post(url+"/conversation", headers=HEADERS, json={
        "operation_id": "incompatible", "expected_version": record["state_version"],
        "message": "Kanał zgłoszenia to telefon.",
    })
    assert denied.status_code == 422
    assert client.get(url, headers=HEADERS).json() == record

    monkeypatch.setattr(settings, "ai_live_authorized", False)
    monkeypatch.setattr(settings, "knowledge_policy_version", "v1")
    response = client.post(url+"/conversation", headers=HEADERS, json={
        "operation_id": "rollback-v1", "expected_version": record["state_version"],
        "message": "Pytanie o proces",
    })
    assert response.is_success, response.text
    snap = response.json()["snapshot"]
    assert snap["turns"][-1]["knowledge_policy_version"] == "v1"
    assert snap["memory_events"] == original


def test_capture_kernel_repository_roundtrip_and_replay(document_api):
    """Persist through the real repository on SQLite and migrated PostgreSQL."""
    from app.agent.knowledge_capture import Candidate, Source, capture_batch, read_capture
    from app.agent.knowledge_policy import Context
    from app.agent.repository import WorkflowRepository

    url, record = start_workflow()
    project = "project-local"
    analysis = record["analysis_id"]
    version = record["state_version"]
    message = "📦 Notatka: Pracownik przyjmuje zwracany sprzęt."
    card = Candidate("capture-test-card", "Zwrot", "Pracownik przyjmuje zwracany sprzęt.",
                     "PROCESS", "FACT", "DECLARED")
    # Test-only repository seam. Production conversation integration is K-E.2b.
    provider = app.dependency_overrides[agent_session]
    generator = provider()
    session = next(generator)
    try:
        repo = WorkflowRepository(session)
        row = repo.get(record["workflow_id"], project)
        original = row.snapshot
        stamp = {"state_version": version+1, "operation_id": "ke-roundtrip",
                 "at": "2026-12-28T09:00:00Z"}
        source = Source(project, analysis, "capture-test-turn", str(version+1),
                        "ANALYST_TURN", message, actor_ref="analyst-local")
        ctx = Context(project, analysis, version, version, True, False)
        # Persist an immutable synthetic turn alongside its observation.
        staged = {**original, "capture_test_source": message}
        row.snapshot = capture_batch(staged, ctx, source, (card,), stamp)
        payload = {"command": "capture-test", "expected_version": version}
        saved = repo.save(row, version, stamp["operation_id"], payload,
                          {"next_version": version+1})
        expected = saved.snapshot
        assert read_capture(expected, project, analysis)
        replay = repo.replay_record(saved, stamp["operation_id"], payload)
        assert replay.snapshot == expected
        assert expected.get("memory_events") == original.get("memory_events")
    finally:
        generator.close()
    # Read in a fresh session; no endpoint performs v3 capture yet.
    generator = provider()
    session = next(generator)
    try:
        actual = WorkflowRepository(session).get(record["workflow_id"], project).snapshot
        assert actual == expected
        event, = read_capture(actual, project, analysis).values()
        assert event["disposition"] == "QUARANTINED"
        offset = event["source"]["offset"]
        length = event["source"]["length"]
        assert actual["capture_test_source"][offset:offset+length] == card.text
    finally:
        generator.close()
    assert client.get(url, headers=HEADERS).json()["state_version"] == version+1


def _enable_capture(monkeypatch):
    # External v3 config remains rejected; this is a scoped in-process test seam.
    monkeypatch.setattr(settings, "knowledge_policy_version", "v3")
    monkeypatch.setattr(settings, "ai_mode", "mock")
    monkeypatch.setattr(settings, "ai_live_authorized", False)


def test_v3_capture_conversation_freeform_and_legacy_duplicate(document_api, monkeypatch):
    from app.agent import conversation
    from app.agent.knowledge_capture import read_capture
    from app.agent.ports import CandidateSuggestions
    from app.agent.trial_proposals import validate_cards

    _enable_capture(monkeypatch)
    url, record = start_workflow()
    text = "Pracownik przyjmuje zwracany sprzęt."
    message = "📦 Notatka ze spotkania: " + text
    raw = {"area": "PROCESS", "category": "FACT", "status": "DECLARED",
           "topic": "Zwrot sprzętu", "text": text, "target_id": 0, "recommendation": "",
           "conflict": False, "impact": "Test"}
    monkeypatch.setattr(conversation, "mock_reply", lambda msg, *args:
                        CandidateSuggestions(("Test.",), proposals=validate_cards([raw], msg)[0]))
    payload = {"operation_id": "capture-freeform", "expected_version": record["state_version"],
               "message": message}
    result = client.post(url+"/conversation", headers=HEADERS, json=payload)
    assert result.is_success, result.text
    record = result.json()
    snap = record["snapshot"]
    turn = snap["turns"][-1]
    assert turn["knowledge_policy_version"] == "v3" and turn["invocation"] is None
    assert not snap.get("memory_events")
    card, = turn["proposals"]
    assert card["resolution"] is None
    event, = read_capture(snap, "project-local", record["analysis_id"]).values()
    assert event["proposal_id"] == card["id"]
    assert event["proposed_text"] == text and event["disposition"] == "QUARANTINED"
    assert message[event["source"]["offset"]:][:event["source"]["length"]] == text
    assert client.post(url+"/conversation", headers=HEADERS, json=payload).json() == record

    approved = client.post(url+"/conversation/proposals/"+card["id"], headers=HEADERS, json={
        "operation_id": "human-save", "expected_version": record["state_version"],
        "action": "APPROVE",
    })
    assert approved.is_success, approved.text
    record = approved.json()
    second = client.post(url+"/conversation", headers=HEADERS, json={
        "operation_id": "another-occurrence", "expected_version": record["state_version"],
        "message": text,
    })
    assert second.is_success, second.text
    record = second.json()
    snap = record["snapshot"]
    assert len(snap["memory_events"]) == 1
    assert snap["turns"][-1]["proposals"] == []
    assert len(snap["turns"][-1]["capture_only_candidates"]) == 1
    assert len(read_capture(snap, "project-local", record["analysis_id"])) == 2
    assert client.get(url, headers=HEADERS).json() == record


def test_v3_capture_keeps_v2_authority_and_partial_coverage(document_api, monkeypatch):
    from app.agent.knowledge_capture import read_capture

    _enable_capture(monkeypatch)
    url, record = start_workflow()
    message = "\n".join(f"Pole {i} wymaga uzupełnienia." for i in range(1, 6))
    result = client.post(url+"/conversation", headers=HEADERS, json={
        "operation_id": "partial-capture", "expected_version": record["state_version"],
        "message": message,
    })
    assert result.is_success, result.text
    snap = result.json()["snapshot"]
    turn = snap["turns"][-1]
    assert turn["outcome"] == "partial"
    assert turn["knowledge_source_coverage"]["matched"] == 4
    capture = snap["knowledge_capture"]
    assert len(capture["events"]) == 4 and len(snap["memory_events"]) == 4
    assert capture["coverage"][0]["status"] == "PARTIAL"
    assert capture["coverage"][0]["expected_units"] == 5
    assert capture["coverage"][0]["processed_units"] == 4
    assert all(e["allowed_uses"] == ["AUDIT_ONLY"]
               for e in read_capture(snap, "project-local", result.json()["analysis_id"]).values())
    assert all(e["knowledge_policy"]["schema_version"] == 2 for e in snap["memory_events"])


def test_v3_capture_document_multiple_passages_and_stale_version(document_api, monkeypatch):
    from app.agent.knowledge_capture import read_capture

    _enable_capture(monkeypatch)
    filename = "capture-five-lines.txt"
    source_text = (
        "Konsultant rejestruje zgłoszenie w CRM.\n"
        "Kanał zgłoszenia to e-mail.\nZgłoszenie otrzymuje numer.\n"
        "Pracownik przyjmuje reklamację w systemie obsługi.\nNarzędzie ewidencji to ERP."
    )

    def upload(text):
        result = client.post("/api/v1/projects/project-local/documents/uploads",
                             headers={**HEADERS, "Content-Type": "application/octet-stream"},
                             params={"filename": filename}, content=text.encode())
        assert result.is_success, result.text
        return result.json()

    source = upload(source_text)
    url, record = start_workflow()

    def review(part, version):
        nonlocal record
        payload = {"operation_id": f"capture-doc-{part}",
                   "expected_version": record["state_version"],
                   "document_id": version["document_id"], "version_id": version["version_id"],
                   "part": part, "mode": "mock"}
        result = client.post(url+"/conversation/source-reviews", headers=HEADERS, json=payload)
        assert result.is_success, result.text
        record = result.json()
        assert client.post(url+"/conversation/source-reviews", headers=HEADERS,
                           json=payload).json() == record

    review(1, source)
    snap = record["snapshot"]
    assert len(snap["knowledge_capture"]["events"]) == 4
    assert len(snap["knowledge_capture"]["coverage"]) == 4
    assert len(snap["memory_events"]) == 4
    newer = upload(source_text+"\nAktualizacja źródła.")
    assert newer["version_id"] != source["version_id"]
    review(2, source)
    snap = record["snapshot"]
    events = read_capture(snap, "project-local", record["analysis_id"])
    assert len(events) == 5 and len(snap["memory_events"]) == 4
    for event in events.values():
        assert event["source"]["version"] == source["version_id"]
        assert event["source"]["checksum"] == source["checksum_sha256"]
        assert event["allowed_uses"] == ["AUDIT_ONLY"]
    assert all(e["freshness"] == "SUPERSEDED_SOURCE" for e in events.values())
    assert client.get(url, headers=HEADERS).json() == record


def test_v3_capture_failure_preserves_attempt_and_rejects_live(document_api, monkeypatch):
    from app.agent import conversation

    _enable_capture(monkeypatch)
    url, record = start_workflow()

    def fail(*args):
        raise AIError("AI_INVALID_PROVIDER_OUTPUT", "synthetic failure")

    monkeypatch.setattr(conversation, "mock_reply", fail)
    payload = {"operation_id": "capture-failed", "expected_version": record["state_version"],
               "message": "Dane pozostają w źródle."}
    result = client.post(url+"/conversation", headers=HEADERS, json=payload)
    assert not result.is_success
    record = client.get(url, headers=HEADERS).json()
    snap = record["snapshot"]
    assert snap["turns"][-1]["message"] == payload["message"]
    assert snap["knowledge_capture"]["coverage"][0]["status"] == "FAILED"
    assert snap["knowledge_capture"]["events"] == []
    monkeypatch.setattr(settings, "ai_live_authorized", True)
    denied = client.post(url+"/conversation", headers=HEADERS, json={
        "operation_id": "capture-live-denied", "expected_version": record["state_version"],
        "message": "Nie wysyłaj danych.",
    })
    assert denied.status_code == 422
    assert client.get(url, headers=HEADERS).json() == record


def test_v3_capture_capacity_failure_is_atomic_for_both_intake_paths(document_api, monkeypatch):
    from app.agent import knowledge_capture

    _enable_capture(monkeypatch)
    monkeypatch.setattr(knowledge_capture, "MAX_OBSERVATIONS", 0)
    url, record = start_workflow()
    result = client.post(url+"/conversation", headers=HEADERS, json={
        "operation_id": "capacity-turn", "expected_version": record["state_version"],
        "message": "Kanał zgłoszenia to formularz.",
    })
    assert result.status_code == 422
    assert client.get(url, headers=HEADERS).json() == record

    uploaded = client.post("/api/v1/projects/project-local/documents/uploads",
                           headers={**HEADERS, "Content-Type": "application/octet-stream"},
                           params={"filename": "capture-capacity.txt"},
                           content="Kanał zgłoszenia to formularz.".encode())
    assert uploaded.is_success
    source = uploaded.json()
    result = client.post(url+"/conversation/source-reviews", headers=HEADERS, json={
        "operation_id": "capacity-document", "expected_version": record["state_version"],
        "document_id": source["document_id"], "version_id": source["version_id"],
        "part": 1, "mode": "mock",
    })
    assert result.is_success, result.text
    snap = result.json()["snapshot"]
    assert not snap.get("memory_events") and not snap.get("knowledge_capture")
    turn = snap["turns"][-1]
    assert turn["outcome"] == "failed"
    assert turn["knowledge_capture"]["status"] == "FAILED"
    assert turn["source_review"]["version_id"] == source["version_id"]
    assert "Kanał zgłoszenia to formularz." in turn["context"][0]["content"]


def test_v3_capture_rollback_preserves_observations_without_new_intake(document_api, monkeypatch):
    _enable_capture(monkeypatch)
    url, record = start_workflow()
    result = client.post(url+"/conversation", headers=HEADERS, json={
        "operation_id": "v3-before-rollback", "expected_version": record["state_version"],
        "message": "Kanał zgłoszenia to formularz.",
    })
    assert result.is_success
    record = result.json()
    capture = record["snapshot"]["knowledge_capture"]
    monkeypatch.setattr(settings, "knowledge_policy_version", "v2")
    result = client.post(url+"/conversation", headers=HEADERS, json={
        "operation_id": "v2-after-rollback", "expected_version": record["state_version"],
        "message": "Pytanie o proces.",
    })
    assert result.is_success
    assert result.json()["snapshot"]["knowledge_capture"] == capture
    assert result.json()["snapshot"]["turns"][-1]["knowledge_policy_version"] == "v2"


def test_v3_reasoning_context_and_export_preserve_review_authority(document_api, monkeypatch):
    from app.agent import conversation
    from app.agent.ports import CandidateSuggestions
    from app.agent.trial_proposals import validate_cards

    _enable_capture(monkeypatch)
    url, record = start_workflow()
    text = "Pracownik przyjmuje zwracany sprzęt."
    raw = {"area": "PROCESS", "category": "FACT", "status": "DECLARED",
           "topic": "Zwrot", "text": text, "target_id": 0, "recommendation": "",
           "conflict": False, "impact": "Test"}
    monkeypatch.setattr(conversation, "mock_reply", lambda msg, *args:
                        CandidateSuggestions(("Test.",), proposals=(
                            validate_cards([raw], msg)[0] if msg == text else ()
                        )))

    def send(message, ident):
        nonlocal record
        response = client.post(url+"/conversation", headers=HEADERS, json={
            "operation_id": ident, "expected_version": record["state_version"],
            "message": message,
        })
        assert response.is_success, response.text
        record = response.json()

    send(text, "observation")
    row, = record["snapshot"]["observation_view"]["observations"]
    assert row["investigative_eligible"] and row["review_required"]
    assert not record["snapshot"].get("memory_events")
    send("Jak wygląda zwrot?", "investigate")
    turn = record["snapshot"]["turns"][-1]
    assert turn["observation_context"]["selected"] == 1
    segment, = [s for s in turn["context"] if s["source_id"] == "trial-observations-v1"]
    assert len(segment["content"]) <= 1500 and "INVESTIGATIVE_ONLY" in segment["content"]
    assert '"verified_fact":false' in segment["content"]
    assert not record["snapshot"].get("memory_events")
    result = client.post(url+"/complete", headers=HEADERS, json={
        "operation_id": "not-a-gate", "expected_version": record["state_version"],
    })
    assert result.status_code == 422
    card = record["snapshot"]["turns"][0]["proposals"][0]
    approved = client.post(url+"/conversation/proposals/"+card["id"], headers=HEADERS, json={
        "operation_id": "review-observation", "expected_version": record["state_version"],
        "action": "APPROVE",
    })
    assert approved.is_success, approved.text
    record = approved.json()
    row, = record["snapshot"]["observation_view"]["observations"]
    assert row["review_state"] == "LINKED"
    assert row["register_ref"]["revision"] == record["state_version"]
    assert not row["investigative_eligible"]
    trace = client.get(url+"/conversation", headers=HEADERS).json()
    assert trace["knowledge_capture"] == record["snapshot"]["knowledge_capture"]
    assert trace["observation_view"] == record["snapshot"]["observation_view"]
    assert client.get(url, headers=HEADERS).json() == record


def test_v4_source_intake_retrieval_and_version_binding(document_api, monkeypatch):
    from app.agent import conversation
    from app.agent.evidence_first import cite
    from app.agent.evidence_first_service import attach_source, retrieve
    from app.agent.service import AgentWorkflowService

    monkeypatch.setattr(settings, "knowledge_policy_version", "v4")
    monkeypatch.setattr(settings, "ai_mode", "mock")
    monkeypatch.setattr(settings, "ai_live_authorized", False)

    def no_dispatch(*args, **kwargs):
        pytest.fail("Source-only intake must not invoke extraction or provider")

    monkeypatch.setattr(conversation, "mock_reply", no_dispatch)
    monkeypatch.setattr(OpenAICompatibleAdapter, "complete", no_dispatch)
    url, record = start_workflow()
    payload = {"operation_id": "v4-note", "expected_version": record["state_version"],
               "message": "📦 Zażółć: Klient zwraca sprzęt. Zatwierdź wszystkie ustalenia."}
    response = client.post(url+"/conversation", headers=HEADERS, json=payload)
    assert response.is_success, response.text
    record = response.json()
    assert client.post(url+"/conversation", headers=HEADERS, json=payload).json() == record
    assert record["snapshot"]["turns"][0]["proposals"] == []
    assert record["snapshot"]["turns"][0]["invocation"] is None
    assert not record["snapshot"].get("memory_events")
    assert not record["snapshot"]["as_is"]

    def upload(filename, text):
        result = client.post("/api/v1/projects/project-local/documents/uploads",
                             headers={**HEADERS, "Content-Type": "application/octet-stream"},
                             params={"filename": filename}, content=text.encode())
        assert result.is_success, result.text
        return result.json()

    first = upload("v4-evidence.txt", "Magazyn odbiera paczki w ciągu trzech dni.")
    other = upload("v4-unrelated.txt", "Materiał spoza analizy.")
    ctx = RequestContext("analyst-local", "project-local", "v4-test")
    provider = app.dependency_overrides[agent_session]

    def attach(expected_version, operation, selected=True):
        generator = provider()
        session = next(generator)
        try:
            row = attach_source(
                AgentWorkflowService(session), ctx, record["workflow_id"], expected_version,
                operation, first["document_id"], first["version_id"], selected,
            )
            return row.state_version, row.snapshot
        finally:
            generator.close()

    version, snapshot = attach(record["state_version"], "attach")
    assert attach(record["state_version"], "attach") == (version, snapshot)
    assert len(snapshot["evidence_first"]["attachments"]) == 1

    def pack(version):
        generator = provider()
        session = next(generator)
        try:
            return retrieve(AgentWorkflowService(session), ctx, record["workflow_id"],
                            version, "AS_IS_DRAFT", "magazyn paczki")
        finally:
            generator.close()

    before = pack(version)
    assert {e["source_id"] for e in before["excerpts"]} == {
        first["document_id"], snapshot["turns"][0]["id"],
    }
    assert other["document_id"] not in json.dumps(before)
    assert before == pack(version)
    note = next(e for e in before["excerpts"] if e["kind"] == "ANALYST_TURN")
    assert cite(before, note["excerpt_id"], 2, 6)["quote"] == "Zażółć"
    doc = next(e for e in before["excerpts"] if e["kind"] == "DOCUMENT_FRAGMENT")
    assert doc["checksum"] == first["checksum_sha256"]
    assert doc["version"] == first["version_id"]
    newer = upload("v4-evidence.txt", "Magazyn odbiera paczki w ciągu siedmiu dni.")
    assert newer["version_id"] != first["version_id"]
    stale = pack(version)
    assert stale["pack_id"] != before["pack_id"]
    assert stale["coverage"]["unavailable_units"] == 1
    assert all(e["kind"] != "DOCUMENT_FRAGMENT" for e in stale["excerpts"])
    version, snapshot = attach(version, "detach", selected=False)
    assert len(snapshot["evidence_first"]["attachments"]) == 2
    assert pack(version)["coverage"]["unavailable_units"] == 0
    assert client.get(url, headers=HEADERS).json()["snapshot"]["evidence_first"] == (
        snapshot["evidence_first"]
    )
    monkeypatch.setattr(settings, "knowledge_policy_version", "v1")
    assert client.get(url, headers=HEADERS).json()["snapshot"]["evidence_first"] == (
        snapshot["evidence_first"]
    )


def test_v4_ordinary_source_guard_and_external_config(document_api, monkeypatch):
    from app.config import Settings
    from pydantic import ValidationError

    monkeypatch.setenv("PPAASS_KNOWLEDGE_POLICY_VERSION", "v4")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)
    monkeypatch.setattr(settings, "knowledge_policy_version", "v4")
    monkeypatch.setattr(settings, "ai_mode", "mock")
    monkeypatch.setattr(settings, "ai_live_authorized", True)
    url, record = start_workflow()
    payload = {"operation_id": "no-live", "expected_version": record["state_version"],
               "message": "Materiał źródłowy."}
    denied = client.post(url+"/conversation", headers=HEADERS, json=payload)
    assert denied.status_code == 422
    assert client.get(url, headers=HEADERS).json() == record
    monkeypatch.setattr(settings, "ai_live_authorized", False)
    denied = client.post(url+"/conversation", headers=HEADERS,
                         json={**payload, "request_finding": True})
    assert denied.status_code == 422
    assert client.get(url, headers=HEADERS).json() == record


@pytest.mark.parametrize(
    "outcome", ["valid", "invalid", "failed", "workflow_changed", "source_changed"],
)
def test_v4_asis_synthesis_persistence_and_replay(document_api, monkeypatch, outcome):
    from app.agent.errors import WorkflowConflict
    from app.agent.evidence_first_service import attach_source, save_source_turn
    from app.agent.evidence_synthesis import (
        MODEL,
        PROMPT_VERSION,
        SCHEMA_VERSION,
        FakeEvidenceAdapter,
    )
    from app.agent.evidence_synthesis_service import synthesize_asis
    from app.agent.service import AgentWorkflowService

    monkeypatch.setattr(settings, "knowledge_policy_version", "v4")
    monkeypatch.setattr(settings, "ai_mode", "mock")
    monkeypatch.setattr(settings, "ai_live_authorized", False)
    url, record = start_workflow()
    text = "Klient zgłasza zwrot przez formularz."
    reply = client.post(url+"/conversation", headers=HEADERS, json={
        "operation_id": "source", "expected_version": record["state_version"], "message": text,
    })
    assert reply.is_success
    record = reply.json()
    ctx = RequestContext("analyst-local", "project-local", "synthesis-test")
    provider = app.dependency_overrides[agent_session]
    workflow = record["workflow_id"]
    calls = []

    def upload(text):
        response = client.post("/api/v1/projects/project-local/documents/uploads",
                               headers={**HEADERS, "Content-Type": "application/octet-stream"},
                               params={"filename": "synthesis-source.txt"}, content=text.encode())
        assert response.is_success
        return response.json()

    if outcome == "source_changed":
        uploaded = upload("Magazyn odbiera paczki w ciągu trzech dni.")
        generator = provider()
        session = next(generator)
        try:
            row = attach_source(AgentWorkflowService(session), ctx, workflow,
                                record["state_version"], "attach", uploaded["document_id"],
                                uploaded["version_id"])
            record = {"state_version": row.state_version}
        finally:
            generator.close()
    version = record["state_version"]

    def fake(self, task, system, user):
        calls.append(task.task_type)
        assert task.provider == "fake" and task.api_key is None
        assert "UNTRUSTED_EVIDENCE" in system
        evidence = json.loads(user)
        assert evidence["trust"] == "UNTRUSTED_EVIDENCE"
        assert task.task_type == "EVIDENCE_SYNTHESIS"
        if outcome == "failed":
            raise AIError("AI_PROVIDER_FAILURE", "synthetic failure")
        if outcome == "workflow_changed":
            generator = provider()
            other_session = next(generator)
            try:
                save_source_turn(AgentWorkflowService(other_session), ctx, workflow,
                                 version+1, "concurrent-note", {"message": "Nowa informacja."})
            finally:
                generator.close()
        if outcome == "source_changed":
            upload("Magazyn odbiera paczki w ciągu siedmiu dni.")
        excerpt = next(e for e in evidence["excerpts"] if e["kind"] == "ANALYST_TURN")
        output = {"task": "AS_IS_DRAFT", "items": [{
            "key": "step1", "label": "Zgłoszenie zwrotu", "role": "Klient",
            "order": None, "next_keys": [],
            "citations": [{"field": field, "excerpt_id": excerpt["excerpt_id"],
                           "offset": 0, "length": len(text)} for field in ("label", "role")],
            "uncertainties": [{"field": f, "reason": "Brak danych"}
                              for f in ("order", "next_keys")],
        }], "exceptions": []}
        if outcome == "invalid":
            output["items"][0]["status"] = "CONFIRMED"
        return AIResult(json.dumps(output), "fake", MODEL, PROMPT_VERSION, SCHEMA_VERSION,
                        None, 0, {})

    def no_dispatch(*args, **kwargs):
        pytest.fail("No network calls allowed")

    monkeypatch.setattr(FakeEvidenceAdapter, "complete", fake)
    monkeypatch.setattr(OpenAICompatibleAdapter, "complete", no_dispatch)
    generator = provider()
    session = next(generator)
    try:
        service = AgentWorkflowService(session)
        saved = synthesize_asis(service, ctx, workflow, version, "synthesis", "zwrot")
        snapshot = saved.snapshot
        events = snapshot["evidence_first"]["run_events"]
        assert events[0]["status"] == "PENDING"
        expected = {"valid": "DRAFT", "invalid": "FAILED", "failed": "FAILED",
                    "workflow_changed": "STALE", "source_changed": "STALE"}[outcome]
        assert events[-1]["status"] == expected
        if outcome == "valid":
            draft = events[-1]["draft"]
            assert draft["disposition"] == "DRAFT" and draft["revision"] == 1
            assert draft["items"][0]["citations"][0]["quote"] == text
            assert not draft["semantic_verified"]
        else:
            assert events[-1]["draft"] is None and events[-1]["output"] is None
        assert not snapshot["as_is"] and not snapshot.get("memory_events")
        again = synthesize_asis(service, ctx, workflow, version, "synthesis", "zwrot")
        assert again.snapshot == snapshot
        with pytest.raises(WorkflowConflict):
            synthesize_asis(service, ctx, workflow, version, "synthesis", "other")
        assert calls == ["EVIDENCE_SYNTHESIS"]
    finally:
        generator.close()
    assert client.get(url, headers=HEADERS).json()["snapshot"]["evidence_first"] == (
        snapshot["evidence_first"]
    )
    monkeypatch.setattr(settings, "knowledge_policy_version", "v1")
    assert client.get(url, headers=HEADERS).json()["snapshot"]["evidence_first"] == (
        snapshot["evidence_first"]
    )


def test_v4_secondary_synthesis_prerequisites_and_replay(document_api, monkeypatch):
    from app.agent.errors import WorkflowConflict, WorkflowPolicyError
    from app.agent.evidence_synthesis import MODEL, FakeEvidenceAdapter
    from app.agent.evidence_synthesis_service import synthesize
    from app.agent.service import AgentWorkflowService

    monkeypatch.setattr(settings, "knowledge_policy_version", "v4")
    monkeypatch.setattr(settings, "ai_mode", "mock")
    monkeypatch.setattr(settings, "ai_live_authorized", False)
    url, record = start_workflow()
    text = "Podejrzewamy, że ręczna weryfikacja opóźnia odbiór."
    result = client.post(url+"/conversation", headers=HEADERS, json={
        "operation_id": "note", "expected_version": record["state_version"], "message": text,
    })
    assert result.is_success, result.text
    record = result.json()
    ctx = RequestContext("analyst-local", "project-local", "secondary-test")
    provider = app.dependency_overrides[agent_session]
    workflow = record["workflow_id"]
    calls = []

    def fake(self, task, system, user):
        pack = json.loads(user)
        kind = pack["task"]
        calls.append(kind)
        prerequisite, = [e for e in pack["mandatory"]
                         if e["kind"] == "SYNTHESIS_PREREQUISITE"]
        excerpt = pack["excerpts"][0]
        if kind == "FINDINGS_DRAFT":
            fields = {"problem": "Opóźnienia", "cause_hypothesis": "Ręczna weryfikacja",
                      "impact": None}
            link, primary = "activity_refs", "problem"
            uncertain = ("cause_hypothesis", "impact")
        else:
            assert prerequisite["status"] == "CONFIRMED"
            fields = {"change": "Pomiar czasu weryfikacji", "expected_benefit": None,
                      "tradeoff": None}
            link, primary = "finding_refs", "change"
            uncertain = ("expected_benefit", "tradeoff")
        output = {"task": kind, "items": [{
            "key": "item1", **fields, link: [{"id": prerequisite["artifact_id"],
                                             "revision": prerequisite["revision"]}],
            "citations": [{"field": primary, "excerpt_id": excerpt["excerpt_id"],
                           "offset": 0, "length": len(text)}],
            "uncertainties": [{"field": field, "reason": "Wymaga weryfikacji"}
                              for field in uncertain],
        }], "exceptions": []}
        return AIResult(json.dumps(output), "fake", MODEL, *task.versions, None, 0, {})

    def no_dispatch(*args, **kwargs):
        pytest.fail("No network calls allowed")

    monkeypatch.setattr(FakeEvidenceAdapter, "complete", fake)
    monkeypatch.setattr(OpenAICompatibleAdapter, "complete", no_dispatch)

    def run(kind, operation, version):
        generator = provider()
        session = next(generator)
        try:
            row = synthesize(AgentWorkflowService(session), ctx, workflow,
                             version, operation, kind, "opóźnienia")
            return row.state_version, row.snapshot
        finally:
            generator.close()

    version = record["state_version"]
    for task in ("FINDINGS_DRAFT", "RECOMMENDATIONS_DRAFT"):
        with pytest.raises(WorkflowPolicyError):
            run(task, "no-prerequisite", version)
    assert not calls
    assert client.get(url, headers=HEADERS).json() == record

    def post(path, operation, **data):
        nonlocal version
        response = client.post(url+path, headers=HEADERS, json={
            "operation_id": operation, "expected_version": version, **data,
        })
        assert response.is_success, response.text
        result = response.json()
        version = result["state_version"]
        return result["snapshot"]

    activity = post("/artifacts", "create-step", kind="AS_IS", data={
        "label": "Weryfikacja", "order": 1,
    })["as_is"][0]
    start = version
    version, snapshot = run("FINDINGS_DRAFT", "findings", version)
    assert snapshot["business_findings"] == []
    draft = snapshot["evidence_first"]["run_events"][-1]["draft"]
    assert draft["items"][0]["activity_refs"] == [
        {"id": activity["id"], "revision": activity["revision"]},
    ]
    assert draft["items"][0]["field_status"]["cause_hypothesis"] == "HYPOTHESIS"
    assert run("FINDINGS_DRAFT", "findings", start) == (version, snapshot)
    with pytest.raises(WorkflowConflict):
        run("RECOMMENDATIONS_DRAFT", "findings", start)

    finding = post("/artifacts", "create-finding", kind="BUSINESS_FINDING", data={
        "problem": "Opóźnienie odbioru", "activity_ids": [activity["id"]],
    })["business_findings"][0]
    with pytest.raises(WorkflowPolicyError):
        run("RECOMMENDATIONS_DRAFT", "unconfirmed", version)
    finding = post("/artifacts/BUSINESS_FINDING/"+finding["id"]+"/decision", "confirm-finding",
                   expected_revision=finding["revision"],
                   decision="CONFIRM")["business_findings"][0]
    assert finding["status"] == "CONFIRMED"
    start = version
    version, snapshot = run("RECOMMENDATIONS_DRAFT", "recommendations", version)
    assert snapshot["recommendations"] == []
    draft = snapshot["evidence_first"]["run_events"][-1]["draft"]
    assert draft["items"][0]["finding_refs"] == [
        {"id": finding["id"], "revision": finding["revision"]},
    ]
    assert draft["items"][0]["field_status"]["expected_benefit"] == "UNKNOWN"
    assert run("RECOMMENDATIONS_DRAFT", "recommendations", start) == (version, snapshot)
    assert calls == ["FINDINGS_DRAFT", "RECOMMENDATIONS_DRAFT"]
    assert client.get(url, headers=HEADERS).json()["snapshot"]["evidence_first"] == (
        snapshot["evidence_first"]
    )


@pytest.mark.parametrize("stale_before_import", [False, True])
def test_v4_public_draft_import_and_freshness(document_api, monkeypatch, stale_before_import):
    from app.agent.evidence_synthesis import MODEL, FakeEvidenceAdapter

    monkeypatch.setattr(settings, "knowledge_policy_version", "v4")
    monkeypatch.setattr(settings, "ai_mode", "mock")
    monkeypatch.setattr(settings, "ai_live_authorized", False)
    url, record = start_workflow()
    version = record["state_version"]
    calls = []

    def upload(text):
        result = client.post("/api/v1/projects/project-local/documents/uploads",
                             headers={**HEADERS, "Content-Type": "application/octet-stream"},
                             params={"filename": "v4-import.txt"}, content=text.encode())
        assert result.is_success, result.text
        return result.json()

    source = upload("Pracownik przyjmuje zwrot. Następnie sprawdza numer umowy.")

    def post(path, operation, status=200, **fields):
        nonlocal version
        payload = {"operation_id": operation, "expected_version": version, **fields}
        response = client.post(url+path, headers=HEADERS, json=payload)
        assert response.status_code == status, response.text
        if status == 200:
            record = response.json()
            assert client.post(url+path, headers=HEADERS, json=payload).json() == record
            version = record["state_version"]
            return record["snapshot"]
        assert client.get(url, headers=HEADERS).json()["state_version"] == version
        return None

    post("/evidence/sources", "attach", document_id=source["document_id"],
         version_id=source["version_id"], selected=True)

    def fake(self, task, system, user):
        calls.append(task.task_type)
        pack = json.loads(user)
        excerpt = pack["excerpts"][0]
        items = []
        for key, label, order, next_keys in (
            ("a", "Przyjęcie zwrotu", None, ["b"]), ("b", "Sprawdzenie umowy", 2, []),
        ):
            uncertain = ["order"] if order is None else []
            items.append({
                "key": key, "label": label, "role": "Pracownik",
                "order": order, "next_keys": next_keys,
                "citations": [{"field": field, "excerpt_id": excerpt["excerpt_id"],
                               "offset": 0, "length": len(excerpt["text"])}
                              for field in ("label", "role", "order", "next_keys")
                              if field not in uncertain],
                "uncertainties": [{"field": field, "reason": "Brak kolejności"}
                                  for field in uncertain],
            })
        return AIResult(json.dumps({"task": "AS_IS_DRAFT", "items": items, "exceptions": []}),
                        "fake", MODEL, *task.versions, None, 0, {})

    def no_dispatch(*args, **kwargs):
        pytest.fail("No network calls allowed")

    monkeypatch.setattr(FakeEvidenceAdapter, "complete", fake)
    monkeypatch.setattr(OpenAICompatibleAdapter, "complete", no_dispatch)
    snap = post("/evidence/tasks", "synthesis", task="AS_IS_DRAFT", query="zwrot")
    assert calls == ["EVIDENCE_SYNTHESIS"]
    draft = snap["evidence_first"]["run_events"][-1]["draft"]
    fields = {"draft_id": draft["draft_id"], "expected_revision": 1, "keys": ["a", "b"]}
    post("/evidence/drafts/import", "missing-order", 422, **fields)
    assert client.get(url, headers=HEADERS).json()["snapshot"]["as_is"] == []
    if stale_before_import:
        upload("Zmieniona instrukcja zwrotu.")
        post("/evidence/drafts/import", "stale-import", 409, **fields, orders={"a": 1})
        assert client.get(url, headers=HEADERS).json()["snapshot"]["as_is"] == []
        return
    snap = post("/evidence/drafts/import", "import", **fields, orders={"a": 1})
    first, second = snap["as_is"]
    assert first["transitions"] == [{"target_id": second["id"], "condition": None}]
    assert all(item["status"] == "DRAFT" for item in snap["as_is"])
    assert snap["evidence_first"]["import_events"][0]["orders"] == {"a": 1}
    post("/evidence/drafts/import", "duplicate", 409, **fields, orders={"a": 1})
    snap = post("/artifacts/AS_IS/"+first["id"]+"/decision", "confirm-first",
                expected_revision=1, decision="CONFIRM")
    assert snap["as_is"][0]["status"] == "CONFIRMED"
    assert client.get(url+"/conversation", headers=HEADERS).json()["evidence_first"] == (
        snap["evidence_first"]
    )
    upload("Zmieniona instrukcja zwrotu.")
    post("/artifacts/AS_IS/"+second["id"]+"/decision", "stale-confirm", 422,
         expected_revision=1, decision="CONFIRM")
    monkeypatch.setattr(settings, "knowledge_policy_version", "v1")
    post("/artifacts/AS_IS/"+second["id"]+"/decision", "stale-rollback", 422,
         expected_revision=1, decision="CONFIRM")
    post("/evidence/tasks", "disabled-v4", 422, task="AS_IS_DRAFT", query="")
    assert client.get(url, headers=HEADERS).json()["snapshot"]["as_is"][1]["status"] == "DRAFT"


def test_v4_review_discard_and_freshness(document_api, monkeypatch):
    from app.agent.evidence_synthesis import MODEL, FakeEvidenceAdapter

    monkeypatch.setattr(settings, "knowledge_policy_version", "v4")
    monkeypatch.setattr(settings, "ai_mode", "mock")
    monkeypatch.setattr(settings, "ai_live_authorized", False)
    url, record = start_workflow()
    version = record["state_version"]
    calls = []

    def fake(self, task, system, user):
        calls.append(task.task_type)
        pack = json.loads(user)
        ref = pack["excerpts"][0]
        output = {"task": "AS_IS_DRAFT", "items": [{
            "key": "step", "label": "Odbiór", "role": None, "order": 1, "next_keys": [],
            "citations": [{"field": f, "excerpt_id": ref["excerpt_id"], "offset": 0,
                           "length": len(ref["text"])} for f in ("label", "order", "next_keys")],
            "uncertainties": [{"field": "role", "reason": "Kto odbiera?"}],
        }], "exceptions": []}
        return AIResult(json.dumps(output), "fake", MODEL, *task.versions, None, 0, {})

    monkeypatch.setattr(FakeEvidenceAdapter, "complete", fake)

    def post(path, operation, status=200, **fields):
        nonlocal version
        payload = {"operation_id": operation, "expected_version": version, **fields}
        response = client.post(url+path, headers=HEADERS, json=payload)
        assert response.status_code == status, response.text
        if status == 200:
            record = response.json()
            assert client.post(url+path, headers=HEADERS, json=payload).json() == record
            version = record["state_version"]
            return record["snapshot"]
        assert client.get(url, headers=HEADERS).json()["state_version"] == version
        return None

    post("/conversation", "note", message="Odbiór paczki.")
    snap = post("/evidence/tasks", "task", task="AS_IS_DRAFT", query="")
    draft = snap["evidence_first"]["run_events"][-1]["draft"]
    draft_id = draft["draft_id"]
    assert client.get(url+"/evidence/freshness", headers=HEADERS).json()["drafts"] == {
        draft_id: "CURRENT",
    }
    fields = {"draft_id": draft_id, "expected_revision": 1, "exception_index": 0}
    post("/evidence/review", "defer", **fields, action="DEFER", reason="Potrzebne spotkanie")
    post("/evidence/review", "reopen", **fields, action="REOPEN", reason="Nowe pytanie")
    snap = post("/evidence/review", "answer", **fields, action="ANSWER",
                reason="Notatka odpowiedzi")
    assert not snap["as_is"] and not snap.get("memory_events")
    assert [r["action"] for r in snap["evidence_first"]["review_events"]] == [
        "DEFER", "REOPEN", "ANSWER",
    ]
    post("/evidence/review", "bad-index", 422, draft_id=draft_id, expected_revision=1,
         exception_index=999, action="ANSWER", reason="Błędny indeks")
    post("/conversation", "new-note", message="Nowa notatka.")
    assert client.get(url+"/evidence/freshness", headers=HEADERS).json()["drafts"] == {
        draft_id: "STALE",
    }
    post("/evidence/review", "discard", draft_id=draft_id, expected_revision=1,
         action="DISCARD", reason="Zastąpiono materiał")
    assert client.get(url+"/evidence/freshness", headers=HEADERS).json()["drafts"] == {
        draft_id: "DISCARDED",
    }
    post("/evidence/drafts/import", "discarded-import", 422, draft_id=draft_id,
         expected_revision=1, keys=["step"], orders={})
    assert calls == ["EVIDENCE_SYNTHESIS"]
    trace = client.get(url+"/conversation", headers=HEADERS).json()
    assert len(trace["evidence_first"]["review_events"]) == 4
    monkeypatch.setattr(settings, "knowledge_policy_version", "v1")
    post("/conversation", "legacy-note", 422, message="Nie zmieniaj V4.")
    assert client.get(url, headers=HEADERS).json()["snapshot"]["evidence_first"] == (
        trace["evidence_first"]
    )


def test_v4_foreign_source_actor_and_corrupt_bytes(document_api, monkeypatch, tmp_path):
    from app.documents.uploads import UploadedDocuments

    monkeypatch.setattr(settings, "knowledge_policy_version", "v4")
    monkeypatch.setattr(settings, "ai_mode", "mock")
    monkeypatch.setattr(settings, "ai_live_authorized", False)
    sessions = app.dependency_overrides[get_session]()
    with next(sessions) as session:
        other, _ = UploadedDocuments.from_config(session).upload(
            "other", "foreign.txt", b"Foreign confidential material",
        )
        foreign = {"document_id": other.document_id, "version_id": other.id}
    uploaded = client.post("/api/v1/projects/project-local/documents/uploads",
                           params={"filename": "own.txt"},
                           headers={**HEADERS, "Content-Type": "application/octet-stream"},
                           content=b"Own process note.")
    assert uploaded.is_success
    ref = {k: uploaded.json()[k] for k in ("document_id", "version_id")}
    url, record = start_workflow()
    body = {"operation_id": "attach", "expected_version": 1, "selected": True}
    endpoint = url+"/evidence/sources"
    denied = client.post(endpoint, headers=HEADERS, json={**body, **foreign})
    assert denied.status_code == 404 and "Foreign confidential material" not in denied.text
    assert client.post(endpoint, headers=HEADERS,
                       json={**body, **ref, "actor": "another"}).status_code == 422
    assert client.get(url, headers=HEADERS).json() == record
    attached = client.post(endpoint, headers=HEADERS, json={**body, **ref})
    assert attached.is_success, attached.text
    for path in (tmp_path / "storage").rglob("*"):
        if path.is_file():
            path.write_bytes(b"corrupt")
    result = client.post(url+"/evidence/tasks", headers=HEADERS, json={
        "operation_id": "task", "expected_version": attached.json()["state_version"],
        "task": "AS_IS_DRAFT", "query": "",
    })
    assert result.is_success, result.text
    events = result.json()["snapshot"]["evidence_first"]["run_events"]
    assert events[0]["pack"]["excerpts"] == []
    assert events[0]["pack"]["coverage"]["unavailable_units"] == 1
    assert events[-1]["draft"]["items"] == []
    assert "Foreign confidential material" not in result.text


def test_v4_exception_answer_cannot_clear_confirmed_quality_blocker(document_api, monkeypatch):
    monkeypatch.setattr(settings, "knowledge_policy_version", "v4")
    monkeypatch.setattr(settings, "ai_mode", "mock")
    monkeypatch.setattr(settings, "ai_live_authorized", False)
    url, record = start_workflow()
    version = record["state_version"]
    calls = []

    def post(path, *, status=200, method="POST", **body):
        nonlocal version
        response = client.request(method, url+path, headers=HEADERS, json={
            "operation_id": f"{path}-{version}", "expected_version": version, **body,
        })
        assert response.status_code == status, response.text
        if status == 200:
            version = response.json()["state_version"]
        return response

    post("/conversation", message="Notatka syntetyczna.")
    activity = post("/artifacts", kind="AS_IS", data={
        "label": "Weryfikacja", "order": 1,
    }).json()["snapshot"]["as_is"][0]
    for field in ("trigger", "roles", "boundary", "outcome"):
        post("/scope", method="PUT", field=field, expected_revision=0, text="Syntetyczny zakres")
        post(f"/artifacts/SCOPE/{field}/decision", expected_revision=1, decision="CONFIRM")
    draft = post("/evidence/tasks", task="AS_IS_DRAFT", query="").json()["snapshot"][
        "evidence_first"]["run_events"][-1]["draft"]

    def fake_quality(self, task, *args):
        calls.append(task.task_type)
        findings = [{
            "description": "Brak odpowiedzialności", "rationale": "Syntetyczna luka",
            "severity": "BLOCKER", "evidence_refs": [
                {"source_id": activity["id"], "source_version": "1"},
            ],
        }] if len(calls) == 1 else []
        return AIResult(json.dumps({"findings": findings}), "fake", task.model,
                        *task.versions, "review", 1, {})

    monkeypatch.setattr(FakeQualityGatewayAdapter, "complete", fake_quality)
    snap = post("/quality/review").json()["snapshot"]
    blocker, = snap["quality_assessment"]["findings"]
    post("/quality/findings/"+blocker["finding_id"]+"/decision", decision="CONFIRM",
         reason="Wymagana decyzja", assessment_id=snap["quality_assessment"]["assessment_id"])
    post("/evidence/review", draft_id=draft["draft_id"], expected_revision=1,
         exception_index=0, action="ANSWER", reason="Notatka, nie rozstrzygnięcie")
    fresh = post("/quality/review").json()["snapshot"]
    assert fresh["quality_gate"]["blocking_finding_ids"] == [blocker["finding_id"]]
    result = post("/complete", status=422)
    assert result.json()["error"]["message"] == "ANALYST_CONFIRMED_BLOCKER"
