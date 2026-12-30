"""Extraction-only manifests cannot request synthesis or publish a draft."""
import json

import pytest
from app.agent.errors import WorkflowPolicyError
from app.ai import gateway
from app.ai.v4_live_export import reconcile
from app.ai.v4_live_runner import IsolatedEvidenceRun
from app.config import settings
from test_v4_live_runner import KEY, MODEL, NOW
from test_v4_live_split import freeze


@pytest.mark.parametrize("stages,limit", [(["extract"], 2), (["review"], 1),
                                          (["extract", "review", "flow"], 3)])
def test_exact_scope(tmp_path, stages, limit):
    with pytest.raises(gateway.AIError):
        freeze(tmp_path, schema_version=4, stages=stages, max_calls=limit)


@pytest.mark.parametrize("fault", ["ok", "missing", "extra", "type", "duplicate", "timeout",
                                    "ignore", "partial"])
def test_extract_only(tmp_path, monkeypatch, fault):
    for name, value in {"environment": "local", "ai_mode": "mock", "ai_live_authorized": False,
                        "ai_automated_test": False, "knowledge_policy_version": "v4"}.items():
        monkeypatch.setattr(settings, name, value)
    root = tmp_path / "private"
    root.mkdir(mode=0o700)
    consent, bundle = freeze(root, schema_version=4, stages=["extract"], max_calls=1)
    calls = []

    class Transport:
        headers = {}

        def open(self, request, timeout):
            payload = json.loads(request.data)
            schema = payload["response_format"]["json_schema"]["schema"]
            ctx = json.loads(payload["messages"][1]["content"])
            calls.append(ctx["stage"])
            assert schema["required"] == [f"R{i}" for i in range(1, 6)]
            if fault == "timeout":
                raise TimeoutError()
            rows = {k: dict(status="CURRENT", action=True, rule=True, end=k == "R2",
                            approval=False, metric=False, gap=False, actor=None)
                    for k in schema["required"]}
            if fault == "missing":
                del rows["R1"]
            if fault == "extra":
                rows["R99"] = rows["R1"]
            if fault == "type":
                rows["R2"]["action"] = 1
            if fault == "ignore":
                rows["R2"]["status"] = "IGNORE"
            if fault == "partial":
                del rows["R1"]["approval"]
            self.wire = json.dumps(rows)
            if fault == "duplicate":
                self.wire = '{"R1":{},' + self.wire[1:]
            return self

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def read(self, size):
            return json.dumps({"model": MODEL, "usage": {"total_tokens": 23},
                               "choices": [{"finish_reason": "stop",
                                            "message": {"content": self.wire}}]}).encode()

    monkeypatch.setattr(gateway, "build_opener", lambda handler: Transport())
    with IsolatedEvidenceRun.create(root, consent, bundle, KEY, clock=lambda: NOW) as run:
        run.prepare("returns", 1)
        result = run.synthesize("op1")
        assert result["status"] == ("EXTRACTED" if fault == "ok" else "FAILED")
        assert result["draft"] is None
        assert run.synthesize("op1") == result
        assert calls == ["extract"]
        with pytest.raises((gateway.AIError, WorkflowPolicyError)):
            run.import_items("op1", ["S1"], [])
    report = reconcile(root, tmp_path / "repo", "a"*40, consent.run_id, consent.digest)
    assert report["reserved_attempts"] == 1 and report["stop_recorded"]
    assert len(report["operations"][0]["stages"]) == 1
    if fault == "ok":
        receipt = root / consent.run_id / "responses" / "op1-extract.json"
        receipt.write_text(json.dumps({**json.loads(receipt.read_text()), "response": "{}"}))
        with pytest.raises(gateway.AIError):
            reconcile(root, tmp_path / "repo", "a"*40, consent.run_id, consent.digest)
