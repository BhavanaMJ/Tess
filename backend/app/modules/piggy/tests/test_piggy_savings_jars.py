"""Backend tests for Piggy Feature 03: Interactive Savings Jars."""

from pathlib import Path
from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.modules.piggy.api.router import get_piggy_repository, get_piggy_service
from app.modules.piggy.repositories.sqlite_repo import PiggySQLiteRepository
from app.modules.piggy.services.dashboard_service import PiggyDashboardService

AUTH_HEADERS = {"Authorization": "Bearer dev-token"}
OTHER_HEADERS = {"Authorization": "Bearer dev-other-user"}


@pytest.fixture()
def jar_client(tmp_path: Path):
    db_file = str(tmp_path / "test_piggy_f3.sqlite3")
    repo = PiggySQLiteRepository(db_path=db_file)
    service = PiggyDashboardService(repository=repo)
    app.dependency_overrides[get_piggy_repository] = lambda: repo
    app.dependency_overrides[get_piggy_service] = lambda: service
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


def test_jar_contributions_withdrawals_and_dashboard_accounting(jar_client: TestClient):
    # Seed primary account with 10,000
    assert jar_client.post(
        "/api/v1/piggy/accounts",
        json={"name": "Main", "opening_balance": "10000.00"},
        headers=AUTH_HEADERS,
    ).status_code == 201

    # Create jar with target 2,000
    r_jar = jar_client.post(
        "/api/v1/piggy/savings-jars",
        json={"name": "Headphones", "target_amount": "2000.00", "color_hex": "#F4A6B7"},
        headers=AUTH_HEADERS,
    )
    assert r_jar.status_code == 201
    jar_id = r_jar.json()["id"]

    # Contribute 500 with idempotency key
    r_c1 = jar_client.post(
        f"/api/v1/piggy/savings-jars/{jar_id}/contributions",
        json={"amount": "500.00", "note": "First save", "idempotency_key": "k1"},
        headers=AUTH_HEADERS,
    )
    assert r_c1.status_code == 200
    assert r_c1.json()["saved_amount"] == "500.00"
    assert r_c1.json()["progress_pct"] == "25.00"

    # Duplicate idempotency key must not double-count
    r_c1_dup = jar_client.post(
        f"/api/v1/piggy/savings-jars/{jar_id}/contributions",
        json={"amount": "500.00", "note": "First save", "idempotency_key": "k1"},
        headers=AUTH_HEADERS,
    )
    assert r_c1_dup.status_code == 200
    assert r_c1_dup.json()["saved_amount"] == "500.00"

    # Dashboard: available_balance = 9500.00, income = 0.00, expenses = 0.00
    dash = jar_client.get("/api/v1/piggy/dashboard", headers=AUTH_HEADERS).json()
    assert dash["balance"]["available_balance"] == "9500.00"
    assert dash["summaries"]["income"] == "0.00"
    assert dash["summaries"]["expenses"] == "0.00"

    # Withdraw 200 -> jar = 300, available = 9700, contribution history preserved
    r_w = jar_client.post(
        f"/api/v1/piggy/savings-jars/{jar_id}/withdrawals",
        json={"amount": "200.00", "note": "Need cash"},
        headers=AUTH_HEADERS,
    )
    assert r_w.status_code == 200
    assert r_w.json()["saved_amount"] == "300.00"

    dash2 = jar_client.get("/api/v1/piggy/dashboard", headers=AUTH_HEADERS).json()
    assert dash2["balance"]["available_balance"] == "9700.00"

    # Insufficient jar balance -> 422
    assert jar_client.post(
        f"/api/v1/piggy/savings-jars/{jar_id}/withdrawals",
        json={"amount": "500.00"},
        headers=AUTH_HEADERS,
    ).status_code == 422

    # Activity history has both CONTRIBUTION and WITHDRAWAL
    acts = jar_client.get(f"/api/v1/piggy/savings-jars/{jar_id}/activities", headers=AUTH_HEADERS).json()
    assert len(acts) == 2
    assert {a["activity_type"] for a in acts} == {"CONTRIBUTION", "WITHDRAWAL"}


def test_goal_reached_purchase_confirmation_and_reversal(jar_client: TestClient):
    r_jar = jar_client.post(
        "/api/v1/piggy/savings-jars",
        json={"name": "Camera", "target_amount": "1000.00"},
        headers=AUTH_HEADERS,
    )
    jar_id = r_jar.json()["id"]

    # Contribute 1000 -> GOAL_REACHED (not COMPLETED, no expense yet)
    r_c = jar_client.post(
        f"/api/v1/piggy/savings-jars/{jar_id}/contributions",
        json={"amount": "1000.00"},
        headers=AUTH_HEADERS,
    )
    assert r_c.status_code == 200
    assert r_c.json()["status"] == "GOAL_REACHED"

    # Progress & milestones
    prog = jar_client.get(f"/api/v1/piggy/savings-jars/{jar_id}/progress", headers=AUTH_HEADERS).json()
    assert all(m["reached"] for m in prog["milestones"])

    # Partial purchase confirmation (850 out of 1000 -> 150 leftover)
    r_buy = jar_client.post(
        f"/api/v1/piggy/savings-jars/{jar_id}/purchase-confirmation",
        json={
            "purchase_amount": "850.00",
            "purchase_date": "2026-12-11",
            "description": "Bought Camera",
            "category": "Shopping",
            "complete_jar": True,
            "idempotency_key": "buy_1",
        },
        headers=AUTH_HEADERS,
    )
    assert r_buy.status_code == 200
    assert r_buy.json()["remaining_amount"] == "150.00"
    assert r_buy.json()["jar"]["status"] == "COMPLETED"
    assert r_buy.json()["transaction"]["transaction_type"] == "EXPENSE"

    # Duplicate purchase request with same idempotency key does not create 2nd expense
    r_buy_dup = jar_client.post(
        f"/api/v1/piggy/savings-jars/{jar_id}/purchase-confirmation",
        json={
            "purchase_amount": "850.00",
            "purchase_date": "2026-12-11",
            "description": "Bought Camera",
            "category": "Shopping",
            "complete_jar": True,
            "idempotency_key": "buy_1",
        },
        headers=AUTH_HEADERS,
    )
    assert r_buy_dup.status_code == 200
    txs = jar_client.get("/api/v1/piggy/transactions?transaction_type=EXPENSE", headers=AUTH_HEADERS).json()
    assert len(txs) == 1


def test_pause_resume_archive_reversal_and_isolation(jar_client: TestClient):
    r_jar = jar_client.post(
        "/api/v1/piggy/savings-jars",
        json={"name": "Trip", "target_amount": "5000.00"},
        headers=AUTH_HEADERS,
    )
    jar_id = r_jar.json()["id"]

    # Pause blocks contribution
    assert jar_client.post(f"/api/v1/piggy/savings-jars/{jar_id}/pause", headers=AUTH_HEADERS).json()["status"] == "PAUSED"
    assert jar_client.post(
        f"/api/v1/piggy/savings-jars/{jar_id}/contributions",
        json={"amount": "100.00"},
        headers=AUTH_HEADERS,
    ).status_code == 422

    # Resume allows contribution
    assert jar_client.post(f"/api/v1/piggy/savings-jars/{jar_id}/resume", headers=AUTH_HEADERS).json()["status"] == "ACTIVE"
    jar_client.post(
        f"/api/v1/piggy/savings-jars/{jar_id}/contributions",
        json={"amount": "300.00"},
        headers=AUTH_HEADERS,
    )

    # Reverse contribution & prevent duplicate reversal
    acts = jar_client.get(f"/api/v1/piggy/savings-jars/{jar_id}/activities", headers=AUTH_HEADERS).json()
    act_id = acts[0]["id"]
    r_rev = jar_client.post(
        f"/api/v1/piggy/savings-jars/{jar_id}/activities/{act_id}/reverse",
        headers=AUTH_HEADERS,
    )
    assert r_rev.status_code == 200
    assert r_rev.json()["saved_amount"] == "0.00"
    assert jar_client.post(
        f"/api/v1/piggy/savings-jars/{jar_id}/activities/{act_id}/reverse",
        headers=AUTH_HEADERS,
    ).status_code == 422

    # User isolation
    assert jar_client.get(f"/api/v1/piggy/savings-jars/{jar_id}", headers=OTHER_HEADERS).status_code == 404
    assert jar_client.post(f"/api/v1/piggy/savings-jars/{jar_id}/archive", headers=AUTH_HEADERS).json()["status"] == "ARCHIVED"

