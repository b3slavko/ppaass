"""Application boundary for test-gated capture; no new model dispatch."""
import json

from app.agent.errors import WorkflowPolicyError
from app.agent.knowledge_capture import (
    Candidate,
    Source,
    Unit,
    capture_units,
    check_snapshot_size,
)
from app.agent.knowledge_policy import Context
from app.documents.errors import DocumentPipelineError
from app.documents.uploads import UploadedDocuments


def candidate(card):
    return Candidate(card["id"], card["topic"], card["text"], card["area"],
                     card["category"], card["status"])


def _commit(domain, turn, record, units, stamp, *, document_latest=None):
    ctx = Context(record.project_id, record.analysis_id, record.state_version,
                  record.state_version, True, record.status == "COMPLETED")
    # Keep the caller's turn/snapshot object identities. The kernel returns a
    # new projection, not permission to change any existing register or card.
    result = capture_units(domain.snapshot, ctx, tuple(units), stamp,
                           document_latest=document_latest)
    capture = result["knowledge_capture"]
    domain.snapshot["knowledge_capture"] = capture
    coverage = [c for c in capture["coverage"] if c["operation_id"] == stamp["operation_id"]]
    turn["knowledge_capture"] = {
        "policy_version": "knowledge-capture-v1",
        "coverage_refs": [c["coverage_id"] for c in coverage],
        "observation_refs": sorted({
            capture["proposal_links"][card.proposal_id] for unit in units for card in unit.cards
        }),
        "candidate_count": sum(c["candidate_count"] for c in coverage),
        "semantic_complete": False,
    }
    check_snapshot_size(domain.snapshot)


def conversation_capture(domain, turn, record, analyst_id, stamp):
    cards = (*turn["proposals"], *turn.get("capture_only_candidates", []))
    coverage = turn.get("knowledge_source_coverage")
    warnings = list(turn["warnings"])
    failed = turn["outcome"] == "failed"
    if coverage:
        expected, processed = coverage["total"], coverage["matched"]
    else:
        expected, processed = 1, int(not failed and any(
            card["text"] == turn["message"].strip() for card in cards
        ))
        if not processed and not failed:
            warnings.append("KNOWLEDGE_SOURCE_COVERAGE_REVIEW")
    source = Source(record.project_id, record.analysis_id, turn["id"],
                    str(turn["state_version"]), "ANALYST_TURN", turn["message"],
                    actor_ref=analyst_id)
    _commit(domain, turn, record, [Unit(
        source, tuple(candidate(card) for card in cards), tuple(warnings[:32]),
        expected, processed, failed,
    )], stamp)


def document_capture(repo, domain, turn, record, analyst_id, stamp, partition):
    """Re-resolve the exact persisted part and lock current document version.

    The saved task context is checked against immutable source bytes, not used
    as authority. An unavailable source is recorded as unresolved, never exact.
    """
    src = turn["source_review"]
    cards = (*turn["proposals"], *turn.get("capture_only_candidates", []))
    failed = turn["outcome"] == "failed"
    try:
        submitted = json.loads(turn["context"][0]["content"])["passages"]
    except (ValueError, KeyError, TypeError, IndexError) as exc:
        raise WorkflowPolicyError("Invalid persisted source part.") from exc
    if not isinstance(submitted, list) or not 1 <= len(submitted) <= 12:
        raise WorkflowPolicyError("Invalid persisted source passages.")
    latest = None
    resolved = False
    documents = UploadedDocuments.from_config(repo.session)
    try:
        document, version, extracted = documents.read_version(
            record.project_id, src["document_id"], src["version_id"], workflow_id=record.id,
        )
        locked = documents.repository.get_by_source(record.project_id, document.source_key)
        versions = documents.repository.list_versions(document.id) if locked else []
        if (locked is not None and locked.id == document.id and versions
                and version.checksum_sha256 == src["checksum_sha256"]
                and extracted.status == "SUCCEEDED"):
            latest = versions[-1].id
            parts = list(partition(extracted.fragments))
            resolved = (len(parts) == src["parts"] and 1 <= src["part"] <= len(parts)
                        and parts[src["part"]-1] == submitted)
    except DocumentPipelineError:
        pass
    units = []
    matched_ids = set()
    for passage in submitted:
        if not isinstance(passage, dict):
            raise WorkflowPolicyError("Invalid persisted source passage.")
        number, location, offset, text = (passage[k] for k in (
            "number", "location", "offset", "text",
        ))
        matching = []
        for card in cards:
            ref = card["source"]
            if (ref["number"], ref["location"]) != (number, location):
                continue
            if not offset <= ref["offset"] < offset + len(text):
                continue
            quote = card["quote"]
            local = ref["offset"] - offset
            if (ref["document_id"] != src["document_id"]
                    or ref["version_id"] != src["version_id"]
                    or ref["checksum_sha256"] != src["checksum_sha256"]
                    or text[local:local+len(quote)] != quote
                    or card["id"] in matched_ids):
                raise WorkflowPolicyError("Invalid capture card source locator.")
            matching.append(card)
            matched_ids.add(card["id"])
        complete = resolved and any(card["quote"] == text.strip()
                                    and card["text"] == card["quote"] for card in matching)
        warnings = list(turn["warnings"])
        if not resolved:
            warnings.append("CAPTURE_SOURCE_UNRESOLVED")
        elif not complete and not failed:
            warnings.append("KNOWLEDGE_SOURCE_COVERAGE_REVIEW")
        # A document passage may omit surrounding qualifiers; all document
        # observations are audit-only at this stage, even when text is exact.
        source = Source(
            record.project_id, record.analysis_id, src["document_id"], src["version_id"],
            "DOCUMENT_VERSION", text if resolved else "",
            fragment=f"{number}:{location}" if resolved else f"{number}:{location}:{offset}",
            offset=offset if resolved else 0, checksum=src["checksum_sha256"],
            actor_ref=turn["id"], resolved=resolved,
            current=resolved and latest == src["version_id"],
        )
        units.append(Unit(source, tuple(candidate(card) for card in matching),
                          tuple(warnings[:32]), 1, int(complete and not failed), failed))
    if matched_ids != {card["id"] for card in cards}:
        raise WorkflowPolicyError("Capture card has no source passage.")
    _commit(domain, turn, record, units, stamp, document_latest=latest if resolved else None)
