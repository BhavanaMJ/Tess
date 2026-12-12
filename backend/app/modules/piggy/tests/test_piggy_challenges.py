"""Backend tests for Piggy Feature 10: Challenges."""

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
def ch_client(tmp_path: Path):
    db_file = str(tmp_path / "test_piggy_f10.sqlite3")
    repo = PiggySQLiteRepository(db_path=db_file)
    service = PiggyDashboardService(repository=repo)
    app.dependency_overrides[get_piggy_repository] = lambda: repo
    app.dependency_overrides[get_piggy_service] = lambda: service
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


def test_challenges_catalog_lifecycle_milestones_and_isolation(ch_client: TestClient):
    cat = ch_client.get("/api/v1/piggy/challenges/catalog", headers=AUTH)
    assert cat.status_code == 200
    assert len(cat.json()) >= 3

    # Setup account + jar
    ch_client.post(
        "/api/v1/piggy/accounts",
        json={"name": "Main", "opening_balance": "10000.00"},
        headers=AUTH,
    )
    r_jar = ch_client.post(
        "/api/v1/piggy/savings-jars",
        json={"name": "Emergency", "target_amount": "10000.00"},
        headers=AUTH,
    )
    jar_id = r_jar.json()["id"]

    # Create SAVINGS_TARGET challenge linked to jar
    r_ch = ch_client.post(
        "/api/v1/piggy/challenges",
        json={
            "template_key": "save_5k_30d",
            "title": "₹5,000 in 30 Days",
            "challenge_type": "SAVINGS_TARGET",
            "target_amount": "5000.00",
            "linked_jar_id": jar_id,
            "start_date": "2026-12-01",
            "end_date": "2026-12-31",
        },
        headers=AUTH,
    )
    assert r_ch.status_code == 201
    ch_id = r_ch.json()["id"]

    # Duplicate active template -> 422
    assert (
        ch_client.post(
            "/api/v1/piggy/challenges",
            json={
                "template_key": "save_5k_30d",
                "title": "Duplicate",
                "challenge_type": "SAVINGS_TARGET",
                "target_amount": "5000.00",
                "start_date": "2026-12-01",
                "end_date": "2026-12-31",
            },
            headers=AUTH,
        ).status_code
        == 422
    )

    # Contribute 2,500 -> 50% progress, milestones 25 and 50
    ch_client.post(
        f"/api/v1/piggy/savings-jars/{jar_id}/contributions",
        json={"amount": "2500.00"},
        headers=AUTH,
    )
    g1 = ch_client.get(f"/api/v1/piggy/challenges/{ch_id}?reference_date=2026-12-12", headers=AUTH).json()
    assert g1["current_value"] == "2500.00"
    assert g1["progress_pct"] == "50.00"
    assert [m["milestone_pct"] for m in g1["milestones"]] == [25, 50]

    # Pause -> Resume -> Complete via another 2,500 contribution
    assert ch_client.post(f"/api/v1/piggy/challenges/{ch_id}/pause", headers=AUTH).json()["status"] == "PAUSED"
    assert ch_client.post(f"/api/v1/piggy/challenges/{ch_id}/resume", headers=AUTH).json()["status"] == "ACTIVE"

    ch_client.post(
        f"/api/v1/piggy/savings-jars/{jar_id}/contributions",
        json={"amount": "2500.00"},
        headers=AUTH,
    )
    g2 = ch_client.get(f"/api/v1/piggy/challenges/{ch_id}?reference_date=2026-12-12", headers=AUTH).json()
    assert g2["status"] == "COMPLETED"
    assert g2["progress_pct"] == "100.00"
    assert [m["milestone_pct"] for m in g2["milestones"]] == [25, 50, 75, 100]

    # Cannot abandon completed challenge -> 422
    assert ch_client.post(f"/api/v1/piggy/challenges/{ch_id}/abandon", headers=AUTH).status_code == 422

    # User isolation
    assert ch_client.get(f"/api/v1/piggy/challenges/{ch_id}", headers=OTHER).status_code == 404


def test_no_spend_and_category_spending_exclusions(ch_client: TestClient):
    r_ns = ch_client.post(
        "/api/v1/piggy/challenges",
        json={
            "title": "No-Spend Weekend",
            "challenge_type": "NO_SPEND",
            "target_amount": "0.00",
            "excluded_categories": ["Groceries"],
            "start_date": "2026-12-10",
            "end_date": "2026-12-12",
        },
        headers=AUTH,
    )
    ns_id = r_ns.json()["id"]

    # Simulated & excluded Groceries should NOT fail no-spend
    ch_client.post(
        "/api/v1/piggy/transactions",
        json={"title": "Milk", "amount": "200.00", "transaction_type": "EXPENSE", "category": "Groceries", "transaction_date": "2026-12-11"},
        headers=AUTH,
    )
    ch_client.post(
        "/api/v1/piggy/transactions",
        json={"title": "Sim", "amount": "999.00", "transaction_type": "EXPENSE", "category": "Shopping", "transaction_date": "2026-12-11", "is_simulated": True},
        headers=AUTH,
    )
    g_ns = ch_client.get(f"/api/v1/piggy/challenges/{ns_id}?reference_date=2026-12-13", headers=AUTH).json()
    assert g_ns["current_value"] == "0.00"
    assert g_ns["status"] == "COMPLETED"

