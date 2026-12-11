"""Backend tests for Piggy Feature 05: Financial Calendar."""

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
def cal_client(tmp_path: Path):
    db_file = str(tmp_path / "test_piggy_f5.sqlite3")
    repo = PiggySQLiteRepository(db_path=db_file)
    service = PiggyDashboardService(repository=repo)
    app.dependency_overrides[get_piggy_repository] = lambda: repo
    app.dependency_overrides[get_piggy_service] = lambda: service
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


def test_calendar_aggregation_day_summary_and_exclusions(cal_client: TestClient):
    # Income 10,000, Expense 1,200, Simulated 9,999 (excluded), Transfer 500 (excluded)
    cal_client.post(
        "/api/v1/piggy/transactions",
        json={"title": "Freelance", "amount": "10000.00", "transaction_type": "INCOME", "category": "Freelance", "transaction_date": "2026-12-11"},
        headers=AUTH,
    )
    cal_client.post(
        "/api/v1/piggy/transactions",
        json={"title": "Lunch", "amount": "1200.00", "transaction_type": "EXPENSE", "category": "Food & Dining", "transaction_date": "2026-12-11"},
        headers=AUTH,
    )
    cal_client.post(
        "/api/v1/piggy/transactions",
        json={"title": "Sim", "amount": "9999.00", "transaction_type": "EXPENSE", "category": "Other", "transaction_date": "2026-12-11", "is_simulated": True},
        headers=AUTH,
    )
    cal_client.post(
        "/api/v1/piggy/transactions",
        json={"title": "Transfer", "amount": "500.00", "transaction_type": "INTERNAL_TRANSFER", "category": "Transfer", "transaction_date": "2026-12-11"},
        headers=AUTH,
    )

    # Unpaid bill due 2026-12-11 (must NOT count in actual_expenses)
    r_bill = cal_client.post(
        "/api/v1/piggy/bills",
        json={"name": "Power Bill", "amount": "1500.00", "due_date": "2026-12-11", "status": "SCHEDULED"},
        headers=AUTH,
    )
    bill_id = r_bill.json()["id"]

    # Active jar with target_date 2026-12-20 & Budget plan Dec 1-31
    cal_client.post(
        "/api/v1/piggy/savings-jars",
        json={"name": "Laptop", "target_amount": "50000.00", "target_date": "2026-12-20"},
        headers=AUTH,
    )
    cal_client.post(
        "/api/v1/piggy/budget-plans",
        json={"name": "Dec Budget", "budget_type": "OVERALL", "start_date": "2026-12-01", "end_date": "2026-12-31", "overall_limit": "20000.00"},
        headers=AUTH,
    )

    # Day summary for 2026-12-11
    day = cal_client.get("/api/v1/piggy/calendar/day-summary?target_date=2026-12-11", headers=AUTH).json()
    assert day["actual_income"] == "10000.00"
    assert day["actual_expenses"] == "1200.00"
    assert day["net_cash_flow"] == "8800.00"
    assert day["bills_due_count"] == 1
    assert day["outstanding_bill_amount"] == "1500.00"

    # Month events & filtering
    events = cal_client.get(
        "/api/v1/piggy/calendar/events?start_date=2026-12-01&end_date=2026-12-31&reference_date=2026-12-11",
        headers=AUTH,
    ).json()
    types = {e["event_type"] for e in events}
    assert types == {"INCOME", "EXPENSE", "BILL", "BUDGET", "SAVINGS_MILESTONE"}

    # Mark bill paid -> excluded from /calendar/upcoming
    cal_client.patch(f"/api/v1/piggy/bills/{bill_id}", json={"status": "PAID"}, headers=AUTH)
    upcoming = cal_client.get(
        "/api/v1/piggy/calendar/upcoming?reference_date=2026-12-11&days=30",
        headers=AUTH,
    ).json()
    assert all(e["source_entity_id"] != bill_id for e in upcoming)

    # Invalid date range -> 422
    assert cal_client.get(
        "/api/v1/piggy/calendar/events?start_date=2026-12-31&end_date=2026-12-01",
        headers=AUTH,
    ).status_code == 422


def test_reminders_crud_and_user_isolation(cal_client: TestClient):
    r_create = cal_client.post(
        "/api/v1/piggy/calendar/reminders",
        json={"title": "Review Budget", "reminder_date": "2026-12-15", "reminder_time": "10:00"},
        headers=AUTH,
    )
    assert r_create.status_code == 201
    rem_id = r_create.json()["id"]

    # User isolation
    assert cal_client.get(f"/api/v1/piggy/calendar/reminders/{rem_id}", headers=OTHER).status_code == 404
    assert cal_client.delete(f"/api/v1/piggy/calendar/reminders/{rem_id}", headers=OTHER).status_code == 404

    # Complete & delete
    r_comp = cal_client.post(f"/api/v1/piggy/calendar/reminders/{rem_id}/complete", headers=AUTH)
    assert r_comp.status_code == 200
    assert r_comp.json()["status"] == "COMPLETED"
    assert cal_client.delete(f"/api/v1/piggy/calendar/reminders/{rem_id}", headers=AUTH).status_code == 204

