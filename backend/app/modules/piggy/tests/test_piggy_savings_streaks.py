"""Backend tests for Piggy Feature 11: Savings Streaks."""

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
def st_client(tmp_path: Path):
    db_file = str(tmp_path / "test_piggy_f11.sqlite3")
    repo = PiggySQLiteRepository(db_path=db_file)
    service = PiggyDashboardService(repository=repo)
    app.dependency_overrides[get_piggy_repository] = lambda: repo
    app.dependency_overrides[get_piggy_service] = lambda: service
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


def test_streaks_cadence_milestones_pause_end_and_isolation(st_client: TestClient):
    st_client.post(
        "/api/v1/piggy/accounts",
        json={"name": "Main", "opening_balance": "10000.00"},
        headers=AUTH,
    )
    r_jar = st_client.post(
        "/api/v1/piggy/savings-jars",
        json={"name": "Streak Jar", "target_amount": "10000.00"},
        headers=AUTH,
    )
    jar_id = r_jar.json()["id"]

    # Create DAILY streak with min 100.00
    today_str = __import__("datetime").date.today().isoformat()
    r_st = st_client.post(
        "/api/v1/piggy/streaks",
        json={
            "name": "Daily ₹100 Saver",
            "cadence": "DAILY",
            "min_amount": "100.00",
            "start_date": today_str,
            "linked_jar_id": jar_id,
        },
        headers=AUTH,
    )
    assert r_st.status_code == 201
    st_id = r_st.json()["id"]
    assert r_st.json()["current_streak"] == 0
    assert r_st.json()["current_period_remaining"] == "100.00"

    # Contribute 100 -> current_streak == 1, remaining == 0.00
    st_client.post(
        f"/api/v1/piggy/savings-jars/{jar_id}/contributions",
        json={"amount": "100.00"},
        headers=AUTH,
    )
    acts = st_client.get(f"/api/v1/piggy/savings-jars/{jar_id}/activities", headers=AUTH).json()
    act_id = acts[0]["id"]
    g1 = st_client.get(f"/api/v1/piggy/streaks/{st_id}?reference_date={today_str}", headers=AUTH).json()
    assert g1["current_streak"] == 1
    assert g1["longest_streak"] == 1
    assert g1["current_period_remaining"] == "0.00"

    # Reverse contribution -> recalculates back to 0!
    st_client.post(f"/api/v1/piggy/savings-jars/{jar_id}/activities/{act_id}/reverse", headers=AUTH)
    g2 = st_client.get(f"/api/v1/piggy/streaks/{st_id}?reference_date={today_str}", headers=AUTH).json()
    assert g2["current_streak"] == 0
    assert g2["current_period_amount"] == "0.00"

    # Pause -> Resume -> End
    assert st_client.post(f"/api/v1/piggy/streaks/{st_id}/pause", headers=AUTH).json()["status"] == "PAUSED"
    assert st_client.post(f"/api/v1/piggy/streaks/{st_id}/resume", headers=AUTH).json()["status"] == "ACTIVE"
    assert st_client.post(f"/api/v1/piggy/streaks/{st_id}/end", headers=AUTH).json()["status"] == "ENDED"
    assert st_client.post(f"/api/v1/piggy/streaks/{st_id}/pause", headers=AUTH).status_code == 422

    # User isolation
    assert st_client.get(f"/api/v1/piggy/streaks/{st_id}", headers=OTHER).status_code == 404
