"""Isolated synthetic V4 browser fixture; not a runtime configuration entrypoint."""
import json

import uvicorn
from app.agent.evidence_synthesis import MODEL, FakeEvidenceAdapter
from app.ai.gateway import AIResult
from app.config import settings

SOURCE = "Pracownik przyjmuje zwrot sprzętu."


def scripted(self, task, system, user):
    pack = json.loads(user)
    excerpt = next((e for e in pack["excerpts"] if SOURCE in e["text"]), None)
    items = []
    if pack["task"] == "AS_IS_DRAFT" and excerpt:
        items = [{
            "key": "receipt", "label": "Przyjęcie zwrotu", "role": "Pracownik",
            "order": None, "next_keys": [],
            "citations": [
                {"field": field, "excerpt_id": excerpt["excerpt_id"],
                 "offset": excerpt["text"].index(SOURCE), "length": len(SOURCE)}
                for field in ("label", "role")
            ],
            "uncertainties": [
                {"field": "order", "reason": "Jaka jest kolejność?"},
                {"field": "next_keys", "reason": "Co następuje dalej?"},
            ],
        }]
    return AIResult(json.dumps({"task": pack["task"], "items": items, "exceptions": []}),
                    "fake", MODEL, *task.versions, None, 0, {})


if __name__ == "__main__":
    if settings.ai_mode != "mock" or settings.ai_live_authorized:
        raise RuntimeError("The test harness is MOCK-only.")
    settings.knowledge_policy_version = "v4"
    FakeEvidenceAdapter.complete = scripted
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000)
