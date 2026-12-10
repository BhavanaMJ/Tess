# TESS — Outfit Calendar Implementation Report

**Branch:** `fix/outfit-calendar-reliability`  
**Date:** 2026-12-09

## 1. Files Changed
- **`backend/app/core/local_db.py`**:
  - Added durable `outfit_plans` and `outfit_calendar_wear_records` tables (with `UNIQUE(user_id, idempotency_key)`) and CRUD methods.
  - Added `wear_count` and `last_worn_date` columns (via safe `PRAGMA table_info` + `ALTER TABLE`) to `wardrobe_items`.
- **`backend/app/services/wardrobe/calendar_service.py`**:
  - Replaced `_SESSION_PLANS_STORE` and `_SESSION_CALENDAR_WEAR_STORE` reads/writes with durable `LocalWardrobeDB` + best-effort Supabase sync.
  - Fixed `record_actual_wear` to enforce `idempotency_key`, update constituent garments in `LocalWardrobeDB` (`laundry_status="WORN"`, `wear_count += 1`, `last_worn_date`), and only mark `plan_id` as `is_worn=True` when `plan["outfit_id"] == req.outfit_id` (Workflow A vs Workflow B).
  - Fixed `get_unused_garments` to return `status_category` (`NEVER_WORN | INACTIVE_LONG_TERM | MISSING_DATA`) and canonical `main_category` / `thumbnail_ref`.
  - Fixed `check_repetition` to read persistent wear history from SQLite.
- **`backend/app/services/wardrobe/weather_service.py`**:
  - Removed hardcoded San Francisco coordinates (`37.7749, -122.4194`); returns `is_forecast_available=False` (`LOCATION_UNAVAILABLE`) when coordinates are not configured.
- **`flutter_app/lib/features/wardrobe/data/repositories/calendar_repository_impl.dart`**:
  - Removed fake-success offline fallbacks from `createPlan`, `updatePlan`, `deletePlan`, and `recordActualWear` so errors propagate honestly.
- **`backend/tests/test_wardrobe_calendar.py`**:
  - Added `test_weather_missing_coordinates_returns_unavailable` and `test_unused_garments_schema_status_category`.

## 2. Database Changes
- SQLite `LocalWardrobeDB` (`backend/app/data/wardrobe.sqlite3`): Added `outfit_plans`, `outfit_calendar_wear_records`, and `wear_count`/`last_worn_date` columns on `wardrobe_items`.
- Supabase PostgreSQL: No new SQL migration file needed (`005_outfit_calendar.sql` already defines `outfit_plans`, `outfit_calendar_wear_records`, `weather_cache`).

