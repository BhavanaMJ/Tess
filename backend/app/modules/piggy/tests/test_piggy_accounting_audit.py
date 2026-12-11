"""Financial Accounting Audit Tests for Piggy Feature 03: Interactive Savings Jars."""

import csv
import io
from decimal import Decimal
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.modules.piggy.api.router import get_piggy_repository, get_piggy_service
from app.modules.piggy.repositories.sqlite_repo import PiggySQLiteRepository
from app.modules.piggy.services.dashboard_service import PiggyDashboardService

AUTH = {"Authorization": "Bearer dev-token"}


@pytest.fixture()
def audit_client(tmp_path: Path):
    db_file = str(tmp_path / "test_piggy_audit.sqlite3")
    repo = PiggySQLiteRepository(db_path=db_file)
    service = PiggyDashboardService(repository=repo)
    app.dependency_overrides[get_piggy_repository] = lambda: repo
    app.dependency_overrides[get_piggy_service] = lambda: service
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


def _setup_account_and_jar(client: TestClient, opening: str = "10000.00", target: str = "2000.00") -> str:
    assert client.post(
        "/api/v1/piggy/accounts",
        json={"name": "Main", "opening_balance": opening},
        headers=AUTH,
    ).status_code == 201
    r_jar = client.post(
        "/api/v1/piggy/savings-jars",
        json={"name": "Goal Jar", "target_amount": target},
        headers=AUTH,
    )
    assert r_jar.status_code == 201
    return r_jar.json()["id"]


def _total_financial_value(dash: dict) -> Decimal:
    avail = Decimal(dash["balance"]["available_balance"])
    jars = Decimal(dash["savings_goals"]["total_saved"])
    return avail + jars


def test_critical_purchase_accounting_and_scenario_c_leftover(audit_client: TestClient):
    jar_id = _setup_account_and_jar(audit_client)

    # Operation 1: Contribute 2,000
    r_c = audit_client.post(
        f"/api/v1/piggy/savings-jars/{jar_id}/contributions",
        json={"amount": "2000.00", "idempotency_key": "crit_c1"},
        headers=AUTH,
    )
    assert r_c.status_code == 200
    dash1 = audit_client.get("/api/v1/piggy/dashboard", headers=AUTH).json()
    assert dash1["balance"]["available_balance"] == "8000.00"
    assert dash1["savings_goals"]["total_saved"] == "2000.00"
    assert dash1["summaries"]["income"] == "0.00"
    assert dash1["summaries"]["expenses"] == "0.00"
    assert _total_financial_value(dash1) == Decimal("10000.00")

    # Operation 2: Confirm purchase of 1,000 from jar
    r_p = audit_client.post(
        f"/api/v1/piggy/savings-jars/{jar_id}/purchase-confirmation",
        json={
            "purchase_amount": "1000.00",
            "purchase_date": "2026-12-11",
            "description": "Jar Purchase",
            "category": "Shopping",
            "complete_jar": False,
            "idempotency_key": "crit_p1",
        },
        headers=AUTH,
    )
    assert r_p.status_code == 200
    assert r_p.json()["remaining_amount"] == "1000.00"

    dash2 = audit_client.get("/api/v1/piggy/dashboard", headers=AUTH).json()
    assert dash2["balance"]["available_balance"] == "8000.00"
    assert dash2["savings_goals"]["total_saved"] == "1000.00"
    assert dash2["summaries"]["expenses"] == "1000.00"
    assert dash2["summaries"]["income"] == "0.00"
    assert _total_financial_value(dash2) == Decimal("9000.00")

    # Expense Manager & CSV export agree
    exps = audit_client.get("/api/v1/piggy/transactions?transaction_type=EXPENSE", headers=AUTH).json()
    assert len(exps) == 1
    assert exps[0]["amount"] == "1000.00"

    csv_text = audit_client.get("/api/v1/piggy/transactions/export?transaction_type=EXPENSE", headers=AUTH).text
    rows = list(csv.reader(io.StringIO(csv_text)))
    assert len(rows) == 2


def test_scenario_a_and_b_withdrawals(audit_client: TestClient):
    jar_id = _setup_account_and_jar(audit_client)
    audit_client.post(
        f"/api/v1/piggy/savings-jars/{jar_id}/contributions",
        json={"amount": "2000.00"},
        headers=AUTH,
    )

    # Scenario B: Partial withdrawal 500
    audit_client.post(
        f"/api/v1/piggy/savings-jars/{jar_id}/withdrawals",
        json={"amount": "500.00"},
        headers=AUTH,
    )
    dash_b = audit_client.get("/api/v1/piggy/dashboard", headers=AUTH).json()
    assert dash_b["balance"]["available_balance"] == "8500.00"
    assert dash_b["savings_goals"]["total_saved"] == "1500.00"
    assert dash_b["summaries"]["income"] == "0.00"
    assert dash_b["summaries"]["expenses"] == "0.00"

    # Scenario A: Withdraw remaining 1,500 -> full 2,000 withdrawn
    audit_client.post(
        f"/api/v1/piggy/savings-jars/{jar_id}/withdrawals",
        json={"amount": "1500.00"},
        headers=AUTH,
    )
    dash_a = audit_client.get("/api/v1/piggy/dashboard", headers=AUTH).json()
    assert dash_a["balance"]["available_balance"] == "10000.00"
    assert dash_a["savings_goals"]["total_saved"] == "0.00"
    assert dash_a["summaries"]["income"] == "0.00"
    assert dash_a["summaries"]["expenses"] == "0.00"

    acts = audit_client.get(f"/api/v1/piggy/savings-jars/{jar_id}/activities", headers=AUTH).json()
    assert len(acts) == 3


def test_scenarios_d_e_f_reversals_and_g_idempotency(audit_client: TestClient):
    jar_id = _setup_account_and_jar(audit_client)

    # Scenario D: Contribute 2,000 then reverse
    audit_client.post(
        f"/api/v1/piggy/savings-jars/{jar_id}/contributions",
        json={"amount": "2000.00", "idempotency_key": "dup_c"},
        headers=AUTH,
    )
    # Scenario G: Retry duplicate contribution
    audit_client.post(
        f"/api/v1/piggy/savings-jars/{jar_id}/contributions",
        json={"amount": "2000.00", "idempotency_key": "dup_c"},
        headers=AUTH,
    )
    acts1 = audit_client.get(f"/api/v1/piggy/savings-jars/{jar_id}/activities", headers=AUTH).json()
    assert len(acts1) == 1
    c_id = acts1[0]["id"]

    assert audit_client.post(f"/api/v1/piggy/savings-jars/{jar_id}/activities/{c_id}/reverse", headers=AUTH).status_code == 200
    # Duplicate reversal blocked
    assert audit_client.post(f"/api/v1/piggy/savings-jars/{jar_id}/activities/{c_id}/reverse", headers=AUTH).status_code == 422

    dash_d = audit_client.get("/api/v1/piggy/dashboard", headers=AUTH).json()
    assert dash_d["balance"]["available_balance"] == "10000.00"
    assert dash_d["savings_goals"]["total_saved"] == "0.00"

    # Scenario E: Contribute 2,000, withdraw 500, reverse withdrawal
    audit_client.post(f"/api/v1/piggy/savings-jars/{jar_id}/contributions", json={"amount": "2000.00"}, headers=AUTH)
    audit_client.post(f"/api/v1/piggy/savings-jars/{jar_id}/withdrawals", json={"amount": "500.00"}, headers=AUTH)
    acts2 = audit_client.get(f"/api/v1/piggy/savings-jars/{jar_id}/activities", headers=AUTH).json()
    w_id = next(a["id"] for a in acts2 if a["activity_type"] == "WITHDRAWAL")
    assert audit_client.post(f"/api/v1/piggy/savings-jars/{jar_id}/activities/{w_id}/reverse", headers=AUTH).status_code == 200

    dash_e = audit_client.get("/api/v1/piggy/dashboard", headers=AUTH).json()
    assert dash_e["savings_goals"]["total_saved"] == "2000.00"
    assert dash_e["balance"]["available_balance"] == "8000.00"

    # Scenario F: Purchase 1,000 then reverse purchase
    audit_client.post(
        f"/api/v1/piggy/savings-jars/{jar_id}/purchase-confirmation",
        json={
            "purchase_amount": "1000.00",
            "purchase_date": "2026-12-11",
            "description": "Item",
            "category": "Shopping",
            "complete_jar": False,
            "idempotency_key": "dup_p",
        },
        headers=AUTH,
    )
    # Retry duplicate purchase
    audit_client.post(
        f"/api/v1/piggy/savings-jars/{jar_id}/purchase-confirmation",
        json={
            "purchase_amount": "1000.00",
            "purchase_date": "2026-12-11",
            "description": "Item",
            "category": "Shopping",
            "complete_jar": False,
            "idempotency_key": "dup_p",
        },
        headers=AUTH,
    )
    acts3 = audit_client.get(f"/api/v1/piggy/savings-jars/{jar_id}/activities", headers=AUTH).json()
    p_id = next(a["id"] for a in acts3 if a["activity_type"] == "PURCHASE_SPENDING")
    assert audit_client.post(f"/api/v1/piggy/savings-jars/{jar_id}/activities/{p_id}/reverse", headers=AUTH).status_code == 200

    dash_f = audit_client.get("/api/v1/piggy/dashboard", headers=AUTH).json()
    assert dash_f["savings_goals"]["total_saved"] == "2000.00"
    assert dash_f["balance"]["available_balance"] == "8000.00"
    assert dash_f["summaries"]["expenses"] == "0.00"

