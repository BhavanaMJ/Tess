"""Backend tests for Piggy Feature 02: Expense Manager."""

import csv
import io
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.modules.piggy.api.router import get_piggy_repository, get_piggy_service
from app.modules.piggy.repositories.sqlite_repo import PiggySQLiteRepository
from app.modules.piggy.services.dashboard_service import PiggyDashboardService
from app.platform.storage import LocalDiskStorage

AUTH_HEADERS = {"Authorization": "Bearer dev-token"}
OTHER_HEADERS = {"Authorization": "Bearer dev-other-user"}


@pytest.fixture()
def expense_client(tmp_path: Path):
    db_file = str(tmp_path / "test_piggy_f2.sqlite3")
    storage_dir = str(tmp_path / "storage")
    repo = PiggySQLiteRepository(db_path=db_file)
    # Re-init repo to verify idempotent seeding does not duplicate built-in categories
    PiggySQLiteRepository(db_path=db_file)
    storage = LocalDiskStorage(root_dir=storage_dir)
    service = PiggyDashboardService(repository=repo, storage=storage)

    app.dependency_overrides[get_piggy_repository] = lambda: repo
    app.dependency_overrides[get_piggy_service] = lambda: service
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


def test_builtin_and_custom_categories_and_subcategories(expense_client: TestClient):
    r_cats = expense_client.get("/api/v1/piggy/categories", headers=AUTH_HEADERS)
    assert r_cats.status_code == 200
    cats = r_cats.json()
    names = [c["name"] for c in cats]
    assert names.count("Food & Dining") == 1
    assert names.count("Salary") == 1

    # Built-in cannot be deleted
    food_id = next(c["id"] for c in cats if c["name"] == "Food & Dining")
    assert expense_client.delete(f"/api/v1/piggy/categories/{food_id}", headers=AUTH_HEADERS).status_code == 422

    # Create custom category & subcategory
    r_custom = expense_client.post(
        "/api/v1/piggy/categories",
        json={"name": "Pets", "transaction_type": "EXPENSE", "icon_name": "pets", "color_hex": "#F4A6B7"},
        headers=AUTH_HEADERS,
    )
    assert r_custom.status_code == 201
    custom_id = r_custom.json()["id"]

    r_sub = expense_client.post(
        f"/api/v1/piggy/categories/{custom_id}/subcategories",
        json={"name": "Vet"},
        headers=AUTH_HEADERS,
    )
    assert r_sub.status_code == 201

    # Create transaction linked to custom category
    r_tx = expense_client.post(
        "/api/v1/piggy/transactions",
        json={
            "title": "Vet Visit",
            "amount": "1500.00",
            "transaction_type": "EXPENSE",
            "category": "Pets",
            "category_id": custom_id,
            "subcategory": "Vet",
            "payment_method": "Credit Card",
            "transaction_date": "2026-12-10",
        },
        headers=AUTH_HEADERS,
    )
    assert r_tx.status_code == 201
    tx_id = r_tx.json()["id"]

    # Delete custom category -> transaction is not orphaned
    assert expense_client.delete(f"/api/v1/piggy/categories/{custom_id}", headers=AUTH_HEADERS).status_code == 204
    tx_after = expense_client.get(f"/api/v1/piggy/transactions/{tx_id}", headers=AUTH_HEADERS).json()
    assert tx_after["category"] == "Pets"
    assert tx_after["category_id"] is None


def test_search_filter_sort_pagination_and_csv_export(expense_client: TestClient):
    items = [
        {"title": "Morning Coffee, \"Latte\"", "amount": "250.00", "transaction_type": "EXPENSE", "category": "Food & Dining", "payment_method": "UPI", "transaction_date": "2026-12-01", "notes": "Cafe\nSpecial"},
        {"title": "Monthly Salary", "amount": "90000.00", "transaction_type": "INCOME", "category": "Salary", "payment_method": "Bank Transfer", "transaction_date": "2026-12-02"},
        {"title": "Metro Pass", "amount": "1200.00", "transaction_type": "EXPENSE", "category": "Transportation", "payment_method": "Debit Card", "transaction_date": "2026-12-03"},
    ]
    for it in items:
        assert expense_client.post("/api/v1/piggy/transactions", json=it, headers=AUTH_HEADERS).status_code == 201

    # Search + filter
    r_search = expense_client.get(
        "/api/v1/piggy/transactions?q=Coffee&payment_method=UPI",
        headers=AUTH_HEADERS,
    )
    assert r_search.status_code == 200
    assert len(r_search.json()) == 1
    assert "Coffee" in r_search.json()[0]["title"]

    # Sort highest_amount + pagination
    r_sorted = expense_client.get(
        "/api/v1/piggy/transactions?sort_by=highest_amount&limit=2&offset=0",
        headers=AUTH_HEADERS,
    )
    assert r_sorted.status_code == 200
    assert r_sorted.json()[0]["amount"] == "90000.00"
    assert len(r_sorted.json()) == 2

    # CSV export with escaping & user isolation
    r_csv = expense_client.get("/api/v1/piggy/transactions/export", headers=AUTH_HEADERS)
    assert r_csv.status_code == 200
    assert "text/csv" in r_csv.headers["content-type"]
    rows = list(csv.reader(io.StringIO(r_csv.text)))
    assert rows[0][0] == "Transaction Date"
    assert len(rows) == 4  # header + 3 transactions

    r_other_csv = expense_client.get("/api/v1/piggy/transactions/export", headers=OTHER_HEADERS)
    assert r_other_csv.status_code == 200
    assert len(list(csv.reader(io.StringIO(r_other_csv.text)))) == 1  # header only


def test_attachments_upload_validation_and_isolation(expense_client: TestClient):
    r_tx = expense_client.post(
        "/api/v1/piggy/transactions",
        json={
            "title": "Pharmacy",
            "amount": "450.00",
            "transaction_type": "EXPENSE",
            "category": "Healthcare",
            "payment_method": "Cash",
            "transaction_date": "2026-12-11",
        },
        headers=AUTH_HEADERS,
    )
    tx_id = r_tx.json()["id"]

    # Invalid extension rejected
    r_bad = expense_client.post(
        f"/api/v1/piggy/transactions/{tx_id}/attachments",
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
        headers=AUTH_HEADERS,
    )
    assert r_bad.status_code == 422

    # Valid PNG upload
    r_ok = expense_client.post(
        f"/api/v1/piggy/transactions/{tx_id}/attachments",
        files={"file": ("receipt.png", b"\x89PNG\r\n\x1a\nfake", "image/png")},
        headers=AUTH_HEADERS,
    )
    assert r_ok.status_code == 201
    att_id = r_ok.json()["id"]

    # Cross-user isolation
    assert expense_client.get(f"/api/v1/piggy/attachments/{att_id}/content", headers=OTHER_HEADERS).status_code == 404
    assert expense_client.delete(f"/api/v1/piggy/attachments/{att_id}", headers=OTHER_HEADERS).status_code == 404

    # Owner retrieve & delete
    r_get = expense_client.get(f"/api/v1/piggy/attachments/{att_id}/content", headers=AUTH_HEADERS)
    assert r_get.status_code == 200
    assert r_get.content.startswith(b"\x89PNG")
    assert expense_client.delete(f"/api/v1/piggy/attachments/{att_id}", headers=AUTH_HEADERS).status_code == 204

