"""Backend tests for Piggy Feature 04: Budget Planner."""

from pathlib import Path
from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.modules.piggy.api.router import get_piggy_repository, get_piggy_service
from app.modules.piggy.repositories.sqlite_repo import PiggySQLiteRepository
from app.modules.piggy.services.dashboard_service import PiggyDashboardService

AUTH = {"Authorization": "Bearer dev-token"}
OTHER = {"Authorization": "Bearer dev-other-user"}


@pytest.fixture()
def budget_client(tmp_path: Path):
    db_file = str(tmp_path / "test_piggy_f4.sqlite3")
    repo = PiggySQLiteRepository(db_path=db_file)
    service = PiggyDashboardService(repository=repo)
    app.dependency_overrides[get_piggy_repository] = lambda: repo
    app.dependency_overrides[get_piggy_service] = lambda: service
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


def test_combined_budget_accounting_alerts_and_exclusions(budget_client: TestClient):
    # Create combined budget: Overall 10,000, Food 4,000, Transport 2,000
    r_bp = budget_client.post(
        "/api/v1/piggy/budget-plans",
        json={
            "name": "December Budget",
            "budget_type": "COMBINED",
            "period_type": "MONTHLY",
            "period_month": "2026-12",
            "start_date": "2026-12-01",
            "end_date": "2026-12-31",
            "overall_limit": "10000.00",
            "rollover_policy": "CARRY_UNUSED",
            "category_limits": [
                {"category": "Food & Dining", "limit_amount": "4000.00"},
                {"category": "Transportation", "limit_amount": "2000.00"},
            ],
        },
        headers=AUTH,
    )
    assert r_bp.status_code == 201
    bp_id = r_bp.json()["id"]

    # Record: Income 50,000 (excluded), Expense Food 3,600 (90% of Food), Simulated 5,000 (excluded)
    budget_client.post(
        "/api/v1/piggy/transactions",
        json={"title": "Salary", "amount": "50000.00", "transaction_type": "INCOME", "category": "Salary", "transaction_date": "2026-12-02"},
        headers=AUTH,
    )
    r_exp = budget_client.post(
        "/api/v1/piggy/transactions",
        json={"title": "Dinner", "amount": "3600.00", "transaction_type": "EXPENSE", "category": "Food & Dining", "transaction_date": "2026-12-05"},
        headers=AUTH,
    )
    exp_id = r_exp.json()["id"]
    budget_client.post(
        "/api/v1/piggy/transactions",
        json={"title": "Sim", "amount": "5000.00", "transaction_type": "EXPENSE", "category": "Shopping", "transaction_date": "2026-12-06", "is_simulated": True},
        headers=AUTH,
    )

    # Also contribute 2,000 to a jar (excluded) and confirm 1,500 purchase (included once!)
    r_jar = budget_client.post(
        "/api/v1/piggy/savings-jars",
        json={"name": "Shoes", "target_amount": "2000.00"},
        headers=AUTH,
    )
    jar_id = r_jar.json()["id"]
    budget_client.post(
        f"/api/v1/piggy/savings-jars/{jar_id}/contributions",
        json={"amount": "2000.00"},
        headers=AUTH,
    )
    budget_client.post(
        f"/api/v1/piggy/savings-jars/{jar_id}/purchase-confirmation",
        json={"purchase_amount": "1500.00", "purchase_date": "2026-12-10", "description": "Running Shoes", "category": "Shopping"},
        headers=AUTH,
    )

    # Verify budget summary: 3600 + 1500 = 5100.00 (51.00% of 10,000)
    plan = budget_client.get(f"/api/v1/piggy/budget-plans/{bp_id}?reference_date=2026-12-11", headers=AUTH).json()
    assert plan["actual_spending"] == "5100.00"
    assert plan["remaining_amount"] == "4900.00"
    assert plan["utilization_pct"] == "51.00"
    assert plan["transaction_count"] == 2

    food_cat = next(c for c in plan["category_summaries"] if c["category"] == "Food & Dining")
    assert food_cat["actual_spending"] == "3600.00"
    assert food_cat["status"] == "NEAR_LIMIT"

    # Alerts deduplicated on repeated reads
    alerts_before = len(plan["alerts"])
    assert alerts_before >= 3  # Overall 50%, Food 50%, 75%, 90%
    plan_again = budget_client.get(f"/api/v1/piggy/budget-plans/{bp_id}?reference_date=2026-12-11", headers=AUTH).json()
    assert len(plan_again["alerts"]) == alerts_before

    # Edit expense to Transportation -> Food drops to 0, Transportation becomes 3600 (EXCEEDED)
    budget_client.patch(
        f"/api/v1/piggy/transactions/{exp_id}",
        json={"category": "Transportation"},
        headers=AUTH,
    )
    plan_edited = budget_client.get(f"/api/v1/piggy/budget-plans/{bp_id}?reference_date=2026-12-11", headers=AUTH).json()
    food_after = next(c for c in plan_edited["category_summaries"] if c["category"] == "Food & Dining")
    trans_after = next(c for c in plan_edited["category_summaries"] if c["category"] == "Transportation")
    assert food_after["actual_spending"] == "0.00"
    assert trans_after["actual_spending"] == "3600.00"
    assert trans_after["status"] == "EXCEEDED"


def test_budget_lifecycle_finalize_rollover_and_isolation(budget_client: TestClient):
    # Invalid date range -> 422
    assert budget_client.post(
        "/api/v1/piggy/budget-plans",
        json={
            "name": "Bad",
            "budget_type": "OVERALL",
            "start_date": "2026-12-31",
            "end_date": "2026-12-01",
            "overall_limit": "5000.00",
        },
        headers=AUTH,
    ).status_code == 422

    r_bp = budget_client.post(
        "/api/v1/piggy/budget-plans",
        json={
            "name": "Simple Monthly",
            "budget_type": "OVERALL",
            "start_date": "2026-12-01",
            "end_date": "2026-12-31",
            "overall_limit": "5000.00",
            "rollover_policy": "CARRY_UNUSED",
        },
        headers=AUTH,
    )
    bp_id = r_bp.json()["id"]

    # Pause & Resume
    assert budget_client.post(f"/api/v1/piggy/budget-plans/{bp_id}/pause", headers=AUTH).json()["status"] == "PAUSED"
    assert budget_client.post(f"/api/v1/piggy/budget-plans/{bp_id}/resume", headers=AUTH).json()["status"] == "HEALTHY"

    # Finalize period -> rollover 5000.00, cannot finalize twice
    r_fin = budget_client.post(f"/api/v1/piggy/budget-plans/{bp_id}/finalize", headers=AUTH)
    assert r_fin.status_code == 200
    assert r_fin.json()["remaining_amount"] == "5000.00"
    assert budget_client.post(f"/api/v1/piggy/budget-plans/{bp_id}/finalize", headers=AUTH).status_code == 422

    # History preserved & user isolation
    assert len(budget_client.get(f"/api/v1/piggy/budget-plans/{bp_id}/history", headers=AUTH).json()) == 1
    assert budget_client.get(f"/api/v1/piggy/budget-plans/{bp_id}", headers=OTHER).status_code == 404
    assert budget_client.post(f"/api/v1/piggy/budget-plans/{bp_id}/archive", headers=AUTH).json()["status"] == "ARCHIVED"

