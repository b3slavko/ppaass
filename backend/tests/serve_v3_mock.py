"""Local synthetic browser harness. Not an application configuration entrypoint."""
import uvicorn

from app.config import settings

if __name__ == "__main__":
    if settings.ai_mode != "mock" or settings.ai_live_authorized:
        raise RuntimeError("The test harness is MOCK-only.")
    settings.knowledge_policy_version = "v3"
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000)
