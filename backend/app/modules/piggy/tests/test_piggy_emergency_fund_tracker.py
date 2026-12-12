"""Backend tests for Piggy Feature 15: Emergency Fund Tracker."""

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
def ef_client(tmp_path: Path):
    db_file = str(tmp_path / "test_piggy_f15.sqlite3")
    repo = PiggySQLiteRepository(db_path=db_file)
    service = PiggyDashboardService(repository=repo)
    app.dependency_overrides[get_piggy_repository] = lambda: repo
    app.dependency_overrides[get_piggy_service] = lambda: service
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


def test_emergency_fund_setup_contributions_withdrawals_reversals_and_isolation(ef_client: TestClient):
    # Unconfigured state
    r0 = ef_client.get("/api/v1/piggy/emergency-fund", headers=AUTH)
    assert r0.status_code == 200
    assert r0.json()["is_configured"] is False

    # Setup 6 months * 10,000 = 60,000 target
    r_setup = ef_client.post(
        "/api/v1/piggy/emergency-fund",
        json={
            "name": "Family Emergency Reserve",
            "target_coverage_months": 6,
            "monthly_essential_expenses": "10000.00",
        },
        headers=AUTH,
    )
    assert r_setup.status_code == 200
    assert r_setup.json()["target_amount"] == "60000.00"
    assert r_setup.json()["coverage_months"] == "0.00"

    # Contribute 30,000 -> 3.00 months coverage, 50.00%
    r_c = ef_client.post(
        "/api/v1/piggy/emergency-fund/contributions",
        json={"amount": "30000.00", "notes": "Initial reserve"},
        headers=AUTH,
    )
    assert r_c.status_code == 200
    assert r_c.json()["current_balance"] == "30000.00"
    assert r_c.json()["coverage_months"] == "3.00"
    assert r_c.json()["progress_pct"] == "50.00"

    # Withdraw > balance -> 422
    assert (
        ef_client.post(
            "/api/v1/piggy/emergency-fund/withdrawals",
            json={"amount": "40000.00", "reason": "Medical emergency"},
            headers=AUTH,
        ).status_code
        == 422
    )

    # Valid withdrawal 10,000 -> 20,000 balance, 2.00 months coverage
    r_w = ef_client.post(
        "/api/v1/piggy/emergency-fund/withdrawals",
        json={"amount": "10000.00", "reason": "Medical emergency"},
        headers=AUTH,
    )
    assert r_w.status_code == 200
    assert r_w.json()["current_balance"] == "20000.00"
    assert r_w.json()["coverage_months"] == "2.00"
    w_id = r_w.json()["recent_activities"][0]["id"]

    # Reverse withdrawal -> restored to 30,000
    r_rev = ef_client.post(
        f"/api/v1/piggy/emergency-fund/activities/{w_id}/reverse",
        headers=AUTH,
    )
    assert r_rev.status_code == 200
    assert r_rev.json()["current_balance"] == "30000.00"

    # Duplicate reversal -> 422
    assert (
        ef_client.post(
            f"/api/v1/piggy/emergency-fund/activities/{w_id}/reverse",
            headers=AUTH,
        ).status_code
        == 422
    )

    # No artificial income/expense created
    assert len(ef_client.get("/api/v1/piggy/transactions", headers=AUTH).json()) == 0

    # User isolation
    assert ef_client.get("/api/v1/piggy/emergency-fund", headers=OTHER).json()["is_configured"] is False

