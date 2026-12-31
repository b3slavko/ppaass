"""Frozen experimental consent and durable, non-resumable request journal.

The operator supplies the independently approved manifest digest. This is a
local operator trust boundary, not a cryptographic signature or remote ACL.
"""
import hashlib
import json
import os
import re
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock

from app.ai.gateway import AIError, ProviderCapabilityRegistry, TaskModel

TASKS = frozenset({"AS_IS_DRAFT", "FINDINGS_DRAFT", "RECOMMENDATIONS_DRAFT"})
ENDPOINT = "https://api.openai.com/v1"
MAX_CALLS = 12


def denied():
    return AIError("V4_CONSENT_DENIED", "Experimental authorization is invalid.")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate key")
        result[key] = value
    return result


def identifier(value):
    return isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", value)


def hex_digest(value, length):
    return isinstance(value, str) and re.fullmatch(rf"[a-f0-9]{{{length}}}", value)


def exact(value, keys):
    return isinstance(value, dict) and set(value) == set(keys.split())


@dataclass(frozen=True)
class Consent:
    raw: bytes
    digest: str
    run_id: str
    expires: datetime
    max_calls: int
    operation_ids: tuple[str, ...]

    def public(self):
        return json.loads(self.raw)


def check_consent(raw, expected_digest, bundle, commit, *, now):
    consent = read_consent(raw, expected_digest, bundle, commit)
    if now.tzinfo is None or consent.expires <= now:
        raise denied()
    return consent


def read_consent(raw, expected_digest, bundle, commit):
    """Validate frozen approval data. Only check_consent can authorize dispatch."""
    if (not isinstance(raw, bytes) or len(raw) > 32_000
            or not isinstance(bundle, bytes) or len(bundle) > 2_000_000
            or not hex_digest(expected_digest, 64) or sha256(raw) != expected_digest
            or not hex_digest(commit, 40)):
        raise denied()
    try:
        body = json.loads(raw, object_pairs_hook=unique_pairs)
        version = body.get("schema_version") if isinstance(body, dict) else None
        keys = ("schema_version run_id commit data_class attested expires_at "
                "provider base_url max_calls bundle_sha256 models operations")
        from app.agent.evidence_live_extract import EXTRACTIONS

        if type(version) is not int or version not in (1, 2, 3, *EXTRACTIONS):
            raise denied()
        if version >= 2:
            keys += " journal_root"
        if version >= 3:
            from app.agent.evidence_live_split import STEPS

            keys += " stages"
            if body.get("stages") != (list(STEPS) if version == 3 else ["extract"]):
                raise denied()
        if not exact(body, keys):
            raise denied()
        if version >= 2 and (
            not isinstance(body["journal_root"], str)
            or not Path(body["journal_root"]).is_absolute()
        ):
            raise denied()
        expires = datetime.fromisoformat(body["expires_at"])
        if (not identifier(body["run_id"]) or body["commit"] != commit
                or body["data_class"] != "synthetic" or body["attested"] is not True
                or body["provider"] != "openai" or body["base_url"] != ENDPOINT
                or expires.tzinfo is None
                or type(body["max_calls"]) is not int
                or not 1 <= body["max_calls"] <= MAX_CALLS
                or body["bundle_sha256"] != sha256(bundle)):
            raise denied()
        operations = body["operations"]
        models = body["models"]
        if (not isinstance(operations, list) or not operations
                or len(operations) > body["max_calls"]
                or not isinstance(models, dict) or not models or not set(models) <= TASKS):
            raise denied()
        ids, slots, tasks = [], set(), set()
        for op in operations:
            if (not exact(op, "id case repeat task") or not identifier(op["id"])
                    or not identifier(op["case"]) or type(op["repeat"]) is not int
                    or not 1 <= op["repeat"] <= 2 or op["task"] not in models):
                raise denied()
            slot = (op["case"], op["repeat"], op["task"])
            if op["id"] in ids or slot in slots:
                raise denied()
            ids.append(op["id"])
            slots.add(slot)
            tasks.add(op["task"])
        if len({s[0] for s in slots}) > 2 or tasks != set(models):
            raise denied()
        if version >= 3:
            if (len(ids) != 1 or tasks != {"AS_IS_DRAFT"}
                    or body["max_calls"] != len(body["stages"])
                    or len(ids[0]) > 56):
                raise denied()
            ids = [f"{ids[0]}-{step}" for step in body["stages"]]
        for kind, model in models.items():
            if not exact(model, "requested returned temperature reasoning_effort"):
                raise denied()
            requested, returned = model["requested"], model["returned"]
            if (not isinstance(requested, str) or not requested
                    or not isinstance(returned, list) or not 1 <= len(returned) <= 4
                    or not all(isinstance(s, str) and s for s in returned)
                    or len(set(returned)) != len(returned)):
                raise denied()
            # Exact model or explicitly approved snapshot of the same family.
            for name in [requested, *returned]:
                if not re.fullmatch(r"gpt-4\.1(?:-mini|-nano)?(?:-2025-04-14)?", name):
                    raise denied()
                if name.removesuffix("-2025-04-14") != requested.removesuffix("-2025-04-14"):
                    raise denied()
                if requested.endswith("-2025-04-14") and name != requested:
                    raise denied()
            temp = model["temperature"]
            if temp is not None and (type(temp) not in (int, float) or not 0 <= temp <= 2):
                raise denied()
            ProviderCapabilityRegistry().validate(TaskModel(
                kind, "openai", requested, ENDPOINT, None, temp, model["reasoning_effort"],
                output_schema={},
            ))
        return Consent(raw, expected_digest, body["run_id"], expires,
                       body["max_calls"], tuple(ids))
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError):
        raise denied() from None


def _sync_directory(path):
    # POSIX local filesystem durability. Windows cannot guarantee directory
    # fsync via this API; the first LIVE runner explicitly requires POSIX.
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _exclusive_json(path, value):
    with path.open("x", encoding="utf-8") as stream:
        os.chmod(path, 0o600)
        json.dump(value, stream, sort_keys=True, ensure_ascii=True)
        stream.flush()
        os.fsync(stream.fileno())
    _sync_directory(path.parent)


def _exclusive_bytes(path, value):
    with path.open("xb") as stream:
        os.chmod(path, 0o600)
        stream.write(value)
        stream.flush()
        os.fsync(stream.fileno())
    _sync_directory(path.parent)


class DurableRunBudget:
    """No reopen/resume path. Exclusive mkdir is the cross-process one-shot lock."""

    def __init__(self, directory, consent, clock):
        self.directory = directory
        self._consent = consent
        self._clock = clock
        self._lock = Lock()
        self._used = 0
        self._stopped = False

    @classmethod
    def create(cls, root: Path, consent: Consent,
               *, clock: Callable = lambda: datetime.now(UTC)):
        if os.name != "posix" or clock() >= consent.expires:
            raise denied()
        if not root.is_dir() or root.is_symlink() or root.resolve() != root.absolute():
            raise denied()
        path = root / consent.run_id
        try:
            path.mkdir(mode=0o700, exist_ok=False)
            _sync_directory(root)
            (path/"attempts").mkdir(mode=0o700)
            _exclusive_bytes(path/"consent.raw", consent.raw)
            _exclusive_json(path/"consent.json", {
                "manifest": consent.public(), "sha256": consent.digest,
            })
            _sync_directory(path)
        except OSError:
            # Even partially created runs cannot be reopened.
            raise AIError(
                "V4_RUN_EXISTS_OR_IO", "Run journal unavailable or already used.",
            ) from None
        return cls(path, consent, clock)

    def for_operation(self, operation_id):
        if operation_id not in self._consent.operation_ids:
            raise denied()
        return OperationBudget(self, operation_id)

    def _reserve(self, operation_id, context_digest=None):
        with self._lock:
            if operation_id not in self._consent.operation_ids:
                raise denied()
            if self._stopped or self._clock() >= self._consent.expires:
                raise AIError("AI_TEST_STOPPED", "Experimental run stopped or expired.")
            if self._used >= self._consent.max_calls:
                raise AIError("AI_TEST_BUDGET_EXHAUSTED", "Experimental budget exhausted.")
            if (self._consent.public()["schema_version"] >= 3
                    and self._consent.operation_ids[self._used] != operation_id):
                raise denied()
            path = self.directory/"attempts"/f"{operation_id}.json"
            if path.exists():
                raise AIError("V4_OPERATION_USED", "Experimental operation already reserved.")
            try:
                _exclusive_json(path, {"operation_id": operation_id,
                                       "ordinal": self._used+1,
                                       "reserved_at": self._clock().isoformat(),
                                       "context_sha256": context_digest})
            except OSError:
                self._stopped = True
                raise AIError("V4_JOURNAL_IO", "Reservation journal write failed.") from None
            self._used += 1

    def stop(self):
        with self._lock:
            if self._stopped:
                return
            self._stopped = True
            try:
                _exclusive_json(self.directory/"stopped.json", {"at": self._clock().isoformat()})
            except OSError:
                raise AIError("V4_JOURNAL_IO", "Stop journal write failed.") from None

    def snapshot(self):
        with self._lock:
            return {"limit": self._consent.max_calls, "used": self._used,
                    "stopped": self._stopped}


@dataclass(frozen=True)
class OperationBudget:
    _run: DurableRunBudget
    operation_id: str

    context_digest: str | None = None
    split_pack: str | None = None

    def bind(self, user):
        if self.context_digest is not None or not isinstance(user, str):
            raise denied()
        return replace(self, context_digest=sha256(user.encode("utf-8")))

    def authorize(self, task, system, user):
        from app.ai.v4_live_preflight import task_model

        consent = self._run._consent
        if consent.public()["schema_version"] >= 3:
            from app.ai.v4_live_preflight import split_task

            if self.split_pack is None:
                raise denied()
            previous = []
            for key in consent.operation_ids:
                if key == self.operation_id:
                    break
                path = self._run.directory / "responses" / f"{key}.json"
                try:
                    receipt = json.loads(path.read_bytes(), object_pairs_hook=unique_pairs)
                    response = receipt["response"]
                    if (not isinstance(response, str) or receipt["metadata"]["error_code"]
                            or receipt["metadata"]["response_digest"] != sha256(
                                json.dumps(response, ensure_ascii=False).encode()
                            )):
                        raise denied()
                    previous.append(json.loads(response, object_pairs_hook=unique_pairs))
                except (KeyError, OSError, TypeError, ValueError, RecursionError):
                    raise denied() from None
            expected, system_text, content = split_task(
                consent, task.api_key, json.loads(self.split_pack), previous,
            )
            if (task != expected or system_text != system or user != content
                    or self.context_digest != sha256(user.encode("utf-8"))):
                raise denied()
            return
        op = next((o for o in consent.public()["operations"]
                   if o["id"] == self.operation_id), None)
        if op is None:
            raise denied()
        expected, expected_system = task_model(consent, op["task"], task.api_key)
        if (task != expected or system != expected_system
                or self.context_digest != sha256(user.encode("utf-8"))):
            raise denied()

    def check_returned_model(self, returned):
        consent = self._run._consent.public()
        op = next(o for o in consent["operations"]
                  if consent["schema_version"] >= 3 or o["id"] == self.operation_id)
        if returned not in consent["models"][op["task"]]["returned"]:
            raise denied()

    def reserve(self):
        self._run._reserve(self.operation_id, self.context_digest)

    def stop(self):
        self._run.stop()
