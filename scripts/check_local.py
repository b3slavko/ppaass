"""Preflight local configuration. Never print credentials or dispatch AI requests."""
import json

from app.agent.trial_coach import readiness
from app.ai.configuration import live_task
from app.ai.gateway import AIError, automated_test_budget
from app.config import settings
from sqlalchemy.engine import make_url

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
