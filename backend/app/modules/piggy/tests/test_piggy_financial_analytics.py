"""Backend tests for Piggy Feature 06: Financial Analytics."""

import csv
import io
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
def analytics_client(tmp_path: Path):
    db_file = str(tmp_path / "test_piggy_f6.sqlite3")
    repo = PiggySQLiteRepository(db_path=db_file)
    service = PiggyDashboardService(repository=repo)
    app.dependency_overrides[get_piggy_repository] = lambda: repo
    app.dependency_overrides[get_piggy_service] = lambda: service
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


def test_analytics_overview_accounting_and_export(analytics_client: TestClient):
    # Zero-income state: savings_rate must be None (not infinity)
    ov_empty = analytics_client.get(
        "/api/v1/piggy/analytics/overview?period=this_month&reference_date=2026-12-12",
        headers=AUTH,
    ).json()
    assert ov_empty["summary"]["savings_rate"] is None

    # Seed income, expense, simulated, transfer, and jar purchase
    analytics_client.post(
        "/api/v1/piggy/transactions",
        json={"title": "Salary", "amount": "100000.00", "transaction_type": "INCOME", "category": "Salary", "transaction_date": "2026-12-01"},
        headers=AUTH,
    )
    analytics_client.post(
        "/api/v1/piggy/transactions",
        json={"title": "Dinner", "amount": "4000.00", "transaction_type": "EXPENSE", "category": "Food & Dining", "subcategory": "Dining Out", "transaction_date": "2026-12-05"},
        headers=AUTH,
    )
    analytics_client.post(
        "/api/v1/piggy/transactions",
        json={"title": "Sim", "amount": "50000.00", "transaction_type": "EXPENSE", "category": "Shopping", "transaction_date": "2026-12-06", "is_simulated": True},
        headers=AUTH,
    )
    analytics_client.post(
        "/api/v1/piggy/transactions",
        json={"title": "Transfer", "amount": "10000.00", "transaction_type": "INTERNAL_TRANSFER", "category": "Transfer", "transaction_date": "2026-12-07"},
        headers=AUTH,
    )

    ov = analytics_client.get(
        "/api/v1/piggy/analytics/overview?period=this_month&reference_date=2026-12-12",
        headers=AUTH,
    ).json()
    assert ov["aggregation"] == "daily"
    assert ov["summary"]["total_income"] == "100000.00"
    assert ov["summary"]["total_expenses"] == "4000.00"
    assert ov["summary"]["net_savings"] == "96000.00"
    assert ov["summary"]["savings_rate"] == "96.00"
    assert ov["categories"][0]["category"] == "Food & Dining"
    assert ov["subcategories"][0]["subcategory"] == "Dining Out"

    # CSV export
    r_csv = analytics_client.get(
        "/api/v1/piggy/analytics/export?period=this_month&reference_date=2026-12-12",
        headers=AUTH,
    )
    assert r_csv.status_code == 200
    rows = list(csv.reader(io.StringIO(r_csv.text)))
    assert rows[0][1] == "Piggy Financial Analytics"

    # User isolation
    ov_other = analytics_client.get(
        "/api/v1/piggy/analytics/overview?period=this_month&reference_date=2026-12-12",
        headers=OTHER,
    ).json()
    assert ov_other["summary"]["total_income"] == "0.00"

    # Invalid custom date range -> 422
    assert analytics_client.get(
        "/api/v1/piggy/analytics/overview?period=custom&start_date=2026-12-31&end_date=2026-12-01",
        headers=AUTH,
    ).status_code == 422

