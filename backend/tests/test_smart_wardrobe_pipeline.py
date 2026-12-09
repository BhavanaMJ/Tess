import io
import os
import pytest
from PIL import Image
from fastapi.testclient import TestClient

from app.main import app
from app.core.local_db import LocalWardrobeDB
from app.services.wardrobe.vision_provider import GarmentVisionProvider, VisionCandidateResult
from app.schemas.wardrobe_capture import CaptureJobQualityStateEnum

client = TestClient(app)
DEV_HEADERS = {"Authorization": "Bearer dev-token"}
OTHER_HEADERS = {"Authorization": "Bearer dev-user-2"}


class MockFastVisionProvider(GarmentVisionProvider):
    @property
    def provider_name(self) -> str:
        return "MOCK_FAST_PROVIDER"

    async def detect_and_segment(self, image_bytes: bytes, filename: str):
        img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        buf = io.BytesIO()
        img.resize((200, 200)).save(buf, format="JPEG")
        return [
            VisionCandidateResult(
                suggested_name="Blue Cotton Shirt",
                main_category="Tops",
                subcategory="Shirt",
                primary_color="Blue",
                pattern="Solid",
                processed_image_bytes=buf.getvalue(),
                original_crop_bytes=buf.getvalue(),
                quality_state=CaptureJobQualityStateEnum.LOCAL_NEURAL_PROCESSING.value,
                vlm_status="SKIPPED",
            )
        ]


def _make_jpeg(w=200, h=200, color=(40, 90, 180)) -> bytes:
    img = Image.new("RGB", (w, h), color)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    return buf.getvalue()


def test_phase1_rejects_unsupported_extension_and_mime():
    res = client.post(
        "/api/v1/wardrobe/capture/jobs",
        files={"image": ("notes.txt", b"hello world", "text/plain")},
        headers=DEV_HEADERS,
    )
    assert res.status_code == 400
    assert "extension" in res.json()["detail"].lower() or "mime" in res.json()["detail"].lower()


def test_phase1_rejects_oversized_image():
    # > 15MB payload
    oversized = b"\xff\xd8\xff" + (b"0" * (15 * 1024 * 1024 + 100))
    res = client.post(
        "/api/v1/wardrobe/capture/jobs",
        files={"image": ("huge.jpg", oversized, "image/jpeg")},
        headers=DEV_HEADERS,
    )
    assert res.status_code == 400
    assert "15mb" in res.json()["detail"].lower()


def test_phase1_rejects_missing_auth():
    res = client.post(
        "/api/v1/wardrobe/capture/jobs",
        files={"image": ("shirt.jpg", _make_jpeg(), "image/jpeg")},
    )
    assert res.status_code in (401, 403)


def test_phase1_durable_sqlite_job_survives_restart_and_private_image_auth(monkeypatch):
    from app.api import wardrobe_capture
    from app.services.wardrobe.capture_service import WardrobeCaptureService

    def _mock_service_factory(user=None, supabase=None):
        return WardrobeCaptureService(supabase, "d6dd3895-95c9-414b-8f08-863ba3985492", vision_provider=MockFastVisionProvider())

    app.dependency_overrides[wardrobe_capture.get_capture_service] = _mock_service_factory
    try:
        res = client.post(
            "/api/v1/wardrobe/capture/jobs",
            files={"image": ("shirt.jpg", _make_jpeg(), "image/jpeg")},
            headers=DEV_HEADERS,
        )
        assert res.status_code == 201
        job = res.json()
        job_id = job["id"]
        orig_ref = job["original_image_ref"]
        cand_id = job["candidates"][0]["id"]

        # Verify job persisted in SQLite directly (survives backend restart)
        db = LocalWardrobeDB.get_instance()
        db_job = db.get_capture_job(job_id, "d6dd3895-95c9-414b-8f08-863ba3985492")
        assert db_job is not None
        assert db_job["status"] == "AWAITING_APPROVAL"
        db_cands = db.get_capture_candidates(job_id, "d6dd3895-95c9-414b-8f08-863ba3985492")
        assert len(db_cands) == 1

        # Private image endpoint requires auth
        unauth_img = client.get(orig_ref)
        assert unauth_img.status_code == 401

        # Cross-user access denied
        cross_img = client.get(orig_ref, headers=OTHER_HEADERS)
        assert cross_img.status_code == 403

        # Owner access via ?token=dev-token succeeds
        owner_img = client.get(f"{orig_ref}?token=dev-token")
        assert owner_img.status_code == 200
        assert len(owner_img.content) > 0

        # Replace candidate catalogue image
        new_img = _make_jpeg(250, 250, (200, 40, 40))
        rep = client.post(
            f"/api/v1/wardrobe/capture/candidates/{cand_id}/image",
            files={"image": ("custom.jpg", new_img, "image/jpeg")},
            headers=DEV_HEADERS,
        )
        assert rep.status_code == 200
        assert "custom" in rep.json()["processed_image_ref"]
    finally:
        app.dependency_overrides.clear()


def test_phase2_detector_zero_garments_returns_empty():
    from app.services.wardrobe.detector import U2NetSalientGarmentDetector

    # Blank uniform wall/background -> should return 0 detections
    blank = Image.new("RGB", (400, 400), (240, 240, 240))
    detector = U2NetSalientGarmentDetector()
    _, boxes = detector.detect(blank)
    assert boxes == []


def test_phase2_and_3_detector_three_separated_garments_and_catalogue():
    from app.services.wardrobe.detector import U2NetSalientGarmentDetector
    from app.services.wardrobe.catalogue_generator import CatalogueGenerator

    # 3 distinct garments on neutral light background
    canvas = Image.new("RGB", (900, 600), (248, 248, 248))
    canvas.paste(Image.new("RGB", (200, 400), (25, 45, 110)), (40, 100))
    canvas.paste(Image.new("RGB", (200, 400), (140, 30, 50)), (350, 100))
    canvas.paste(Image.new("RGB", (200, 400), (30, 110, 60)), (660, 100))

    detector = U2NetSalientGarmentDetector()
    _, boxes = detector.detect(canvas)
    assert len(boxes) == 3

    cat_gen = CatalogueGenerator()
    for box in boxes:
        assert 0.0 <= box.confidence <= 1.0
        cat_bytes = cat_gen.create_catalogue_image(box.rgba_crop)
        cat_img = Image.open(io.BytesIO(cat_bytes))
        assert cat_img.size == (800, 800)
        # Neutral studio background check at top-left corner (#FAFAFA)
        corner_px = cat_img.getpixel((5, 5))
        assert all(c >= 245 for c in corner_px)


def test_phase4_ollama_structured_json_and_unavailable_fallback(monkeypatch):
    from app.services.wardrobe.vision_provider import OllamaVisionProvider
    import asyncio

    provider = OllamaVisionProvider(base_url="http://127.0.0.1:11434", model_name="moondream:latest")

    # 1. Valid structured JSON from Ollama (including Bottomwear alias normalization + Ethnic Wear)
    monkeypatch.setattr(
        provider,
        "_query_vlm",
        lambda img_bytes, prompt: (
            '{"main_category": "Ethnicwear", "subcategory": "Kurta", "primary_color": "Wine", '
            '"pattern": "Embroidered", "sleeve_length": "3/4 Sleeves", "neckline": "Round Neck", '
            '"style": "Festive", "occasion_suitability": ["Festive", "Family Gathering"]}',
            "SUCCESS",
        ),
    )
    def _make_garment_photo(w=300, h=500, color=(110, 25, 45)) -> bytes:
        canvas = Image.new("RGB", (w, h), (245, 245, 245))
        canvas.paste(Image.new("RGB", (w - 80, h - 80), color), (40, 40))
        buf = io.BytesIO()
        canvas.save(buf, format="JPEG", quality=90)
        return buf.getvalue()

    res_ok = asyncio.run(provider.detect_and_segment(_make_garment_photo(300, 500, (110, 25, 45)), "kurta.jpg"))
    assert len(res_ok) == 1
    assert res_ok[0].main_category == "Ethnic Wear"
    assert res_ok[0].subcategory == "Kurta"
    assert res_ok[0].fabric_material is None  # Never fabricated from photo
    assert res_ok[0].brand is None
    assert res_ok[0].vlm_status == "SUCCESS"

    # 2. Ollama unavailable / timed out -> candidate still preserved for manual review
    monkeypatch.setattr(provider, "_query_vlm", lambda img_bytes, prompt: (None, "TIMED_OUT"))
    res_down = asyncio.run(provider.detect_and_segment(_make_garment_photo(300, 400, (30, 80, 160)), "shirt.jpg"))
    assert len(res_down) == 1
    assert res_down[0].vlm_status == "TIMED_OUT"
    assert res_down[0].quality_state == "NEEDS_MANUAL_REVIEW"
    assert res_down[0].processed_image_bytes is not None
    assert res_down[0].fabric_material is None


class MockMultiGarmentProvider(GarmentVisionProvider):
    @property
    def provider_name(self) -> str:
        return "MOCK_MULTI_PROVIDER"

    async def detect_and_segment(self, image_bytes: bytes, filename: str):
        img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        buf = io.BytesIO()
        img.resize((200, 200)).save(buf, format="JPEG")
        return [
            VisionCandidateResult(
                suggested_name="Navy Linen Kurta",
                main_category="Ethnicwear",  # Alias to be normalized on registration
                subcategory="Kurta",
                primary_color="Navy Blue",
                pattern="Solid",
                processed_image_bytes=buf.getvalue(),
                original_crop_bytes=buf.getvalue(),
            ),
            VisionCandidateResult(
                suggested_name="Cream Lounge Pants",
                main_category="Bottomwear",  # Alias to be normalized on registration
                subcategory="Lounge Pants",
                primary_color="Cream",
                pattern="Solid",
                processed_image_bytes=buf.getvalue(),
                original_crop_bytes=buf.getvalue(),
            ),
            VisionCandidateResult(
                suggested_name="False Shadow Detection",
                main_category="Tops",
                subcategory="Shirt",
                primary_color="Grey",
                processed_image_bytes=buf.getvalue(),
            ),
        ]


def test_phase6_and_7_batch_registration_idempotency_and_wardrobe_integration():
    from app.api import wardrobe_capture
    from app.services.wardrobe.capture_service import WardrobeCaptureService

    test_uid = "test-smart-wardrobe-user"
    test_headers = {"Authorization": "Bearer dev_smart_test"}
    db = LocalWardrobeDB.get_instance()

    # Clean up any leftover test user items
    for existing in db.get_items(test_uid, include_archived=True):
        db.delete_item(existing["id"], test_uid, hard_delete=True)

    def _factory(user=None, supabase=None):
        return WardrobeCaptureService(supabase, test_uid, vision_provider=MockMultiGarmentProvider())

    app.dependency_overrides[wardrobe_capture.get_capture_service] = _factory
    try:
        # 1. Upload & detect 3 candidates
        res = client.post(
            "/api/v1/wardrobe/capture/jobs",
            files={"image": ("outfit.jpg", _make_jpeg(), "image/jpeg")},
            headers=test_headers,
        )
        assert res.status_code == 201
        job = res.json()
        job_id = job["id"]
        cands = job["candidates"]
        assert len(cands) == 3

        # 2. Exclude the 3rd false detection before approval
        excl = client.patch(
            f"/api/v1/wardrobe/capture/candidates/{cands[2]['id']}",
            json={"is_included": False},
            headers=test_headers,
        )
        assert excl.status_code == 200
        assert excl.json()["is_included"] is False

        # Verify permanent wardrobe still has 0 items before approval
        inv_before = client.get("/api/v1/wardrobe/items", headers={"Authorization": "Bearer dev-token"})
        assert db.get_items(test_uid) == []

        # 3. Confirm batch registration of the 2 included candidates
        conf = client.post(
            f"/api/v1/wardrobe/capture/jobs/{job_id}/confirm",
            json={},
            headers=test_headers,
        )
        assert conf.status_code == 200
        conf_data = conf.json()
        assert conf_data["success"] is True
        assert conf_data["registered_count"] == 2
        assert len(conf_data["registered_garment_ids"]) == 2

        # 4. Idempotency: repeated approval does NOT create duplicates
        conf_again = client.post(
            f"/api/v1/wardrobe/capture/jobs/{job_id}/confirm",
            json={},
            headers=test_headers,
        )
        assert conf_again.status_code == 200
        assert conf_again.json()["registered_count"] == 0

        # 5. Verify canonical normalization & laundry_status=None in SQLite
        saved_items = db.get_items(test_uid)
        assert len(saved_items) == 2
        cats = {item["main_category"] for item in saved_items}
        assert cats == {"Ethnic Wear", "Bottoms"}
        for item in saved_items:
            assert item["laundry_status"] is None

        # 6. Cross-user confirm blocked (restore real dependency)
        app.dependency_overrides.clear()
        cross_conf = client.post(
            f"/api/v1/wardrobe/capture/jobs/{job_id}/confirm",
            json={},
            headers=OTHER_HEADERS,
        )
        assert cross_conf.status_code in (404, 403)
    finally:
        app.dependency_overrides.clear()
        for existing in db.get_items(test_uid, include_archived=True):
            db.delete_item(existing["id"], test_uid, hard_delete=True)


def test_bulk_import_nested_corrupt_duplicates_resume_and_confirm(tmp_path):
    from app.api import wardrobe_capture
    from app.services.wardrobe.bulk_import_service import BulkWardrobeImportService

    # Create temporary import folder with nested dirs, valid images, duplicate, corrupt, and unsupported
    nested = tmp_path / "ethnic"
    nested.mkdir()
    import time
    salt = (int(time.time() * 10) % 150) + 30
    shirt_bytes = _make_jpeg(250, 250, (salt, 70, 150))
    (tmp_path / "shirt.jpg").write_bytes(shirt_bytes)
    (tmp_path / "shirt_copy.jpg").write_bytes(shirt_bytes)  # Exact duplicate, different filename
    (nested / "kurta.png").write_bytes(_make_jpeg(250, 400, (120, salt, 50)))
    (tmp_path / "corrupt.jpg").write_bytes(b"not-a-valid-image")
    (tmp_path / "readme.txt").write_text("ignore me")

    bulk_uid = "test-bulk-import-user"
    bulk_headers = {"Authorization": "Bearer dev_bulk_test"}
    db = LocalWardrobeDB.get_instance()
    for existing in db.get_items(bulk_uid, include_archived=True):
        db.delete_item(existing["id"], bulk_uid, hard_delete=True)

    def _bulk_factory(user=None, supabase=None):
        return BulkWardrobeImportService(supabase, bulk_uid, vision_provider=MockFastVisionProvider())

    app.dependency_overrides[wardrobe_capture.get_bulk_import_service] = _bulk_factory
    try:
        # 1. Start bulk import
        res = client.post(
            "/api/v1/wardrobe/capture/bulk-import",
            json={"folder_path": str(tmp_path)},
            headers=bulk_headers,
        )
        assert res.status_code == 201, res.text
        batch = res.json()
        batch_id = batch["id"]
        assert batch["total_discovered"] == 4  # readme.txt ignored
        assert batch["images_processed"] == 3
        assert batch["images_failed"] == 1  # corrupt.jpg failed gracefully
        assert batch["garments_detected"] == 3
        assert batch["duplicates_flagged"] >= 1

        # 2. Resume batch -> idempotent, does not reprocess or fail on already-processed files
        res_resume = client.post(
            "/api/v1/wardrobe/capture/bulk-import",
            json={"folder_path": str(tmp_path), "batch_id": batch_id},
            headers=bulk_headers,
        )
        assert res_resume.status_code == 201
        assert res_resume.json()["images_processed"] == 3

        # 3. Bulk approve all detected candidates
        conf = client.post(
            f"/api/v1/wardrobe/capture/bulk-import/{batch_id}/confirm",
            json={},
            headers=bulk_headers,
        )
        assert conf.status_code == 200
        assert conf.json()["success"] is True
        assert conf.json()["registered_count"] == 2

        # 4. Repeated bulk approval -> 0 duplicates
        conf2 = client.post(
            f"/api/v1/wardrobe/capture/bulk-import/{batch_id}/confirm",
            json={},
            headers=bulk_headers,
        )
        assert conf2.status_code == 200
        assert conf2.json()["registered_count"] == 0

        # 5. Verify 2 unique items persisted in SQLite wardrobe_items (duplicate not double-registered)
        assert len(db.get_items(bulk_uid)) == 2
    finally:
        app.dependency_overrides.clear()
        for existing in db.get_items(bulk_uid, include_archived=True):
            db.delete_item(existing["id"], bulk_uid, hard_delete=True)


def test_catalogue_pack_importer_20_items_idempotent_and_invalid_image(tmp_path):
    from app.services.wardrobe.catalogue_pack_importer import CataloguePackImporter
    from app.core.auth import get_supabase_client

    pack_uid = "test-catalogue-pack-user"
    db = LocalWardrobeDB.get_instance()
    for existing in db.get_items(pack_uid, include_archived=True):
        db.delete_item(existing["id"], pack_uid, hard_delete=True)

    try:
        importer = CataloguePackImporter(get_supabase_client(), pack_uid)
        pack_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
            "TESS_Wardrobe_Individual_Catalogue_Pack",
        )
        res1 = importer.import_pack(pack_dir)
        assert res1["total_records"] == 20
        assert res1["valid_images"] == 20
        assert res1["imported_count"] == 20
        assert res1["failed_count"] == 0

        # Idempotent re-run
        res2 = importer.import_pack(pack_dir)
        assert res2["imported_count"] == 0
        assert res2["skipped_duplicates_count"] == 20

        # Invalid image causes visible failure
        bad_pack = tmp_path / "bad_pack"
        (bad_pack / "catalogue_images").mkdir(parents=True)
        (bad_pack / "catalogue_images" / "bad.jpg").write_bytes(b"corrupt")
        import json
        (bad_pack / "wardrobe_metadata.json").write_text(json.dumps([{
            "item_id": "WRD-BAD-1",
            "name": "Bad Item",
            "category": "Top",
            "color_and_pattern": "Red",
            "catalogue_image": "catalogue_images/bad.jpg",
        }]))
        res_bad = importer.import_pack(str(bad_pack))
        assert res_bad["failed_count"] == 1
        assert res_bad["imported_count"] == 0
    finally:
        for existing in db.get_items(pack_uid, include_archived=True):
            db.delete_item(existing["id"], pack_uid, hard_delete=True)
