"""Process-local budget for an isolated automated LIVE test backend."""
from threading import Lock

from app.ai.gateway import AIError


class TestRequestBudget:
    __test__ = False

    def __init__(self, limit: int):
        if type(limit) is not int or limit < 1:
            raise ValueError("A positive request limit is required.")
        self.limit = limit
        self.used = 0
        self.stopped = False
        self._lock = Lock()

    def reserve(self):
        with self._lock:
            if self.stopped:
                raise AIError("AI_TEST_STOPPED", "Automated LIVE test stopped.")
            if self.used >= self.limit:
                raise AIError("AI_TEST_BUDGET_EXHAUSTED", "Automated LIVE test budget exhausted.")
            self.used += 1

    def stop(self):
        with self._lock:
            self.stopped = True

    def snapshot(self):
        with self._lock:
            return {"limit": self.limit, "used": self.used, "stopped": self.stopped}
