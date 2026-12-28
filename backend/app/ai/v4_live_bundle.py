"""Frozen source bundle, no file paths or operator-supplied runtime text."""
import json

from app.agent.errors import WorkflowPolicyError
from app.agent.evidence_first import string
from app.ai.v4_live_guard import TASKS, denied, exact, identifier, sha256, unique_pairs


def read_bundle(raw, consent):
    if sha256(raw) != consent.public()["bundle_sha256"]:
        raise denied()
    try:
        body = json.loads(raw, object_pairs_hook=unique_pairs)
        if (not exact(body, "schema_version cases") or type(body["schema_version"]) is not int
                or body["schema_version"] != 1 or not isinstance(body["cases"], list)
                or not 1 <= len(body["cases"]) <= 2):
            raise denied()
        result = {}
        for case in body["cases"]:
            if (not exact(case, "id notes documents queries") or not identifier(case["id"])
                    or case["id"] in result or not isinstance(case["notes"], list)
                    or not isinstance(case["documents"], list)
                    or len(case["notes"]) > 32 or len(case["documents"]) > 32
                    or not (case["notes"] or case["documents"])
                    or not isinstance(case["queries"], dict)
                    or not set(case["queries"]) <= TASKS):
                raise denied()
            for note in case["notes"]:
                string(note, 4000)
            ids = set()
            for document in case["documents"]:
                if (not exact(document, "id text") or not identifier(document["id"])
                        or document["id"] in ids):
                    raise denied()
                ids.add(document["id"])
                string(document["text"], 200_000)
            for query in case["queries"].values():
                string(query, 1000, empty=True)
            result[case["id"]] = case
        operations = consent.public()["operations"]
        if set(result) != {op["case"] for op in operations}:
            raise denied()
        for case_id, case in result.items():
            if set(case["queries"]) != {op["task"] for op in operations if op["case"] == case_id}:
                raise denied()
        return result
    except (ValueError, KeyError, TypeError, RecursionError, WorkflowPolicyError):
        raise denied() from None
