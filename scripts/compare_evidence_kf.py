"""Compare measured F01 API counts without equating a register to an evidence draft."""
import hashlib
import json
import sys
from pathlib import Path

from app.agent.evidence_first import Fragment, build_pack, encode

PROFILES = ("baseline", "v1", "v2", "v3", "v4")
NON_REQUESTS = {"candidate_items", "automatic", "gate_probe"}


def compare(directory, suffix=""):
    rows = [json.loads((directory / f"{p}{suffix}.json").read_text()) for p in PROFILES]
    assert len({r["cohort"] for r in rows}) == 1
    assert [r["profile"] for r in rows] == list(PROFILES)
    assert len({r["fixture_sha256"] for r in rows}) == 1
    assert len({r["source_bytes"] for r in rows}) == 1
    assert all(r["final"] == rows[0]["final"] for r in rows), "Different artifact authority"
    assert all(r["external_calls"] == 0 and r["human_active_ms"] is None for r in rows)
    results = []
    for row in rows:
        counts = row["counts"]
        requests = sum(v for k, v in counts.items() if k not in NON_REQUESTS)
        results.append({
            "profile": row["profile"],
            "workflow_requests_excluding_probes": requests,
            "first_importable_draft_requests": row["first_importable_draft_requests"],
            "knowledge_save": counts.get("knowledge_save", 0),
            "candidate_items": counts.get("candidate_items", 0),
            "formal_confirm": counts.get("formal_confirm", 0),
            "artifact_writes": counts.get("artifact_write", 0),
            "synthesis_and_import": counts.get("task", 0) + counts.get("draft_import", 0),
            "question_writes": counts["question_write"],
            "manual_recommendation": counts.get("manual_recommendation", 0),
            "pending_cards": row["pending_cards"],
            "explicit_activity_order_values": row["explicit_activity_order_values"],
            "active_register": row["active_register"],
            "scripted_model_tasks": sum(row["calls"].values()),
            "gate_probes": counts["gate_probe"],
            "script_elapsed_ms": row["script_elapsed_ms"],
        })
    base = results[0]["workflow_requests_excluding_probes"]
    v4 = results[-1]["workflow_requests_excluding_probes"]
    return {
        "case": "F01", "cohort": rows[0]["cohort"], "same_required_artifact_fields_statuses": True,
        "same_intermediate_knowledge_authority": rows[0]["cohort"] == "F2",
        "same_intermediate_knowledge_product": False,
        "full_equal_authority_target_assessed": False,
        "human_time_target_assessed": False,
        "profiles": results,
        "workflow_request_reduction_baseline_to_v4_pct": round(100 * (base-v4)/base, 2),
        "v4_citations": rows[-1]["exact_citations"],
        "v4_draft_items": rows[-1]["draft_items"],
        "v4_draft_exceptions": rows[-1]["draft_exceptions"],
        "v4_coverage": rows[-1]["coverage"],
        "limits": [
            "Scripted output, not measured LLM quality.",
            "Legacy register entries and V4 source/draft lineage are not equivalent products.",
            "Request counts exclude test-only denied probes and read-side UI interactions.",
            "F1 confirms findings before recommendations; F2 uses manual recommendation fallback.",
        ],
    }


def dense_retrieval():
    raw = Path("docs/evaluation/fixtures/evidence-f02-retrieval.json").read_bytes()
    fixture = json.loads(raw)
    fragments = [Fragment("p", "a", "ANALYST_TURN", r["id"], "1", 1, "message", r["text"])
                 for r in fixture["sources"]]
    pack = build_pack("p", "a", 3, "AS_IS_DRAFT", fixture["query"], fragments, [])
    selected = sorted({e["source_id"] for e in pack["excerpts"]})
    assert set(fixture["expected"]["selected"]) <= set(selected)
    assert pack["coverage"]["omitted_units"] >= fixture["expected"]["omitted_min"]
    assert pack == build_pack("p", "a", 3, "AS_IS_DRAFT", fixture["query"], fragments[::-1], [])
    return {
        "fixture_sha256": hashlib.sha256(raw).hexdigest(),
        "coverage": pack["coverage"], "selected_source_ids": selected,
        "source_characters": sum(len(r["text"]) for r in fixture["sources"]),
        "selected_characters": sum(len(e["text"]) for e in pack["excerpts"]),
        "context_characters": len(encode(pack["context"])),
        "omitted_ranges": len(pack["omitted"]),
        "deterministic": True,
    }


def main(directory):
    result = compare(directory)
    result["investigative"] = compare(directory, "-f2")
    result["dense_retrieval"] = dense_retrieval()
    text = json.dumps(result, indent=2, ensure_ascii=False)
    (directory / "comparison.json").write_text(text+"\n", encoding="utf-8")
    print("KF_COMPARISON "+json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
