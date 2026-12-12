"""Backend tests for Piggy Feature 08: Financial Intelligence."""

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
def intel_client(tmp_path: Path):
    db_file = str(tmp_path / "test_piggy_f8.sqlite3")
    repo = PiggySQLiteRepository(db_path=db_file)
    service = PiggyDashboardService(repository=repo)
    app.dependency_overrides[get_piggy_repository] = lambda: repo
    app.dependency_overrides[get_piggy_service] = lambda: service
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


def test_insufficient_data_state(intel_client: TestClient):
    res = intel_client.get("/api/v1/piggy/intelligence/overview?reference_date=2026-12-12", headers=AUTH)
    assert res.status_code == 200
    body = res.json()
    assert body["has_sufficient_data"] is False
    assert body["insufficient_data_message"] is not None
    assert body["total_active_insights"] == 0


def test_intelligence_rules_dismissal_dedup_and_isolation(intel_client: TestClient):
    intel_client.post(
        "/api/v1/piggy/accounts",
        json={"name": "Main", "opening_balance": "10000.00"},
        headers=AUTH,
    )
    # Income 50,000
    intel_client.post(
        "/api/v1/piggy/transactions",
        json={
            "title": "Salary",
            "amount": "50000.00",
            "transaction_type": "INCOME",
            "category": "Salary",
            "transaction_date": "2026-12-01",
        },
        headers=AUTH,
    )
    # 3 normal Food expenses + 1 unusually large Food expense
    for i, amt in enumerate(["200.00", "250.00", "300.00", "5000.00"], start=1):
        intel_client.post(
            "/api/v1/piggy/transactions",
            json={
                "title": f"Food {i}",
                "amount": amt,
                "transaction_type": "EXPENSE",
                "category": "Food & Dining",
                "transaction_date": f"2026-12-0{i+1}",
            },
            headers=AUTH,
        )

    # Refresh insights
    r_ref = intel_client.post("/api/v1/piggy/intelligence/insights/refresh?reference_date=2026-12-12", headers=AUTH)
    assert r_ref.status_code == 200
    data = r_ref.json()
    assert data["has_sufficient_data"] is True
    types = {i["insight_type"] for i in data["insights"]}
    assert "SPENDING_CONCENTRATION" in types
    assert "UNUSUAL_EXPENSE" in types
    assert "HEALTHY_SAVINGS_RATE" in types

    first_id = data["insights"][0]["id"]

    # Mark read
    r_read = intel_client.post(f"/api/v1/piggy/intelligence/insights/{first_id}/read", headers=AUTH)
    assert r_read.status_code == 200
    assert r_read.json()["is_read"] is True

    # Explain (AI fallback when Ollama not running)
    r_exp = intel_client.post(f"/api/v1/piggy/intelligence/insights/{first_id}/explain", headers=AUTH)
    assert r_exp.status_code == 200
    assert r_exp.json()["insight_id"] == first_id
    assert len(r_exp.json()["explanation"]) > 0

    # Dismiss and verify it does not reappear on refresh
    r_dis = intel_client.post(f"/api/v1/piggy/intelligence/insights/{first_id}/dismiss", headers=AUTH)
    assert r_dis.status_code == 200
    assert r_dis.json()["status"] == "DISMISSED"

    r_ref2 = intel_client.post("/api/v1/piggy/intelligence/insights/refresh?reference_date=2026-12-12", headers=AUTH)
    assert all(i["id"] != first_id for i in r_ref2.json()["insights"])

    # User isolation: OTHER user cannot access or dismiss AUTH's insight
    assert intel_client.get(f"/api/v1/piggy/intelligence/insights/{first_id}", headers=OTHER).status_code == 404
    assert intel_client.post(f"/api/v1/piggy/intelligence/insights/{first_id}/dismiss", headers=OTHER).status_code == 404

