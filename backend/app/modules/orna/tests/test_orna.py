"""Unit and API tests for the isolated Orna module."""

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from app.modules.orna.api.router import get_orna_service, router
from app.modules.orna.repositories.sqlite_repo import OrnaSQLiteRepository
from app.modules.orna.services.service import OrnaService
from app.core.auth import get_current_user, get_supabase_client, get_user_id
from app.platform.storage import LocalDiskStorage
from fastapi import Depends


@pytest.fixture()
def orna_client(tmp_path):
    repo = OrnaSQLiteRepository(db_path=str(tmp_path / "orna_test.sqlite3"))
    storage = LocalDiskStorage(root_dir=str(tmp_path / "media"), allowed_extensions={".jpg", ".png"})

    app = FastAPI()
    app.include_router(router, prefix="/api/v1/orna")

    def _override_service(user=Depends(get_current_user)):
        return OrnaService(user_id=get_user_id(user), repository=repo, storage=storage)

    app.dependency_overrides[get_supabase_client] = lambda: None
    app.dependency_overrides[get_orna_service] = _override_service
    return TestClient(app)


def test_orna_health(orna_client):
    res = orna_client.get("/api/v1/orna/health")
    assert res.status_code == 200
    assert res.json()["module"] == "orna"


def test_orna_crud_and_user_isolation(orna_client):
    headers_a = {"Authorization": "Bearer dev-user-a"}
    headers_b = {"Authorization": "Bearer dev-user-b"}

    cats = orna_client.get("/api/v1/orna/categories", headers=headers_a)
    assert cats.status_code == 200
    assert len(cats.json()) == 10
    ring_cat_id = cats.json()[0]["id"]

    created = orna_client.post(
        "/api/v1/orna/items",
        headers=headers_a,
        json={
            "name": "Solitaire Ring",
            "category_id": ring_cat_id,
            "purchase_price": "120000",
            "metal_details": {"metal_type": "Platinum", "purity": "950", "weight_grams": 4.2},
            "gemstone_details": [{"stone_type": "Diamond", "carat_weight": 0.75, "stone_count": 1}],
        },
    )
    assert created.status_code == 201
    item_id = created.json()["id"]
    assert created.json()["purchase_price"] == "120000.00"

    # Other user cannot see user A's item
    other_list = orna_client.get("/api/v1/orna/items", headers=headers_b)
    assert other_list.status_code == 200
    assert other_list.json() == []

    # Upload photo and verify dashboard
    photo_res = orna_client.post(
        f"/api/v1/orna/items/{item_id}/photos",
        headers=headers_a,
        files={"file": ("ring.jpg", b"fake-jpeg-bytes", "image/jpeg")},
    )
    assert photo_res.status_code == 201

    dash = orna_client.get("/api/v1/orna/dashboard", headers=headers_a)
    assert dash.status_code == 200
    assert dash.json()["total_items"] == 1
    assert dash.json()["items_with_photos_count"] == 1
    assert dash.json()["total_purchase_value"] == "120000.00"

    # Edit item: clear metal details
    updated = orna_client.patch(
        f"/api/v1/orna/items/{item_id}",
        headers=headers_a,
        json={"name": "Solitaire Ring Updated", "category_id": ring_cat_id, "clear_metal_details": True},
    )
    assert updated.status_code == 200
    assert updated.json()["metal_details"] is None

    # Delete item
    deleted = orna_client.delete(f"/api/v1/orna/items/{item_id}", headers=headers_a)
    assert deleted.status_code == 204
    assert orna_client.get("/api/v1/orna/dashboard", headers=headers_a).json()["total_items"] == 0


def test_registered_in_tess():
    from app.main import app
    assert TestClient(app).get("/api/v1/orna/health").json() == {"status": "ok", "module": "orna"}


def test_wear_history_atomic_idempotent_and_private(orna_client):
    a = {"Authorization": "Bearer dev-user-a"}
    b = {"Authorization": "Bearer dev-user-b"}
    prefix = "/api/v1/orna"
    ids = [
        orna_client.post(prefix + "/items", headers=a, json={"name": name}).json()["id"]
        for name in ["Ring", "Chain"]
    ]
    payload = {"event_id": "wear-1", "item_ids": ids, "worn_at": "2025-01-01T12:00:00Z"}
    assert orna_client.post(prefix + "/wear-history", headers=a, json=payload).status_code == 201
    assert orna_client.post(prefix + "/wear-history", headers=a, json=payload).status_code == 201
    assert len(orna_client.get(prefix + "/wear-history", headers=a).json()) == 2
    assert orna_client.get(prefix + "/wear-history", headers=b).json() == []
    assert orna_client.post(prefix + "/wear-history", headers=a, json={
        **payload, "event_id": "invalid", "item_ids": [ids[0], "missing"]
    }).status_code == 404
    assert len(orna_client.get(prefix + "/wear-history", headers=a).json()) == 2
    assert orna_client.patch(prefix + "/wear-history/wear-1", headers=b, json={"worn_at": "2025-02-01T12:00:00Z"}).status_code == 404
    updated = orna_client.patch(prefix + "/wear-history/wear-1", headers=a, json={"worn_at": "2025-02-01T12:00:00Z"})
    assert updated.status_code == 200
    assert all(row["worn_at"].startswith("2025-02-01") for row in updated.json())
    assert orna_client.delete(prefix + "/wear-history/wear-1", headers=b).status_code == 404
    assert orna_client.delete(prefix + "/wear-history/wear-1", headers=a).status_code == 204
    assert orna_client.get(prefix + "/wear-history", headers=a).json() == []
    assert orna_client.post(prefix + "/wear-history", headers=a, json=payload).status_code == 400


def test_photo_content_private(orna_client):
    a = {"Authorization": "Bearer dev-user-a"}
    b = {"Authorization": "Bearer dev-user-b"}
    prefix = "/api/v1/orna"
    item = orna_client.post(prefix + "/items", headers=a, json={"name": "Private ring"}).json()
    url = prefix + "/items/" + item["id"] + "/photos"
    photo = orna_client.post(url, headers=a, files={"file": ("ring.jpg", b"photo-fixture", "image/jpeg")})
    assert photo.status_code == 201
    content_url = url + "/" + photo.json()["id"] + "/content"
    assert orna_client.get(content_url, headers=a).content == b"photo-fixture"
    assert orna_client.get(content_url, headers=b).status_code == 404
    assert orna_client.get(content_url).status_code in {401, 403}
