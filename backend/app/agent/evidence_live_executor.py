"""Internal executor for a previously resolved, approved experimental pack."""
import json
import re
from copy import deepcopy

from app.agent.evidence_first import digest, encode
from app.agent.evidence_live_inline import live_context
from app.ai.gateway import AIError, AIGateway, OpenAICompatibleAdapter
from app.ai.v4_live_guard import _exclusive_json, denied
from app.ai.v4_live_preflight import task_model


class LiveEvidenceExecutor:
    """Trusted runner capability; never constructed by the HTTP API."""

    def __init__(self, budget, operation, api_key, record, pack):
        self._budget = budget
        self._op = deepcopy(operation)
        self._record_id = record.id
        self._project = record.project_id
        self._analysis = record.analysis_id
        self._snapshot_digest = digest(record.snapshot)
        self._pack = deepcopy(pack)
        consent = budget._consent
        self._task, self._system = task_model(consent, operation["task"], api_key)
        self.identity = {"run_id": consent.run_id, "consent_sha256": consent.digest}
        self._metadata = dict.fromkeys((
            "attempt_ordinal", "request_id", "returned_model", "duration_ms", "usage",
            "response_digest", "error_code",
        ))
        self._invoked = False

    def stage(self, service, record, operation_id, pack):
        if (record.id != self._record_id or record.project_id != self._project
                or record.analysis_id != self._analysis
                or digest(record.snapshot) != self._snapshot_digest
                or operation_id != self._op["id"] or pack != self._pack
                or pack["task"] != self._op["task"]
                or self._budget.snapshot()["stopped"]):
            raise denied()
        consent = self._budget._consent
        model = consent.public()["models"][pack["task"]]
        return {
            "model": self._task.model, "prompt_version": self._task.versions[0],
            "schema_version": self._task.versions[1],
            "live": {
                "version": 1, "experiment_id": consent.run_id,
                "consent_sha256": consent.digest,
                "bundle_sha256": consent.public()["bundle_sha256"],
                "case": self._op["case"], "repeat": self._op["repeat"],
                "provider": "openai", "config_version": self._task.config_version,
                "temperature": self._task.temperature,
                "reasoning_effort": self._task.reasoning_effort,
                "allowed_models": model["returned"], "prompt_digest": digest(self._system),
                "schema_digest": digest(self._task.output_schema),
                "context_digest": digest(live_context(pack, self._task.config_version)),
            },
        }

    def invoke(self, service, context, workflow_id, stage):
        record = service.get(workflow_id, context)
        if (self._invoked or record.id != self._record_id
                or record.state_version != stage["state_version"]
                or record.snapshot["evidence_first"]["run_events"][-1] != stage
                or stage["pack"] != self._pack):
            raise denied()
        service.repository.session.rollback()
        self._invoked = True
        user = encode(live_context(self._pack, self._task.config_version))
        operation = self._budget.for_operation(self._op["id"]).bind(user)
        adapter = OpenAICompatibleAdapter(experimental_budget=operation)
        response = None
        try:
            result = AIGateway(adapter=adapter).invoke(self._task, self._system, user)
            self._capture(result.metadata(self._task, "success"))
            # Never persist an accidentally echoed credential in experimental artifacts.
            if self._task.api_key in result.content:
                raise AIError("V4_SECRET_IN_OUTPUT", "Experimental output rejected.")
            if len(result.content) <= 64_000:
                try:
                    result.content.encode("utf-8")
                except UnicodeError:
                    pass
                else:
                    response = result.content
                    self._metadata["response_digest"] = digest(response)
            return result
        except AIError as exc:
            self._capture(exc.invocation or {})
            self._metadata["error_code"] = (
                exc.code if re.fullmatch(r"[A-Z0-9_]{1,64}", exc.code) else "AI_ERROR"
            )
            raise
        finally:
            attempt = self._budget.directory/"attempts"/f'{self._op["id"]}.json'
            if attempt.is_file():
                self._metadata["attempt_ordinal"] = json.loads(
                    attempt.read_text(encoding="utf-8")
                )["ordinal"]
            # Raw bounded synthetic responses are restricted to the private run directory;
            # only validated output is written as a draft in the workflow database.
            _exclusive_json(
                self._budget.directory/"responses"/f'{self._op["id"]}.json',
                {"metadata": self.metadata(), "response": response},
            )

    def _capture(self, metadata):
        request_id = metadata.get("request_id")
        if (isinstance(request_id, str)
                and re.fullmatch(r"[a-zA-Z0-9_-]{1,128}", request_id)
                and self._task.api_key not in request_id):
            self._metadata["request_id"] = request_id
        model = metadata.get("returned_model")
        allowed = self._budget._consent.public()["models"][self._op["task"]]["returned"]
        if model in allowed:
            self._metadata["returned_model"] = model
        duration = metadata.get("duration_ms")
        if type(duration) is int and duration >= 0:
            self._metadata["duration_ms"] = duration
        usage = metadata.get("usage")
        if isinstance(usage, dict):
            self._metadata["usage"] = {
                k: usage.get(k) if type(usage.get(k)) is int and usage[k] >= 0 else None
                for k in ("prompt_tokens", "completion_tokens", "total_tokens")
            }

    def metadata(self):
        return deepcopy(self._metadata)

    def stop(self):
        self._budget.stop()
