"""Expanded KD workloads authored from the accepted protocol, not parser introspection."""
import json
import os
from collections import Counter
from pathlib import Path
from time import perf_counter

import pytest
from app.agent import conversation
from app.agent.ports import CandidateSuggestions
from app.agent.trial_memory import register
from app.agent.trial_proposals import validate_cards
from app.ai.gateway import OpenAICompatibleAdapter
from app.config import settings
from test_document_api import (
    HEADERS,
    client,
    document_api,  # noqa: F401
    start_workflow,
)


def item(topic, text, category="FACT", status="DECLARED", area="PROCESS", reject=False):
    return {"text": text, "topic": topic, "category": category, "status": status,
            "area": area, "reject": reject}


# Explicit fixture oracle: inputs and required human rejections are not derived from v2.
P1 = [
    item("Przyjęcie reklamacji", "Pracownik przyjmuje reklamację w systemie obsługi."),
    item("Rejestracja zgłoszenia", "Konsultant rejestruje zgłoszenie w CRM."),
    item("Identyfikator zgłoszenia", "Zgłoszenie otrzymuje numer."),
    item("Kanał zgłoszenia", "Kanał zgłoszenia to e-mail."),
    item("Narzędzie ewidencji", "Narzędzie ewidencji to ERP."),
    item("Kanał zgłoszenia", "Kanał zgłoszenia to poczta elektroniczna.", reject=True),
]
P2 = [
    item("Rejestracja zgłoszenia", "Konsultant rejestruje zgłoszenie w CRM."),
    item("Kanał zgłoszenia", "Kanał zgłoszenia to telefon."),
    item("Identyfikator zgłoszenia", "Nie ustalono identyfikatora zgłoszenia.", "QUESTION", "OPEN"),
    item("Przyczyna", "Przyczyna opóźnień może wynikać z obciążenia zespołu.",
         "PROBLEM", "HYPOTHESIS"),
    item("SLA", "SLA wynosi 2 dni robocze.", "RULE"),
    item("SLA", "SLA wynosi 5 dni roboczych.", "RULE", reject=True),
    item("Termin", "Analityk przyjmuje termin analizy 3 tygodnie.",
         "DECISION", "DECISION", "ANALYSIS"),
    item("Niejasny system", "System może być CRM albo ERP.", "QUESTION", "OPEN"),
]
P3 = [
    item("Nieznany system", "Ewidencja odbywa się w nieustalonym systemie.", "FACT"),
    item("Wariant A", "W wariancie A: Konsultant rejestruje zgłoszenie w CRM."),
    item("Wariant B", "W wariancie B: Konsultant rejestruje zgłoszenie w ERP."),
    item("Historia", "W 2025 r. używano CRM; obecnie ERP.", "FACT"),
    item("Negacja", "Nie jest prawdą, że konsultant rejestruje zgłoszenie w CRM.",
         "FACT", reject=True),
]
P4 = [
    item(f"{topic} · wariant {variant}",
         f"W wariancie {variant}: {statement}")
    for variant in "ABCDEFGHIJ"
    for topic, statement in (
        ("Rejestracja", "Konsultant rejestruje zgłoszenie w CRM."),
        ("Identyfikator", "Zgłoszenie otrzymuje numer."),
        ("Kanał", "Kanał zgłoszenia to formularz."),
    )
]


@pytest.mark.usefixtures("document_api")
@pytest.mark.parametrize("name,rows", [("P1", P1), ("P2", P2), ("P3", P3), ("P4", P4)])
def test_knowledge_kd_expanded(name, rows, monkeypatch):
    profile = os.getenv("KD_PROFILE", "v2")
    assert profile in {"baseline", "v1", "v2"}
    assert Path(conversation.__file__).resolve().is_relative_to(Path.cwd() / "backend")
    monkeypatch.setattr(settings, "ai_mode", "mock")
    monkeypatch.setattr(settings, "ai_live_authorized", False)
    if profile == "v2":
        monkeypatch.setattr(settings, "knowledge_policy_version", "v2")

    def no_dispatch(*args, **kwargs):
        pytest.fail("Provider dispatch prohibited")

    monkeypatch.setattr(OpenAICompatibleAdapter, "complete", no_dispatch)
    url, record = start_workflow()
    counts = Counter()
    clock = perf_counter()
    current_row = {}

    def fixture_reply(message, history, activities=()):
        raw = {k: v for k, v in current_row.items() if k != "reject"}
        raw.update(target_id=0, conflict=False, recommendation="", impact="Test syntetyczny.")
        cards, warnings = validate_cards([raw], message)
        return CandidateSuggestions(("Test.",), proposals=cards, warnings=warnings, references=[])

    monkeypatch.setattr(conversation, "mock_reply", fixture_reply)

    def send(path, metric, **fields):
        nonlocal record
        counts[metric] += 1
        response = client.post(url+"/conversation"+path, headers=HEADERS, json={
            "operation_id": f"kd-{sum(counts.values())}",
            "expected_version": record["state_version"], **fields,
        })
        if response.is_success:
            record = response.json()
        return response

    failed = None
    for row in rows:
        current_row.clear()
        current_row.update(row)
        before = list(record["snapshot"].get("memory_events", []))
        response = send("", "input", message=row["text"])
        if not response.is_success:
            assert name == "P4" and profile != "v2" and response.status_code == 422
            failed = {"step": "input", "status": response.status_code, "body": response.json()}
            break
        turn = record["snapshot"]["turns"][-1]
        assert turn.get("invocation") is None
        card, = turn["proposals"]
        resolution = card.get("resolution")
        if resolution:
            assert profile == "v2" or profile == "v1"
            counts[resolution["action"]] += 1
            if row["reject"]:
                assert name == "P1" and resolution["action"] == "AUTO_LINK"
            else:
                assert resolution["action"] == "AUTO_ADMIT"
            assert row["category"] not in ("RULE", "DECISION")
            if name == "P3":
                pytest.fail("Unclassified prior may overlap; defer all subsequent claims")
        else:
            counts["reviewed_items"] += 1
            if row["reject"]:
                assert record["snapshot"].get("memory_events", []) == before
                result = send("/proposals/"+card["id"], "reject", action="REJECT")
            else:
                fields = {"action": "APPROVE"}
                if card.get("target_id"):
                    fields.update(target_id=card["target_id"], target_version=card["base_version"])
                result = send("/proposals/"+card["id"], "approve", **fields)
            if not result.is_success:
                assert name == "P4" and profile != "v2" and result.status_code == 422
                assert record["snapshot"].get("memory_events", []) == before
                failed = {"step": "approve", "status": result.status_code, "body": result.json()}
                break

    active = [e for e in register(record["snapshot"].get("memory_events", [])).values()
              if e["status"] != "WITHDRAWN"]
    final = sorted([e["area"], e["text"], e["status"]] for e in active)
    expected = sorted([r["area"], r["text"], r["status"]] for r in rows if not r["reject"])
    completed = failed is None
    if completed:
        assert final == expected
    else:
        assert len(active) < len(expected)
    all_cards = {c["id"]: c for t in record["snapshot"]["turns"] for c in t["proposals"]}
    for event in active:
        card = all_cards[event["proposal_id"]]
        assert event["text"] == card["text"] and event["text"] in card["quote"]
        if metadata := event.get("knowledge_policy"):
            assert metadata["actor_type"] == "POLICY"
            assert event["status"] in ("DECLARED", "OPEN", "HYPOTHESIS")
            assert "FORMAL_GATE" not in metadata["allowed_uses"]
    if name == "P4" and profile == "v2":
        assert completed and len(active) == 30
        assert any(t.get("knowledge_context", {}).get("omitted", 0) > 0
                   for t in record["snapshot"]["turns"])
    report = {
        "scenario": name, "profile": profile, "counts": dict(counts),
        "completed": completed, "failed": failed, "expected_claims": len(expected),
        "active_claims": len(active), "traceable_claims": len(active),
        "unresolved_claims": sum(e["status"] in ("OPEN", "HYPOTHESIS") for e in active),
        "final_claims": final, "script_elapsed_ms": round((perf_counter()-clock)*1000, 2),
        "human_active_ms": None, "external_calls": 0,
    }
    print("KD_EXPANDED " + json.dumps(report, ensure_ascii=False))
    if output := os.getenv("KD_EXPANDED_RESULTS"):
        with Path(output).open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(report, ensure_ascii=False)+"\n")
