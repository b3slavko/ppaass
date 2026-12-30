"""Three physically separate provider calls over an intercepted HTTP transport."""
import json
from datetime import timedelta

import pytest
from app.ai import gateway
from app.ai.v4_live_export import reconcile
from app.ai.v4_live_guard import check_consent, sha256
from app.ai.v4_live_runner import IsolatedEvidenceRun
from app.config import settings
from test_v4_live_runner import KEY, MODEL, NOW, inputs

STEPS = ["extract", "review", "flow"]


def freeze(root, **changes):
    old, data = inputs()
    corpus = json.loads(data)
    case = corpus["cases"][0]
    case["notes"] = ["Pracownik przyjmuje zwrot. Po kontroli zamyka sprawę."]
    case["documents"] = [{"id": "rules", "text": "Dawniej 7 dni. Termin 15 dni. Szablon 10 dni."}]
    case["queries"] = {"AS_IS_DRAFT": "Zwrot"}
    bundle = json.dumps(corpus).encode()
    body = old.public()
    body.update(schema_version=3, journal_root=str(root), stages=STEPS,
                bundle_sha256=sha256(bundle), operations=body["operations"][:1],
                models={"AS_IS_DRAFT": body["models"]["AS_IS_DRAFT"]})
    body.update(changes)
    raw = json.dumps(body).encode()
    return check_consent(raw, sha256(raw), bundle, "a"*40, now=NOW), bundle


@pytest.mark.parametrize("changes", [{"max_calls": 2}, {"max_calls": 4},
                                     {"stages": STEPS[::-1]}, {"schema_version": 2}])
def test_split_requires_exact_opt_in_and_budget(tmp_path, changes):
    with pytest.raises(gateway.AIError):
        freeze(tmp_path, **changes)


@pytest.mark.parametrize(("fault", "count"), [
    ("ok", 3), ("bad-extraction", 1), ("history-conflict", 2), ("timeout", 2),
    ("bad-flow", 3), ("expired", 1),
])
def test_split_provider(tmp_path, monkeypatch, fault, count):
    for name, value in {"environment": "local", "ai_mode": "mock", "ai_live_authorized": False,
                        "ai_automated_test": False, "knowledge_policy_version": "v4"}.items():
        monkeypatch.setattr(settings, name, value)
    root = tmp_path / "private"
    root.mkdir(mode=0o700)
    consent, bundle = freeze(root)
    calls = []
    now = NOW

    class Reply:
        headers = {"x-request-id": "fake"}

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def read(self, size):
            return self.raw

    class Transport:
        def open(self, request, timeout):
            nonlocal now
            payload = json.loads(request.data)
            assert KEY not in request.data.decode()
            schema = payload["response_format"]["json_schema"]["schema"]
            ctx = json.loads(payload["messages"][1]["content"])
            calls.append(ctx["stage"])
            assert run.budget_snapshot()["used"] == len(calls)
            if len(calls) == 1:
                if fault == "expired":
                    now += timedelta(days=1)
                result = {"claims": [
                    {"source": "R96" if fault == "bad-extraction" else "R1",
                     "status": "CURRENT", "functions": ["RULE", "ACTION"], "actor": "Pracownik"},
                    {"source": "R2", "status": "CURRENT", "functions": ["END"], "actor": None},
                    {"source": "R3", "status": "HISTORY", "functions": ["RULE"], "actor": None},
                    {"source": "R4", "status": "CURRENT", "functions": ["RULE"], "actor": None},
                    {"source": "R5", "status": "CURRENT", "functions": ["RULE"], "actor": None},
                ]}
            elif len(calls) == 2:
                if fault == "timeout":
                    raise TimeoutError()
                assert "R3" not in json.dumps(schema)
                result = {"conflicts": [{"left": "R3" if fault == "history-conflict" else "R4",
                                         "right": "R5", "question": "Który termin?"}],
                          "gaps": None, "decisions": None}
            else:
                assert "R3" not in json.dumps(schema) and "R4" not in json.dumps(schema)
                result = {"flow": [{"source": "R1", "next_actions": ["R2"]},
                                   {"source": "R4" if fault == "bad-flow" else "R2",
                                    "next_actions": []}]}
            reply = Reply()
            reply.raw = json.dumps({"model": MODEL, "usage": {"total_tokens": 23},
                                    "choices": [{"finish_reason": "stop",
                                                 "message": {"content": json.dumps(result)}}]
                                    }).encode()
            return reply

    monkeypatch.setattr(gateway, "build_opener", lambda handler: Transport())
    with IsolatedEvidenceRun.create(root, consent, bundle, KEY, clock=lambda: now) as run:
        run.prepare("returns", 1)
        result = run.synthesize("op1")
        assert result["status"] == ("DRAFT" if fault == "ok" else "FAILED")
        assert run.synthesize("op1") == result
        assert calls == STEPS[:count]
        if fault == "ok":
            assert result["draft"]["items"][0]["next_keys"] == ["S2"]
            assert result["draft"]["exceptions"][0]["kind"] == "CONFLICT"
            assert result["live"]["usage"]["total_tokens"] == 69
    report = reconcile(root, tmp_path / "repo", "a"*40, consent.run_id, consent.digest)
    assert report["reserved_attempts"] == count and report["stop_recorded"]
    assert len(report["operations"][0]["stages"]) == 3
    assert KEY not in json.dumps(report)
    if fault == "ok":
        path = root / consent.run_id / "attempts" / "op1-review.json"
        path.write_text(json.dumps({**json.loads(path.read_text()), "context_sha256": "0"*64}))
        with pytest.raises(gateway.AIError):
            reconcile(root, tmp_path / "repo", "a"*40, consent.run_id, consent.digest)


def test_stable_input_and_distinct_eligibility():
    from app.agent.errors import WorkflowPolicyError
    from app.agent.evidence_live_split import request

    pack = {"excerpts": [{"kind": "note", "text": text, "offset": 0, "excerpt_id": str(i)}
                         for i, text in enumerate(["B. C.", "A."])],
            "context": {"query": "Proces", "mandatory": []}}
    initial = request(pack, [])
    pack["excerpts"].reverse()
    assert initial == request(pack, [])
    claims = {"claims": [
        {"source": "R1", "status": "CURRENT", "functions": ["ACTION", "APPROVAL"],
         "actor": "Kierownik"},
        {"source": "R2", "status": "PROPOSAL", "functions": ["ACTION"], "actor": None},
        {"source": "R3", "status": "HISTORY", "functions": ["RULE"], "actor": None},
    ]}
    _, schema, _ = request(pack, [claims])
    props = schema["properties"]
    assert props["conflicts"] == {"type": "null"}
    assert props["decisions"]["items"]["properties"]["source"]["enum"] == ["R1"]
    assert props["gaps"]["items"]["properties"]["source"]["enum"] == ["R2"]
    review = {"conflicts": None, "decisions": [{"source": "R1", "question": "Kto?"}],
              "gaps": [{"source": "R2", "question": "Kiedy?"}]}
    ctx, schema, _ = request(pack, [claims, review])
    assert [c["source"] for c in ctx["claims"]] == ["R1"]
    assert schema["$defs"]["Selection"]["properties"]["source"]["enum"] == ["R1"]
    review["decisions"][0]["source"] = "R2"
    with pytest.raises(WorkflowPolicyError):
        request(pack, [claims, review])
    claims["claims"][0]["status"] = "PROPOSAL"
    with pytest.raises(WorkflowPolicyError):
        request(pack, [claims])


def test_order_and_original_budget_remain_enforced(tmp_path):
    from app.ai.v4_live_guard import DurableRunBudget

    consent, _ = freeze(tmp_path)
    budget = DurableRunBudget.create(tmp_path, consent, clock=lambda: NOW)
    with pytest.raises(gateway.AIError):
        budget.for_operation("op1")
    with pytest.raises(gateway.AIError):
        budget.for_operation("op1-flow").reserve()
    assert budget.snapshot()["used"] == 0
    for step in STEPS:
        budget.for_operation(f"op1-{step}").reserve()
    with pytest.raises(gateway.AIError):
        budget.for_operation("op1-flow").reserve()
    assert budget.snapshot()["used"] == 3
