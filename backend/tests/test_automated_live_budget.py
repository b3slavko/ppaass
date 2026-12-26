from concurrent.futures import ThreadPoolExecutor

import pytest
from app.ai.gateway import AIError
from app.ai.test_budget import TestRequestBudget


def test_budget_boundary():
    budget = TestRequestBudget(12)
    for _ in range(12):
        budget.reserve()
    with pytest.raises(AIError, match="budget exhausted"):
        budget.reserve()
    assert budget.used == 12


@pytest.mark.parametrize("limit", [0, -1, True, 1.5])
def test_invalid_limit(limit):
    with pytest.raises(ValueError):
        TestRequestBudget(limit)


def test_unknown_outcome_stops_budget():
    budget = TestRequestBudget(12)
    budget.reserve()
    budget.stop()
    with pytest.raises(AIError, match="test stopped"):
        budget.reserve()
    assert budget.used == 1


def test_concurrent_reservations():
    budget = TestRequestBudget(3)

    def reserve(_):
        try:
            budget.reserve()
            return True
        except AIError:
            return False

    with ThreadPoolExecutor(max_workers=8) as pool:
        assert sum(pool.map(reserve, range(20))) == 3


def test_manual_mode_unlimited(monkeypatch):
    from app.ai.gateway import automated_test_budget
    from app.config import settings

    monkeypatch.setattr(settings, "ai_automated_test", False)
    monkeypatch.setattr(settings, "ai_test_request_limit", 1)
    assert automated_test_budget() is None


def test_automated_mode_requires_limit(monkeypatch):
    from app.ai.gateway import automated_test_budget
    from app.config import settings

    monkeypatch.setattr(settings, "ai_automated_test", True)
    monkeypatch.setattr(settings, "environment", "local")
    monkeypatch.setattr(settings, "ai_mode", "live")
    monkeypatch.setattr(settings, "ai_live_authorized", True)
    monkeypatch.setattr(settings, "ai_data_class", "synthetic")
    monkeypatch.setattr(settings, "ai_test_request_limit", None)
    with pytest.raises(AIError, match="positive limit"):
        automated_test_budget()


@pytest.mark.parametrize("kind", ["COACH", "EXTRACTOR", "QUALITY_REVIEW"])
def test_adapter_counts_attempt_and_blocks_before_network(monkeypatch, kind):
    from types import SimpleNamespace
    from urllib.error import HTTPError

    from app.ai import gateway

    budget = TestRequestBudget(1)
    calls = []

    def dispatch(request, timeout):
        calls.append(request)
        raise HTTPError(request.full_url, 429, "Rate limited", {}, None)

    monkeypatch.setattr(gateway, "automated_test_budget", lambda: budget)
    monkeypatch.setattr(gateway, "build_opener", lambda *args: SimpleNamespace(open=dispatch))
    task = gateway.TaskModel(kind, "openai", "gpt-4.1-mini",
                             "https://api.openai.com/v1", "fixture")
    with pytest.raises(AIError) as failed:
        gateway.OpenAICompatibleAdapter().complete(task, "s", "synthetic")
    assert failed.value.code == "AI_RATE_LIMITED"
    with pytest.raises(AIError) as exhausted:
        gateway.OpenAICompatibleAdapter().complete(task, "s", "synthetic")
    assert exhausted.value.code == "AI_TEST_BUDGET_EXHAUSTED"
    assert len(calls) == budget.snapshot()["used"] == 1


def test_adapter_unknown_transport_outcome_stops_future_dispatch(monkeypatch):
    from types import SimpleNamespace

    from app.ai import gateway

    budget = TestRequestBudget(12)
    calls = []

    def dispatch(request, timeout):
        calls.append(request)
        raise TimeoutError()

    monkeypatch.setattr(gateway, "automated_test_budget", lambda: budget)
    monkeypatch.setattr(gateway, "build_opener", lambda *args: SimpleNamespace(open=dispatch))
    task = gateway.TaskModel("COACH", "openai", "gpt-4.1-mini",
                             "https://api.openai.com/v1", "fixture")
    with pytest.raises(AIError) as failed:
        gateway.OpenAICompatibleAdapter().complete(task, "s", "synthetic")
    assert failed.value.code == "AI_UNKNOWN_OUTCOME"
    with pytest.raises(AIError) as stopped:
        gateway.OpenAICompatibleAdapter().complete(task, "s", "synthetic")
    assert stopped.value.code == "AI_TEST_STOPPED"
    assert len(calls) == 1
    assert budget.snapshot() == {"limit": 12, "used": 1, "stopped": True}


def test_automated_redirect_policy_does_not_follow_redirect():
    from app.ai.gateway import NoTestRedirect

    assert NoTestRedirect().redirect_request(None, None, 302, "", {},
                                              "https://example.invalid") is None


@pytest.mark.parametrize("attribute,value", [
    ("ai_live_authorized", False), ("ai_data_class", "test"),
    ("ai_mode", "mock"), ("environment", "production"), ("ai_test_run_id", None),
])
def test_automated_preflight_rejects_unsafe_configuration(monkeypatch, attribute, value):
    from app.ai.gateway import automated_test_budget
    from app.config import settings

    for name, valid in {
        "ai_automated_test": True, "environment": "local", "ai_mode": "live",
        "ai_live_authorized": True, "ai_data_class": "synthetic",
        "ai_test_request_limit": 12, "ai_test_run_id": "test-run",
    }.items():
        monkeypatch.setattr(settings, name, valid)
    monkeypatch.setattr(settings, attribute, value)
    with pytest.raises(AIError) as exc:
        automated_test_budget()
    assert exc.value.code == "AI_NOT_CONFIGURED"


@pytest.mark.parametrize("budget", [
    {"automated": False, "run_id": None, "budget": None},
    {"automated": True, "run_id": "other", "budget": {"limit": 12, "used": 0, "stopped": False}},
    {"automated": True, "run_id": "test-run", "budget": {"limit": 13, "used": 0, "stopped": False}},
    {"automated": True, "run_id": "test-run", "budget": {"limit": 12, "used": 1, "stopped": False}},
])
def test_runner_rejects_mismatched_backend_before_writes(monkeypatch, tmp_path, budget):
    import io
    import json
    import runpy
    import sys

    runner = runpy.run_path("scripts/run_live_trial.py")
    calls = []

    def request(req, timeout):
        assert req.get_method() == "GET"
        calls.append(req.full_url)
        if req.full_url.endswith("/trial/mode"):
            return io.BytesIO(b'{"mode":"live","configuration":"ready"}')
        assert req.full_url.endswith("/trial/budget")
        return io.BytesIO(json.dumps(budget).encode())

    monkeypatch.setitem(runner["main"].__globals__, "urlopen", request)
    trace = tmp_path / "trace.json"
    monkeypatch.setattr(sys, "argv", ["runner", "--live", "--output", str(trace),
                                    "--max-calls", "12", "--run-id", "test-run"])
    with pytest.raises(ValueError, match="identity or budget mismatch"):
        runner["main"]()
    assert len(calls) == 2
    assert not trace.exists()
