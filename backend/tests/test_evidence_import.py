"""V4 import contracts: no automatic approval, no fabricated ordering."""
import pytest
from app.agent.artifacts import ArtifactSnapshot
from app.agent.errors import WorkflowPolicyError
from app.agent.evidence_import import materialize


def draft():
    return {"draft_id": "draft-example", "revision": 1, "task": "AS_IS_DRAFT",
            "disposition": "DRAFT", "items": [
                {"key": "a", "label": "Przyjęcie", "role": None, "order": 1,
                 "next_keys": ["b"], "uncertainties": [{"field": "role", "reason": "Brak"}],
                 "field_status": {"label": "SOURCE_LINKED", "role": "UNKNOWN",
                                  "order": "SOURCE_LINKED", "next_keys": "SOURCE_LINKED"}},
                {"key": "b", "label": "Weryfikacja", "role": "Pracownik", "order": 2,
                 "next_keys": [], "uncertainties": [],
                 "field_status": {"label": "SOURCE_LINKED", "role": "SOURCE_LINKED",
                                  "order": "SOURCE_LINKED", "next_keys": "SOURCE_LINKED"}},
            ]}


def test_import_preserves_unknown_conditions_and_draft_authority():
    domain = ArtifactSnapshot({}, "analyst")
    refs = materialize(domain, draft(), ["a", "b"], {})
    first, second = domain.snapshot["as_is"]
    assert first["transitions"] == [{"target_id": second["id"], "condition": None}]
    assert first["unknowns"] and first["role"] is None
    assert all(item["status"] == "DRAFT" for item in (first, second))
    assert refs == [{"key": k, "kind": "AS_IS", "id": item["id"], "revision": 1}
                    for k, item in zip(("a", "b"), (first, second), strict=True)]


@pytest.mark.parametrize("selection", [["a"], ["a", "a"], ["foreign"], []])
def test_bad_selection_rejected(selection):
    with pytest.raises(WorkflowPolicyError):
        materialize(ArtifactSnapshot({}, "analyst"), draft(), selection, {})


def test_missing_order_requires_explicit_human_value():
    source = draft()
    source["items"][0]["order"] = None
    source["items"][0]["field_status"]["order"] = "UNKNOWN"
    with pytest.raises(WorkflowPolicyError):
        materialize(ArtifactSnapshot({}, "analyst"), source, ["a", "b"], {})
    domain = ArtifactSnapshot({}, "analyst")
    materialize(domain, source, ["a", "b"], {"a": 3})
    assert domain.snapshot["as_is"][0]["order"] == 3
    assert domain.snapshot["as_is"][0]["status"] == "DRAFT"
    assert domain.snapshot["as_is"][0]["unknowns"]
