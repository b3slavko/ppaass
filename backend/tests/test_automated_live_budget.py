import pytest
from concurrent.futures import ThreadPoolExecutor

from app.ai.gateway import AIError
from app.ai.test_budget import TestRequestBudget


def test_budget_boundary():
    budget = TestRequestBudget(12)
    for _ in range(12):
        budget.reserve()
    with pytest.raises(AIError, match="budget exhausted"):
        budget.reserve()
    assert budget.used == 12


@pytest.mark.parametrize("limit", [0, -1, True, 1.5])
def test_invalid_limit(limit):
    with pytest.raises(ValueError):
        TestRequestBudget(limit)


def test_unknown_outcome_stops_budget():
    budget = TestRequestBudget(12)
    budget.reserve()
    budget.stop()
    with pytest.raises(AIError, match="test stopped"):
        budget.reserve()
    assert budget.used == 1


def test_concurrent_reservations():
    budget = TestRequestBudget(3)

    def reserve(_):
        try:
            budget.reserve()
            return True
        except AIError:
            return False

    with ThreadPoolExecutor(max_workers=8) as pool:
        assert sum(pool.map(reserve, range(20))) == 3
