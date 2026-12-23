"""Do not let a developer's LIVE .env authorize dispatch during pytest."""
import os

os.environ["PPAASS_AI_MODE"] = "mock"
os.environ["PPAASS_AI_LIVE_AUTHORIZED"] = "false"
os.environ["PPAASS_OPENAI_API_KEY"] = "offline-test-only"
