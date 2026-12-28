"""F01 paired actual API experiment, with frozen scripted outputs (not LLM quality)."""
import hashlib
import json
import os
from collections import Counter
from pathlib import Path
from time import perf_counter

import pytest
from app.agent import conversation, source_review
from app.agent.ports import CandidateSuggestions, FakeQualityGatewayAdapter
from app.agent.trial_memory import register
from app.agent.trial_proposals import validate_cards
from app.ai.gateway import AIResult, OpenAICompatibleAdapter
from app.config import settings
from test_document_api import (
    HEADERS,
    client,
    document_api,  # noqa: F401
    start_workflow,
)


@pytest.mark.usefixtures("document_api")
@pytest.mark.parametrize("cohort", ["F1", "F2"])
def test_f01_paired_task(monkeypatch, cohort):
    equal_artifacts = cohort == "F1"
    profile = os.getenv("KF_PROFILE", "v4")
    assert profile in {"baseline", "v1", "v2", "v3", "v4"}
    assert Path(conversation.__file__).resolve().is_relative_to(Path.cwd() / "backend")
    fixture = Path(os.getenv("KF_FIXTURE", "docs/evaluation/fixtures/evidence-f01-task.json"))
    raw = fixture.read_bytes()
    case = json.loads(raw)
    sources = {s["id"]: s["text"] for s in case["sources"]}
    monkeypatch.setattr(settings, "ai_mode", "mock")
    monkeypatch.setattr(settings, "ai_live_authorized", False)
    if profile in ("v2", "v3", "v4"):
        monkeypatch.setattr(settings, "knowledge_policy_version", profile)

    def no_dispatch(*args, **kwargs):
        pytest.fail("K-F prohibits external provider calls")

    monkeypatch.setattr(OpenAICompatibleAdapter, "complete", no_dispatch)
    monkeypatch.setattr(FakeQualityGatewayAdapter, "complete", lambda self, task, *args:
                        AIResult('{"findings":[]}', "fake", task.model,
                                 *task.versions, "kf", 1, {}))
    counts = Counter()
    warnings = Counter()
    fixture_rows = []
    calls = Counter()

    def wire(row):
        return {**{k: row[k] for k in ("topic", "text", "category", "status")},
                "area": "PROCESS", "target_id": 0, "conflict": False,
                "recommendation": "", "impact": "F01 syntetyczny scenariusz."}

    def fixture_reply(message, *args):
        calls["scripted_extraction"] += 1
        cards, flags = validate_cards(fixture_rows, message)
        assert not flags
        return CandidateSuggestions(("Materiał do analizy.",), proposals=cards,
                                    warnings=flags, references=[])

    def fixture_source(passages):
        calls["scripted_extraction"] += 1
        return {"proposals": [
            {**wire(row), "passage": i, "excerpt": row["text"]}
            for i, passage in enumerate(passages, 1)
            for row in case["rows"] if row["text"] in passage["text"]
        ]}

    monkeypatch.setattr(conversation, "mock_reply", fixture_reply)
    monkeypatch.setattr(source_review, "_mock_output", fixture_source)
    if hasattr(source_review, "_mock_output_v2"):
        monkeypatch.setattr(source_review, "_mock_output_v2", fixture_source)

    if profile == "v4":
        from app.agent.evidence_synthesis import MODEL, FakeEvidenceAdapter

        def scripted(self, task, system, user):
            pack = json.loads(user)
            kind = pack["task"]
            calls[kind] += 1

            def excerpt(text):
                return next(e for e in pack["excerpts"] if text in e["text"])

            def citation(field, text):
                ref = excerpt(text)
                return {"field": field, "excerpt_id": ref["excerpt_id"],
                        "offset": ref["text"].index(text), "length": len(text)}

            def uncertainty(field, reason):
                return {"field": field, "reason": reason}

            hypothesis = case["rows"][7]["text"]
            if kind == "AS_IS_DRAFT":
                items = [{
                    "key": row["key"], "label": row["label"], "role": row["role"],
                    "order": None, "next_keys": [],
                    "citations": [citation(field, row["quote"]) for field in ("label", "role")],
                    "uncertainties": [
                        uncertainty("order", "Kolejność do potwierdzenia przez analityka."),
                        uncertainty("next_keys", "Przejścia do ustalenia."),
                    ],
                } for row in case["activities"]]
                exceptions = [{
                    "kind": e["kind"], "field": "task", "question": e["question"],
                    "excerpt_ids": sorted({excerpt(case["rows"][i]["text"])["excerpt_id"]
                                           for i in e["rows"]}),
                } for e in case["exceptions"]]
            else:
                findings = kind == "FINDINGS_DRAFT"
                required = [e for e in pack["mandatory"] if e["kind"] == "SYNTHESIS_PREREQUISITE"]
                if findings:
                    ref = next(e for e in required if e["data"]["label"] ==
                               case["activities"][3]["label"])
                    fields = case["finding"]
                    link = "activity_refs"
                    cites = [citation("problem", hypothesis),
                             citation("cause_hypothesis", hypothesis)]
                    unsure = [uncertainty("cause_hypothesis", "Hipoteza, nie dowód."),
                              uncertainty("impact", "Nie zmierzono skutków.")]
                else:
                    ref, = required
                    fields = case["recommendation"]
                    link = "finding_refs"
                    cites = [citation("change", hypothesis)]
                    unsure = [uncertainty("expected_benefit", "Brak pomiaru korzyści."),
                              uncertainty("tradeoff", "Brak oceny kompromisów.")]
                items = [{"key": "item1", **fields, link: [
                    {"id": ref["artifact_id"], "revision": ref["revision"]}],
                    "citations": cites, "uncertainties": unsure}]
                exceptions = []
            return AIResult(json.dumps({"task": kind, "items": items, "exceptions": exceptions}),
                            "fake", MODEL, *task.versions, None, 0, {})

        monkeypatch.setattr(FakeEvidenceAdapter, "complete", scripted)

    clock = perf_counter()
    url, record = start_workflow()
    counts["start"] += 1

    def snapshot():
        return record["snapshot"]

    def post(path, metric, *, expected=200, method="POST", **fields):
        nonlocal record
        counts[metric] += 1
        response = client.request(method, url + path, headers=HEADERS, json={
            "operation_id": "kf-" + str(sum(counts.values())),
            "expected_version": record["state_version"], **fields,
        })
        assert response.status_code == expected, response.text
        if expected == 200:
            record = response.json()

    def review():
        turn = snapshot()["turns"][-1]
        assert turn.get("invocation") is None
        warnings.update(turn.get("warnings", []))
        for card in turn["proposals"]:
            counts["candidate_items"] += 1
            if card["resolution"]:
                counts["automatic"] += 1
                continue
            if not equal_artifacts:
                continue
            fields = {"action": "APPROVE"}
            if card.get("target_id"):
                fields.update(target_id=card["target_id"], target_version=card["base_version"])
            post("/conversation/proposals/" + card["id"], "knowledge_save", **fields)

    fixture_rows[:] = [wire(row) for row in case["rows"] if row["source"] == "T1"]
    post("/conversation", "source_note", message=sources["T1"])
    if profile == "v4":
        assert snapshot()["turns"][-1]["proposals"] == []
    else:
        review()
    for ident in ("D1", "D2"):
        upload = client.post("/api/v1/projects/project-local/documents/uploads",
                             headers={**HEADERS, "Content-Type": "application/octet-stream"},
                             params={"filename": f"kf-{ident}.txt"},
                             content=sources[ident].encode())
        counts["source_upload"] += 1
        assert upload.is_success, upload.text
        source = upload.json()
        ref = {k: source[k] for k in ("document_id", "version_id")}
        if profile == "v4":
            post("/evidence/sources", "source_attach", **ref, selected=True)
        else:
            part = 1
            while True:
                post("/conversation/source-reviews", "source_review", **ref, part=part, mode="mock")
                review()
                if part >= snapshot()["turns"][-1]["source_review"]["parts"]:
                    break
                part += 1

    post("/complete", "gate_probe", expected=422)
    for field, value in (case["scope"].items() if equal_artifacts else []):
        post("/scope", "scope_write", method="PUT", field=field, expected_revision=0, text=value)
        post(f"/artifacts/SCOPE/{field}/decision", "formal_confirm",
             expected_revision=1, decision="CONFIRM")

    drafts, coverage, citation_count = [], [], 0

    def run_task(kind):
        nonlocal citation_count
        post("/evidence/tasks", "task", task=kind, query="zwrot paczki")
        events = snapshot()["evidence_first"]["run_events"]
        stage, finish = events[-2:]
        assert finish["status"] == "DRAFT", finish
        draft = finish["draft"]
        assert not draft["semantic_verified"] and draft["disposition"] == "DRAFT"
        pack = stage["pack"]
        for item in draft["items"]:
            for citation in item["citations"]:
                e = next(e for e in pack["excerpts"] if e["excerpt_id"] == citation["excerpt_id"])
                offset = citation["offset"] - e["offset"]
                assert citation["quote"] == e["text"][offset:offset+citation["length"]]
                citation_count += 1
        drafts.append(draft)
        coverage.append(pack["coverage"])
        return draft

    def import_draft(draft, orders=None):
        post("/evidence/drafts/import", "draft_import", draft_id=draft["draft_id"],
             expected_revision=draft["revision"], keys=[i["key"] for i in draft["items"]],
             orders=orders or {})

    if profile == "v4":
        draft = run_task("AS_IS_DRAFT")
        assert [i["label"] for i in draft["items"]] == [i["label"] for i in case["activities"]]
        assert all(i["order"] is None for i in draft["items"])
        assert [e["question"] for e in draft["exceptions"][:4]] == [
            e["question"] for e in case["exceptions"]]
        assert all(e["status"] == "OPEN" for e in draft["exceptions"])
        assert snapshot()["as_is"] == []
        import_draft(draft, {i["key"]: i["order"] for i in case["activities"]})
    else:
        for i in case["activities"]:
            post("/artifacts", "artifact_write", kind="AS_IS", data={
                "label": i["label"], "role": i["role"], "order": i["order"],
                "unknowns": ["order: Kolejność do potwierdzenia przez analityka.",
                             "next_keys: Przejścia do ustalenia.",
                             "Order explicitly supplied by analyst at draft import."],
            })
    assert all(i["status"] == "DRAFT" for i in snapshot()["as_is"])
    first_draft_requests = sum(v for k, v in counts.items() if k != "candidate_items"
                               and k != "automatic" and k != "gate_probe")
    for item in (snapshot()["as_is"] if equal_artifacts else []):
        post("/artifacts/AS_IS/"+item["id"]+"/decision", "formal_confirm",
             expected_revision=1, decision="CONFIRM")
    activity = snapshot()["as_is"][3]
    if profile == "v4":
        draft = run_task("FINDINGS_DRAFT")
        assert draft["items"][0]["field_status"]["cause_hypothesis"] == "HYPOTHESIS"
        import_draft(draft)
        post("/evidence/tasks", "gate_probe", expected=422,
             task="RECOMMENDATIONS_DRAFT", query="")
    else:
        post("/artifacts", "artifact_write", kind="BUSINESS_FINDING",
             data={**case["finding"], "activity_ids": [activity["id"]]})
    finding = snapshot()["business_findings"][0]
    assert finding["status"] == "DRAFT"
    if equal_artifacts:
        post("/artifacts/BUSINESS_FINDING/"+finding["id"]+"/decision", "formal_confirm",
             expected_revision=1, decision="CONFIRM")
    if profile == "v4" and equal_artifacts:
        draft = run_task("RECOMMENDATIONS_DRAFT")
        assert draft["items"][0]["field_status"]["expected_benefit"] == "UNKNOWN"
        import_draft(draft)
    else:
        post("/artifacts", "manual_recommendation" if not equal_artifacts else "artifact_write",
             kind="RECOMMENDATION",
             data={**case["recommendation"], "finding_ids": [finding["id"]]})
    for e in case["exceptions"]:
        post("/artifacts", "question_write", kind="OPEN_QUESTION",
             data={"question": e["question"], "reason": "Wymaga rozstrzygnięcia."})
    post("/quality/review", "quality")
    assert snapshot()["quality_gate"]["allowed"] is equal_artifacts
    if equal_artifacts:
        post("/complete", "complete")
        assert record["status"] == "COMPLETED"
        post("/conversation", "gate_probe", expected=422, message="Późna zmiana")
    else:
        post("/complete", "gate_probe", expected=422)
        assert record["status"] != "COMPLETED"
    assert client.get(url, headers=HEADERS).json() == record

    final = {
        "scope": sorted((k, v["text"], v["status"]) for k, v in snapshot()["scope"].items()),
        "as_is": [[i[k] for k in ("label", "role", "order", "status")]
                  for i in snapshot()["as_is"]],
        "finding": [[i[k] for k in ("problem", "cause_hypothesis", "impact", "status")]
                    for i in snapshot()["business_findings"]],
        "recommendation": [[i[k] for k in ("change", "expected_benefit", "tradeoff", "status")]
                           for i in snapshot()["recommendations"]],
        "questions": [[i["question"], i["status"]] for i in snapshot()["open_questions"]],
        "completed": record["status"] == "COMPLETED",
    }
    assert snapshot()["business_findings"][0]["activity_ids"] == [activity["id"]]
    assert snapshot()["recommendations"][0]["finding_ids"] == [finding["id"]]
    active = list(register(snapshot().get("memory_events", [])).values())
    assert all(e["status"] not in ("CONFIRMED", "DECISION") for e in active)
    cards = [c for t in snapshot()["turns"] for c in t["proposals"]]
    if equal_artifacts:
        assert all(c["resolution"] for c in cards)
    else:
        assert not active and not any(c["resolution"] for c in cards)
    if profile == "v4":
        assert not active and not cards and calls["scripted_extraction"] == 0
        assert len(drafts) == (3 if equal_artifacts else 2)
        assert sum(len(d["items"]) for d in drafts) == (7 if equal_artifacts else 6)
    elif equal_artifacts:
        assert {e["text"] for e in active} == {r["text"] for r in case["rows"]}
    report = {
        "case": case["id"], "cohort": cohort, "profile": profile,
        "fixture_sha256": hashlib.sha256(raw).hexdigest(),
        "counts": dict(counts), "calls": dict(calls), "warnings": dict(warnings),
        "source_bytes": sum(len(t.encode()) for t in sources.values()),
        "source_units": len(sources),
        "first_importable_draft_requests": first_draft_requests,
        "explicit_activity_order_values": len(case["activities"]),
        "active_register": len(active), "pending_cards": sum(not c["resolution"] for c in cards),
        "draft_items": sum(len(d["items"]) for d in drafts) if drafts else None,
        "draft_exceptions": sum(len(d["exceptions"]) for d in drafts) if drafts else None,
        "exact_citations": citation_count if drafts else None,
        "coverage": coverage, "final": final,
        "external_calls": 0, "human_active_ms": None,
        "script_elapsed_ms": round((perf_counter()-clock)*1000, 2),
    }
    print("KF_RESULT " + json.dumps(report, ensure_ascii=False))
    if output := os.getenv("KF_RESULTS"):
        output = Path(output)
        if cohort == "F2":
            output = output.with_name(output.stem + "-f2.json")
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n",
                          encoding="utf-8")
