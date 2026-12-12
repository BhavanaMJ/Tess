"""Backend tests for Piggy Feature 14: Purchase Affordability Checker."""

from pathlib import Path
from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.modules.piggy.api.router import get_piggy_repository, get_piggy_service
from app.modules.piggy.repositories.sqlite_repo import PiggySQLiteRepository
from app.modules.piggy.services.dashboard_service import PiggyDashboardService

AUTH = {"Authorization": "Bearer dev-token"}


@pytest.fixture()
def aff_client(tmp_path: Path):
    db_file = str(tmp_path / "test_piggy_f14.sqlite3")
    repo = PiggySQLiteRepository(db_path=db_file)
    service = PiggyDashboardService(repository=repo)
    app.dependency_overrides[get_piggy_repository] = lambda: repo
    app.dependency_overrides[get_piggy_service] = lambda: service
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


def test_affordability_assess_compare_and_commitments(aff_client: TestClient):
    # Insufficient data before accounts
    r0 = aff_client.post(
        "/api/v1/piggy/affordability/assess?reference_date=2026-12-12",
        json={"purchase_name": "Phone", "purchase_price": "20000.00"},
        headers=AUTH,
    )
    assert r0.status_code == 200
    assert r0.json()["outcome"] == "INSUFFICIENT_DATA"

    # Setup 25,000 balance + 5,000 unpaid bill -> 20,000 net available
    aff_client.post(
        "/api/v1/piggy/accounts",
        json={"name": "Main", "opening_balance": "25000.00"},
        headers=AUTH,
    )
    aff_client.post(
        "/api/v1/piggy/bills",
        json={"name": "Electricity", "amount": "5000.00", "due_date": "2026-12-20"},
        headers=AUTH,
    )

    # 10,000 purchase -> 10,000 remaining (>= 20% of 10,000) -> COMFORTABLE
    r1 = aff_client.post(
        "/api/v1/piggy/affordability/assess?reference_date=2026-12-12",
        json={"purchase_name": "Chair", "purchase_price": "10000.00"},
        headers=AUTH,
    )
    assert r1.status_code == 200
    assert r1.json()["outcome"] == "COMFORTABLE"
    assert r1.json()["remaining_projected_balance"] == "10000.00"

    # Compare 25,000 immediate (NOT_RECOMMENDED) vs 5-month installment (COMFORTABLE)
    r_cmp = aff_client.post(
        "/api/v1/piggy/affordability/compare?reference_date=2026-12-12",
        json={
            "scenario_a": {"purchase_name": "Laptop", "purchase_price": "25000.00", "installment_months": 1},
            "scenario_b": {"purchase_name": "Laptop", "purchase_price": "25000.00", "installment_months": 5},
        },
        headers=AUTH,
    )
    assert r_cmp.status_code == 200
    assert r_cmp.json()["scenario_a"]["outcome"] == "NOT_RECOMMENDED"
    assert r_cmp.json()["scenario_b"]["outcome"] == "COMFORTABLE"
    assert r_cmp.json()["projected_balance_diff_b_minus_a"] == "20000.00"
