"""Report E1 equal authority and E2 investigative task separately."""
import json
import sys
from pathlib import Path


def load(path):
    rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()]
    result = {row.get("scenario", row.get("variant", row["profile"])): row for row in rows}
    assert len(result) == len(rows)
    return result


def compare(baseline, v2, v3):
    assert set(baseline) == set(v2) == set(v3)
    result = []
    for key, new in v3.items():
        old, middle = baseline[key], v2[key]
        assert new["capture_policy"] == "v3"
        assert middle["completed"] == new["completed"] is True
        assert middle["final_claims"] == new["final_claims"]
        assert middle["traceable_claims"] == new["traceable_claims"]
        assert new["external_calls"] == 0
        assert new["captured_occurrences"] == new["valid_candidate_occurrences"]
        assert new["captured_occurrences"] == new["unique_observations"]
        for field in ("formal_confirm", "reject"):
            assert middle["counts"].get(field, 0) == new["counts"].get(field, 0)
        if "gate_allowed" in middle:
            assert middle["gate_allowed"] == new["gate_allowed"] is True
        if "gate_probes_passed" in middle:
            assert middle["gate_probes_passed"] == new["gate_probes_passed"] == 3
        comparable = old["completed"]
        saves = [x["counts"].get("approve", 0) for x in (old, middle, new)]
        result.append({
            "scenario": key, "comparable": comparable,
            "manual_saves": saves,
            "manual_reviews": [x["counts"].get("reviewed_items", 0)
                               for x in (old, middle, new)],
            "formal_confirmations": new["counts"].get("formal_confirm", 0),
            "rejections": new["counts"].get("reject", 0),
            "observations": new["unique_observations"],
            "exact_spans": new["exact_spans"],
            "quarantined": new["quarantined"],
            "advisory_relations": new["advisory_relations"],
            "review_required_observations": new["review_required_observations"],
            "traceable_claims": new["traceable_claims"],
        })
    eligible = [r for r in result if r["comparable"]]
    totals = [sum(r["manual_saves"][i] for r in eligible) for i in range(3)]
    reduction = round(100*(totals[0]-totals[2])/totals[0], 2) if totals[0] else None
    return {"scenarios": result, "manual_saves": totals,
            "historical_reduction_pct": reduction,
            "v3_vs_v2_reduction_pct": round(100*(totals[1]-totals[2])/totals[1], 2)
            if totals[1] else None,
            "captured_observations": sum(r["observations"] for r in result),
            "exact_spans": sum(r["exact_spans"] for r in result),
            "quarantined": sum(r["quarantined"] for r in result),
            "traceable_claims": sum(r["traceable_claims"] for r in result)}


if __name__ == "__main__":
    kd_base, kd_v2, kd_v3, h_base, h_v2, h_v3, e2_path, output = sys.argv[1:]
    kd = [load(p) for p in (kd_base, kd_v2, kd_v3)]
    original = ("routine", "mixed", "conservative")
    expanded = ("P1", "P2", "P3", "P4")
    e2 = load(e2_path)
    assert e2["v2"]["pending_cards"] == e2["v3"]["pending_cards"]
    assert e2["v2"]["manual_saves"] == e2["v3"]["manual_saves"] == 0
    assert e2["v3"]["captured_observations"] == e2["v3"]["valid_candidates"]
    report = {
        "arms": ["historical", "v2", "v3"],
        "E1_original": compare(*[{k: a[k] for k in original} for a in kd]),
        "E1_expanded": compare(*[{k: a[k] for k in expanded} for a in kd]),
        "E1_H01": compare(*[load(p) for p in (h_base, h_v2, h_v3)]),
        "E2_investigative": e2,
        "human_active_time_reduction_pct": None, "external_calls": 0,
    }
    text = json.dumps(report, indent=2, ensure_ascii=False)
    Path(output).write_text(text+"\n", encoding="utf-8")
    print(text)
