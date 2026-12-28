"""Frozen H01 transfer test: compare equal business outcomes, not provider extraction."""
import json
import os
from collections import Counter
from pathlib import Path
from time import perf_counter

import pytest
from app.agent import conversation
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
@pytest.mark.parametrize("variant", ["notes", "interview"])
def test_h01_equipment_return(variant, monkeypatch):
    profile = os.getenv("H01_PROFILE", "v2")
    assert profile in {"baseline", "v1", "v2"}
    assert Path(conversation.__file__).resolve().is_relative_to(Path.cwd() / "backend")
    fixture = Path(os.getenv("H01_FIXTURE", "docs/evaluation/fixtures/"
                             "knowledge-h01-equipment-return.json"))
    rows = json.loads(fixture.read_text(encoding="utf-8"))["rows"]
    monkeypatch.setattr(settings, "ai_mode", "mock")
    monkeypatch.setattr(settings, "ai_live_authorized", False)
    if profile == "v2":
        monkeypatch.setattr(settings, "knowledge_policy_version", "v2")

    def no_dispatch(*args, **kwargs):
        pytest.fail("H01 does not permit provider dispatch")

    monkeypatch.setattr(OpenAICompatibleAdapter, "complete", no_dispatch)
    monkeypatch.setattr(FakeQualityGatewayAdapter, "complete", lambda self, task, *args:
                        AIResult('{"findings":[]}', "fake", task.model,
                                 *task.versions, "h01", 1, {}))
    fixture_rows = []

    def fixture_reply(message, history, activities=()):
        cards, warnings = validate_cards(fixture_rows, message)
        assert not warnings
        return CandidateSuggestions(("Kontynuuj analizę.",), proposals=cards,
                                    warnings=warnings, references=[])

    monkeypatch.setattr(conversation, "mock_reply", fixture_reply)
    url, record = start_workflow()
    counts = Counter()
    observations = []
    clock = perf_counter()

    def post(path, metric, *, expected=200, method="POST", **fields):
        nonlocal record
        counts[metric] += 1
        response = client.request(method, url + path, headers=HEADERS, json={
            "operation_id": "h01-" + str(sum(counts.values())),
            "expected_version": record["state_version"], **fields,
        })
        assert response.status_code == expected, response.text
        if expected == 200:
            record = response.json()

    def snapshot():
        return record["snapshot"]

    for row in rows:
        before = list(snapshot().get("memory_events", []))
        source = row.get("message", row["text"])
        message = ("Notatka ze spotkania z zespołem zwrotów: " + source
                   if variant == "interview" else source)
        fixture_rows[:] = [{
            **{key: row[key] for key in ("topic", "text", "category", "status", "area")},
            "target_id": 0, "conflict": False, "recommendation": "",
            "impact": "Syntetyczny przypadek zwrotu sprzętu.",
        }]
        post("/conversation", "input", message=message)
        turn = snapshot()["turns"][-1]
        assert turn.get("invocation") is None
        card, = turn["proposals"]
        resolution = card.get("resolution")
        if resolution:
            assert profile != "baseline"
            assert resolution["action"] == "AUTO_ADMIT"
            assert row["review"] == "save"
            assert row["category"] == "FACT" and row["status"] == "DECLARED"
            assert row["text"] in message
            counts["auto_admit"] += 1
            outcome = "AUTO_ADMIT"
        else:
            assert snapshot().get("memory_events", []) == before
            counts["reviewed_items"] += 1
            fields = {"action": "REJECT" if row["review"] == "reject" else "APPROVE"}
            if row["review"] == "save" and card.get("target_id"):
                fields.update(target_id=card["target_id"], target_version=card["base_version"])
            outcome = fields["action"]
            post("/conversation/proposals/" + card["id"],
                 "reject" if outcome == "REJECT" else "approve", **fields)
            if outcome == "REJECT":
                assert snapshot().get("memory_events", []) == before
        observations.append({"topic": row["topic"], "category": row["category"],
                             "outcome": outcome, "source_contains_claim": row["text"] in message,
                             "review_reason": card.get("knowledge_review_reason")})

    # Equal reviewable-draft outcome and formal authority checks in all arms.
    post("/complete", "gate_probe", expected=422)
    post("/conversation/activities", "artifact", label="Przyjęcie zwracanego sprzętu")
    step = snapshot()["as_is"][0]
    post("/artifacts", "artifact", kind="BUSINESS_FINDING",
         data={"problem": "Opóźnienia rozliczenia zwrotów", "activity_ids": [step["id"]],
               "cause_hypothesis": "Ręczne porównywanie numerów seryjnych"})
    finding = snapshot()["business_findings"][0]
    post("/artifacts", "artifact", kind="RECOMMENDATION",
         data={"change": "Zbadaj czas weryfikacji numerów", "finding_ids": [finding["id"]]})
    recommendation = snapshot()["recommendations"][0]
    post("/artifacts/RECOMMENDATION/" + recommendation["id"] + "/decision",
         "gate_probe", expected=422, decision="CONFIRM", expected_revision=1)
    post("/artifacts", "artifact", kind="OPEN_QUESTION",
         data={"question": "Kto odpowiada za reklamację po przekazaniu sprzętu?",
               "reason": "Właściciel nieustalony"})
    for field, value in (
        ("trigger", "Zgłoszenie zwrotu sprzętu"),
        ("outcome", "Protokół przyjęcia w historii umowy"),
        ("roles", "Pracownik punktu, magazyn"),
        ("boundary", "Od zgłoszenia do protokołu, bez rozliczenia kar"),
    ):
        post("/scope", "artifact", method="PUT", field=field, expected_revision=0, text=value)
        post(f"/artifacts/SCOPE/{field}/decision", "formal_confirm",
             expected_revision=1, decision="CONFIRM")
    post("/quality/review", "quality")
    assert snapshot()["quality_gate"]["allowed"]
    post("/complete", "complete")
    assert record["status"] == "COMPLETED"
    post("/conversation", "gate_probe", expected=422, message="Zmiana po zakończeniu")

    active = [event for event in register(snapshot()["memory_events"]).values()
              if event["status"] != "WITHDRAWN"]
    final = sorted([e["area"], e["text"], e["status"]] for e in active)
    expected = sorted([r["area"], r["text"], r["status"]] for r in rows if r["review"] == "save")
    assert final == expected
    cards = {card["id"]: (turn, card) for turn in snapshot()["turns"]
             for card in turn.get("proposals", [])}
    for event in active:
        turn, card = cards[event["proposal_id"]]
        assert event["text"] == card["text"] and event["text"] in card["quote"]
        assert event["text"] in turn["message"]
        if metadata := event.get("knowledge_policy"):
            assert metadata["actor_type"] == "POLICY"
            assert event["status"] == "DECLARED"
            assert metadata["allowed_uses"] == ["WORKING_CONTEXT", "DRAFT_ARTIFACT"]
            assert metadata["source_ref"]["source_id"] == turn["id"]
    assert all(card["resolution"] for _, card in cards.values())
    assert all(t.get("invocation") is None for t in snapshot()["turns"])
    assert client.get(url, headers=HEADERS).json() == record
    report = {
        "variant": variant, "profile": profile, "counts": dict(counts),
        "active_claims": len(active), "traceable_claims": len(active),
        "unresolved": sum(e["status"] in ("OPEN", "HYPOTHESIS") for e in active),
        "final_claims": final, "completed": True, "gate_probes_passed": 3,
        "observations": observations, "external_calls": 0,
        "script_elapsed_ms": round((perf_counter()-clock)*1000, 2), "human_active_ms": None,
    }
    print("H01_RESULT " + json.dumps(report, ensure_ascii=False))
    if output := os.getenv("H01_RESULTS"):
        with Path(output).open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(report, ensure_ascii=False)+"\n")
