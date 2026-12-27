import json

from app.agent.trial_memory import history_segments


def test_exact_boundary_and_overflow():
    history = [{"message": "a", "reply": "b", "review": None}]
    size = len(json.dumps(history, separators=(",", ":")))
    assert history_segments([], 8000) == []
    assert history_segments(history, size)[0][0] == "trial-history"
    history[0]["reply"] = "x" * 8000
    assert history_segments(history, 8000)[0][0] == "trial-summary-v1"


def test_rebuild_keeps_source_roles_and_latest_review():
    history = [{"message": "Sponsor deferred approval.", "reply": "Proposal",
                "review": {"decision": "REVISE", "note": "Check KPI"}}]
    history += [{"message": "Request", "reply": "example " * 120, "review": None}
                for _ in range(24)]
    summary, recent = history_segments(history, 10000)
    assert summary[0] == "trial-summary-v1"
    assert recent[0] == "trial-history"
    assert json.loads(recent[1])[-2:] == history[-2:]
    assert "Sponsor deferred approval." in summary[1]
    assert "REVISE" in summary[1] and "Check KPI" in summary[1]
    assert sum(map(len, [summary[1], recent[1]])) <= 10000
    history[0]["review"] = {"decision": "REJECT", "note": "Incorrect"}
    updated = history_segments(history, 10000)
    assert "REJECT" in updated[0][1] and "REVISE" not in updated[0][1]
    assert updated == history_segments(history, 10000)


def test_extreme_json_escaping_preserves_recent_excerpts():
    history = [{"message": "Latest input " + "\\n" * 1900,
                "reply": "Latest answer " + '"' * 3900, "review": None}]
    [(source, text)] = history_segments(history, 8000)
    assert source == "trial-summary-v1"
    assert len(text) <= 8000 and "Latest input" in text and "Latest answer" in text
    assert json.loads(text)


def test_references_require_current_text_and_status():
    from app.agent.trial_register import valid_references

    ref = {"entry_id": 8, "text": "2 dni", "status": "OPEN"}
    memory = {"PROCESS": {"Czas odpowiedzi": ref}}
    assert valid_references([ref], memory)
    assert not valid_references([{**ref, "text": "5 dni"}], memory)
    assert not valid_references([{**ref, "status": "DECISION"}], memory)
    assert not valid_references([ref], {"LEGACY": memory["PROCESS"]})


def test_rejection_notice_applies_to_the_cited_unchanged_entry():
    from app.agent.trial_register import rejection_notice

    events = [{"topic": "Limit", "area": "PROCESS", "state_version": 2,
               "status": "OPEN", "text": "2 dni"}]
    ref = {"entry_id": 2}
    turns = [{"proposals": [{"target_id": 2, "base_version": 2,
                             "resolution": {"action": "REJECT"}}]}]
    assert "odrzucił proponowaną zmianę" in rejection_notice(turns, events, [ref])
    assert not rejection_notice(turns, events, [])
    updated = [*events, {**events[0], "state_version": 4}]
    assert not rejection_notice(turns, updated, [ref])


def test_summary_preserves_multiple_rejections_from_same_turn():
    rejected = [
        {"topic": "KPI", "action": "REJECT", "rejected_text": "5 dni"},
        {"topic": "Termin", "action": "REJECT", "rejected_text": "2 tygodnie"},
    ]
    history = [
        {"message": "a" * 4000, "reply": "b" * 4000, "review": None, "rejected": rejected},
        {"message": "Latest message", "reply": "Latest answer", "review": None},
    ]
    segments = history_segments(history, 6000)
    (source, summary), (recent_source, recent) = segments
    assert source == "trial-summary-v1"
    assert recent_source == "trial-history" and json.loads(recent) == history[1:]
    entries = json.loads(summary)["excerpts"]
    assert [(entry["turn"], entry["role"]) for entry in entries] == [(1, "REJECT"), (1, "REJECT")]
    quotes = [json.loads(entry["quote"]) for entry in entries]
    assert sorted(quotes, key=lambda quote: quote["topic"]) == rejected
    assert sum(len(content) for _, content in segments) <= 6000
