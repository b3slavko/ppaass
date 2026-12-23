from app.agent.next_best_action import NextBestActionSelector


def test_v2_next_action_tracks_authoritative_facts():
    selector = NextBestActionSelector()
    snapshot = {"scope": {}}
    assert selector.select_v2(snapshot, "ACTIVE").action == "CONFIRM_SCOPE"
    snapshot["scope"] = {
        field: {"status": "CONFIRMED", "text": "Known value"}
        for field in ("trigger", "outcome", "roles", "boundary")
    }
    assert selector.select_v2(snapshot, "ACTIVE").action == "REVIEW_QUALITY"
    snapshot["quality_assessment"] = {"assessment_id": "a"}
    snapshot["quality_gate"] = {"allowed": False, "reason": "ANALYST_CONFIRMED_BLOCKER"}
    assert selector.select_v2(snapshot, "ACTIVE").action == "RESOLVE_QUALITY_BLOCKER"
    snapshot["quality_gate"]["allowed"] = True
    assert selector.select_v2(snapshot, "ACTIVE").action == "COMPLETE_ANALYSIS"
    snapshot.pop("quality_gate")
    assert selector.select_v2(snapshot, "ACTIVE").action == "REVIEW_QUALITY"
    assert selector.select_v2(snapshot, "COMPLETED").action == "ANALYSIS_COMPLETED"
