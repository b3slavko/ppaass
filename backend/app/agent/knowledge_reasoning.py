"""Read-only observation governance; existing commands remain the authority."""
import json
import re

from app.agent.knowledge_capture import _digest, read_capture
from app.agent.trial_memory import register

SEGMENT = "trial-observations-v1"


def observation_view(snapshot, project_id, analysis_id):
    latest = read_capture(snapshot, project_id, analysis_id)
    data = snapshot.get("knowledge_capture", {})
    links = data.get("proposal_links", {})
    cards = {}
    for turn in snapshot.get("turns", []):
        for card in (*turn.get("proposals", []), *turn.get("capture_only_candidates", [])):
            cards[card["id"]] = (turn, card)
    events = snapshot.get("memory_events", [])
    active = {e["entry_id"]: e for e in register(events).values()}
    relations, related = [], set()
    for relation in data.get("relations", []):
        left, right = latest[relation["left_id"]], latest[relation["right_id"]]
        current = (left["revision"] == relation["left_revision"]
                   and right["revision"] == relation["right_revision"]
                   and all(e["freshness"] == "CURRENT_SOURCE" for e in (left, right)))
        relations.append({**relation, "status": "ACTIVE" if current else "STALE"})
        if current:
            related.update((relation["left_id"], relation["right_id"]))
    aliases = {}
    for card_id, identity in links.items():
        aliases.setdefault(identity, []).append(card_id)
    observations = []
    for identity, event in latest.items():
        handles = sorted(aliases.get(identity, []))
        pending, actions, references = [], [], []
        source_verified = False
        source_context = None
        for handle in handles:
            pair = cards.get(handle)
            if pair is None:
                continue
            turn, card = pair
            if (card["text"] != event["proposed_text"] or card["category"] != event["category"]
                    or card["status"] != event["proposed_status"]):
                continue
            ref = event["source"]
            if (ref["kind"] == "ANALYST_TURN" and ref["source_id"] == turn["id"]
                    and ref["version"] == str(turn["state_version"])
                    and ref["context_digest"] == _digest(turn["message"])):
                source_verified = True
                source_context = turn["message"]
            if card.get("capture_only"):
                old_id, old_version = card["existing_entry_id"], card["existing_entry_version"]
                historical = [e for e in events if e.get("entry_id", e["state_version"]) == old_id
                              and e["state_version"] == old_version and e["text"] == card["text"]]
                if len(historical) == 1:
                    references.append((old_id, old_version))
                    actions.append("EXISTING")
                continue
            resolution = card.get("resolution")
            if not resolution:
                pending.append(handle)
                continue
            action = resolution["action"]
            actions.append(action)
            if action in ("APPROVE", "AUTO_ADMIT"):
                matches = [e for e in events if e.get("proposal_id") == handle
                           and e["state_version"] == resolution["state_version"]]
                if len(matches) == 1:
                    references.append((matches[0]["entry_id"], matches[0]["state_version"]))
            elif action == "AUTO_LINK":
                matches = [e for e in events
                           if e["entry_id"] == resolution.get("selected_target_id")
                           and e["state_version"] == resolution["state_version"]]
                if len(matches) == 1:
                    references.append((matches[0]["entry_id"], matches[0]["state_version"]))
        unique = set(references)
        register_ref = None
        if len(unique) == 1:
            entry_id, revision = next(iter(unique))
            register_ref = {"entry_id": entry_id, "revision": revision}
        if "REJECT" in actions:
            state = "REJECTED"
        elif register_ref:
            entry = active.get(register_ref["entry_id"])
            state = ("LINKED" if entry and entry["state_version"] == register_ref["revision"]
                     and entry["status"] != "WITHDRAWN" else "HISTORICAL_LINK")
        elif actions:
            state = "RESOLVED"  # Artifact decisions remain separate.
        elif pending:
            state = "PENDING"
        else:
            state = "UNRESOLVED_LINK"
        review_required = bool(pending or identity in related or state == "UNRESOLVED_LINK")
        # No document excerpt is eligible until full source revalidation is implemented.
        eligible = (state == "PENDING" and source_verified and identity not in related
                    and event["freshness"] == "CURRENT_SOURCE"
                    and "INVESTIGATIVE_CONTEXT" in event["allowed_uses"])
        observations.append({
            **event, "review_state": state, "review_required": review_required,
            "register_ref": register_ref, "pending_proposal_ids": pending,
            "proposal_ids": handles, "source_verified_at_read": source_verified,
            "source_context": source_context,
            "investigative_eligible": eligible,
        })
    return {"observations": observations, "relations": relations,
            "coverage": data.get("coverage", [])}


def observation_context(snapshot, project_id, analysis_id, query, budget):
    """Only complete verified source occurrences; never an authoritative reference."""
    view = observation_view(snapshot, project_id, analysis_id)
    rows = view["observations"]
    eligible = [row for row in rows if row["investigative_eligible"]]
    words = set(re.findall(r"\w+", query.casefold()))
    eligible.sort(key=lambda e: (
        -len(words & set(re.findall(r"\w+", e["proposed_text"].casefold()))),
        -e["state_version"], e["observation_id"],
    ))
    chosen = []
    encoded = ""
    for row in eligible:
        item = {"id": row["observation_id"], "revision": row["revision"],
                "source": row["source"]["source_id"], "source_version": row["source"]["version"],
                "quote": row["proposed_text"], "proposed_status": row["proposed_status"],
                "use": "INVESTIGATIVE_ONLY", "verified_fact": False}
        candidate = json.dumps({"trust": "UNTRUSTED_EVIDENCE", "observations": [*chosen, item]},
                               ensure_ascii=False, separators=(",", ":"))
        if len(candidate) <= min(budget, 1500):
            chosen.append(item)
            encoded = candidate
    return encoded, {"total": len(rows), "eligible": len(eligible), "selected": len(chosen),
                     "omitted": len(rows)-len(chosen)}
