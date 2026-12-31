"""Extraction-only manifests cannot request synthesis or publish a draft."""
import json

import pytest
from app.agent.errors import WorkflowPolicyError
from app.ai import gateway
from app.ai.v4_live_export import reconcile
from app.ai.v4_live_runner import IsolatedEvidenceRun
from app.config import settings
from test_v4_live_runner import KEY, MODEL, NOW
from test_v4_live_split import freeze


@pytest.mark.parametrize("version", [4, 5, 6, 7, 8, 9, 10, 11, 12])
@pytest.mark.parametrize("stages,limit", [(["extract"], 2), (["review"], 1),
                                          (["extract", "review", "flow"], 3)])
def test_exact_scope(tmp_path, version, stages, limit):
    with pytest.raises(gateway.AIError):
        freeze(tmp_path, schema_version=version, stages=stages, max_calls=limit)


@pytest.mark.parametrize("version", [4, 5, 6, 7, 8, 9, 10, 11, 12])
@pytest.mark.parametrize("fault", ["ok", "missing", "extra", "type", "duplicate", "timeout",
                                    "ignore", "partial"])
def test_extract_only(tmp_path, monkeypatch, version, fault):
    for name, value in {"environment": "local", "ai_mode": "mock", "ai_live_authorized": False,
                        "ai_automated_test": False, "knowledge_policy_version": "v4"}.items():
        monkeypatch.setattr(settings, name, value)
    root = tmp_path / "private"
    root.mkdir(mode=0o700)
    consent, bundle = freeze(root, schema_version=version, stages=["extract"], max_calls=1)
    calls = []

    class Transport:
        headers = {}

        def open(self, request, timeout):
            payload = json.loads(request.data)
            schema = payload["response_format"]["json_schema"]["schema"]
            ctx = json.loads(payload["messages"][1]["content"])
            calls.append(ctx["stage"])
            if version == 11:
                schema = schema["properties"]["spans"]
            assert schema["required"] == [f"R{i}" for i in range(1, 6)]
            if fault == "timeout":
                raise TimeoutError()
            rows = {k: dict(status="CURRENT", action=True, rule=True, end=k == "R2",
                            approval=False, metric=False, gap=False, actor=None)
                    for k in schema["required"]}
            if version in (10, 11):
                for key, row in rows.items():
                    del row["action"], row["end"], row["status"]
                    row["role"] = {"R1": "WORK", "R2": "CLOSE"}.get(key, "CONTEXT")
            if version == 12:
                for key, row in rows.items():
                    del row["action"], row["end"], row["approval"]
                    row["event"] = {"R1": "WORK", "R2": "CASE_CLOSED"}.get(key, "NONE")
            if version == 9:
                for key, row in rows.items():
                    row["kind"] = "PRACTICE" if key in ("R1", "R2") else "OTHER"
                    row["action"] = key in ("R1", "R2")
            if version in (7, 8):
                assert "quote" not in schema["$defs"]["Assessment"]["properties"]
                for key, row in rows.items():
                    del row["action"]
                    action = "STEP" if version == 7 else "ACTIVITY"
                    row["kind"] = action if key in ("R1", "R2") else "CONSTRAINT"
            if version in (5, 6):
                if version == 5:
                    assert "quote" in schema["$defs"]["Assessment"]["required"]
                for source in ctx["sources"]:
                    for key, text in source.items():
                        del rows[key]["action"]
                        rows[key].update(kind="STEP", quote=text)
            if fault == "missing":
                del rows["R1"]
            if fault == "extra":
                rows["R99"] = rows["R1"]
            if fault == "type":
                rows["R2"]["rule"] = 1
            if fault == "ignore":
                rows["R2"]["status"] = "IGNORE"
            if fault == "partial":
                del rows["R1"]["event" if version == 12 else "approval"]
            if version == 11:
                for row in rows.values():
                    row.pop("approval", None)
                    if row.get("role") == "CLOSE":
                        row["role"] = "WORK"
                if fault == "partial":
                    del rows["R1"]["actor"]
                rows = dict(closures=["R2"], approvals=[], permissions=[], pending=[], spans=rows)
            self.wire = json.dumps(rows)
            if fault == "duplicate":
                field = "spans" if version == 11 else "R1"
                self.wire = json.dumps({field: {}})[:-1] + "," + self.wire[1:]
            return self

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def read(self, size):
            return json.dumps({"model": MODEL, "usage": {"total_tokens": 23},
                               "choices": [{"finish_reason": "stop",
                                            "message": {"content": self.wire}}]}).encode()

    monkeypatch.setattr(gateway, "build_opener", lambda handler: Transport())
    with IsolatedEvidenceRun.create(root, consent, bundle, KEY, clock=lambda: NOW) as run:
        run.prepare("returns", 1)
        result = run.synthesize("op1")
        assert result["status"] == ("EXTRACTED" if fault == "ok" else "FAILED")
        assert result["draft"] is None
        assert run.synthesize("op1") == result
        assert calls == ["extract"]
        with pytest.raises((gateway.AIError, WorkflowPolicyError)):
            run.import_items("op1", ["S1"], [])
    report = reconcile(root, tmp_path / "repo", "a"*40, consent.run_id, consent.digest)
    assert report["reserved_attempts"] == 1 and report["stop_recorded"]
    assert len(report["operations"][0]["stages"]) == 1
    if version == 12 and fault == "ok":
        assert report["operations"][0]["event_refs"] == {
            "closures": ["R2"], "approvals": [], "permissions": [], "pending": [],
        }
    if version in (7, 8, 9, 10, 11, 12) and fault == "ok":
        assert report["operations"][0]["step_quotes"] == {
            "R1": "Pracownik przyjmuje zwrot.", "R2": "Po kontroli zamyka sprawę.",
        }
    else:
        assert "step_quotes" not in report["operations"][0]
    if fault == "ok":
        receipt = root / consent.run_id / "responses" / "op1-extract.json"
        receipt.write_text(json.dumps({**json.loads(receipt.read_text()), "response": "{}"}))
        with pytest.raises(gateway.AIError):
            reconcile(root, tmp_path / "repo", "a"*40, consent.run_id, consent.digest)


@pytest.mark.parametrize("kind", ["STATE", "CONSTRAINT", "AUTHORITY", "EXAMPLE",
                                  "PENDING_DECISION", "OTHER"])
def test_context_cannot_supply_step_or_end(kind):
    from app.agent.evidence_live_extract import WIRE_V11, validate_extraction

    pack = {"excerpts": [{"kind": "note", "text": "Kierownik może zatwierdzić.",
                          "offset": 0, "excerpt_id": "1"}],
            "context": {"query": "Proces", "mandatory": []}}
    row = dict(kind=kind, status="CURRENT", quote=None, actor="Kierownik",
               approval=True, rule=True, end=False, gap=False, metric=False)
    validate_extraction(pack, json.dumps({"R1": row}), WIRE_V11)
    for change in ({"quote": "może zatwierdzić"}, {"end": True}):
        with pytest.raises(WorkflowPolicyError):
            validate_extraction(pack, json.dumps({"R1": row | change}), WIRE_V11)


@pytest.mark.parametrize("change", [{"quote": None}, {"quote": " "}, {"quote": "."},
                                     {"quote": "zamyka sprawę"}, {"quote": "zatwierdził"},
                                     {"quote": "zatwierdz"},
                                     {"status": "HISTORY"}, {"status": "PROPOSAL"},
                                     {"status": "DECLARATION"}, {"status": "IGNORE"}])
def test_quote_must_be_in_own_current_span(change):
    from app.agent.evidence_live_extract import WIRE_V11, validate_extraction

    pack = {"excerpts": [{"kind": "note", "text": "Kierownik zatwierdza. Dział zamyka sprawę.",
                          "offset": 0, "excerpt_id": "1"}],
            "context": {"query": "Proces", "mandatory": []}}
    row = dict(kind="STEP", quote="Kierownik zatwierdza", status="CURRENT", actor=None,
               approval=True, rule=True, end=False, metric=False, gap=False)
    rows = {"R1": row, "R2": row | dict(quote="zamyka sprawę", end=True, approval=False)}
    validate_extraction(pack, json.dumps(rows), WIRE_V11)
    row.update(change)
    with pytest.raises(WorkflowPolicyError):
        validate_extraction(pack, json.dumps(rows), WIRE_V11)


def test_bound_steps_and_context():
    from app.agent.evidence_live_extract import WIRE_V12, extract_request, validate_extraction

    texts = ["System porównuje dane.", "Klient może wysłać paczkę.",
             "Odpowiedz w ciągu doby.", "Tylko dyrektor może zatwierdzić.",
             "Termin wynosi dobę.", "System jest dostępny."]
    pack = {"excerpts": [{"kind": "note", "text": " ".join(texts),
                          "offset": 0, "excerpt_id": "1"}],
            "context": {"query": "Proces", "mandatory": []}}
    _, schema, _ = extract_request(pack, WIRE_V12)
    rows = {}
    kinds = ["STEP", "STEP", "STEP", "AUTHORITY", "CONSTRAINT", "STATE"]
    for i, (kind, text) in enumerate(zip(kinds, texts, strict=True), 1):
        key = f"R{i}"
        step, context, ignore = schema["properties"][key]["anyOf"]
        assert step["properties"]["quote"]["enum"] == [text]
        assert step["properties"]["status"]["enum"] == ["CURRENT"]
        assert context == {"$ref": "#/$defs/Context"}
        assert ignore == {"$ref": "#/$defs/Ignored"}
        rows[key] = dict(kind=kind, status="CURRENT", quote=text if kind == "STEP" else None,
                         rule=i in (3, 4, 5), approval=i == 4, end=False, metric=False,
                         gap=False, actor=None)
    props = schema["$defs"]["Context"]["properties"]
    assert props["quote"] == {"type": "null"}
    assert "STEP" not in props["kind"]["enum"]
    assert props["end"]["enum"] == [False]
    validate_extraction(pack, json.dumps(rows), WIRE_V12)
    for key, change in [("R1", {"quote": texts[1]}), ("R1", {"quote": "porównuje dane"}),
                        ("R2", {"status": "PROPOSAL"}), ("R3", {"quote": None}),
                        ("R4", {"quote": texts[3]}), ("R5", {"end": True})]:
        with pytest.raises(WorkflowPolicyError):
            validate_extraction(pack, json.dumps(rows | {key: rows[key] | change}), WIRE_V12)


def test_local_citation_rejects_provider_quotes_and_unqualified_steps():
    from app.agent.evidence_live_extract import WIRE_V13, validate_extraction

    pack = {"excerpts": [{"kind": "note", "text": "System wysyła pismo.",
                          "offset": 0, "excerpt_id": "1"}],
            "context": {"query": "Proces", "mandatory": []}}
    row = dict(kind="STEP", status="CURRENT", actor=None, approval=False,
               rule=False, end=False, metric=False, gap=False)
    assert validate_extraction(pack, json.dumps({"R1": row}), WIRE_V13) == {
        "R1": "System wysyła pismo.",
    }
    for change in ({"quote": "System wysyła pismo."}, {"status": "HISTORY"},
                   {"kind": "STATE", "end": True}, {"status": "PROPOSAL"}):
        with pytest.raises(WorkflowPolicyError):
            validate_extraction(pack, json.dumps({"R1": row | change}), WIRE_V13)


@pytest.mark.parametrize("status", ["CURRENT", "HISTORY", "PROPOSAL", "UNKNOWN",
                                    "HYPOTHESIS", "DECLARATION"])
def test_activity_eligibility(status):
    from app.agent.evidence_live_extract import WIRE_V14, validate_extraction

    pack = {"excerpts": [{"kind": "note", "text": "Dział wystawia dokument.",
                          "offset": 0, "excerpt_id": "1"}],
            "context": {"query": "Proces", "mandatory": []}}
    row = dict(kind="ACTIVITY", status=status, actor="Dział", approval=False,
               rule=True, end=False, metric=False, gap=False)
    quotes = validate_extraction(pack, json.dumps({"R1": row}), WIRE_V14)
    assert quotes == ({"R1": "Dział wystawia dokument."} if status == "CURRENT" else {})
    for kind in ("HEADER", "AUTHORITY", "NEGATION", "PENDING_DECISION", "EXAMPLE"):
        assert not validate_extraction(pack, json.dumps({"R1": row | {"kind": kind}}), WIRE_V14)
    if status != "CURRENT":
        with pytest.raises(WorkflowPolicyError):
            validate_extraction(pack, json.dumps({"R1": row | {"end": True}}), WIRE_V14)


def test_work_independent_of_rules_and_approval():
    from app.agent.evidence_live_extract import WIRE_V15, validate_extraction

    texts = ["Wyślij w ciągu doby.", "Zgodę wydaje prezes.", "Brak pola w systemie.",
             "Prezes może zatwierdzić.", "System sprawdza saldo.", "Dodajmy etap kontroli."]
    pack = {"excerpts": [{"kind": "note", "text": " ".join(texts),
                          "offset": 0, "excerpt_id": "1"}],
            "context": {"query": "Proces", "mandatory": []}}
    kinds = ["PROCEDURE", "PROCEDURE", "STATE", "AUTHORITY", "PRACTICE", "PROCEDURE"]
    rows = {f"R{i}": dict(kind=kind, status="PROPOSAL" if i == 6 else "CURRENT",
                           action=i != 4, actor=None, approval=i in (2, 4), rule=i in (1, 2, 4),
                           metric=False, gap=False, end=False)
            for i, kind in enumerate(kinds, 1)}
    assert validate_extraction(pack, json.dumps(rows), WIRE_V15) == {
        "R1": texts[0], "R2": texts[1], "R5": texts[4],
    }
    rows["R3"]["end"] = True
    with pytest.raises(WorkflowPolicyError):
        validate_extraction(pack, json.dumps(rows), WIRE_V15)


def test_role_extraction_keeps_history_out_of_current_closures():
    from app.agent.evidence_live_extract import WIRE_V16, extract_request, validate_extraction

    texts = ["Dawniej księgowanie kończyło sprawę.", "Teraz zamyka ją opiekun.",
             "Przekaż dokument w ciągu doby.", "Proponujemy zamknięcie po tygodniu."]
    pack = {"excerpts": [{"kind": "note", "text": " ".join(texts),
                          "offset": 0, "excerpt_id": "1"}],
            "context": {"query": "Proces", "mandatory": []}}
    _, schema, _ = extract_request(pack, WIRE_V16)
    props = schema["$defs"]["Assessment"]["properties"]
    assert not {"end", "action", "status", "quote"} & set(props)
    rows = {f"R{i}": dict(role=role, actor=None, approval=False, rule=True, metric=False,
                           gap=False) for i, role in enumerate(
        ["HISTORY", "CLOSE", "REQUIRED_WORK", "PROPOSAL"], 1)}
    assert validate_extraction(pack, json.dumps(rows), WIRE_V16) == {
        "R2": texts[1], "R3": texts[2],
    }
    for change in ({"end": True}, {"role": "UNKNOWN_ROLE"}, {"status": "CURRENT"},
                   {"quote": texts[0]}, {"role": "IGNORE", "approval": True}):
        with pytest.raises(WorkflowPolicyError):
            validate_extraction(pack, json.dumps(rows | {"R1": rows["R1"] | change}), WIRE_V16)


def test_decision_roles_and_closure_consistency():
    from app.agent.evidence_live_extract import WIRE_V17, validate_extraction

    texts = ["Zamknięto kiedyś.", "Dyrektor zatwierdza.", "Może zdecydować.",
             "Ustali właściciel.", "Zamyka sprawę."]
    pack = {"excerpts": [{"kind": "note", "text": " ".join(texts),
                          "offset": 0, "excerpt_id": "1"}],
            "context": {"query": "Proces", "mandatory": []}}
    roles = ["HISTORY", "WORK", "CONTEXT", "PROPOSAL", "WORK"]
    rows = {f"R{i}": dict(role=role, actor=None, rule=False, metric=False, gap=False)
            for i, role in enumerate(roles, 1)}
    data = dict(spans=rows, closures=["R5"], approvals=["R2"], permissions=["R3"],
                pending=["R4"])
    assert validate_extraction(pack, json.dumps(data), WIRE_V17) == {
        "R2": texts[1], "R5": texts[4],
    }
    for change in ({"closures": ["R1"]}, {"approvals": ["R4"]}, {"permissions": ["R2"]},
                   {"pending": ["R3"]}, {"closures": ["R5", "R5"]}, {"pending": ["R6"]},
                   {"closures": "R5"}, {"approvals": ["R1"]}, {"pending": ["R5"]}):
        with pytest.raises(WorkflowPolicyError):
            validate_extraction(pack, json.dumps(data | change), WIRE_V17)


def test_source_events_separate_closure_and_authority_by_applicability():
    from app.agent.evidence_live_extract import WIRE_V18, extract_request, validate_extraction

    texts = ["Zamykał archiwista.", "Teraz zamyka agent.", "Wyłącznie prezes może zatwierdzić.",
             "Prezes zatwierdza.", "Ma zdecydować sponsor.", "Projekt nowej kontroli."]
    pack = {"excerpts": [{"kind": "note", "text": " ".join(texts),
                          "offset": 0, "excerpt_id": "1"}],
            "context": {"query": "Proces", "mandatory": []}}
    _, schema, _ = extract_request(pack, WIRE_V18)
    props = schema["$defs"]["Assessment"]["properties"]
    assert props["event"]["type"] == "string"
    assert not {"approval", "action", "end"} & set(props)
    events = ["CASE_CLOSED", "CASE_CLOSED", "PERMISSION", "APPROVAL", "PENDING", "WORK"]
    rows = {f"R{i}": dict(event=event, actor=None, rule=False, metric=False, gap=False,
                           status={1: "HISTORY", 6: "PROPOSAL"}.get(i, "CURRENT"))
            for i, event in enumerate(events, 1)}
    assert validate_extraction(pack, json.dumps(rows), WIRE_V18) == {
        "R2": texts[1], "R4": texts[3],
    }
    for value in (["APPROVAL", "PERMISSION"], "UNRECOGNIZED", None):
        rows["R4"]["event"] = value
        with pytest.raises(WorkflowPolicyError):
            validate_extraction(pack, json.dumps(rows), WIRE_V18)
