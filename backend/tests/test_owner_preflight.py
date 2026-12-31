"""Owner task configuration checks run locally without a provider or database."""
import json
import runpy
import sys
from pathlib import Path

import pytest
from app.config import settings

SCRIPT = Path(__file__).resolve().parents[2] / "scripts/check_local.py"


@pytest.mark.parametrize(("trial", "mode", "authorized", "data", "key", "accepted"), [
    ("Live", "live", True, "synthetic", "placeholder", True),
    ("Live", "mock", False, "synthetic", "", False),
    ("Live", "live", False, "synthetic", "placeholder", False),
    ("Live", "live", True, "test", "placeholder", False),
    ("Live", "live", True, "synthetic", "", False),
    ("Mock", "mock", False, "unclassified", "", True),
    ("Mock", "mock", True, "synthetic", "placeholder", False),
    ("Mock", "live", True, "synthetic", "placeholder", False),
])
def test_owner_preflight(monkeypatch, capsys, trial, mode, authorized, data, key, accepted):
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), "--owner", trial])
    for name, value in {
        "ai_mode": mode, "ai_live_authorized": authorized, "ai_data_class": data,
        "openai_api_key": key, "ai_automated_test": False, "knowledge_policy_version": "v1",
        "database_url": "postgresql+psycopg://localhost:5432/ppaass",
    }.items():
        monkeypatch.setattr(settings, name, value)
    if accepted:
        runpy.run_path(str(SCRIPT))
        output = capsys.readouterr().out
        assert json.loads(output)["mode"] == mode
        assert "placeholder" not in output
    else:
        with pytest.raises(SystemExit) as exc:
            runpy.run_path(str(SCRIPT))
        assert "placeholder" not in str(exc.value)
        assert not capsys.readouterr().out
