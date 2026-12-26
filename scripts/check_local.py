"""Preflight the Windows dry-run before migrations. Never print credentials."""
import json

from app.agent.trial_coach import readiness
from app.ai.configuration import live_task
from app.ai.gateway import automated_test_budget
from app.config import settings
from sqlalchemy.engine import make_url

url = make_url(settings.database_url)
if (url.get_backend_name() != "postgresql" or url.host not in {"localhost", "127.0.0.1"}
        or url.port not in (None, 5432) or url.database != "ppaass" or url.query):
    raise SystemExit("Local dry-run requires the Compose database on localhost:5432/ppaass.")
if settings.ai_automated_test:
    if settings.ai_mode != "live" or settings.ai_data_class != "synthetic":
        raise SystemExit("Automated test requires LIVE and synthetic data.")
    automated_test_budget()
    models = {task: live_task(settings, task).model
              for task in ("COACH", "EXTRACTOR", "QUALITY_REVIEW")}
    print(json.dumps({"models": models, "max_calls": settings.ai_test_request_limit}))
state = readiness()
if state != "ready":
    raise SystemExit(f"Check the root .env and inherited AI settings ({state}).")
print(json.dumps({"mode": settings.ai_mode, "analyst": settings.local_analyst_id,
                  "project": settings.local_project_id}))
