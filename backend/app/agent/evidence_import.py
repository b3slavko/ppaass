"""Import selected V4 draft items through the existing artifact domain."""
from copy import deepcopy

from app.agent.artifacts import ArtifactSnapshot, now
from app.agent.errors import WorkflowConflict, WorkflowPolicyError
from app.agent.evidence_first import check_size, fail, integer, read_manifest, string
from app.agent.evidence_first_service import _guard, _write_guard, retrieve
from app.agent.evidence_synthesis import validate_runs

KINDS = {"AS_IS_DRAFT": "AS_IS", "FINDINGS_DRAFT": "BUSINESS_FINDING",
         "RECOMMENDATIONS_DRAFT": "RECOMMENDATION"}


def materialize(domain, draft, keys, orders):
    """The caller commits only the entire successful domain snapshot."""
    if (not isinstance(keys, list) or not 1 <= len(keys) <= 12
            or not isinstance(orders, dict)):
        raise fail()
    for key in keys:
        string(key, 32)
    if len(set(keys)) != len(keys):
        raise fail()
    task = draft["task"]
    kind = KINDS[task]
    items = {item["key"]: item for item in draft["items"]}
    if not set(keys) <= items.keys() or not set(orders) <= set(keys):
        raise fail()
    if orders and kind != "AS_IS":
        raise fail()
    for value in orders.values():
        integer(value, 1)
        if value > 10000:
            raise fail()
    # Stage in a copy so a failed batch cannot mutate even the caller's domain.
    staged = ArtifactSnapshot(domain.snapshot, domain.analyst)
    selected = [items[key] for key in keys]
    refs = []
    created = {}
    if kind == "AS_IS":
        for item in selected:
            key = item["key"]
            if not set(item["next_keys"]) <= set(keys):
                raise WorkflowPolicyError("Select linked successor activities too.")
            order = orders.get(key, item["order"])
            if item["label"] is None or order is None:
                raise WorkflowPolicyError("Missing label or explicit activity order.")
            if item["field_status"]["order"] != "SOURCE_LINKED" and key not in orders:
                raise WorkflowPolicyError("Supply the uncertain order explicitly.")
            unknowns = [f'{u["field"]}: {u["reason"]}' for u in item["uncertainties"]]
            if key in orders:
                unknowns.append("Order explicitly supplied by analyst at draft import.")
            if item["next_keys"]:
                unknowns.append("Transition conditions are not specified by synthesis.")
            created[key] = staged.create(kind, {
                "label": item["label"], "role": item["role"], "order": order,
                "unknowns": unknowns,
            })
        for item in selected:
            target = created[item["key"]]
            values = staged._validate(kind, {
                **{k: target[k] for k in ("label", "role", "order", "unknowns")},
                "transitions": [{"target_id": created[k]["id"], "condition": None}
                                for k in item["next_keys"]],
            })
            target.update(values)
    else:
        findings = kind == "BUSINESS_FINDING"
        field_names = ("problem", "cause_hypothesis", "impact") if findings else (
            "change", "expected_benefit", "tradeoff",
        )
        link = "activity_refs" if findings else "finding_refs"
        target_kind = "AS_IS" if findings else "BUSINESS_FINDING"
        for item in selected:
            if item[field_names[0]] is None:
                raise WorkflowPolicyError("Missing primary draft field.")
            for ref in item[link]:
                target = staged.require_revision(target_kind, ref["id"], ref["revision"])
                allowed = ("DRAFT", "CONFIRMED") if findings else ("CONFIRMED",)
                if target["status"] not in allowed:
                    raise WorkflowPolicyError("Draft prerequisite is no longer eligible.")
            created[item["key"]] = staged.create(kind, {
                **{k: item[k] for k in field_names},
                ("activity_ids" if findings else "finding_ids"): [r["id"] for r in item[link]],
            })
    for key, artifact in created.items():
        artifact["provenance"]["origin"] = "EVIDENCE_DRAFT_IMPORT"
        refs.append({"key": key, "kind": kind, "id": artifact["id"],
                     "revision": artifact["revision"]})
    domain.snapshot = staged.snapshot
    return refs


def draft_runs(manifest, project, analysis):
    return {finish["draft"]["draft_id"]: (stage, finish)
            for stage, finish in validate_runs(
                manifest.get("run_events", []), project, analysis,
            ).values() if finish and finish["status"] == "DRAFT"}


def validate_imports(manifest, project, analysis):
    events = manifest.get("import_events", [])
    if not isinstance(events, list) or len(events) > 500:
        raise fail()
    drafts = draft_runs(manifest, project, analysis)
    seen, ids, last = set(), set(), 0
    for event in events:
        if not isinstance(event, dict) or set(event) != {
            "draft_id", "revision", "state_version", "actor", "at", "operation_id",
            "artifacts", "orders",
        }:
            raise fail()
        ident = string(event["draft_id"], 128)
        string(event["actor"], 128)
        string(event["operation_id"], 128)
        string(event["at"], 64)
        version = integer(event["state_version"], 2)
        if (ident not in drafts or ident in seen or integer(event["revision"], 1) != 1
                or version <= last or version <= drafts[ident][1]["state_version"]):
            raise fail()
        seen.add(ident)
        last = version
        draft = drafts[ident][1]["draft"]
        keys = {item["key"] for item in draft["items"]}
        refs = event["artifacts"]
        if not isinstance(refs, list) or not 1 <= len(refs) <= 12:
            raise fail()
        used = set()
        for ref in refs:
            if not isinstance(ref, dict) or set(ref) != {"key", "kind", "id", "revision"}:
                raise fail()
            key = string(ref["key"], 32)
            item_id = string(ref["id"], 36)
            if (key not in keys or key in used or item_id in ids
                    or ref["kind"] != KINDS[draft["task"]]
                    or integer(ref["revision"], 1) != 1):
                raise fail()
            used.add(key)
            ids.add(item_id)
        orders = event["orders"]
        if (not isinstance(orders, dict) or not set(orders) <= used
                or (orders and draft["task"] != "AS_IS_DRAFT")):
            raise fail()
        for value in orders.values():
            if integer(value, 1) > 10000:
                raise fail()


def import_draft(service, context, workflow_id, version, operation_id,
                 draft_id, revision, keys, orders):
    _guard()
    string(operation_id, 128)
    string(draft_id, 128)
    integer(revision, 1)
    if not isinstance(keys, list) or not isinstance(orders, dict):
        raise fail()
    repo = service.repository
    record = service.get(workflow_id, context)
    payload = {"command": "v4_import", "expected_version": version, "draft_id": draft_id,
               "revision": revision, "keys": keys, "orders": orders}
    replay = repo.replay_record(record, operation_id, payload)
    if replay is not None:
        return replay
    _write_guard(record, version)
    manifest = read_manifest(record.snapshot, record.project_id, record.analysis_id)
    drafts = draft_runs(manifest, record.project_id, record.analysis_id)
    if draft_id not in drafts or revision != 1:
        raise WorkflowPolicyError("Unknown draft or revision.")
    from app.agent.evidence_review import validate_reviews

    _, discarded = validate_reviews(manifest, record.project_id, record.analysis_id)
    if draft_id in discarded:
        raise WorkflowPolicyError("Discarded draft cannot be imported.")
    if any(e["draft_id"] == draft_id for e in manifest.get("import_events", [])):
        raise WorkflowConflict("Draft already imported.")
    stage, finish = drafts[draft_id]
    pack = stage["pack"]
    fresh = retrieve(service, context, workflow_id, version, pack["task"],
                     pack["context"]["query"])
    if (fresh["catalogue_digest"] != pack["catalogue_digest"]
            or fresh["context"] != pack["context"]
            or fresh["coverage"]["unavailable_units"]):
        raise WorkflowConflict("Draft sources or prerequisites changed; regenerate.")
    domain = ArtifactSnapshot(record.snapshot, context.analyst_id)
    refs = materialize(domain, finish["draft"], keys, orders)
    manifest.setdefault("import_events", []).append({
        "draft_id": draft_id, "revision": revision, "state_version": version+1,
        "actor": context.analyst_id, "at": now(), "operation_id": operation_id,
        "artifacts": refs, "orders": deepcopy(orders),
    })
    domain.snapshot["evidence_first"] = manifest
    check_size(domain.snapshot)
    record.snapshot = domain.snapshot
    return repo.save(record, version, operation_id, payload, {})


def check_import_freshness(service, record, *, target=None):
    """Fail closed for live imported dependencies, even after compatible rollback.

    No mutation or new authority. Original source catalogue and prior constraints
    must remain current; later confirmed artifacts do not invalidate earlier work
    merely by being added. Stale imported items need explicit replacement.
    """
    if "evidence_first" not in record.snapshot:
        return
    from app.agent.evidence_first_service import _mandatory, _prerequisites, resolve_pack

    manifest = read_manifest(record.snapshot, record.project_id, record.analysis_id)
    imports = manifest.get("import_events", [])
    if not imports:
        return
    domain = ArtifactSnapshot(record.snapshot, record.analyst_id)
    drafts = draft_runs(manifest, record.project_id, record.analysis_id)
    by_artifact = {(r["kind"], r["id"]): event for event in imports for r in event["artifacts"]}
    queue = [target] if target else list(by_artifact)
    seen, checked = set(), set()
    source_digest = None
    mandatory = _mandatory(record.snapshot)
    while queue:
        key = queue.pop()
        if key in seen:
            continue
        seen.add(key)
        artifact = domain.get(*key)
        if artifact["status"] in ("REJECTED", "SUPERSEDED"):
            if target == key:
                raise WorkflowPolicyError("Inactive imported artifact.")
            continue
        queue.extend(("AS_IS" if key[0] == "AS_IS" else key[0], t["target_id"])
                     for t in artifact.get("transitions", []))
        for kind, field in (("AS_IS", "activity_ids"), ("BUSINESS_FINDING", "finding_ids"),
                            ("AS_IS", "as_is_ids"), ("RECOMMENDATION", "recommendation_ids")):
            queue.extend((kind, ref) for ref in artifact.get(field, []))
        event = by_artifact.get(key)
        if not event or event["draft_id"] in checked:
            continue
        checked.add(event["draft_id"])
        pack = drafts[event["draft_id"]][0]["pack"]
        if source_digest is None:
            current = resolve_pack(service, record, "AS_IS_DRAFT", "", sources_only=True)
            if current["coverage"]["unavailable_units"]:
                raise WorkflowPolicyError("Imported evidence source unavailable.")
            source_digest = current["catalogue_digest"]
        if source_digest != pack["catalogue_digest"]:
            raise WorkflowPolicyError("Imported evidence is stale; replace the draft.")
        original = pack["context"]["mandatory"]
        constraints = ("SCOPE", "REGISTER")
        if ([r for r in original if r["kind"] in constraints]
                != [r for r in mandatory if r["kind"] in constraints]):
            raise WorkflowPolicyError("Imported draft constraints changed.")
        if any(r not in mandatory for r in original
               if r["kind"] not in (*constraints, "SYNTHESIS_PREREQUISITE")):
            raise WorkflowPolicyError("Imported draft authoritative dependency changed.")
        prerequisites = _prerequisites(record.snapshot, pack["task"])
        for old in original:
            if old["kind"] != "SYNTHESIS_PREREQUISITE":
                continue
            if not any(all(old[k] == ref[k] for k in old if k != "status")
                       and (old["status"] == ref["status"]
                            or old["status"] == "DRAFT" and ref["status"] == "CONFIRMED")
                       for ref in prerequisites):
                raise WorkflowPolicyError("Imported draft prerequisite changed.")
            queue.append((old["artifact_kind"], old["artifact_id"]))
