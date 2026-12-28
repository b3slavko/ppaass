"""AS-IS synthesis boundary: exact citations do not establish truth."""
import json
from copy import deepcopy
from pathlib import Path

import pytest
from app.agent.errors import WorkflowPolicyError
from app.agent.evidence_first import Fragment, build_pack
from app.agent.evidence_synthesis import validate_output

FIELDS = ("label", "role", "order", "next_keys")


def fixture():
    pack = build_pack("p", "a", 2, "AS_IS_DRAFT", "zwrot", [
        Fragment("p", "a", "ANALYST_TURN", "t", "1", 1, "message",
                 "📦 Pracownik przyjmuje zwrot sprzętu."),
    ], [])
    excerpt = pack["excerpts"][0]["excerpt_id"]
    raw = {"task": "AS_IS_DRAFT", "items": [{
        "key": "step1", "label": "Przyjęcie zwrotu", "role": "Pracownik",
        "order": None, "next_keys": [],
        "citations": [{"field": field, "excerpt_id": excerpt, "offset": 2, "length": 9}
                      for field in ("label", "role")],
        "uncertainties": [{"field": field, "reason": "Brak danych"} for field in
                          ("order", "next_keys")],
    }], "exceptions": []}
    return pack, raw


def test_source_linked_not_verified_and_unknowns():
    pack, raw = fixture()
    draft = validate_output(pack, json.dumps(raw))
    item, = draft["items"]
    assert item["field_status"] == {"label": "SOURCE_LINKED", "role": "SOURCE_LINKED",
                                    "order": "UNKNOWN", "next_keys": "UNCERTAIN"}
    assert item["citations"][0]["quote"] == "Pracownik"
    assert draft["disposition"] == "DRAFT"
    assert draft["semantic_verified"] is False
    assert {e["field"] for e in draft["exceptions"]} >= {"step1.order", "step1.next_keys"}


@pytest.mark.parametrize("case", [
    "authority", "foreign_citation", "out_of_range", "missing_target", "duplicate_key",
    "unmarked_field", "wrong_task", "invalid_unicode", "unknown_field", "duplicate_json_key",
])
def test_f03_rejects_invalid_output(case):
    pack, raw = fixture()
    oracle = json.loads(Path(
        "docs/evaluation/fixtures/evidence-f03-asis-output.json"
    ).read_text(encoding="utf-8"))
    assert any(c["change"] == case and c["expected"] == "REJECT" for c in oracle["cases"])
    item = raw["items"][0]
    if case == "authority":
        item["status"] = "CONFIRMED"
    elif case == "foreign_citation":
        item["citations"][0]["excerpt_id"] = "foreign"
    elif case == "out_of_range":
        item["citations"][0]["length"] = 10000
    elif case == "missing_target":
        item["next_keys"] = ["missing"]
    elif case == "duplicate_key":
        raw["items"].append(deepcopy(item))
    elif case == "unmarked_field":
        item["uncertainties"] = []
    elif case == "wrong_task":
        raw["task"] = "FINDINGS_DRAFT"
    elif case == "invalid_unicode":
        item["label"] = "\ud800"
    elif case == "unknown_field":
        item["citations"][0]["field"] = "status"
    wire = json.dumps(raw)
    if case == "duplicate_json_key":
        wire = wire.replace('"task":', '"task":"AS_IS_DRAFT","task":', 1)
    with pytest.raises(WorkflowPolicyError):
        validate_output(pack, wire)


def test_empty_draft_reports_missing_and_coverage():
    pack, _ = fixture()
    draft = validate_output(pack, '{"task":"AS_IS_DRAFT","items":[],"exceptions":[]}')
    assert draft["items"] == []
    assert any(e["kind"] == "MISSING" for e in draft["exceptions"])
    assert draft["coverage"]["semantic_complete"] is False


def test_f01_coherent_draft_preserves_competing_accounts():
    sources = [
        "Klient zgłasza zwrot przez formularz. Pracownik punktu sprawdza numer umowy i listę "
        "wydanego sprzętu. Po odczytaniu numeru seryjnego pracownik wydaje potwierdzenie "
        "przyjęcia paczki.",
        "Magazyn odbiera paczki w ciągu trzech dni roboczych. Jeżeli brakuje zasilacza, "
        "pracownik rejestruje brak i przekazuje sprawę do rozliczenia.",
        "Zespół mówi o siedmiu dniach roboczych na odbiór paczek. Nie ustalono właściciela "
        "reklamacji po przekazaniu sprzętu do magazynu. Podejrzewamy, że opóźnienia wynikają "
        "z ręcznej weryfikacji numerów seryjnych. Nie podjęto decyzji o rezygnacji "
        "z fotografowania uszkodzeń.",
    ]
    pack = build_pack("p", "a", 4, "AS_IS_DRAFT", "zwrot paczki", [
        Fragment("p", "a", "ANALYST_TURN", f"t{i}", str(i), 1, "message", text)
        for i, text in enumerate(sources, 1)
    ], [])
    excerpts = {e["source_id"]: e for e in pack["excerpts"]}
    items = []
    for i, (label, role, source, phrase) in enumerate([
        ("Zgłoszenie zwrotu", "Klient", "t1", "Klient zgłasza zwrot przez formularz."),
        ("Sprawdzenie umowy", "Pracownik punktu", "t1",
         "Pracownik punktu sprawdza numer umowy i listę wydanego sprzętu."),
        ("Odczyt numeru i potwierdzenie", "pracownik", "t1",
         "Po odczytaniu numeru seryjnego pracownik wydaje potwierdzenie przyjęcia paczki."),
        ("Odbiór paczek", "Magazyn", "t2", "Magazyn odbiera paczki"),
        ("Obsługa braku zasilacza", "pracownik", "t2",
         "Jeżeli brakuje zasilacza, pracownik rejestruje brak i przekazuje sprawę do rozliczenia."),
    ], 1):
        excerpt = excerpts[source]
        items.append({
            "key": f"step{i}", "label": label, "role": role, "order": None, "next_keys": [],
            "citations": [{"field": field, "excerpt_id": excerpt["excerpt_id"],
                           "offset": excerpt["text"].index(phrase), "length": len(phrase)}
                          for field in ("label", "role")],
            "uncertainties": [{"field": field, "reason": "Kolejność do weryfikacji"}
                              for field in ("order", "next_keys")],
        })
    # Scripted expected output, not proof of actual model comprehension.
    questions = [
        ("CONFLICT", "step4.label", "Trzy czy siedem dni?"),
        ("MISSING", "task", "Kto jest właścicielem reklamacji?"),
        ("UNSUPPORTED", "task", "Czy hipoteza ręcznej weryfikacji jest potwierdzona?"),
        ("DECISION_REQUIRED", "task", "Nie podjęto decyzji o fotografowaniu."),
    ]
    output = {"task": "AS_IS_DRAFT", "items": items, "exceptions": [
        {"kind": kind, "field": field, "question": question,
         "excerpt_ids": [excerpts["t2"]["excerpt_id"], excerpts["t3"]["excerpt_id"]]}
        for kind, field, question in questions
    ]}
    draft = validate_output(pack, json.dumps(output, ensure_ascii=False))
    assert len(draft["items"]) == 5
    assert {e["kind"] for e in draft["exceptions"]} >= {
        "CONFLICT", "MISSING", "UNSUPPORTED", "DECISION_REQUIRED",
    }
    assert all(e["status"] == "OPEN" for e in draft["exceptions"])
    assert not draft["semantic_verified"]


def test_semantically_wrong_but_exact_citation_remains_unverified():
    # Deliberately false interpretation of a real quote: a contract test must
    # not misreport this as semantic verification or an authoritative fact.
    pack, raw = fixture()
    raw["items"][0]["label"] = "Klient odmawia zwrotu sprzętu."
    result = validate_output(pack, json.dumps(raw))
    assert result["items"][0]["field_status"]["label"] == "SOURCE_LINKED"
    assert result["semantic_verified"] is False
    assert result["disposition"] == "DRAFT"
