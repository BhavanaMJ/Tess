"""Backend tests for Piggy Feature 13: What-if Simulator."""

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
def sim_client(tmp_path: Path):
    db_file = str(tmp_path / "test_piggy_f13.sqlite3")
    repo = PiggySQLiteRepository(db_path=db_file)
    service = PiggyDashboardService(repository=repo)
    app.dependency_overrides[get_piggy_repository] = lambda: repo
    app.dependency_overrides[get_piggy_service] = lambda: service
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


def test_simulator_projections_isolation_compare_and_security(sim_client: TestClient):
    # Setup baseline: 20,000 balance, 50,000 income, 20,000 expenses -> +30,000/mo surplus
    sim_client.post(
        "/api/v1/piggy/accounts",
        json={"name": "Main", "opening_balance": "20000.00"},
        headers=AUTH,
    )
    sim_client.post(
        "/api/v1/piggy/transactions",
        json={"title": "Salary", "amount": "50000.00", "transaction_type": "INCOME", "category": "Salary", "transaction_date": "2026-12-01"},
        headers=AUTH,
    )
    sim_client.post(
        "/api/v1/piggy/transactions",
        json={"title": "Rent", "amount": "20000.00", "transaction_type": "EXPENSE", "category": "Rent", "transaction_date": "2026-12-02"},
        headers=AUTH,
    )

    # Preview without saving
    r_prev = sim_client.post(
        "/api/v1/piggy/simulations/preview?reference_date=2026-12-12",
        json={
            "name": "Quick Preview",
            "scenario_type": "SAVINGS_PROJECTION",
            "duration_months": 3,
            "assumptions": {
                "monthly_savings_contribution": "10000.00",
                "target_amount": "25000.00",
            },
        },
        headers=AUTH,
    )
    assert r_prev.status_code == 200
    assert r_prev.json()["is_hypothetical"] is True
    assert r_prev.json()["months_to_target"] == 3
    assert r_prev.json()["projected_total_savings"] == "30000.00"

    # Save Scenario A (Combined with one-time purchase) & Scenario B (Income boost)
    r_a = sim_client.post(
        "/api/v1/piggy/simulations?reference_date=2026-12-12",
        json={
            "name": "Buy Laptop",
            "scenario_type": "PURCHASE_IMPACT",
            "duration_months": 3,
            "assumptions": {"one_time_purchase_amount": "50000.00", "purchase_month": 1},
        },
        headers=AUTH,
    )
    assert r_a.status_code == 201
    sim_a_id = r_a.json()["id"]

    r_b = sim_client.post(
        "/api/v1/piggy/simulations?reference_date=2026-12-12",
        json={
            "name": "Freelance Boost",
            "scenario_type": "INCOME_CHANGE",
            "duration_months": 3,
            "assumptions": {"monthly_income_delta": "15000.00", "monthly_savings_contribution": "5000.00"},
        },
        headers=AUTH,
    )
    assert r_b.status_code == 201
    sim_b_id = r_b.json()["id"]

    # Compare A vs B
    r_cmp = sim_client.post(
        "/api/v1/piggy/simulations/compare",
        json={"scenario_a_id": sim_a_id, "scenario_b_id": sim_b_id},
        headers=AUTH,
    )
    assert r_cmp.status_code == 200
    assert r_cmp.json()["total_savings_diff_b_minus_a"] == "15000.00"

    # Isolation check: real ledger & dashboard untouched
    dash = sim_client.get("/api/v1/piggy/dashboard?reference_date=2026-12-12", headers=AUTH).json()
    assert dash["balance"]["available_balance"] == "50000.00"
    assert len(sim_client.get("/api/v1/piggy/transactions", headers=AUTH).json()) == 2

    # User isolation
    assert sim_client.get(f"/api/v1/piggy/simulations/{sim_a_id}", headers=OTHER).status_code == 404
    assert sim_client.delete(f"/api/v1/piggy/simulations/{sim_a_id}", headers=OTHER).status_code == 404

