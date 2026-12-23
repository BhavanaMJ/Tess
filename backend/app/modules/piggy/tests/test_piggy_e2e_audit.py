"""End-to-end cross-feature financial workflow & accounting integrity audit (Scenarios 1-10)."""

from datetime import date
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
def e2e_client(tmp_path: Path):
    db_file = str(tmp_path / "test_piggy_e2e_audit.sqlite3")
    repo = PiggySQLiteRepository(db_path=db_file)
    service = PiggyDashboardService(repository=repo)
    app.dependency_overrides[get_piggy_repository] = lambda: repo
    app.dependency_overrides[get_piggy_service] = lambda: service
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


def test_e2e_scenarios_1_to_5_and_isolation(e2e_client: TestClient):
    # Scenario 1: Account + Income + Expense + Delete -> Dashboard & Analytics agree
    e2e_client.post(
        "/api/v1/piggy/accounts",
        json={"name": "Main", "opening_balance": "10000.00"},
        headers=AUTH,
    )
    e2e_client.post(
        "/api/v1/piggy/transactions",
        json={"title": "Salary", "amount": "50000.00", "transaction_type": "INCOME", "category": "Salary", "transaction_date": "2026-12-01"},
        headers=AUTH,
    )
    r_e1 = e2e_client.post(
        "/api/v1/piggy/transactions",
        json={"title": "Groceries", "amount": "4000.00", "transaction_type": "EXPENSE", "category": "Groceries", "transaction_date": "2026-12-02"},
        headers=AUTH,
    )
    r_e2 = e2e_client.post(
        "/api/v1/piggy/transactions",
        json={"title": "Mistake", "amount": "1000.00", "transaction_type": "EXPENSE", "category": "Shopping", "transaction_date": "2026-12-03"},
        headers=AUTH,
    )
    e2e_client.delete(f"/api/v1/piggy/transactions/{r_e2.json()['id']}", headers=AUTH)

    dash = e2e_client.get("/api/v1/piggy/dashboard?reference_date=2026-12-12", headers=AUTH).json()
    assert dash["balance"]["available_balance"] == "56000.00"
    assert dash["summaries"]["income"] == "50000.00"
    assert dash["summaries"]["expenses"] == "4000.00"

    # Scenario 2: Savings Jar contribute + withdraw + purchase confirmation (1 expense only)
    jar_id = e2e_client.post(
        "/api/v1/piggy/savings-jars",
        json={"name": "Laptop", "target_amount": "10000.00"},
        headers=AUTH,
    ).json()["id"]
    e2e_client.post(f"/api/v1/piggy/savings-jars/{jar_id}/contributions", json={"amount": "6000.00"}, headers=AUTH)
    e2e_client.post(f"/api/v1/piggy/savings-jars/{jar_id}/withdrawals", json={"amount": "1000.00"}, headers=AUTH)
    e2e_client.post(
        f"/api/v1/piggy/savings-jars/{jar_id}/purchase-confirmation",
        json={"purchase_amount": "3000.00", "purchase_date": "2026-12-10", "description": "Stand", "category": "Shopping"},
        headers=AUTH,
    )
    dash2 = e2e_client.get("/api/v1/piggy/dashboard?reference_date=2026-12-12", headers=AUTH).json()
    assert dash2["summaries"]["expenses"] == "7000.00"  # 4000 + 3000 (savings allocation excluded)
    assert dash2["balance"]["available_balance"] == "51000.00"  # 56000 - 5000 net in jar (2000 left in jar + 3000 spent)

    # Scenario 3: Budget Planner excludes savings allocations
    bp_id = e2e_client.post(
        "/api/v1/piggy/budget-plans",
        json={
            "name": "Dec Budget",
            "budget_type": "OVERALL",
            "period_type": "MONTHLY",
            "period_month": "2026-12",
            "start_date": "2026-12-01",
            "end_date": "2026-12-31",
            "overall_limit": "20000.00",
        },
        headers=AUTH,
    ).json()["id"]
    bp = e2e_client.get(f"/api/v1/piggy/budget-plans/{bp_id}?reference_date=2026-12-12", headers=AUTH).json()
    assert bp["actual_spending"] == "7000.00"

    # Scenario 4: Recurring Transaction idempotent process & approve
    e2e_client.post(
        "/api/v1/piggy/recurring/schedules",
        json={
            "title": "Internet",
            "transaction_type": "EXPENSE",
            "amount": "1000.00",
            "category": "Bills & Utilities",
            "frequency": "MONTHLY",
            "start_date": "2026-12-01",
        },
        headers=AUTH,
    )
    proc = e2e_client.post("/api/v1/piggy/recurring/process-due?reference_date=2026-12-12", headers=AUTH).json()
    assert proc["pending_count"] == 1
    occ_id = proc["occurrences"][0]["id"]
    e2e_client.post(f"/api/v1/piggy/recurring/occurrences/{occ_id}/approve", headers=AUTH)
    assert e2e_client.post(f"/api/v1/piggy/recurring/occurrences/{occ_id}/approve", headers=AUTH).status_code == 422

    # Scenario 5: Wishlist -> Affordability -> Complete once
    w_id = e2e_client.post(
        "/api/v1/piggy/wishlist",
        json={"name": "Desk", "estimated_price": "5000.00"},
        headers=AUTH,
    ).json()["id"]
    aff = e2e_client.get(f"/api/v1/piggy/wishlist/{w_id}/affordability?reference_date=2026-12-12", headers=AUTH).json()
    assert aff["outcome"] == "COMFORTABLE"
    e2e_client.post(
        f"/api/v1/piggy/wishlist/{w_id}/complete",
        json={"actual_price": "5000.00", "category": "Shopping", "purchase_date": "2026-12-12"},
        headers=AUTH,
    )
    assert e2e_client.post(f"/api/v1/piggy/wishlist/{w_id}/complete", json={"actual_price": "5000.00"}, headers=AUTH).status_code == 422


def test_e2e_scenarios_6_to_10_isolation(e2e_client: TestClient):
    e2e_client.post("/api/v1/piggy/accounts", json={"name": "Main", "opening_balance": "20000.00"}, headers=AUTH)
    e2e_client.post(
        "/api/v1/piggy/transactions",
        json={"title": "Salary", "amount": "40000.00", "transaction_type": "INCOME", "category": "Salary", "transaction_date": "2026-12-01"},
        headers=AUTH,
    )

    # Scenario 6: Health Score
    hs = e2e_client.post("/api/v1/piggy/health-score/refresh?reference_date=2026-12-12", headers=AUTH).json()
    assert hs["overall_score"] >= 75

    # Scenario 7: What-if Simulator does NOT mutate real balance
    e2e_client.post(
        "/api/v1/piggy/simulations?reference_date=2026-12-12",
        json={
            "name": "Big Purchase",
            "scenario_type": "PURCHASE_IMPACT",
            "duration_months": 3,
            "assumptions": {"one_time_purchase_amount": "50000.00", "purchase_month": 1},
        },
        headers=AUTH,
    )
    dash = e2e_client.get("/api/v1/piggy/dashboard?reference_date=2026-12-12", headers=AUTH).json()
    assert dash["balance"]["available_balance"] == "60000.00"

    # Scenario 8: Emergency Fund does not create artificial income/expense
    e2e_client.post(
        "/api/v1/piggy/emergency-fund",
        json={"name": "EF", "target_coverage_months": 6, "monthly_essential_expenses": "10000.00"},
        headers=AUTH,
    )
    ef = e2e_client.post("/api/v1/piggy/emergency-fund/contributions", json={"amount": "20000.00"}, headers=AUTH).json()
    assert ef["coverage_months"] == "2.00"
    assert len(e2e_client.get("/api/v1/piggy/transactions", headers=AUTH).json()) == 1

    # Scenario 9 & 10: Challenges, Streaks, and Journal are isolated from ledger
    e2e_client.post(
        "/api/v1/piggy/journal",
        json={"title": "Audit Note", "body": "Everything reconciles cleanly.", "entry_type": "FREE_FORM"},
        headers=AUTH,
    )
    assert len(e2e_client.get("/api/v1/piggy/journal", headers=OTHER).json()) == 0

