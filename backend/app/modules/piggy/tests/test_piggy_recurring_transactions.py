"""Backend tests for Piggy Feature 07: Recurring Transactions."""

from datetime import date
from pathlib import Path
from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.modules.piggy.api.router import get_piggy_repository, get_piggy_service
from app.modules.piggy.domain.calculations import compute_next_occurrence
from app.modules.piggy.repositories.sqlite_repo import PiggySQLiteRepository
from app.modules.piggy.services.dashboard_service import PiggyDashboardService

AUTH = {"Authorization": "Bearer dev-token"}
OTHER = {"Authorization": "Bearer dev-other-user"}


@pytest.fixture()
def rec_client(tmp_path: Path):
    db_file = str(tmp_path / "test_piggy_f7.sqlite3")
    repo = PiggySQLiteRepository(db_path=db_file)
    service = PiggyDashboardService(repository=repo)
    app.dependency_overrides[get_piggy_repository] = lambda: repo
    app.dependency_overrides[get_piggy_service] = lambda: service
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


def test_recurrence_date_calculations_month_end_and_leap_year():
    # Monthly on 31st: Jan 31 -> Feb 28 -> Mar 31 (no drift!)
    d1 = compute_next_occurrence(date(2026, 1, 31), 31, "MONTHLY")
    assert d1 == date(2026, 2, 28)
    d2 = compute_next_occurrence(d1, 31, "MONTHLY")
    assert d2 == date(2026, 3, 31)

    # Yearly on Feb 29 leap year -> Feb 28 in non-leap year -> Feb 29 in next leap year
    y1 = compute_next_occurrence(date(2024, 2, 29), 29, "YEARLY")
    assert y1 == date(2025, 2, 28)
    y4 = compute_next_occurrence(date(2027, 2, 28), 29, "YEARLY")
    assert y4 == date(2028, 2, 29)

    assert compute_next_occurrence(date(2026, 12, 1), 1, "DAILY") == date(2026, 12, 2)
    assert compute_next_occurrence(date(2026, 12, 1), 1, "WEEKLY") == date(2026, 12, 8)
    assert compute_next_occurrence(date(2026, 12, 1), 1, "BIWEEKLY") == date(2026, 12, 15)
    assert compute_next_occurrence(date(2026, 1, 31), 31, "QUARTERLY") == date(2026, 4, 30)


def test_require_confirmation_approve_skip_and_accounting(rec_client: TestClient):
    rec_client.post(
        "/api/v1/piggy/accounts",
        json={"name": "Main", "opening_balance": "10000.00"},
        headers=AUTH,
    )

    # Create schedule with default REQUIRE_CONFIRMATION
    r_s = rec_client.post(
        "/api/v1/piggy/recurring/schedules",
        json={
            "title": "Netflix",
            "transaction_type": "EXPENSE",
            "amount": "649.00",
            "category": "Subscriptions",
            "payment_method": "UPI",
            "frequency": "MONTHLY",
            "start_date": "2026-12-01",
            "max_occurrences": 2,
        },
        headers=AUTH,
    )
    assert r_s.status_code == 201
    sched_id = r_s.json()["id"]
    assert r_s.json()["posting_mode"] == "REQUIRE_CONFIRMATION"

    # Process due on 2026-12-12 -> creates 1 PENDING_APPROVAL, balance untouched!
    r_proc = rec_client.post("/api/v1/piggy/recurring/process-due?reference_date=2026-12-12", headers=AUTH)
    assert r_proc.status_code == 200
    assert r_proc.json()["pending_count"] == 1
    assert r_proc.json()["posted_count"] == 0
    occ_id = r_proc.json()["occurrences"][0]["id"]

    dash_before = rec_client.get("/api/v1/piggy/dashboard?reference_date=2026-12-12", headers=AUTH).json()
    assert dash_before["balance"]["available_balance"] == "10000.00"
    assert dash_before["summaries"]["expenses"] == "0.00"

    # Approve -> posts exactly 1 EXPENSE, updates balance
    r_app = rec_client.post(f"/api/v1/piggy/recurring/occurrences/{occ_id}/approve", headers=AUTH)
    assert r_app.status_code == 200
    assert r_app.json()["status"] == "POSTED"
    assert r_app.json()["linked_transaction_id"] is not None

    # Duplicate approve -> 422
    assert rec_client.post(f"/api/v1/piggy/recurring/occurrences/{occ_id}/approve", headers=AUTH).status_code == 422

    dash_after = rec_client.get("/api/v1/piggy/dashboard?reference_date=2026-12-12", headers=AUTH).json()
    assert dash_after["balance"]["available_balance"] == "9351.00"
    assert dash_after["summaries"]["expenses"] == "649.00"

    # Cancel schedule -> posted transaction remains in history
    assert rec_client.post(f"/api/v1/piggy/recurring/schedules/{sched_id}/cancel", headers=AUTH).json()["status"] == "CANCELLED"
    txs = rec_client.get("/api/v1/piggy/transactions", headers=AUTH).json()
    assert len(txs) == 1


def test_automatic_posting_idempotency_and_isolation(rec_client: TestClient):
    r_s = rec_client.post(
        "/api/v1/piggy/recurring/schedules",
        json={
            "title": "Salary",
            "transaction_type": "INCOME",
            "amount": "50000.00",
            "category": "Salary",
            "frequency": "MONTHLY",
            "start_date": "2026-12-01",
            "posting_mode": "AUTOMATIC",
        },
        headers=AUTH,
    )
    sched_id = r_s.json()["id"]

    # First process-due posts 1 transaction
    r1 = rec_client.post("/api/v1/piggy/recurring/process-due?reference_date=2026-12-12", headers=AUTH).json()
    assert r1["posted_count"] == 1

    # Second process-due is idempotent (0 duplicates)
    r2 = rec_client.post("/api/v1/piggy/recurring/process-due?reference_date=2026-12-12", headers=AUTH).json()
    assert r2["processed_count"] == 0

    # User isolation
    assert rec_client.get(f"/api/v1/piggy/recurring/schedules/{sched_id}", headers=OTHER).status_code == 404

