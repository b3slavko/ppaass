"""Experimental entrypoint and reconciliation without provider network access."""
import json
import os
import shutil
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest
from app.ai import v4_live_cli
from app.ai.v4_live_guard import sha256
from app.config import settings
from test_v4_live_runner import KEY, TASKS, inputs, transport

REPO = Path(__file__).resolve().parents[2]


def git(repo, *args):
    return subprocess.check_output(
        ["git", "-C", str(repo), *args], text=True, stderr=subprocess.PIPE,
    ).strip()


def init(repo):
    git(repo, "init", "-q")
    git(repo, "add", ".")
    git(repo, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
        "commit", "-qm", "Synthetic checkout")
    return git(repo, "rev-parse", "HEAD")


def freeze(root, commit, *, expiry=None, approved_root=None):
    original, bundle = inputs()
    consent = {**original.public(), "schema_version": 2, "commit": commit,
               "journal_root": str(approved_root or root),
               "expires_at": (expiry or datetime.now(UTC) + timedelta(hours=1)).isoformat()}
    manifest_bytes = json.dumps(consent).encode()
    manifest = root / "input-consent.json"
    corpus = root / "input-bundle.json"
    for path, data in ((manifest, manifest_bytes), (corpus, bundle)):
        path.write_bytes(data)
        path.chmod(0o600)
    return ["--root", str(root), "--approved-sha256", sha256(manifest_bytes)], [
        "--manifest", str(manifest), "--bundle", str(corpus),
    ]


@pytest.fixture
def local(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "tracked").write_text("trusted")
    commit = init(repo)
    root = tmp_path / "runs"
    root.mkdir(mode=0o700)
    for name, value in {
        "environment": "local", "knowledge_policy_version": "v1", "ai_mode": "mock",
        "ai_live_authorized": False, "ai_automated_test": False,
        "ai_base_url": "https://api.openai.com/v1", "openai_api_key": KEY,
    }.items():
        monkeypatch.setattr(settings, name, value)
    monkeypatch.setenv("PPAASS_OPENAI_API_KEY", KEY)
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    return repo, root, commit


def test_preflight_validates_root_and_does_not_open_journal(local, capsys):
    repo, root, commit = local
    args, inputs_args = freeze(root, commit)
    assert v4_live_cli.main(repo, ["preflight", *args, *inputs_args]) == 0
    assert json.loads(capsys.readouterr().out)["network_attempts"] == 0
    assert not (root / "kf4-run").exists()

    args, inputs_args = freeze(root, commit, approved_root=root / "wrong")
    assert v4_live_cli.main(repo, ["preflight", *args, *inputs_args]) == 2
    assert not (root / "kf4-run").exists()


@pytest.mark.parametrize("outcome", ["valid", "timeout", "interrupt"])
def test_operator_cli_no_network_and_read_only_export(local, monkeypatch, outcome):
    repo, root, commit = local
    args, inputs_args = freeze(root, commit)
    calls = []
    shown = []
    real_create = v4_live_cli.IsolatedEvidenceRun.create

    def intercepted(*args, **kwargs):
        run = real_create(*args, **kwargs)
        calls.append(transport(monkeypatch, run, outcome="valid" if outcome == "interrupt"
                               else outcome))
        return run

    def respond(prompt):
        if prompt.startswith("Type RUN"):
            return "RUN kf4-run"
        if "type DISPATCH" in prompt:
            return prompt.split("type ", 1)[1].split(" for one", 1)[0]
        if prompt.startswith("After review"):
            assert calls[0] == list(TASKS[:2])
            return "CONFIRM " + shown[-1]["findings_for_review"][0]["id"]
        stage = shown[-1]["operation"]
        item = {"op1": "step", "op2": "finding", "op3": "rec"}[stage]
        return json.dumps({"keys": [item], "orders": {"step": 1} if stage == "op1" else {}})

    if outcome == "interrupt":
        from app.agent.evidence_live_executor import LiveEvidenceExecutor

        invoke = LiveEvidenceExecutor.invoke

        def interrupted(*args, **kwargs):
            invoke(*args, **kwargs)
            raise KeyboardInterrupt  # Receipt durable, workflow finish not written.

        monkeypatch.setattr(LiveEvidenceExecutor, "invoke", interrupted)
    monkeypatch.setattr(v4_live_cli.IsolatedEvidenceRun, "create", intercepted)
    monkeypatch.setattr(v4_live_cli, "show", shown.append)
    monkeypatch.setattr("builtins.input", respond)
    monkeypatch.setattr(sys, "stdin", SimpleNamespace(isatty=lambda: True))
    assert v4_live_cli.main(repo, ["run", *args, *inputs_args]) == (0 if outcome == "valid" else 2)
    assert calls == [list(TASKS if outcome == "valid" else TASKS[:1])]
    assert settings.knowledge_policy_version == "v1"
    journal = root / "kf4-run"
    before = {p.relative_to(journal): p.read_bytes() for p in journal.rglob("*") if p.is_file()}
    export = ["export", *args, "--run-id", "kf4-run", "--output", "audit.json"]
    assert v4_live_cli.main(repo, export) == 0
    assert before == {p.relative_to(journal): p.read_bytes()
                      for p in journal.rglob("*") if p.is_file()}
    data = (root / "audit.json").read_text()
    report = json.loads(data)
    assert KEY not in data
    assert report["reserved_attempts"] == len(calls[0])
    expected = ["DRAFT"] * 3 if outcome == "valid" else ["UNKNOWN_OUTCOME", "NOT_STARTED",
                                                        "NOT_STARTED"]
    assert [op["status"] for op in report["operations"]] == expected
    assert v4_live_cli.main(repo, export) == 2
    assert v4_live_cli.main(repo, ["preflight", *args, *inputs_args]) == 2


def test_clean_checkout_bootstrap_with_hostile_pythonpath(tmp_path):
    repo = tmp_path / "repo"
    (repo / "backend").mkdir(parents=True)
    (repo / "scripts").mkdir()
    shutil.copytree(REPO / "backend/app", repo / "backend/app",
                    ignore=shutil.ignore_patterns("__pycache__"))
    script = repo / "scripts/run_evidence_v4_live.py"
    shutil.copyfile(REPO / "scripts" / script.name, script)
    commit = init(repo)
    root = tmp_path / "runs"
    root.mkdir(mode=0o700)
    args, inputs_args = freeze(root, commit)
    decoy = tmp_path / "decoy"
    (decoy / "app").mkdir(parents=True)
    (decoy / "app/__init__.py").write_text("raise RuntimeError('wrong app imported')")
    env = {k: v for k, v in os.environ.items() if not k.startswith("PPAASS_")}
    env.update(PYTHONPATH=str(decoy), PPAASS_OPENAI_API_KEY=KEY)
    command = [sys.executable, "-I", "-B", str(script), "preflight", *args, *inputs_args]
    result = subprocess.run(command, env=env, capture_output=True, text=True, check=True)
    assert json.loads(result.stdout)["status"] == "READY"
    (repo / "backend/app/config.py").write_text("raise RuntimeError('must never import')")
    dirty = subprocess.run(command, env=env, capture_output=True, text=True)
    assert dirty.returncode != 0 and "clean checkout" in dirty.stderr
    assert not (root / "kf4-run").exists()
