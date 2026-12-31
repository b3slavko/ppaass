"""Preflight local configuration. Never print credentials or dispatch AI requests."""
import argparse
import json

from app.agent.trial_coach import readiness
from app.ai.configuration import live_task
from app.ai.gateway import AIError, automated_test_budget
from app.config import settings
from sqlalchemy.engine import make_url

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--owner", choices=("Default", "Mock", "Live"), default="Default")
owner = parser.parse_args().owner
if owner != "Default" and (
    settings.ai_mode != owner.lower() or settings.ai_automated_test
    or settings.knowledge_policy_version != "v1"
    or (owner == "Live" and settings.ai_data_class != "synthetic")
    or (owner == "Mock" and settings.ai_live_authorized)
):
    raise SystemExit(f"Expected owner {owner} configuration. Check .env and inherited settings.")

url = make_url(settings.database_url)
if (url.get_backend_name() != "postgresql" or url.host not in {"localhost", "127.0.0.1"}
        or url.port not in (None, 5432) or url.database != "ppaass" or url.query):
    raise SystemExit("Local dry-run requires the Compose database on localhost:5432/ppaass.")
result = {"mode": settings.ai_mode, "analyst": settings.local_analyst_id,
          "project": settings.local_project_id}
if settings.ai_automated_test:
    try:
        automated_test_budget()
        result.update(
            models={task: live_task(settings, task).model
                    for task in ("COACH", "EXTRACTOR", "QUALITY_REVIEW")},
            max_calls=settings.ai_test_request_limit,
            run_id=settings.ai_test_run_id,
        )
    except AIError as exc:
        raise SystemExit(f"Automated LIVE configuration rejected ({exc.code}).") from None
state = readiness()
if state != "ready":
    raise SystemExit(f"Check the root .env and inherited AI settings ({state}).")
print(json.dumps(result))
