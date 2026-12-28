"""K-D actual three-arm comparison; separate equal-completion and capacity cases."""
import argparse
import json
from pathlib import Path


def load(path):
    rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()]
    result = {row["scenario"]: row for row in rows}
    assert len(result) == len(rows) == 7
    return result


def normalized(row):
    # v2 canonicalizes some topics. Preserve the raw topic in evidence, compare semantic
    # outcome by area, exact source assertion text and business status for original K-C.
    claims = row["final_claims"]
    return sorted([claim[0], claim[-2], claim[-1]] for claim in claims)


def summarize(arms, cohort):
    rows = []
    for name in cohort:
        a, b, c = (arm[name] for arm in arms)
        comparable = all(row["completed"] for row in (a, b, c))
        assert [row["profile"] for row in (a, b, c)] == ["baseline", "v1", "v2"]
        assert all(row["external_calls"] == 0 for row in (a, b, c))
        assert all(row["traceable_claims"] == row["active_claims"] for row in (a, b, c))
        if comparable:
            assert normalized(a) == normalized(b) == normalized(c), name
            assert a["unresolved_claims"] == b["unresolved_claims"] == c["unresolved_claims"]
        if name in ("routine", "mixed", "conservative"):
            assert comparable
            assert all(row["gate_allowed"] for row in (a, b, c))
            assert all(row["counts"].get("formal_confirm") == 4 for row in (a, b, c))
        rows.append({
            "scenario": name, "comparable": comparable,
            "approvals": [row["counts"].get("approve", 0) for row in (a, b, c)],
            "reviews": [row["counts"].get("reviewed_items", 0) for row in (a, b, c)],
            "formal": [row["counts"].get("formal_confirm", 0) for row in (a, b, c)],
            "rejections": [row["counts"].get("reject", 0) for row in (a, b, c)],
            "automatic_admissions": [row["counts"].get("AUTO_ADMIT", 0) for row in (a, b, c)],
            "automatic_links": [row["counts"].get("AUTO_LINK", 0) for row in (a, b, c)],
            "active_claims": [row["active_claims"] for row in (a, b, c)],
            "unresolved": [row["unresolved_claims"] for row in (a, b, c)],
            "completed": [row["completed"] for row in (a, b, c)],
            "failed": [row.get("failed") for row in (a, b, c)],
            "script_ms": [row["script_elapsed_ms"] for row in (a, b, c)],
        })
    eligible = [r for r in rows if r["comparable"]]
    approvals = [sum(r["approvals"][i] for r in eligible) for i in range(3)]
    reviews = [sum(r["reviews"][i] for r in eligible) for i in range(3)]
    formal = [sum(r["formal"][i] for r in eligible) for i in range(3)]

    def reduction(old, new):
        return round(100*(old-new)/old, 2) if old else None

    return {
        "scenarios": rows, "comparable_approvals": approvals, "comparable_reviews": reviews,
        "formal_confirmations": formal,
        "v2_vs_baseline_approval_reduction_pct": reduction(approvals[0], approvals[2]),
        "v2_vs_v1_approval_reduction_pct": reduction(approvals[1], approvals[2]),
        "v2_vs_baseline_all_confirmation_reduction_pct": reduction(
            approvals[0]+formal[0], approvals[2]+formal[2],
        ),
        "v2_vs_baseline_review_reduction_pct": reduction(reviews[0], reviews[2]),
        "v2_traceable_claims": sum(r["active_claims"][2] for r in rows),
        "human_active_time_reduction_pct": None,
        "external_calls": 0,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("baseline")
    parser.add_argument("v1")
    parser.add_argument("v2")
    parser.add_argument("output")
    args = parser.parse_args()
    arms = [load(path) for path in (args.baseline, args.v1, args.v2)]
    result = {"order": ["baseline", "v1", "v2"],
              "original": summarize(arms, ["routine", "mixed", "conservative"]),
              "expanded": summarize(arms, ["P1", "P2", "P3", "P4"]),
              "limitations": "Synthetic fixed cards, no human time, no real provider."}
    output = json.dumps(result, indent=2, ensure_ascii=False)
    Path(args.output).write_text(output+"\n", encoding="utf-8")
    print(output)
