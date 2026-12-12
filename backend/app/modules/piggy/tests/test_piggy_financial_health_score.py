"""Backend tests for Piggy Feature 12: Financial Health Score."""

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
def hs_client(tmp_path: Path):
    db_file = str(tmp_path / "test_piggy_f12.sqlite3")
    repo = PiggySQLiteRepository(db_path=db_file)
    service = PiggyDashboardService(repository=repo)
    app.dependency_overrides[get_piggy_repository] = lambda: repo
    app.dependency_overrides[get_piggy_service] = lambda: service
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


def test_health_score_insufficient_provisional_complete_and_isolation(hs_client: TestClient):
    # 1. Insufficient data
    r0 = hs_client.get("/api/v1/piggy/health-score?reference_date=2026-12-12", headers=AUTH)
    assert r0.status_code == 200
    assert r0.json()["band"] == "Insufficient Data"
    assert r0.json()["is_provisional"] is True
    assert r0.json()["data_coverage_pct"] == 0

    # 2. Partial data (account + income + expense, no budget) -> provisional score
    hs_client.post(
        "/api/v1/piggy/accounts",
        json={"name": "Main", "opening_balance": "20000.00"},
        headers=AUTH,
    )
    hs_client.post(
        "/api/v1/piggy/transactions",
        json={"title": "Salary", "amount": "50000.00", "transaction_type": "INCOME", "category": "Salary", "transaction_date": "2026-12-01"},
        headers=AUTH,
    )
    hs_client.post(
        "/api/v1/piggy/transactions",
        json={"title": "Rent", "amount": "10000.00", "transaction_type": "EXPENSE", "category": "Rent", "transaction_date": "2026-12-02"},
        headers=AUTH,
    )
    r1 = hs_client.post("/api/v1/piggy/health-score/refresh?reference_date=2026-12-12", headers=AUTH)
    assert r1.status_code == 200
    assert r1.json()["is_provisional"] is True
    assert r1.json()["data_coverage_pct"] == 80
    assert r1.json()["overall_score"] >= 75

    # 3. Add active budget -> 100% coverage, complete score
    hs_client.post(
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
    )
    r2 = hs_client.post("/api/v1/piggy/health-score/refresh?reference_date=2026-12-12", headers=AUTH)
    assert r2.status_code == 200
    assert r2.json()["is_provisional"] is False
    assert r2.json()["data_coverage_pct"] == 100

    # History deduplicated for same period + formula_version
    hist = hs_client.get("/api/v1/piggy/health-score/history", headers=AUTH).json()
    assert len(hist) == 1
    assert hist[0]["formula_version"] == "v1.0"

    # User isolation
    other_hist = hs_client.get("/api/v1/piggy/health-score/history", headers=OTHER).json()
    assert len(other_hist) == 0

