"""Compare two actual K-C fixture runs. Never turn script latency into human time."""
import argparse
import json
from pathlib import Path


def load(path):
    rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()]
    result = {row["scenario"]: row for row in rows}
    assert len(result) == len(rows) == 3
    return result


def compare(baseline, autopilot):
    rows = []
    for name in sorted(baseline):
        a, b = baseline[name], autopilot[name]
        assert a["profile"] == "baseline" and b["profile"] == "autopilot"
        assert a["final_claims"] == b["final_claims"], name
        assert a["gate_allowed"] and b["gate_allowed"]
        assert a["completed"] and b["completed"]
        assert a["external_calls"] == b["external_calls"] == 0
        assert a["traceable_claims"] == a["active_claims"]
        assert b["traceable_claims"] == b["active_claims"]
        ac, bc = a["counts"], b["counts"]
        row = {
            "scenario": name,
            "baseline_approvals": ac.get("approve", 0),
            "autopilot_approvals": bc.get("approve", 0),
            "baseline_reviews": ac.get("reviewed_items", 0),
            "autopilot_reviews": bc.get("reviewed_items", 0),
            "formal_confirmations_each": ac.get("formal_confirm", 0),
            "baseline_rejections": ac.get("reject", 0),
            "autopilot_rejections": bc.get("reject", 0),
            "baseline_script_ms": a["script_elapsed_ms"],
            "autopilot_script_ms": b["script_elapsed_ms"],
            "automatic_admissions": bc.get("AUTO_ADMIT", 0),
            "automatic_links": bc.get("AUTO_LINK", 0),
            "active_claims": b["active_claims"],
            "traceable_claims": b["traceable_claims"],
            "baseline_warnings": ac.get("warnings", 0),
            "autopilot_warnings": bc.get("warnings", 0),
        }
        assert ac.get("formal_confirm") == bc.get("formal_confirm")
        assert ac.get("reject", 0) == bc.get("reject", 0)
        rows.append(row)
    before = sum(r["baseline_approvals"] for r in rows)
    after = sum(r["autopilot_approvals"] for r in rows)
    formal = sum(r["formal_confirmations_each"] for r in rows)
    return {
        "scenarios": rows,
        "baseline_approvals": before, "autopilot_approvals": after,
        "knowledge_approval_reduction_pct": round(100 * (before-after)/before, 2) if before else None,
        "all_confirmation_reduction_pct": (
            round(100 * (before-after)/(before+formal), 2) if before+formal else None
        ),
        "human_active_time_reduction_pct": None,
        "traceability": {
            "traceable": sum(r["traceable_claims"] for r in rows),
            "active": sum(r["active_claims"] for r in rows),
        },
        "external_calls": 0,
        "note": "Scripted API latency is not analyst time. No real LLM extraction or participant.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("baseline")
    parser.add_argument("autopilot")
    parser.add_argument("output")
    args = parser.parse_args()
    result = compare(load(args.baseline), load(args.autopilot))
    output = json.dumps(result, indent=2, ensure_ascii=False)
    Path(args.output).write_text(output + "\n", encoding="utf-8")
    print(output)
