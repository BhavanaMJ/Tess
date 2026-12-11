"""Unit, Repository, and API Integration Tests for Piggy Feature 01: Financial Dashboard."""

from datetime import date
from decimal import Decimal
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.modules.piggy.api.router import get_piggy_repository
from app.modules.piggy.domain.calculations import (
    ZERO,
    calculate_balances,
    calculate_budget_utilization,
    calculate_goal_progress,
    calculate_net_savings,
    calculate_savings_rate,
    classify_bill_status,
    to_decimal,
)
from app.modules.piggy.repositories.sqlite_repo import PiggySQLiteRepository


# ── Financial Calculation Engine Unit Tests ─────────────────────────────────


def test_net_savings_and_savings_rate_cases():
    # Zero income
    net = calculate_net_savings(ZERO, Decimal("500.00"))
    assert net == Decimal("-500.00")
    assert calculate_savings_rate(ZERO, net) == ZERO

    # Zero expenses
    net2 = calculate_net_savings(Decimal("10000.00"), ZERO)
    assert net2 == Decimal("10000.00")
    assert calculate_savings_rate(Decimal("10000.00"), net2) == Decimal("100.00")

    # Positive net savings
    net3 = calculate_net_savings(Decimal("100000.00"), Decimal("65000.00"))
    assert net3 == Decimal("35000.00")
    assert calculate_savings_rate(Decimal("100000.00"), net3) == Decimal("35.00")

    # Negative net savings
    net4 = calculate_net_savings(Decimal("40000.00"), Decimal("52000.00"))
    assert net4 == Decimal("-12000.00")
    assert calculate_savings_rate(Decimal("40000.00"), net4) == Decimal("-30.00")


def test_budget_utilization_and_goal_progress_cases():
    # Zero budget safe
    assert calculate_budget_utilization(Decimal("1200.00"), ZERO) == ZERO
    # Overspending beyond budget
    assert calculate_budget_utilization(Decimal("12500.00"), Decimal("10000.00")) == Decimal("125.00")
    # Goal progress capped at 100%
    assert calculate_goal_progress(Decimal("15000.00"), Decimal("10000.00")) == Decimal("100.00")
    assert calculate_goal_progress(Decimal("2500.00"), Decimal("10000.00")) == Decimal("25.00")
    assert calculate_goal_progress(Decimal("1000.00"), ZERO) == ZERO


def test_accounting_rules_and_emergency_fund_separation():
    accounts = [
        {
            "id": "acc_chk",
            "account_type": "CHECKING",
            "opening_balance": "50000.00",
            "is_emergency_fund": 0,
            "is_active": 1,
        },
        {
            "id": "acc_emg",
            "account_type": "EMERGENCY_FUND",
            "opening_balance": "100000.00",
            "is_emergency_fund": 1,
            "is_active": 1,
        },
    ]
    transactions = [
        {"transaction_type": "INCOME", "amount": "20000.00", "account_id": "acc_chk", "is_deleted": 0, "is_reversed": 0, "is_simulated": 0},
        {"transaction_type": "EXPENSE", "amount": "5000.00", "account_id": "acc_chk", "is_deleted": 0, "is_reversed": 0, "is_simulated": 0},
        # Savings allocation to emergency fund: reduces available, adds emergency, not income/expense
        {"transaction_type": "SAVINGS_ALLOCATION", "amount": "10000.00", "account_id": "acc_chk", "target_account_id": "acc_emg", "is_deleted": 0, "is_reversed": 0, "is_simulated": 0},
        # Internal transfer within operating accounts: net 0
        {"transaction_type": "INTERNAL_TRANSFER", "amount": "3000.00", "account_id": "acc_chk", "target_account_id": "acc_chk", "is_deleted": 0, "is_reversed": 0, "is_simulated": 0},
        # Simulated, reversed, deleted must be ignored
        {"transaction_type": "INCOME", "amount": "99999.00", "account_id": "acc_chk", "is_deleted": 0, "is_reversed": 0, "is_simulated": 1},
        {"transaction_type": "EXPENSE", "amount": "9999.00", "account_id": "acc_chk", "is_deleted": 0, "is_reversed": 1, "is_simulated": 0},
        {"transaction_type": "EXPENSE", "amount": "9999.00", "account_id": "acc_chk", "is_deleted": 1, "is_reversed": 0, "is_simulated": 0},
    ]
    bal = calculate_balances(accounts, transactions)
    # 50000 + 20000 - 5000 - 10000 = 55000.00
    assert bal["available_balance"] == Decimal("55000.00")
    # 100000 + 10000 = 110000.00
    assert bal["emergency_fund_balance"] == Decimal("110000.00")
    assert bal["total_income_all_time"] == Decimal("20000.00")
    assert bal["total_expense_all_time"] == Decimal("5000.00")


def test_bill_classification_never_auto_completes():
    ref = date(2026, 12, 11)
    assert classify_bill_status("SCHEDULED", "2026-12-05", ref) == ("OVERDUE", -6)
    assert classify_bill_status("CONFIRMED", "2026-12-15", ref) == ("CONFIRMED", 4)
    assert classify_bill_status("PAID", "2026-12-01", ref) == ("PAID", -10)


# ── API & SQLite Integration Tests ───────────────────────────────────────────


@pytest.fixture()
def piggy_client(tmp_path: Path):
    db_file = str(tmp_path / "test_piggy.sqlite3")
    repo = PiggySQLiteRepository(db_path=db_file)
    app.dependency_overrides[get_piggy_repository] = lambda: repo
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


AUTH_HEADERS = {"Authorization": "Bearer dev-token"}
OTHER_HEADERS = {"Authorization": "Bearer dev-other-user"}


def test_auth_required_on_dashboard(piggy_client: TestClient):
    resp = piggy_client.get("/api/v1/piggy/dashboard")
    assert resp.status_code in (401, 403)


def test_empty_dashboard_and_full_lifecycle(piggy_client: TestClient):
    # 1. Empty dashboard state
    resp = piggy_client.get(
        "/api/v1/piggy/dashboard?period=this_month&reference_date=2026-12-11",
        headers=AUTH_HEADERS,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["currency"] == "INR"
    assert data["locale"] == "en-IN"
    assert data["balance"]["available_balance"] == "0.00"
    assert data["summaries"]["income"] == "0.00"
    assert data["summaries"]["expenses"] == "0.00"
    assert data["budget"]["has_budget"] is False
    assert data["budget"]["warning_state"] == "UNSET"
    assert data["recent_transactions"] == []
    assert data["upcoming_bills"] == []

    # 2. Create primary + emergency accounts
    r_acc = piggy_client.post(
        "/api/v1/piggy/accounts",
        json={"name": "Primary Bank", "account_type": "CHECKING", "opening_balance": "100000.00"},
        headers=AUTH_HEADERS,
    )
    assert r_acc.status_code == 201
    acc_id = r_acc.json()["id"]

    r_emg = piggy_client.post(
        "/api/v1/piggy/accounts",
        json={"name": "Emergency Vault", "account_type": "EMERGENCY_FUND", "opening_balance": "50000.00", "is_emergency_fund": True},
        headers=AUTH_HEADERS,
    )
    assert r_emg.status_code == 201

    # 3. Create income, expense, internal transfer, simulated transaction
    r_inc = piggy_client.post(
        "/api/v1/piggy/transactions",
        json={
            "title": "December Salary",
            "amount": "80000.00",
            "transaction_type": "INCOME",
            "category": "Salary",
            "payment_method": "Bank Transfer",
            "transaction_date": "2026-12-01",
            "account_id": acc_id,
        },
        headers=AUTH_HEADERS,
    )
    assert r_inc.status_code == 201

    r_exp = piggy_client.post(
        "/api/v1/piggy/transactions",
        json={
            "title": "Groceries",
            "amount": "12000.00",
            "transaction_type": "EXPENSE",
            "category": "Groceries",
            "payment_method": "UPI",
            "transaction_date": "2026-12-05",
            "account_id": acc_id,
        },
        headers=AUTH_HEADERS,
    )
    assert r_exp.status_code == 201
    exp_id = r_exp.json()["id"]

    r_tr = piggy_client.post(
        "/api/v1/piggy/transactions",
        json={
            "title": "Self Transfer",
            "amount": "15000.00",
            "transaction_type": "INTERNAL_TRANSFER",
            "category": "Transfer",
            "transaction_date": "2026-12-06",
            "account_id": acc_id,
        },
        headers=AUTH_HEADERS,
    )
    assert r_tr.status_code == 201

    r_sim = piggy_client.post(
        "/api/v1/piggy/transactions",
        json={
            "title": "Simulated Bonus",
            "amount": "50000.00",
            "transaction_type": "INCOME",
            "category": "Bonus",
            "transaction_date": "2026-12-07",
            "is_simulated": True,
        },
        headers=AUTH_HEADERS,
    )
    assert r_sim.status_code == 201

    # 4. Budget, Savings Jar, Bills
    r_bud = piggy_client.post(
        "/api/v1/piggy/budgets",
        json={"period_month": "2026-12", "category": "OVERALL", "budget_amount": "10000.00"},
        headers=AUTH_HEADERS,
    )
    assert r_bud.status_code == 201

    r_jar = piggy_client.post(
        "/api/v1/piggy/savings-jars",
        json={"name": "Goa Trip", "target_amount": "40000.00", "saved_amount": "10000.00"},
        headers=AUTH_HEADERS,
    )
    assert r_jar.status_code == 201

    r_bill = piggy_client.post(
        "/api/v1/piggy/bills",
        json={"name": "Internet Bill", "amount": "999.00", "due_date": "2026-12-08", "status": "SCHEDULED"},
        headers=AUTH_HEADERS,
    )
    assert r_bill.status_code == 201

    # 5. Verify aggregated dashboard
    dash = piggy_client.get(
        "/api/v1/piggy/dashboard?period=this_month&reference_date=2026-12-11",
        headers=AUTH_HEADERS,
    ).json()

    # Available = 100000 + 80000 - 12000 = 168000.00 (emergency 50000 separate, transfer 0, simulated ignored)
    assert dash["balance"]["available_balance"] == "168000.00"
    assert dash["balance"]["emergency_fund_balance"] == "50000.00"
    assert dash["summaries"]["income"] == "80000.00"
    assert dash["summaries"]["expenses"] == "12000.00"
    assert dash["summaries"]["net_savings"] == "68000.00"
    assert dash["summaries"]["savings_rate"] == "85.00"
    assert dash["budget"]["warning_state"] == "EXCEEDED"
    assert dash["budget"]["utilization_pct"] == "120.00"
    assert dash["savings_goals"]["active_count"] == 1
    assert dash["savings_goals"]["jars"][0]["progress_pct"] == "25.00"
    assert dash["upcoming_bills"][0]["effective_status"] == "OVERDUE"

    # 6. Edit transaction -> recalculates summaries
    r_patch = piggy_client.patch(
        f"/api/v1/piggy/transactions/{exp_id}",
        json={"amount": "8000.00"},
        headers=AUTH_HEADERS,
    )
    assert r_patch.status_code == 200
    dash2 = piggy_client.get(
        "/api/v1/piggy/dashboard?period=this_month&reference_date=2026-12-11",
        headers=AUTH_HEADERS,
    ).json()
    assert dash2["summaries"]["expenses"] == "8000.00"
    assert dash2["balance"]["available_balance"] == "172000.00"
    assert dash2["budget"]["warning_state"] == "WARNING"  # 8000/10000 = 80%

    # 7. User isolation: another user sees empty dashboard and 404 on tx
    other_dash = piggy_client.get(
        "/api/v1/piggy/dashboard?period=this_month&reference_date=2026-12-11",
        headers=OTHER_HEADERS,
    ).json()
    assert other_dash["balance"]["available_balance"] == "0.00"
    assert piggy_client.get(f"/api/v1/piggy/transactions/{exp_id}", headers=OTHER_HEADERS).status_code == 404

    # 8. Delete transaction -> recalculates summaries
    r_del = piggy_client.delete(f"/api/v1/piggy/transactions/{exp_id}", headers=AUTH_HEADERS)
    assert r_del.status_code == 204
    dash3 = piggy_client.get(
        "/api/v1/piggy/dashboard?period=this_month&reference_date=2026-12-11",
        headers=AUTH_HEADERS,
    ).json()
    assert dash3["summaries"]["expenses"] == "0.00"
    assert dash3["balance"]["available_balance"] == "180000.00"

    # 9. Different reporting periods
    for period in ("last_month", "last_3_months", "last_6_months", "this_year"):
        r_p = piggy_client.get(
            f"/api/v1/piggy/dashboard?period={period}&reference_date=2026-12-11",
            headers=AUTH_HEADERS,
        )
        assert r_p.status_code == 200


def test_invalid_monetary_inputs_return_422(piggy_client: TestClient):
    r_bad_acc = piggy_client.post(
        "/api/v1/piggy/accounts",
        json={"name": "Bad", "opening_balance": "not-a-number"},
        headers=AUTH_HEADERS,
    )
    assert r_bad_acc.status_code == 422

    r_bad_tx = piggy_client.post(
        "/api/v1/piggy/transactions",
        json={
            "title": "Bad",
            "amount": "NaN",
            "transaction_type": "EXPENSE",
            "category": "Other",
            "transaction_date": "2026-12-11",
        },
        headers=AUTH_HEADERS,
    )
    assert r_bad_tx.status_code == 422


def test_savings_jar_add_savings_edit_and_delete(piggy_client: TestClient):
    r_create = piggy_client.post(
        "/api/v1/piggy/savings-jars",
        json={"name": "Laptop", "target_amount": "50000.00", "saved_amount": "10000.00"},
        headers=AUTH_HEADERS,
    )
    assert r_create.status_code == 201
    jar_id = r_create.json()["id"]

    # Add savings
    r_add = piggy_client.patch(
        f"/api/v1/piggy/savings-jars/{jar_id}",
        json={"add_amount": "15000.00"},
        headers=AUTH_HEADERS,
    )
    assert r_add.status_code == 200
    assert r_add.json()["saved_amount"] == "25000.00"
    assert r_add.json()["progress_pct"] == "50.00"

    # Edit name and target
    r_edit = piggy_client.patch(
        f"/api/v1/piggy/savings-jars/{jar_id}",
        json={"name": "Workstation", "target_amount": "25000.00"},
        headers=AUTH_HEADERS,
    )
    assert r_edit.status_code == 200
    assert r_edit.json()["name"] == "Workstation"
    assert r_edit.json()["status"] == "COMPLETED"
    assert r_edit.json()["progress_pct"] == "100.00"

    # User isolation on delete
    assert piggy_client.delete(f"/api/v1/piggy/savings-jars/{jar_id}", headers=OTHER_HEADERS).status_code == 404

    # Owner delete
    assert piggy_client.delete(f"/api/v1/piggy/savings-jars/{jar_id}", headers=AUTH_HEADERS).status_code == 204
    assert piggy_client.get("/api/v1/piggy/savings-jars", headers=AUTH_HEADERS).json() == []

