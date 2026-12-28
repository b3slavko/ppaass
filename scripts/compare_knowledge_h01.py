"""H01: compare equal business outcomes across three pinned arms."""
import json
import sys
from pathlib import Path


def load(path):
    rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()]
    result = {row["variant"]: row for row in rows}
    assert len(result) == len(rows) == 2
    return result


def compare(arms):
    results = []
    for variant in ("notes", "interview"):
        rows = [arm[variant] for arm in arms]
        assert [r["profile"] for r in rows] == ["baseline", "v1", "v2"]
        assert rows[0]["final_claims"] == rows[1]["final_claims"] == rows[2]["final_claims"]
        assert all(r["completed"] and r["gate_probes_passed"] == 3 for r in rows)
        assert all(r["traceable_claims"] == r["active_claims"] == 10 for r in rows)
        assert all(r["unresolved"] == 2 and r["external_calls"] == 0 for r in rows)
        assert all(r["counts"]["reject"] == 2 and r["counts"]["formal_confirm"] == 4 for r in rows)
        saves = [r["counts"].get("approve", 0) for r in rows]
        reviews = [r["counts"]["reviewed_items"] for r in rows]
        results.append({
            "variant": variant, "manual_saves": saves, "manual_reviews": reviews,
            "automatic_admissions": [r["counts"].get("auto_admit", 0) for r in rows],
            "formal_confirmations": [4, 4, 4], "rejections": [2, 2, 2],
            "unresolved": [2, 2, 2], "traceable_claims": [10, 10, 10],
            "v2_save_reduction_pct": round(100*(saves[0]-saves[2])/saves[0], 2),
            "script_ms": [r["script_elapsed_ms"] for r in rows],
        })
    totals = [sum(r["manual_saves"][i] for r in results) for i in range(3)]
    return {"arm_order": ["baseline", "v1", "v2"], "variants": results,
            "manual_saves": totals,
            "v2_vs_baseline_save_reduction_pct": round(100*(totals[0]-totals[2])/totals[0], 2),
            "human_active_time_reduction_pct": None, "external_calls": 0,
            "limitations": "One assistant-authored synthetic case in two formats, fixed cards."}


if __name__ == "__main__":
    result = compare([load(p) for p in sys.argv[1:4]])
    report = json.dumps(result, indent=2, ensure_ascii=False)
    Path(sys.argv[4]).write_text(report+"\n", encoding="utf-8")
    print(report)
