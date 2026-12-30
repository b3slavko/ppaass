"""K-F.4.2a: frozen consent, durable one-shot budget and blocked transport tests."""
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import UTC, datetime, timedelta

import pytest
from app.ai.gateway import AIError
from app.ai.v4_live_guard import DurableRunBudget, check_consent

NOW = datetime(2026, 12, 28, 12, tzinfo=UTC)
SHA = "a"*40
TASK = "AS_IS_DRAFT"
MODEL = "gpt-4.1-mini"
SOURCE = b"synthetic note"
HASH = hashlib.sha256(SOURCE).hexdigest()


def manifest():
    return {
        "schema_version": 1, "run_id": "kf4-test", "commit": SHA,
        "data_class": "synthetic", "attested": True,
        "expires_at": (NOW+timedelta(hours=1)).isoformat(),
        "provider": "openai", "base_url": "https://api.openai.com/v1",
        "max_calls": 2, "bundle_sha256": HASH,
        "models": {TASK: {"requested": MODEL, "returned": [MODEL],
                         "temperature": None, "reasoning_effort": None}},
        "operations": [
            {"id": "op1", "case": "case1", "repeat": 1, "task": TASK},
            {"id": "op2", "case": "case1", "repeat": 2, "task": TASK},
        ],
    }


def approved(raw=None):
    raw = raw if raw is not None else json.dumps(manifest()).encode()
    return check_consent(raw, hashlib.sha256(raw).hexdigest(), SOURCE, SHA, now=NOW)


@pytest.mark.parametrize("key,value", [
    ("schema_version", 2), ("run_id", "../escape"), ("data_class", "test"),
    ("attested", False), ("max_calls", 13), ("max_calls", True),
    ("max_calls", 1), ("provider", "unknown"), ("base_url", "https://example.com/v1"),
    ("expires_at", NOW.isoformat()), ("commit", "b"*40), ("bundle_sha256", "0"*64),
])
def test_bad_consent_rejected(key, value):
    body = manifest()
    body[key] = value
    with pytest.raises(AIError):
        approved(json.dumps(body).encode())


def test_exact_bytes_and_closed_task_list():
    raw = json.dumps(manifest()).encode()
    with pytest.raises(AIError):
        check_consent(raw+b" ", hashlib.sha256(raw).hexdigest(), SOURCE, SHA, now=NOW)
    with pytest.raises(AIError):
        check_consent(raw, hashlib.sha256(raw).hexdigest(), SOURCE+b" ", SHA, now=NOW)
    body = manifest()
    body["operations"][1]["id"] = "op1"
    with pytest.raises(AIError):
        approved(json.dumps(body).encode())
    body = manifest()
    body["models"][TASK]["requested"] = "unknown"
    with pytest.raises(AIError):
        approved(json.dumps(body).encode())
    body = manifest()
    body["operations"][0]["task"] = "COACH"
    with pytest.raises(AIError):
        approved(json.dumps(body).encode())
    with pytest.raises(AIError):
        approved(raw.replace(b'"schema_version":', b'"schema_version":1,"schema_version":', 1))


def test_durable_reserve_once_and_no_reopen(tmp_path):
    consent = approved()
    budget = DurableRunBudget.create(tmp_path, consent, clock=lambda: NOW)
    one = budget.for_operation("op1")
    one.reserve()
    assert budget.snapshot()["used"] == 1
    assert json.loads((budget.directory/"attempts"/"op1.json").read_text())["ordinal"] == 1
    with pytest.raises(AIError):
        one.reserve()
    with pytest.raises(AIError):
        DurableRunBudget.create(tmp_path, consent, clock=lambda: NOW)
    assert budget.snapshot()["used"] == 1
    one.stop()
    with pytest.raises(AIError):
        budget.for_operation("op2").reserve()
    assert (budget.directory/"stopped.json").is_file()
    assert budget.snapshot()["stopped"]


def test_parallel_reservations_cannot_duplicate(tmp_path):
    budget = DurableRunBudget.create(tmp_path, approved(), clock=lambda: NOW)

    def attempt(_):
        try:
            budget.for_operation("op1").reserve()
            return True
        except AIError:
            return False

    with ThreadPoolExecutor(max_workers=8) as pool:
        assert sum(pool.map(attempt, range(16))) == 1
    assert budget.snapshot()["used"] == 1
    budget.for_operation("op2").reserve()
    assert budget.snapshot()["used"] == 2
    with pytest.raises(AIError):
        budget.for_operation("op3")


def test_expiry_checked_again_before_reserve(tmp_path):
    current = [NOW]
    budget = DurableRunBudget.create(tmp_path, approved(), clock=lambda: current[0])
    current[0] += timedelta(hours=2)
    with pytest.raises(AIError):
        budget.for_operation("op1").reserve()
    assert budget.snapshot()["used"] == 0


def test_mutable_input_not_shared_with_authorization():
    body = manifest()
    consent = approved(json.dumps(body).encode())
    before = deepcopy(consent.public())
    body["operations"].clear()
    copied = consent.public()
    copied["operations"].clear()
    assert consent.public() == before


@pytest.mark.parametrize("kind", ["AS_IS_DRAFT", "FINDINGS_DRAFT", "RECOMMENDATIONS_DRAFT"])
def test_provider_schema_preserves_closed_shape(kind):
    from app.agent.evidence_live_inline import SPAN_IDS
    from app.agent.evidence_synthesis import contract
    from app.ai.v4_live_preflight import provider_schema, task_model

    body = manifest()
    body["models"][kind] = body["models"].pop(TASK)
    for op in body["operations"]:
        op["task"] = kind
    consent = approved(json.dumps(body).encode())
    task, system = task_model(consent, kind, "synthetic-key")
    assert task.output_schema["additionalProperties"] is False
    assert "Write human-readable text in Polish" in system
    if kind == TASK:
        assert task.output_schema["$defs"]["SpanId"]["enum"] == list(SPAN_IDS)
        assert task.config_version == "v4-experiment-wire-v8"
        assert task.versions[0].endswith("-live8")
        pair = task.output_schema["$defs"]["Disagreement"]
        assert set(pair["required"]) == {"left", "right", "question"}
        assert task.output_schema["required"] == ["task", "extraction", "review", "flow"]
        assert "three stages" in system
    else:
        assert task.output_schema == provider_schema(contract(kind)[3].model_json_schema())
        assert set(task.output_schema["required"]) == {"task", "items", "exceptions"}
        assert task.config_version == "v4-experiment-wire-v2"
        assert task.versions[0].endswith("-live2")
    assert task.output_schema["properties"]["task"]["enum"] == [kind]
    assert "synthetic-key" not in system
    with pytest.raises(AIError):
        provider_schema({"type": "string", "unknownKeyword": True})
    with pytest.raises(AIError):
        provider_schema({"type": "object", "properties": {}, "required": []})


def test_original_live_as_is_contract_keeps_first_run_digests():
    from app.agent.evidence_first import digest
    from app.ai.v4_live_preflight import WIRE_V1, wire_contract

    prompt, schema, output, system = wire_contract(TASK, config_version=WIRE_V1)
    assert (prompt, schema) == ("evidence-asis-prompt-v1-live1", "evidence-asis-output-v1")
    assert digest(system) == "8a7c525dca1cf2e99fd4adf21e1bd3c8b0d6d0a00a5ffda88dfe224cb5a9b09c"
    assert digest(output) == "0be8ab0709ea33563df2ce19f141f58e61b3b477ae136efb07489c2dc81adc57"


def test_legacy_quoted_as_is_contract_keeps_recorded_digests():
    from app.agent.evidence_first import digest
    from app.agent.evidence_live_output import WIRE_V3
    from app.ai.v4_live_preflight import wire_contract

    prompt, schema, output, system = wire_contract(TASK, config_version=WIRE_V3)
    assert (prompt, schema) == ("evidence-asis-prompt-v1-live3", "evidence-asis-quoted-output-v1")
    assert digest(system) == "1fd9c766e1b49b8d89872a8d182bdde70ba99c9b773cfdb5f36e31ce9f84f76e"
    assert digest(output) == "0d64fecbae37467b90c173e511c2c3ef7b544b704ac233aaa47216f91454332f"


def test_legacy_text_quoted_as_is_contract_keeps_recorded_digests():
    from app.agent.evidence_first import digest
    from app.agent.evidence_live_output import WIRE_V4
    from app.ai.v4_live_preflight import wire_contract

    prompt, schema, output, system = wire_contract(TASK, config_version=WIRE_V4)
    assert (prompt, schema) == ("evidence-asis-prompt-v1-live4", "evidence-asis-quoted-output-v2")
    assert digest(system) == "d6656ce9b003d12c1c95cc572d2b63ec1ea11b852564b441a2b8109d0fbe6183"
    assert digest(output) == "f61444d82d2b6bf8016ada9e39ebce1fe395b17755895f372e60daf8567ed9a6"


def test_preflight_has_no_side_effects_and_rejects_runtime_modes(tmp_path, monkeypatch):
    from app.ai import v4_live_preflight as pre
    from app.config import Settings

    checkout, root = tmp_path/"checkout", tmp_path/"runs"
    checkout.mkdir()
    root.mkdir(mode=0o700)
    monkeypatch.setattr(pre, "clean_commit", lambda path: SHA)
    config = Settings(_env_file=None, environment="local", ai_mode="mock",
                      ai_live_authorized=False, ai_automated_test=False,
                      knowledge_policy_version="v1", openai_api_key="synthetic-key",
                      ai_base_url="https://api.openai.com/v1")
    raw = json.dumps(manifest()).encode()

    def run(config):
        return pre.preflight(raw, hashlib.sha256(raw).hexdigest(), SOURCE,
                             checkout, root, config, now=NOW)

    consent, report = run(config)
    assert consent.run_id == "kf4-test"
    assert report["max_calls"] == 2 and "synthetic-key" not in json.dumps(report)
    assert not list(root.iterdir())
    for change in ({"environment": "prod"}, {"ai_mode": "live"},
                   {"ai_live_authorized": True}, {"ai_automated_test": True},
                   {"openai_api_key": ""}, {"knowledge_policy_version": "v4"}):
        with pytest.raises(AIError):
            run(config.model_copy(update=change))
    root.chmod(0o755)
    with pytest.raises(AIError):
        run(config)


@pytest.mark.parametrize(
    "outcome", ["success", "timeout", "http_error", "wrong_model", "refusal", "truncated"],
)
def test_adapter_reserves_before_transport_and_never_retries(tmp_path, monkeypatch, outcome):
    from urllib.error import HTTPError

    from app.ai import gateway
    from app.ai.v4_live_preflight import task_model
    from app.config import settings

    monkeypatch.setattr(settings, "environment", "local")
    monkeypatch.setattr(settings, "ai_mode", "mock")
    monkeypatch.setattr(settings, "ai_live_authorized", False)
    monkeypatch.setattr(settings, "ai_automated_test", False)
    consent = approved()
    budget = DurableRunBudget.create(tmp_path, consent, clock=lambda: NOW)
    task, system = task_model(consent, TASK, "synthetic-key")
    calls = []

    class Reply:
        headers = {"x-request-id": "fake-request"}

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def read(self, size):
            return json.dumps({
                "model": "unapproved" if outcome == "wrong_model" else MODEL,
                "usage": {"total_tokens": 2},
                "choices": [{"finish_reason": "length" if outcome == "truncated" else "stop",
                             "message": {"content": "{}", "refusal": outcome == "refusal"}}],
            }).encode()

    class Opener:
        def open(self, request, timeout):
            assert budget.snapshot()["used"] == 1
            assert (budget.directory/"attempts"/"op1.json").is_file()
            assert request.full_url == "https://api.openai.com/v1/chat/completions"
            assert json.loads(request.data)["response_format"]["type"] == "json_schema"
            calls.append(request.full_url)
            if outcome == "timeout":
                raise TimeoutError()
            if outcome == "http_error":
                raise HTTPError(request.full_url, 429, "synthetic", {}, None)
            return Reply()

    def opener(handler):
        assert isinstance(handler, gateway.NoTestRedirect)
        assert handler.redirect_request(None, None, 302, "", {}, "https://example.com") is None
        return Opener()

    monkeypatch.setattr(gateway, "build_opener", opener)

    def no_network(*args, **kwargs):
        pytest.fail("Unbudgeted transport forbidden")

    monkeypatch.setattr(gateway, "urlopen", no_network)
    adapter = gateway.OpenAICompatibleAdapter(
        experimental_budget=budget.for_operation("op1").bind("{}"),
    )
    with pytest.raises(AIError):
        gateway.OpenAICompatibleAdapter().complete(task, system, "{}")
    if outcome == "success":
        result = gateway.AIGateway(adapter=adapter).invoke(task, system, "{}")
        assert result.request_id == "fake-request" and result.usage["total_tokens"] == 2
    else:
        with pytest.raises(AIError):
            gateway.AIGateway(adapter=adapter).invoke(task, system, "{}")
        assert budget.snapshot()["stopped"]
    with pytest.raises(AIError):
        adapter.complete(task, system, "{}")
    assert len(calls) == 1 and budget.snapshot()["used"] == 1
    assert "synthetic-key" not in (budget.directory/"consent.json").read_text()


def test_experimental_transport_rejects_mixed_budget(tmp_path, monkeypatch):
    from app.ai.gateway import OpenAICompatibleAdapter
    from app.ai.v4_live_preflight import task_model
    from app.config import settings

    consent = approved()
    budget = DurableRunBudget.create(tmp_path, consent, clock=lambda: NOW)
    task, system = task_model(consent, TASK, "synthetic-key")
    monkeypatch.setattr(settings, "ai_automated_test", True)
    with pytest.raises(AIError):
        OpenAICompatibleAdapter(
            experimental_budget=budget.for_operation("op1").bind("{}"),
        ).complete(task, system, "{}")
    assert budget.snapshot()["used"] == 0


def test_adapter_rejects_tampered_task_before_reservation(tmp_path, monkeypatch):
    from dataclasses import replace

    from app.ai import gateway
    from app.ai.v4_live_preflight import task_model
    from app.config import settings

    monkeypatch.setattr(settings, "environment", "local")
    monkeypatch.setattr(settings, "ai_mode", "mock")
    monkeypatch.setattr(settings, "ai_live_authorized", False)
    monkeypatch.setattr(settings, "ai_automated_test", False)
    consent = approved()
    budget = DurableRunBudget.create(tmp_path, consent, clock=lambda: NOW)
    task, system = task_model(consent, TASK, "synthetic-key")

    def denied_network(*args, **kwargs):
        pytest.fail("Unauthorized network")

    monkeypatch.setattr(gateway, "build_opener", denied_network)
    adapter = gateway.OpenAICompatibleAdapter(
        experimental_budget=budget.for_operation("op1").bind("{}"),
    )
    with pytest.raises(AIError):
        adapter.complete(replace(task, model="gpt-4.1"), system, "{}")
    assert budget.snapshot()["used"] == 0
    assert budget.snapshot()["stopped"]


def test_reservation_io_failure_stops_run(tmp_path, monkeypatch):
    from app.ai import v4_live_guard as guard

    budget = DurableRunBudget.create(tmp_path, approved(), clock=lambda: NOW)

    def fail_write(*args):
        raise OSError("simulated write failure")

    monkeypatch.setattr(guard, "_exclusive_json", fail_write)
    with pytest.raises(AIError):
        budget.for_operation("op1").reserve()
    assert budget.snapshot()["stopped"] and budget.snapshot()["used"] == 0
    with pytest.raises(AIError):
        budget.for_operation("op2").reserve()
    with pytest.raises(AIError):
        DurableRunBudget.create(tmp_path, approved(), clock=lambda: NOW)


@pytest.mark.parametrize("bound", [False, True])
def test_unbound_or_substituted_context_denied(tmp_path, monkeypatch, bound):
    from app.ai import gateway
    from app.ai.v4_live_preflight import task_model
    from app.config import settings

    monkeypatch.setattr(settings, "environment", "local")
    monkeypatch.setattr(settings, "ai_mode", "mock")
    monkeypatch.setattr(settings, "ai_live_authorized", False)
    monkeypatch.setattr(settings, "ai_automated_test", False)
    consent = approved()
    budget = DurableRunBudget.create(tmp_path, consent, clock=lambda: NOW)
    task, system = task_model(consent, TASK, "synthetic-key")

    def denied_network(*args, **kwargs):
        pytest.fail("Unauthorized context reached network")

    monkeypatch.setattr(gateway, "build_opener", denied_network)
    operation = budget.for_operation("op1")
    if bound:
        operation = operation.bind("{}")
    adapter = gateway.OpenAICompatibleAdapter(experimental_budget=operation)
    with pytest.raises(AIError):
        adapter.complete(task, system, '{"unexpected":"source"}')
    assert budget.snapshot()["used"] == 0 and budget.snapshot()["stopped"]


def test_observation_contract_matches_retained_v5_receipt():
    from app.agent.evidence_first import digest
    from app.agent.evidence_live_asis import WIRE_V5
    from app.ai.v4_live_preflight import wire_contract

    _, _, output, system = wire_contract(TASK, config_version=WIRE_V5)
    assert digest(system) == "3488b450c8cf4f47790328b38c2355459809e2435ce240cc94b24daf76457a87"
    assert digest(output) == "35f9ae49a5826943a06034b9e157fefb30754a4632d1f4b3f62f3ed64591ba54"


def test_inline_contract_matches_retained_v6_receipts():
    from app.agent.evidence_first import digest
    from app.agent.evidence_live_inline import WIRE_V6
    from app.ai.v4_live_preflight import wire_contract

    _, _, output, system = wire_contract(TASK, config_version=WIRE_V6)
    assert digest(system) == "8d0670409f17633a08b63d46e297db8b3f011776058b1eeda3dac6af90b46819"
    assert digest(output) == "c9a55e76e914135b8df378cde838c41cdd7d0d0fd819ea4f7df97eb57c443ca4"
