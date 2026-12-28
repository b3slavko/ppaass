"""Deterministic advisory shortlist, not semantic or factual authority."""
import hashlib
import json

from app.agent.knowledge_v2 import Relation, compare_identity, identity_for_review


def relation_kind(left, right):
    if left["area"] != right["area"]:
        return None
    a, b = left["proposed_text"], right["proposed_text"]
    if (a == b and left["category"] == right["category"]
            and left["proposed_status"] == right["proposed_status"]):
        return "POSSIBLE_DUPLICATE", "SAME_TEXT"
    typed = compare_identity(identity_for_review(a), identity_for_review(b))
    if typed == Relation.EQUIVALENT:
        return "POSSIBLE_DUPLICATE", "TYPED_ALIAS"
    if typed == Relation.CONFLICT:
        return "POSSIBLE_CONFLICT", "TYPED_CONFLICT"
    if (typed == Relation.UNKNOWN and left["topic"].casefold() == right["topic"].casefold()
            and a != b):
        return "POSSIBLE_CONFLICT", "SAME_TOPIC_DIFFERENT_TEXT"
    return None


def relation_record(left, right, stamp):
    if left["observation_id"] == right["observation_id"]:
        return None
    if left["observation_id"] > right["observation_id"]:
        left, right = right, left
    kind = relation_kind(left, right)
    if kind is None:
        return None
    payload = {
        "left_id": left["observation_id"], "left_revision": left["revision"],
        "right_id": right["observation_id"], "right_revision": right["revision"],
        "kind": kind[0], "reason": kind[1], "project_id": left["project_id"],
        "analysis_id": left["analysis_id"], "actor": "POLICY",
        "policy_version": "knowledge-relations-v1",
    }
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
    return {"relation_id": "rel-" + digest, **payload, **stamp}
