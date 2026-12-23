"""Bounded v2 artifact domain; no database or provider dependencies."""
from copy import deepcopy
from datetime import UTC, datetime
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.agent.errors import WorkflowConflict, WorkflowPolicyError


class Data(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Transition(Data):
    target_id: str = Field(min_length=1, max_length=36)
    condition: str | None = Field(default=None, max_length=4000)


class Activity(Data):
    label: str = Field(min_length=1, max_length=4000)
    role: str | None = Field(default=None, max_length=4000)
    order: int = Field(ge=1)
    transitions: list[Transition] = Field(default_factory=list, max_length=20)
    unknowns: list[str] = Field(default_factory=list, max_length=20)


class Finding(Data):
    problem: str = Field(min_length=1, max_length=4000)
    cause_hypothesis: str | None = Field(default=None, max_length=4000)
    impact: str | None = Field(default=None, max_length=4000)
    activity_ids: list[str] = Field(default_factory=list, max_length=20)


class Recommendation(Data):
    change: str = Field(min_length=1, max_length=4000)
    expected_benefit: str | None = Field(default=None, max_length=4000)
    tradeoff: str | None = Field(default=None, max_length=4000)
    finding_ids: list[str] = Field(default_factory=list, max_length=20)


class ToBe(Activity):
    as_is_ids: list[str] = Field(default_factory=list, max_length=20)
    recommendation_ids: list[str] = Field(default_factory=list, max_length=20)
    change_rationale: str = Field(min_length=1, max_length=4000)


class ArtifactRef(Data):
    kind: str = Field(min_length=1, max_length=32)
    id: str = Field(min_length=1, max_length=36)
    revision: int = Field(ge=1)


class OpenQuestion(Data):
    artifact_ref: ArtifactRef | None = None
    question: str = Field(min_length=1, max_length=4000)
    reason: str = Field(min_length=1, max_length=4000)


COLLECTIONS = {
    "OPEN_QUESTION": ("open_questions", OpenQuestion),
    "AS_IS": ("as_is", Activity),
    "BUSINESS_FINDING": ("business_findings", Finding),
    "RECOMMENDATION": ("recommendations", Recommendation),
    "TO_BE": ("to_be", ToBe),
}


def now():
    return datetime.now(UTC).isoformat()


class ArtifactSnapshot:
    def __init__(self, snapshot: dict, analyst: str):
        self.snapshot = deepcopy(snapshot)
        self.analyst = analyst
        version = snapshot.get("schema_version", 1)
        if version not in (1, 2):
            raise WorkflowConflict("Unknown snapshot schema.")
        if version == 1:
            self.snapshot.update(
                schema_version=2, scope={}, as_is=[], business_findings=[],
                recommendations=[], to_be=[], open_questions=[], artifact_history=[],
                quality_assessments=[], to_be_disposition={"status": "NOT_STARTED"},
            )
            if snapshot.get("quality_assessment"):
                self.snapshot["quality_assessments"].append(
                    {**deepcopy(snapshot["quality_assessment"]), "stale": True}
                )

    def collection(self, kind):
        if kind not in COLLECTIONS:
            raise WorkflowPolicyError("Unknown artifact kind.")
        return self.snapshot[COLLECTIONS[kind][0]]

    def get(self, kind, item_id):
        if kind == "SCOPE":
            item = self.snapshot["scope"].get(item_id)
            if item is not None:
                return item
            raise WorkflowPolicyError("Unknown scope field.")
        for item in self.collection(kind):
            if item["id"] == item_id:
                return item
        raise WorkflowPolicyError("Unknown artifact reference.")

    def _validate(self, kind, data):
        self.collection(kind)
        try:
            values = COLLECTIONS[kind][1].model_validate(data).model_dump()
        except ValidationError as exc:
            raise WorkflowPolicyError("Invalid artifact data.") from exc
        for value in values.values():
            if isinstance(value, str) and not value.strip():
                raise WorkflowPolicyError("Artifact text cannot be blank.")
        links = {
            "activity_ids": "AS_IS", "finding_ids": "BUSINESS_FINDING",
            "as_is_ids": "AS_IS", "recommendation_ids": "RECOMMENDATION",
        }
        for field, target in links.items():
            for item_id in values.get(field, []):
                self._active(target, item_id)
        for transition in values.get("transitions", []):
            self._active(kind, transition["target_id"])
            if not transition["condition"] and not values["unknowns"]:
                raise WorkflowPolicyError("Record unknown transition conditions.")
        ref = values.get("artifact_ref")
        if ref:
            self.require_revision(ref["kind"], ref["id"], ref["revision"])
            self._active(ref["kind"], ref["id"])
        return values

    def _active(self, kind, item_id):
        item = self.get(kind, item_id)
        if item["status"] in {"REJECTED", "SUPERSEDED"}:
            raise WorkflowPolicyError("Inactive artifact reference.")
        return item

    def _provenance(self):
        return {"origin": "ANALYST", "actor_id": self.analyst, "created_at": now()}

    def invalidate_quality(self):
        for assessment in self.snapshot["quality_assessments"]:
            assessment["stale"] = True
        self.snapshot.pop("quality_gate", None)
        current = self.snapshot.pop("quality_assessment", None)
        if current is not None:
            historical = {**deepcopy(current), "stale": True}
            if historical not in self.snapshot["quality_assessments"]:
                self.snapshot["quality_assessments"].append(historical)

    def create(self, kind, data):
        collection = self.collection(kind)
        if len(collection) >= 100:
            raise WorkflowPolicyError("Artifact collection limit reached.")
        item = {
            **self._validate(kind, data), "id": str(uuid4()), "revision": 1,
            "status": "DRAFT", "provenance": self._provenance(),
        }
        if kind == "BUSINESS_FINDING":
            item.update(source_refs=[], support_status="UNSUPPORTED")
        if kind == "OPEN_QUESTION":
            item["status"] = "OPEN"
        collection.append(item)
        self.invalidate_quality()
        return item

    def require_revision(self, kind, item_id, revision):
        item = self.get(kind, item_id)
        if item["revision"] != revision:
            raise WorkflowConflict("Stale artifact revision.")
        return item

    def _archive(self, kind, item):
        self.snapshot["artifact_history"].append({"kind": kind, **deepcopy(item)})

    def edit(self, kind, item_id, revision, data):
        item = self.require_revision(kind, item_id, revision)
        values = self._validate(kind, data)
        self._archive(kind, item)
        self._invalidate_dependents(kind, item_id)
        item.update(values, revision=revision + 1, status="DRAFT",
                    provenance=self._provenance())
        item.pop("decision_reason", None)
        if kind == "OPEN_QUESTION":
            item["status"] = "OPEN"
            item.pop("answer_or_reason", None)
        if kind == "BUSINESS_FINDING":
            self._reset_review(item)
        self.invalidate_quality()
        return item

    def decide(self, kind, item_id, revision, decision, reason=None):
        item = self.require_revision(kind, item_id, revision)
        if kind == "OPEN_QUESTION":
            if decision not in {"CONFIRM", "DEFER"} or not reason or not reason.strip():
                raise WorkflowPolicyError("Question requires answer or deferral reason.")
            item.update(status="ANSWERED" if decision == "CONFIRM" else "DEFERRED",
                        answer_or_reason=reason)
            self.invalidate_quality()
            return item
        if decision == "CONFIRM":
            if kind == "RECOMMENDATION" and not any(
                self._active("BUSINESS_FINDING", ref)["status"] == "CONFIRMED"
                for ref in item["finding_ids"]
            ):
                raise WorkflowPolicyError("Confirm a linked finding first.")
            if kind == "TO_BE" and not (
                any(self._active("RECOMMENDATION", ref)["status"] == "CONFIRMED"
                    for ref in item["recommendation_ids"])
                or any(self._active("AS_IS", ref)["status"] == "CONFIRMED"
                       for ref in item["as_is_ids"])
            ):
                raise WorkflowPolicyError("Link confirmed recommendation or AS-IS.")
            item["status"] = "CONFIRMED"
            item["provenance"].update(confirmed_by=self.analyst, confirmed_at=now())
        elif decision in {"REJECT", "DEFER"} and reason and reason.strip():
            if decision == "REJECT" and self._dependents(kind, item_id):
                raise WorkflowPolicyError("Revise dependent artifacts before rejection.")
            self._invalidate_dependents(kind, item_id)
            item["status"] = {"REJECT": "REJECTED", "DEFER": "DEFERRED"}[decision]
            item["provenance"].pop("confirmed_by", None)
            item["provenance"].pop("confirmed_at", None)
            item["decision_reason"] = reason
        else:
            raise WorkflowPolicyError("Invalid artifact decision or missing reason.")
        self.invalidate_quality()
        return item

    def _dependents(self, kind, item_id):
        fields = {
            "AS_IS": ("activity_ids", "as_is_ids"),
            "BUSINESS_FINDING": ("finding_ids",),
            "RECOMMENDATION": ("recommendation_ids",),
            "TO_BE": (),
        }.get(kind, ())
        result = []
        for other_kind in COLLECTIONS:
            for other in self.collection(other_kind):
                if other["status"] in {"REJECTED", "SUPERSEDED"}:
                    continue
                linked = any(item_id in other.get(field, []) for field in fields)
                linked = linked or (other_kind == kind and any(
                    t["target_id"] == item_id for t in other.get("transitions", [])
                ))
                if linked:
                    result.append((other_kind, other))
        return result

    def _invalidate_dependents(self, kind, item_id):
        pending = [(kind, item_id)]
        visited = set(pending)
        while pending:
            target = pending.pop()
            for other_kind, other in self._dependents(*target):
                key = (other_kind, other["id"])
                if key in visited:
                    continue
                visited.add(key)
                pending.append(key)
                confirmed = other["status"] == "CONFIRMED"
                reviewed = other_kind == "BUSINESS_FINDING" and any(
                    link.get("reviewed_by") for link in other["source_refs"]
                )
                if confirmed or reviewed:
                    self._archive(other_kind, other)
                    other.update(status="DRAFT" if confirmed else other["status"],
                                 revision=other["revision"] + 1,
                                 provenance=self._provenance())
                    if other_kind == "BUSINESS_FINDING":
                        self._reset_review(other)

    @staticmethod
    def _reset_review(item):
        for link in item["source_refs"]:
            link.pop("reviewed_by", None)
            link.pop("reviewed_at", None)
        item["support_status"] = "LINKED" if item["source_refs"] else "UNSUPPORTED"
        item.pop("source_removal_reason", None)

    def change_source(self, kind, item_id, revision, source=None, link_id=None, reason=None):
        if kind != "BUSINESS_FINDING":
            raise WorkflowPolicyError("Sources are supported only for business findings.")
        item = self.require_revision(kind, item_id, revision)
        self._active(kind, item_id)
        links = deepcopy(item["source_refs"])
        if source is not None:
            if len(links) >= 20:
                raise WorkflowPolicyError("Source link limit reached.")
            if any(all(link.get(k) == v for k, v in source.items()) for link in links):
                raise WorkflowPolicyError("Source already linked.")
            links.append({**source, "link_id": str(uuid4()), "provenance": self._provenance()})
        else:
            if not reason or not reason.strip() or len(reason) > 4000:
                raise WorkflowPolicyError("Source removal requires a reason.")
            if not any(link["link_id"] == link_id for link in links):
                raise WorkflowPolicyError("Unknown source link.")
            links = [link for link in links if link["link_id"] != link_id]
        self._archive(kind, item)
        self._invalidate_dependents(kind, item_id)
        item.update(source_refs=links, revision=revision + 1, status="DRAFT",
                    provenance=self._provenance())
        self._reset_review(item)
        item.pop("decision_reason", None)
        if source is None:
            item["source_removal_reason"] = reason
        self.invalidate_quality()
        return item

    def review_sources(self, kind, item_id, revision, reviewed_ids):
        item = self.require_revision(kind, item_id, revision)
        if kind != "BUSINESS_FINDING":
            raise WorkflowPolicyError("Only business finding sources can be reviewed.")
        links = item["source_refs"]
        if len(set(reviewed_ids)) != len(reviewed_ids):
            raise WorkflowPolicyError("Duplicate reviewed source link.")
        if not set(reviewed_ids) <= {link["link_id"] for link in links}:
            raise WorkflowPolicyError("Unknown reviewed source link.")
        for link in links:
            if link["link_id"] in reviewed_ids:
                link.update(reviewed_by=self.analyst, reviewed_at=now())
        item["support_status"] = (
            "REVIEWED" if links and all(link.get("reviewed_by") for link in links)
            else "LINKED" if links else "UNSUPPORTED"
        )
        self.invalidate_quality()

    def disposition(self, decision, reason=None):
        if decision == "DEFER" and reason and reason.strip() and len(reason) <= 4000:
            self.snapshot["to_be_disposition"] = {"status": "DEFERRED", "reason": reason}
        elif decision == "RESUME":
            self.snapshot["to_be_disposition"] = {"status": "DRAFT"}
        else:
            raise WorkflowPolicyError("Invalid TO-BE disposition or missing reason.")
        self.invalidate_quality()

    def put_scope(self, field, text, revision):
        if field not in {"purpose", "trigger", "outcome", "boundary", "roles"}:
            raise WorkflowPolicyError("Unknown scope field.")
        if not isinstance(text, str) or not text.strip() or len(text) > 4000:
            raise WorkflowPolicyError("Invalid scope text.")
        old = self.snapshot["scope"].get(field)
        if revision != (old["revision"] if old else 0):
            raise WorkflowConflict("Stale scope revision.")
        if old:
            self._archive("SCOPE", old)
        item = {"id": field, "text": text.strip(), "revision": revision + 1,
                "status": "DRAFT", "provenance": self._provenance()}
        self.snapshot["scope"][field] = item
        self.invalidate_quality()
        return item


def confirmed_scope_facts(snapshot):
    facts = {}
    for field, key in (("trigger", "trigger"), ("outcome", "outcome"),
                       ("roles", "roles"), ("boundary", "scope")):
        statement = snapshot.get("scope", {}).get(field, {})
        if statement.get("status") != "CONFIRMED":
            continue
        text = statement.get("text", "").strip()
        if text.lower() not in {"", "unknown", "not known", "unsupported", "n/a",
                               "not applicable"}:
            facts[key] = text
    return facts
