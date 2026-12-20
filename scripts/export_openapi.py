"""Export the FastAPI application's canonical OpenAPI document."""

import json
from pathlib import Path

from app.main import app

repository_root = Path(__file__).resolve().parents[1]
output = repository_root / "backend" / "openapi.json"
output.write_text(
    json.dumps(app.openapi(), indent=2, sort_keys=True) + "\n",
    encoding="utf-8",
)
