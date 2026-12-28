"""K-D versioned repetition of K-C; original fixture remains unchanged."""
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

BASELINE = "10c51034128b72d596fd19ae86e68404a8629b25"
ROUTINE = [
    ("Rejestracja zgłoszenia", "Konsultant rejestruje zgłoszenie w CRM."),
    ("Identyfikator zgłoszenia", "Zgłoszenie otrzymuje numer."),
    ("Kanał zgłoszenia", "Kanał zgłoszenia to e-mail."),
]


def row(topic, text, category="FACT", status="DECLARED", area="PROCESS"):
    return dict(topic=topic, text=text, category=category, status=status, area=area,
                target_id=0, conflict=False, recommendation="", impact="Test syntetyczny.")


@pytest.mark.usefixtures("document_api")
@pytest.mark.parametrize("scenario", ["routine", "mixed", "conservative"])
def test_knowledge_kd_comparative(scenario, monkeypatch):
    profile = os.getenv("KD_PROFILE", "v2")
    assert profile in {"baseline", "v1", "v2"}
    if profile == "v2":
        monkeypatch.setattr(settings, "knowledge_policy_version", "v2")
    assert Path(conversation.__file__).resolve().is_relative_to(Path.cwd() / "backend")
    monkeypatch.setattr(settings, "ai_mode", "mock")
    monkeypatch.setattr(settings, "ai_live_authorized", False)

    def no_dispatch(*args, **kwargs):
        pytest.fail("External provider dispatch is forbidden in K-C")

    monkeypatch.setattr(OpenAICompatibleAdapter, "complete", no_dispatch)
    monkeypatch.setattr(FakeQualityGatewayAdapter, "complete", lambda self, task, *args:
                        AIResult('{"findings":[]}', "fake", task.model,
                                 *task.versions, "kc", 1, {}))
    fixture_rows = []

    def fixture_reply(message, history, activities=()):
        cards, warnings = validate_cards(fixture_rows, message)
        return CandidateSuggestions(("Kontynuuj analizę.",), proposals=cards,
                                    warnings=warnings, references=[])

    monkeypatch.setattr(conversation, "mock_reply", fixture_reply)

    def fixture_source(passages):
        passage, = passages
        topic, text = ROUTINE[0]
        assert passage["text"].strip() == text
        return {"proposals": [{**row(topic, text), "passage": 1, "excerpt": text}]}

    monkeypatch.setattr(source_review, "_mock_output", fixture_source)
    if profile == "v2":
        monkeypatch.setattr(source_review, "_mock_output_v2", fixture_source)
    url, record = start_workflow()
    counts = Counter()
    timings = Counter()
    source = None
    clock = perf_counter()

    def post(path, *, expected=200, method="POST", metric="input", **fields):
        nonlocal record
        counts[metric] += 1
        start = perf_counter()
        response = client.request(method, url + path, headers=HEADERS, json={
            "operation_id": "kc-" + str(sum(counts.values())),
            "expected_version": record["state_version"], **fields,
        })
        timings[metric] += perf_counter() - start
        assert response.status_code == expected, response.text
        if expected == 200:
            record = response.json()
        return response

    def snapshot():
        return record["snapshot"]

    def current():
        return register(snapshot().get("memory_events", []))

    def message(text, rows):
        fixture_rows[:] = rows
        post("/conversation", message=text)
        turn = snapshot()["turns"][-1]
        assert turn.get("invocation") is None
        counts["warnings"] += len(turn.get("warnings", []))
        return turn

    def review(turn, *, reject=False):
        for card in turn.get("proposals", []):
            resolution = card.get("resolution")
            if resolution:
                assert profile in {"v1", "v2"}
                assert resolution["action"] in {"AUTO_ADMIT", "AUTO_LINK"}
                counts[resolution["action"]] += 1
                continue
            counts["reviewed_items"] += 1
            fields = {"action": "REJECT" if reject else "APPROVE"}
            if not reject and card.get("target_id"):
                fields.update(target_id=card["target_id"], target_version=card["base_version"])
            post("/conversation/proposals/" + card["id"],
                 metric="reject" if reject else "approve", **fields)

    def routine():
        turn = message("\n".join(text for _, text in ROUTINE),
                       [row(topic, text) for topic, text in ROUTINE])
        assert len(turn["proposals"]) == 3
        review(turn)

    if scenario != "conservative":
        routine()
        start = perf_counter()
        upload = client.post("/api/v1/projects/project-local/documents/uploads",
                             headers={**HEADERS, "Content-Type": "application/octet-stream"},
                             params={"filename": "kc-duplicate.txt"},
                             content=ROUTINE[0][1].encode())
        timings["upload"] += perf_counter() - start
        counts["upload"] += 1
        assert upload.is_success, upload.text
        source = upload.json()
        post("/conversation/source-reviews", document_id=source["document_id"],
             version_id=source["version_id"], part=1, mode="mock")
        review(snapshot()["turns"][-1])
        assert len(current()) == 3
        if profile in {"v1", "v2"}:
            assert counts["AUTO_ADMIT"] == 3
            assert counts["AUTO_LINK"] == 1
            linked = current()["PROCESS", ROUTINE[0][0].casefold()]
            ref = linked["evidence_associations"][0]["source_ref"]
            assert ref["version"] == source["version_id"]
    else:
        text = "Pracownik przyjmuje reklamację w systemie obsługi."
        review(message(text, [row("Przyjęcie reklamacji", text)]))
        routine()  # Unknown prior process identity must prevent unsafe automatic admission.
        assert counts["AUTO_ADMIT"] == (4 if profile == "v2" else 0)

    if scenario == "mixed":
        rule = "SLA wynosi 2 dni robocze."
        review(message(rule, [row("SLA", rule, "RULE")]))
        before = list(snapshot()["memory_events"])
        alternative = "SLA wynosi 5 dni roboczych."
        turn = message(alternative, [row("SLA", alternative, "RULE")])
        assert turn["proposals"][0]["resolution"] is None
        assert snapshot()["memory_events"] == before
        review(turn, reject=True)
        cause = "Przyczyna opóźnień może wynikać z obciążenia zespołu."
        review(message(cause, [row("Przyczyna", cause, "PROBLEM", "HYPOTHESIS")]))
        decision = "Analityk przyjmuje termin analizy 3 tygodnie."
        turn = message(decision, [row("Termin", decision, "DECISION", "DECISION", "ANALYSIS")])
        assert turn["proposals"][0]["resolution"] is None
        review(turn)
        dense = [(f"Dane {i}", f"Pole {i} wymaga uzupełnienia.") for i in range(1, 6)]
        turn = message("\n".join(text for _, text in dense),
                       [row(topic, text, "CONSTRAINT", "OPEN") for topic, text in dense])
        assert turn["outcome"] == "partial" and len(turn["proposals"]) == 4
        assert "PROPOSAL_LIMIT_EXCEEDED" in turn["warnings"]
        review(turn)
        review(message(dense[-1][1], [row(*dense[-1], "CONSTRAINT", "OPEN")]))
        revised = "SLA wynosi 3 dni robocze."
        review(message(revised, [row("SLA", revised, "RULE")]))
        assert current()["PROCESS", "sla"]["text"] == revised
        assert any(e["text"] == cause and e["status"] == "HYPOTHESIS"
                   for e in current().values())
        assert len([e for e in snapshot()["memory_events"] if e["topic"] == "SLA"]) == 2

    # Compare identical formal workflow steps, never count a draft as a decision.
    post("/complete", expected=422, metric="gate_probe")
    post("/conversation/activities", label="Rejestracja zgłoszenia", metric="artifact")
    step = snapshot()["as_is"][0]
    post("/artifacts", kind="BUSINESS_FINDING", metric="artifact",
         data={"problem": "Nieznane przyczyny opóźnień", "activity_ids": [step["id"]],
               "cause_hypothesis": "Obciążenie zespołu"})
    finding = snapshot()["business_findings"][0]
    post("/artifacts", kind="RECOMMENDATION", metric="artifact",
         data={"change": "Zbadaj przyczyny opóźnień", "finding_ids": [finding["id"]]})
    recommendation = snapshot()["recommendations"][0]
    post("/artifacts/RECOMMENDATION/" + recommendation["id"] + "/decision",
         expected=422, metric="gate_probe", decision="CONFIRM", expected_revision=1)
    post("/artifacts", kind="OPEN_QUESTION", metric="artifact",
         data={"question": "Jaka jest rzeczywista przyczyna opóźnień?",
               "reason": "Brak zweryfikowanego dowodu"})
    for field, text in (
        ("trigger", "Wpływ zgłoszenia"), ("outcome", "Zapis zgłoszenia"),
        ("roles", "Konsultant"), ("boundary", "Od wpływu do rejestracji"),
    ):
        post("/scope", method="PUT", field=field, expected_revision=0, text=text, metric="artifact")
        post(f"/artifacts/SCOPE/{field}/decision", expected_revision=1, decision="CONFIRM",
             metric="formal_confirm")
    post("/quality/review", metric="quality")
    assert snapshot()["quality_gate"]["allowed"]
    post("/complete", metric="complete")
    assert record["status"] == "COMPLETED"
    post("/conversation", expected=422, metric="gate_probe", message="Późna zmiana")

    # Exact persisted source linkage for every active declaration, not just receipt counts.
    cards = {card["id"]: (turn, card) for turn in snapshot()["turns"]
             for card in turn.get("proposals", [])}
    active = [event for event in current().values() if event["status"] != "WITHDRAWN"]
    traceable = 0
    automatic = []
    for event in active:
        turn, card = cards[event["proposal_id"]]
        assert event["text"] == card["text"] and event["text"] in card["quote"]
        traceable += 1
        metadata = event.get("knowledge_policy")
        if metadata:
            assert metadata["actor_type"] == "POLICY"
            assert event["status"] in {"DECLARED", "OPEN", "HYPOTHESIS"}
            if event["status"] == "DECLARED":
                assert event["category"] == "FACT"
            else:
                assert profile == "v2" and metadata["schema_version"] == 2
            ref = metadata["source_ref"]
            # The original admission turn is retained even after a later evidence link.
            original = next(t for t in snapshot()["turns"] if t["id"] == ref["source_id"])
            assert ref["origin"] == "ANALYST" and event["text"] in original["message"]
            assert metadata["allowed_uses"] == (["WORKING_CONTEXT", "DRAFT_ARTIFACT"]
                                                if event["status"] == "DECLARED"
                                                else ["WORKING_CONTEXT"])
            automatic.append(event)
    assert traceable == len(active)
    assert not [card for _, card in cards.values() if card["resolution"] is None]
    assert all(t.get("invocation") is None for t in snapshot()["turns"])
    assert client.get(url, headers=HEADERS).json() == record
    report = {
        "scenario": scenario, "profile": profile, "counts": dict(counts),
        "active_claims": len(active), "traceable_claims": traceable,
        "operational_claims": len(automatic),
        "unresolved_claims": sum(e["status"] in ("OPEN", "HYPOTHESIS") for e in active),
        "final_claims": sorted([e["area"], e["topic"], e["text"], e["status"]] for e in active),
        "gate_allowed": snapshot()["quality_gate"]["allowed"], "completed": True,
        "script_elapsed_ms": round((perf_counter() - clock) * 1000, 2),
        "request_ms": {key: round(value * 1000, 2) for key, value in timings.items()},
        "human_active_ms": None, "external_calls": 0,
    }
    print("KD_RESULT " + json.dumps(report, ensure_ascii=False))
    if output := os.getenv("KD_RESULTS"):
        with Path(output).open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(report, ensure_ascii=False) + "\n")
