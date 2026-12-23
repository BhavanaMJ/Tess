"""Regression tests for authoritative Wardrobe persistence across restarts."""

from unittest.mock import MagicMock
from app.schemas.wardrobe import GarmentCreate, LaundryStatusEnum
from app.schemas.laundry import GarmentLaundryStatusUpdate
from app.services.wardrobe.service import WardrobeService, _SESSION_WARDROBE_STORE
from app.services.wardrobe.laundry_service import LaundryService


def test_laundry_updates_survive_session_cache_clear():
    user_id = "user-restart-persist"
    mock_supabase = MagicMock()
    mock_supabase.table.side_effect = RuntimeError("Offline SQLite mode")

    wardrobe_svc = WardrobeService(supabase=mock_supabase, user_id=user_id)
    laundry_svc = LaundryService(supabase=mock_supabase, user_id=user_id, wardrobe_service=wardrobe_svc)

    # Create garment
    garment = wardrobe_svc.create_item(
        GarmentCreate(
            id="CLO-PERSIST-1",
            name="Persistence Test Shirt",
            main_category="Tops",
            primary_color="Blue",
            laundry_status=LaundryStatusEnum.CLEAN,
        )
    )
    assert garment.laundry_status == "CLEAN"

    # Transition WORN -> WASHING -> CLEAN
    laundry_svc.update_garment_laundry_status(
        "CLO-PERSIST-1",
        GarmentLaundryStatusUpdate(laundry_status=LaundryStatusEnum.WORN, source="MANUAL"),
    )
    laundry_svc.update_garment_laundry_status(
        "CLO-PERSIST-1",
        GarmentLaundryStatusUpdate(laundry_status=LaundryStatusEnum.WASHING, source="MANUAL"),
    )
    updated = laundry_svc.update_garment_laundry_status(
        "CLO-PERSIST-1",
        GarmentLaundryStatusUpdate(laundry_status=LaundryStatusEnum.CLEAN, source="MANUAL"),
    )
    assert updated.laundry_status == "CLEAN"
    assert updated.wear_count >= 1
    assert updated.wash_count >= 1

    # Simulate server restart by clearing in-memory session store
    _SESSION_WARDROBE_STORE.pop(user_id, None)
    restarted_wardrobe_svc = WardrobeService(supabase=mock_supabase, user_id=user_id)
    reloaded = restarted_wardrobe_svc.get_item("CLO-PERSIST-1")

    assert reloaded is not None
    assert reloaded.laundry_status == "CLEAN"
    assert reloaded.wear_count >= 1
    assert reloaded.wash_count >= 1

