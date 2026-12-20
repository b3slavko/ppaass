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


COLLECTIONS = {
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
        return values

    def _active(self, kind, item_id):
        item = self.get(kind, item_id)
        if item["status"] in {"REJECTED", "SUPERSEDED"}:
            raise WorkflowPolicyError("Inactive artifact reference.")
        return item

    def _provenance(self):
        return {"origin": "ANALYST", "actor_id": self.analyst, "created_at": now()}

    def _stale(self):
        for assessment in self.snapshot["quality_assessments"]:
            assessment["stale"] = True
        self.snapshot.pop("quality_gate", None)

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
        collection.append(item)
        self._stale()
        return item

    def _revision(self, kind, item_id, revision):
        item = self.get(kind, item_id)
        if item["revision"] != revision:
            raise WorkflowConflict("Stale artifact revision.")
        return item

    def _archive(self, kind, item):
        self.snapshot["artifact_history"].append({"kind": kind, **deepcopy(item)})

    def edit(self, kind, item_id, revision, data):
        item = self._revision(kind, item_id, revision)
        values = self._validate(kind, data)
        self._archive(kind, item)
        item.update(values, revision=revision + 1, status="DRAFT",
                    provenance=self._provenance())
        self._stale()
        return item

    def decide(self, kind, item_id, revision, decision, reason=None):
        item = self._revision(kind, item_id, revision)
        if decision == "CONFIRM":
            if kind == "RECOMMENDATION" and not any(
                self._active("BUSINESS_FINDING", ref)["status"] == "CONFIRMED"
                for ref in item["finding_ids"]
            ):
                raise WorkflowPolicyError("Confirm a linked finding first.")
            if kind == "TO_BE" and not (
                any(self._active("RECOMMENDATION", ref)["status"] == "CONFIRMED"
                    for ref in item["recommendation_ids"])
                or item["as_is_ids"]
            ):
                raise WorkflowPolicyError("Link confirmed recommendation or AS-IS.")
            item["status"] = "CONFIRMED"
            item["provenance"].update(confirmed_by=self.analyst, confirmed_at=now())
        elif decision in {"REJECT", "DEFER"} and reason and reason.strip():
            item["status"] = {"REJECT": "REJECTED", "DEFER": "DEFERRED"}[decision]
            item["decision_reason"] = reason
        else:
            raise WorkflowPolicyError("Invalid artifact decision or missing reason.")
        self._stale()
        return item
