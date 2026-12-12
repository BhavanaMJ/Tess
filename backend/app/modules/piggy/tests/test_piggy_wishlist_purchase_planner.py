"""Backend tests for Piggy Feature 09: Wishlist & Purchase Planner."""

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
def wl_client(tmp_path: Path):
    db_file = str(tmp_path / "test_piggy_f9.sqlite3")
    repo = PiggySQLiteRepository(db_path=db_file)
    service = PiggyDashboardService(repository=repo)
    app.dependency_overrides[get_piggy_repository] = lambda: repo
    app.dependency_overrides[get_piggy_service] = lambda: service
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


def test_wishlist_crud_validation_and_isolation(wl_client: TestClient):
    # Invalid URL scheme -> 422
    r_bad_url = wl_client.post(
        "/api/v1/piggy/wishlist",
        json={"name": "Laptop", "estimated_price": "80000.00", "product_url": "javascript:alert(1)"},
        headers=AUTH,
    )
    assert r_bad_url.status_code == 422

    # Invalid price -> 422
    r_bad_price = wl_client.post(
        "/api/v1/piggy/wishlist",
        json={"name": "Laptop", "estimated_price": "0.00"},
        headers=AUTH,
    )
    assert r_bad_price.status_code == 422

    # Create valid item
    r_create = wl_client.post(
        "/api/v1/piggy/wishlist",
        json={
            "name": "Noise Cancelling Headphones",
            "estimated_price": "15000.00",
            "category": "Shopping",
            "priority": "HIGH",
            "product_url": "https://example.com/headphones",
            "desired_purchase_date": "2026-12-25",
        },
        headers=AUTH,
    )
    assert r_create.status_code == 201
    item_id = r_create.json()["id"]
    assert r_create.json()["status"] == "WISHLIST"

    # Search & filter
    assert len(wl_client.get("/api/v1/piggy/wishlist?search=Headphones", headers=AUTH).json()) == 1
    assert len(wl_client.get("/api/v1/piggy/wishlist?priority=LOW", headers=AUTH).json()) == 0

    # User isolation
    assert wl_client.get(f"/api/v1/piggy/wishlist/{item_id}", headers=OTHER).status_code == 404
    assert wl_client.delete(f"/api/v1/piggy/wishlist/{item_id}", headers=OTHER).status_code == 404


def test_purchase_plan_affordability_and_atomic_completion(wl_client: TestClient):
    # Insufficient data before accounts
    r_w0 = wl_client.post(
        "/api/v1/piggy/wishlist",
        json={"name": "Desk Lamp", "estimated_price": "2000.00"},
        headers=AUTH,
    )
    w0_id = r_w0.json()["id"]
    aff0 = wl_client.get(f"/api/v1/piggy/wishlist/{w0_id}/affordability", headers=AUTH).json()
    assert aff0["outcome"] == "INSUFFICIENT_DATA"

    # Create account with 20,000
    wl_client.post(
        "/api/v1/piggy/accounts",
        json={"name": "Main", "opening_balance": "20000.00"},
        headers=AUTH,
    )
    # Create Savings Jar & contribute 5,000 (available becomes 15,000, jar is 5,000)
    r_jar = wl_client.post(
        "/api/v1/piggy/savings-jars",
        json={"name": "Gadget Fund", "target_amount": "15000.00"},
        headers=AUTH,
    )
    jar_id = r_jar.json()["id"]
    wl_client.post(
        f"/api/v1/piggy/savings-jars/{jar_id}/contributions",
        json={"amount": "5000.00"},
        headers=AUTH,
    )

    # Create Purchase Plan linked to jar
    r_plan = wl_client.post(
        "/api/v1/piggy/purchases/plans",
        json={
            "wishlist_item_id": w0_id,
            "target_amount": "2000.00",
            "planned_date": "2026-12-20",
            "linked_jar_id": jar_id,
        },
        headers=AUTH,
    )
    assert r_plan.status_code == 201
    plan_id = r_plan.json()["id"]
    assert r_plan.json()["jar_saved_amount"] == "5000.00"
    assert r_plan.json()["progress_pct"] == "100.00"

    # Pause & resume plan
    assert wl_client.post(f"/api/v1/piggy/purchases/plans/{plan_id}/pause", headers=AUTH).json()["status"] == "PAUSED"
    assert wl_client.post(f"/api/v1/piggy/purchases/plans/{plan_id}/resume", headers=AUTH).json()["status"] == "ACTIVE"

    # Affordability: 15,000 available + 5,000 jar - 2,000 = 18,000 -> COMFORTABLE
    aff1 = wl_client.get(
        f"/api/v1/piggy/wishlist/{w0_id}/affordability?linked_jar_id={jar_id}",
        headers=AUTH,
    ).json()
    assert aff1["outcome"] == "COMFORTABLE"

    # Complete purchase -> creates exactly 1 EXPENSE in piggy_transactions
    r_comp = wl_client.post(
        f"/api/v1/piggy/wishlist/{w0_id}/complete",
        json={"actual_price": "1850.00", "category": "Shopping", "purchase_date": "2026-12-12", "plan_id": plan_id},
        headers=AUTH,
    )
    assert r_comp.status_code == 200
    assert r_comp.json()["status"] == "PURCHASED"
    assert r_comp.json()["actual_price"] == "1850.00"
    assert r_comp.json()["linked_transaction_id"] is not None

    # Duplicate completion -> 422
    assert wl_client.post(
        f"/api/v1/piggy/wishlist/{w0_id}/complete",
        json={"actual_price": "1850.00", "category": "Shopping"},
        headers=AUTH,
    ).status_code == 422

    # Cannot delete purchased item -> 422
    assert wl_client.delete(f"/api/v1/piggy/wishlist/{w0_id}", headers=AUTH).status_code == 422

    # Ledger has exactly 1 EXPENSE of 1850.00
    txs = [t for t in wl_client.get("/api/v1/piggy/transactions", headers=AUTH).json() if t["transaction_type"] == "EXPENSE"]
    assert len(txs) == 1
    assert txs[0]["amount"] == "1850.00"
