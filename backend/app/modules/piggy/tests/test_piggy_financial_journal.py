"""Backend tests for Piggy Feature 16: Financial Journal."""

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
def jrn_client(tmp_path: Path):
    db_file = str(tmp_path / "test_piggy_f16.sqlite3")
    repo = PiggySQLiteRepository(db_path=db_file)
    service = PiggyDashboardService(repository=repo)
    app.dependency_overrides[get_piggy_repository] = lambda: repo
    app.dependency_overrides[get_piggy_service] = lambda: service
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


def test_journal_crud_search_archive_summary_and_isolation(jrn_client: TestClient):
    r_c = jrn_client.post(
        "/api/v1/piggy/journal",
        json={
            "title": "December Savings Win",
            "body": "Stuck to my weekly savings target and avoided impulse shopping.",
            "entry_type": "SAVINGS_REFLECTION",
            "entry_date": "2026-12-12",
            "tags": ["Savings", "Lessons Learned"],
            "mood": "Confident",
        },
        headers=AUTH,
    )
    assert r_c.status_code == 201
    e_id = r_c.json()["id"]

    # Search & tag filter
    assert len(jrn_client.get("/api/v1/piggy/journal?search=impulse", headers=AUTH).json()) == 1
    assert len(jrn_client.get("/api/v1/piggy/journal?tag=Savings", headers=AUTH).json()) == 1

    # Summary
    summ = jrn_client.get("/api/v1/piggy/journal/summary?reference_date=2026-12-12", headers=AUTH).json()
    assert summ["total_entries"] == 1
    assert summ["entries_this_month"] == 1
    assert summ["top_tags"]["Savings"] == 1

    # Archive & restore
    assert jrn_client.post(f"/api/v1/piggy/journal/{e_id}/archive", headers=AUTH).json()["is_archived"] is True
    assert len(jrn_client.get("/api/v1/piggy/journal", headers=AUTH).json()) == 0
    assert jrn_client.post(f"/api/v1/piggy/journal/{e_id}/restore", headers=AUTH).json()["is_archived"] is False

    # User isolation
    assert jrn_client.get(f"/api/v1/piggy/journal/{e_id}", headers=OTHER).status_code == 404
    assert jrn_client.delete(f"/api/v1/piggy/journal/{e_id}", headers=OTHER).status_code == 404

