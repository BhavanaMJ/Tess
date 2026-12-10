# TESS — Outfit Calendar Repair Audit

**Branch:** `fix/outfit-calendar-reliability`  
**Date:** 2026-12-09

## 1. Existing Architecture
- **Backend:** `backend/app/api/wardrobe_calendar.py` → `CalendarService` (`calendar_service.py`) + `WeatherService` (`weather_service.py`) + `OutfitService` (`outfit_service.py`) + `LocalWardrobeDB` (`local_db.py`).
- **Database Schema:** `backend/migrations/005_outfit_calendar.sql` (`outfit_plans`, `outfit_calendar_wear_records`, `weather_cache`).
- **Flutter:** `calendar_repository_impl.dart`, `calendar_api_service.dart`, `calendar_controller.dart`, `outfit_calendar_screen.dart`, `outfit_plan_screen.dart`, `actual_wear_screen.dart`, `calendar_day_screen.dart`.

## 2. Confirmed Bugs
1. **In-Memory-Only Calendar Storage (`calendar_service.py`):** `_SESSION_PLANS_STORE` and `_SESSION_CALENDAR_WEAR_STORE` lose all plans and wear history on backend restart when Supabase returns `PGRST205`.
2. **False-Success Fallbacks (`calendar_repository_impl.dart`):** `createPlan`, `updatePlan`, `deletePlan`, and `recordActualWear` catch API errors and return fabricated success records.
3. **Actual Wear Sync Failure (`test_wardrobe_calendar.py`):** 2 baseline tests fail (`assert 'CLEAN' == 'WORN'`) because `wear_outfit` updates `_SESSION_WARDROBE_STORE` instead of `LocalWardrobeDB`.
4. **Hardcoded San Francisco & Simulated Weather (`weather_service.py`):** Defaults to `37.7749, -122.4194` and marks simulated weather as `is_forecast_available=True`.
5. **Unused Garment Schema Mismatch (`calendar_service.py`):** Constructs `days_unused` instead of `status_category` (`NEVER_WORN | INACTIVE_LONG_TERM | MISSING_DATA`).
6. **Silent Error Swallowing (`calendar_controller.dart`):** `loadUpcomingPlans`, `loadHistory`, `loadIntelligence` swallow errors without surfacing UI error states.

## 3. Proposed Fixes
- **Stage 1:** Add durable `outfit_plans` and `outfit_calendar_wear_records` (with `UNIQUE(user_id, idempotency_key)`) to `LocalWardrobeDB` and migrate `CalendarService` reads/writes to SQLite + best-effort Supabase.
- **Stage 2:** Remove fake fallbacks in `calendar_repository_impl.dart`; surface real errors in `outfit_plan_screen.dart` and `actual_wear_screen.dart`.
- **Stage 3:** Fix `CalendarService.record_actual_wear` to update constituent garments in `LocalWardrobeDB` (`laundry_status='WORN'`, `wear_count += 1`), enforce `idempotency_key`, and handle Workflow A/B/C.
- **Stage 4–5:** Remove hardcoded SF coordinates and simulated `is_forecast_available=True` in `weather_service.py`; fix `UnusedGarmentItem` `status_category` and persistent repetition checks.
- **Stage 6–7:** Fix `CalendarController` month/year navigation & error states, run full backend + Flutter tests + `flutter analyze`.

