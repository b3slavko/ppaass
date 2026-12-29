"""Actual V4 workflow through isolated SQLite and a blocked provider transport."""
import hashlib
import json
from copy import deepcopy
from datetime import UTC, datetime, timedelta

import pytest
from app.agent.errors import WorkflowPolicyError
from app.agent.evidence_first import digest, read_manifest
from app.agent.evidence_live_output import WIRE_V4, locate_quote, resolve_quotes
from app.ai import gateway
from app.ai.gateway import AIError
from app.ai.v4_live_guard import check_consent
from app.ai.v4_live_preflight import WIRE_V1, wire_contract
from app.ai.v4_live_runner import IsolatedEvidenceRun
from app.config import settings

NOW = datetime(2026, 12, 28, 12, tzinfo=UTC)
TASKS = ("AS_IS_DRAFT", "FINDINGS_DRAFT", "RECOMMENDATIONS_DRAFT")
NOTE = "Pracownik przyjmuje zwrot sprzętu."
DOC = "Zespół podejrzewa opóźnienie odbioru."
MODEL = "gpt-4.1-mini"
KEY = "synthetic-transport-key"


def inputs():
    bundle = json.dumps({"schema_version": 1, "cases": [{
        "id": "returns", "notes": [NOTE], "documents": [{"id": "procedure", "text": DOC}],
        "queries": dict.fromkeys(TASKS, "zwrot"),
    }]}).encode()
    body = {
        "schema_version": 1, "run_id": "kf4-run", "commit": "a"*40,
        "data_class": "synthetic", "attested": True,
        "expires_at": (NOW+timedelta(hours=1)).isoformat(),
        "provider": "openai", "base_url": "https://api.openai.com/v1",
        "max_calls": 3, "bundle_sha256": hashlib.sha256(bundle).hexdigest(),
        "models": {task: {"requested": MODEL, "returned": [MODEL],
                          "temperature": None, "reasoning_effort": None} for task in TASKS},
        "operations": [{"id": f"op{i}", "case": "returns", "repeat": 1, "task": task}
                       for i, task in enumerate(TASKS, 1)],
    }
    raw = json.dumps(body).encode()
    consent = check_consent(raw, hashlib.sha256(raw).hexdigest(), bundle, "a"*40, now=NOW)
    return consent, bundle


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "environment", "local")
    monkeypatch.setattr(settings, "knowledge_policy_version", "v4")
    monkeypatch.setattr(settings, "ai_mode", "mock")
    monkeypatch.setattr(settings, "ai_live_authorized", False)
    monkeypatch.setattr(settings, "ai_automated_test", False)
    monkeypatch.setattr(settings, "database_url", "sqlite:///forbidden-existing.db")
    monkeypatch.setattr(settings, "document_storage_dir", str(tmp_path/"forbidden"))
    root = tmp_path/"runs"
    root.mkdir(mode=0o700)
    consent, bundle = inputs()
    with IsolatedEvidenceRun.create(root, consent, bundle, KEY, clock=lambda: NOW) as run:
        yield run
    assert not (tmp_path/"forbidden").exists()


def transport(monkeypatch, run, outcome="valid"):
    calls = []

    class Reply:
        headers = {"x-request-id": "fake-request"}

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def read(self, size):
            return self.raw

    class Opener:
        def open(self, request, timeout):
            request_body = json.loads(request.data)
            pack = json.loads(request_body["messages"][1]["content"])
            kind = pack["task"]
            calls.append(kind)
            assert run.budget_snapshot()["used"] == len(calls)
            assert request_body["response_format"]["type"] == "json_schema"
            assert all(e["text"] in (NOTE, DOC) for e in pack["excerpts"])
            assert KEY not in request.data.decode()
            excerpt = next(e for e in pack["excerpts"] if NOTE in e["text"])

            def refs(fields):
                return [{"field": field, "excerpt_id": excerpt["excerpt_id"],
                         "offset": 0, "length": len(NOTE)} for field in fields]

            def unknown(fields):
                return [{"field": f, "reason": "Brak danych"} for f in fields]

            exceptions = []
            if kind == TASKS[0]:
                item = {"key": "step", "label": "Przyjęcie zwrotu", "role": "Pracownik",
                        "order": None, "next_keys": [], "evidence": {
                            field: {"quote": text, "additional_quotes": [], "uncertainty": None}
                            for field, text in (("label", "tu."), ("role", "Pracownik"))
                        }}
                item["evidence"].update(order={"uncertainty": "Brak danych"},
                                        next_keys={"uncertainty": "Brak danych"})
                if outcome == "missing-field":
                    del item["evidence"]["role"]
                if outcome == "quote-missing":
                    item["evidence"]["label"]["quote"] = "Przesłano przypomnienie."
                if outcome == "quote-ambiguous":
                    item["evidence"]["label"]["quote"] = "r"
                if outcome == "old-excerpt-id":
                    item["evidence"]["label"]["quote"] = {
                        "excerpt_id": excerpt["excerpt_id"], "text": "tu.",
                    }
                if outcome == "legacy-offsets":
                    del item["evidence"]
                    item.update(citations=[{"field": "label", "excerpt_id": excerpt["excerpt_id"],
                                            "offset": 204, "length": 229}],
                                uncertainties=[])
                exceptions = [{"kind": "MISSING", "target": None,
                               "question": "Czy zmierzono opóźnienie?", "quotes": [DOC]}]
                if outcome == "unknown-target":
                    exceptions[0]["target"] = {"item_key": "missing", "field": "order"}
            else:
                required = next(e for e in pack["mandatory"]
                                if e["kind"] == "SYNTHESIS_PREREQUISITE")
                link = [{"id": required["artifact_id"], "revision": required["revision"]}]
                if kind == TASKS[1]:
                    item = {"key": "finding", "problem": "Opóźnienie", "cause_hypothesis": None,
                            "impact": None, "activity_refs": link, "citations": refs(("problem",)),
                            "uncertainties": unknown(("cause_hypothesis", "impact"))}
                else:
                    assert required["status"] == "CONFIRMED"
                    item = {"key": "rec", "change": "Pomiar czasu", "expected_benefit": None,
                            "tradeoff": None, "finding_refs": link, "citations": refs(("change",)),
                            "uncertainties": unknown(("expected_benefit", "tradeoff"))}
            if outcome == "invalid":
                item["status"] = "CONFIRMED"
            if outcome == "timeout":
                raise TimeoutError()
            reply = Reply()
            reply.raw = json.dumps({
                "model": MODEL, "usage": {"total_tokens": 23},
                "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(
                    {"task": kind, "items": [item], "exceptions": exceptions},
                )}}],
            }).encode()
            return reply

    monkeypatch.setattr(gateway, "build_opener", lambda handler: Opener())

    def no_network(*args, **kwargs):
        pytest.fail("No real transport allowed")

    monkeypatch.setattr(gateway, "urlopen", no_network)
    return calls


def test_three_tasks_actual_domain_with_human_gate(isolated, monkeypatch):
    run = isolated
    calls = transport(monkeypatch, run)
    run.prepare("returns", 1)
    first = run.synthesize("op1")
    assert first["status"] == "DRAFT" and first["live"]["usage"]["total_tokens"] == 23
    assert not first["draft"]["semantic_verified"]
    citation = first["draft"]["items"][0]["citations"][0]
    assert citation["quote"] == "tu."
    assert (citation["offset"], citation["length"]) == (NOTE.index("tu."), 3)
    exception = first["draft"]["exceptions"][0]
    assert exception["field"] == "task"
    excerpt, = [e for e in run.operation_pack("op1")["excerpts"] if e["text"] == DOC]
    assert exception["excerpt_ids"] == [excerpt["excerpt_id"]]
    assert run.synthesize("op1") == first
    assert calls == [TASKS[0]]
    run.import_items("op1", ["step"], {"step": 1})
    second = run.synthesize("op2")
    assert second["status"] == "DRAFT"
    snapshot = run.import_items("op2", ["finding"], {})
    finding, = snapshot["business_findings"]
    assert finding["status"] == "DRAFT"
    # No automatic confirmation; exact review token and named finding required.
    with pytest.raises(WorkflowPolicyError):
        run.confirm_finding("op2", finding["id"], 1, "wrong")
    with pytest.raises(WorkflowPolicyError):
        run.synthesize("op3")
    assert run.budget_snapshot()["used"] == 2
    token = run.review_token("op2", finding["id"], 1)
    run.confirm_finding("op2", finding["id"], 1, token)
    third = run.synthesize("op3")
    assert third["status"] == "DRAFT"
    final = run.import_items("op3", ["rec"], {})
    assert final["recommendations"][0]["status"] == "DRAFT"
    assert final["business_findings"][0]["status"] == "CONFIRMED"
    assert not final.get("memory_events")
    assert calls == list(TASKS)
    assert run.budget_snapshot()["used"] == 3
    assert KEY not in json.dumps(final)
    manifest = final["evidence_first"]
    assert read_manifest(final, manifest["project_id"], manifest["analysis_id"]) == manifest
    corrupt = deepcopy(final)
    corrupt["evidence_first"]["run_events"][0]["live"]["context_digest"] = "0"*64
    with pytest.raises(WorkflowPolicyError):
        read_manifest(corrupt, manifest["project_id"], manifest["analysis_id"])

    # Older stored stages retain their original contract alongside newer ones.
    historical = deepcopy(final)
    stage, finish = historical["evidence_first"]["run_events"][:2]
    prompt, schema, output, system = wire_contract(TASKS[0], config_version=WIRE_V1)
    stage.update(prompt_version=prompt, schema_version=schema)
    stage["live"].update(config_version=WIRE_V1, prompt_digest=digest(system),
                         schema_digest=digest(output))
    legacy_output = resolve_quotes(stage["pack"], finish["output"], config_version=WIRE_V4)
    finish.update(output=legacy_output, output_digest=digest(legacy_output))
    finish["live"]["response_digest"] = finish["output_digest"]
    read_manifest(historical, manifest["project_id"], manifest["analysis_id"])
    stage["live"]["config_version"] = "unrecognized"
    with pytest.raises(WorkflowPolicyError):
        read_manifest(historical, manifest["project_id"], manifest["analysis_id"])


@pytest.mark.parametrize("outcome", [
    "invalid", "timeout", "missing-field", "quote-missing", "quote-ambiguous", "legacy-offsets",
    "old-excerpt-id",
    "unknown-target",
])
def test_failed_attempt_persists_without_retry(isolated, monkeypatch, outcome):
    calls = transport(monkeypatch, isolated, outcome)
    isolated.prepare("returns", 1)
    failed = isolated.synthesize("op1")
    assert failed["status"] == "FAILED" and failed["draft"] is None
    assert failed["output"] is None and failed["live"]["attempt_ordinal"] == 1
    assert isolated.budget_snapshot()["stopped"]
    assert isolated.synthesize("op1") == failed
    with pytest.raises(AIError):
        isolated.synthesize("op2")
    assert calls == [TASKS[0]]


def test_unqualified_quote_must_be_unique_across_pack():
    quote = "Magazyn potwierdza odbiór."
    current = "Po sprawdzeniu numeru: " + quote
    assert locate_quote(quote, {"procedure": current, "interview": "Inny krok."}) == (
        "procedure", current.index(quote), len(quote),
    )
    with pytest.raises(WorkflowPolicyError):
        locate_quote(quote, {"procedure": current, "archive": quote})
    with pytest.raises(WorkflowPolicyError):
        locate_quote(quote, {"procedure": current + " " + quote})


def test_unapproved_bundle_cannot_create_run(tmp_path):
    consent, bundle = inputs()
    with pytest.raises(AIError):
        IsolatedEvidenceRun.create(tmp_path, consent, bundle+b" ", KEY, clock=lambda: NOW)
    assert not list(tmp_path.iterdir())


def test_source_corruption_stops_before_transport(isolated, monkeypatch):
    calls = transport(monkeypatch, isolated)
    isolated.prepare("returns", 1)
    directory = isolated._budget.directory
    files = [p for p in (directory/"documents").rglob("*") if p.is_file()]
    assert len(files) == 1
    files[0].write_bytes(b"not authorized")
    with pytest.raises(AIError):
        isolated.synthesize("op1")
    assert not calls and isolated.budget_snapshot()["stopped"]
    assert isolated.budget_snapshot()["used"] == 0


def test_snapshot_mutation_stops_before_transport(isolated, monkeypatch):
    from app.agent.models import WorkflowRecord

    calls = transport(monkeypatch, isolated)
    exposed = isolated.prepare("returns", 1)
    exposed["turns"][0]["message"] = "Not authorized"
    # Caller-facing snapshot is detached, but direct DB tampering is detected.
    state = isolated._states[("returns", 1)]
    record = isolated._session.get(WorkflowRecord, state.workflow_id)
    assert record.snapshot["turns"][0]["message"] == NOTE
    record.snapshot = exposed
    isolated._session.commit()
    with pytest.raises(AIError):
        isolated.synthesize("op1")
    assert not calls and isolated.budget_snapshot()["stopped"]


def test_raw_evidence_retained_and_bound_to_reservation(isolated, monkeypatch):
    from app.agent.evidence_first import digest, encode

    transport(monkeypatch, isolated)
    isolated.prepare("returns", 1)
    finish = isolated.synthesize("op1")
    directory = isolated._budget.directory
    assert (directory/"consent.raw").read_bytes() == isolated._budget._consent.raw
    bundle = (directory/"bundle.json").read_bytes()
    assert hashlib.sha256(bundle).hexdigest() == isolated._budget._consent.public()["bundle_sha256"]
    receipt = json.loads((directory/"responses"/"op1.json").read_text())
    assert receipt["metadata"] == finish["live"]
    assert digest(receipt["response"]) == finish["output_digest"]
    attempt = json.loads((directory/"attempts"/"op1.json").read_text())
    state = isolated._states[("returns", 1)]
    pack = isolated._record(state).snapshot["evidence_first"]["run_events"][0]["pack"]
    assert attempt["context_sha256"] == hashlib.sha256(encode(pack["context"]).encode()).hexdigest()
    assert KEY not in (directory/"responses"/"op1.json").read_text()
