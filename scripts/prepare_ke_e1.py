"""Generate v3 instrumentation of frozen K-D/H01 test runners, not new fixtures.

The original runners and oracle remain untouched. Only select the test-gated
policy and record capture evidence; all v2 outcome assertions stay active.
"""
from pathlib import Path

TESTS = Path("backend/tests")
FILES = ("test_knowledge_kd_comparative.py", "test_knowledge_kd_expanded.py",
         "test_knowledge_h01.py")

for name in FILES:
    original = (TESTS / name).read_text(encoding="utf-8")
    selector = 'monkeypatch.setattr(settings, "knowledge_policy_version", "v2")'
    assert original.count(selector) == 1
    modified = original.replace(selector, selector.replace('"v2"', '"v3"'))
    target = '    report = {\n'
    assert modified.count(target) == 1
    modified = modified.replace(target, """    capture_snapshot = record["snapshot"]
    capture = capture_snapshot["knowledge_capture"]
    observed = capture_snapshot["observation_view"]["observations"]
    links = capture["proposal_links"]
    cards_captured = [
        c for t in capture_snapshot["turns"]
        for c in (*t.get("proposals", []), *t.get("capture_only_candidates", []))
    ]
    assert set(links) == {c["id"] for c in cards_captured}
    assert all(o["allowed_uses"] in (["AUDIT_ONLY"],
               ["AUDIT_ONLY", "INVESTIGATIVE_CONTEXT"]) for o in observed)
    assert all(o["source"]["context_digest"] or o["evidence_state"] == "UNRESOLVED_SOURCE"
               for o in observed)
    assert all(not c["semantic_complete"] for c in capture["coverage"])
    report = {
        "capture_policy": "v3",
        "valid_candidate_occurrences": len(cards_captured),
        "captured_occurrences": len(links),
        "unique_observations": len(observed),
        "quarantined": sum(o["disposition"] == "QUARANTINED" for o in observed),
        "review_required_observations": sum(o["review_required"] for o in observed),
        "advisory_relations": len(capture["relations"]),
        "exact_spans": sum(o["evidence_state"] == "EXACT_SPAN" for o in observed),
""")
    # Keep the original internal v2 branch assertions; record actual v3 selection
    # only in the report. The output's 'profile' remains the inherited test arm.
    (TESTS / ("test_ke_e1_" + name.removeprefix("test_"))).write_text(
        modified, encoding="utf-8",
    )
