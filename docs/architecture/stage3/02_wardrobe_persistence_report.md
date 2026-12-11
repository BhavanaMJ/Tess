# Deliverable 2: Wardrobe Persistence Consistency Report

## 1. Investigation Findings
Prior to Stage 3, Smart Wardrobe exhibited a **split-brain persistence model**:
- `WardrobeService` (`app/services/wardrobe/service.py`) persisted garments to **Supabase** (when available), **SQLite** (`LocalWardrobeDB` in `wardrobe.sqlite3`), and an in-memory/JSON cache (`_SESSION_WARDROBE_STORE`), reading from `LocalWardrobeDB` first on local fallback.
- `LaundryService` (`app/services/wardrobe/laundry_service.py`) and `OutfitService` (`app/services/wardrobe/outfit_service.py`) mutated and read `_SESSION_WARDROBE_STORE` directly without updating `LocalWardrobeDB`.
- `LocalWardrobeDB` (`wardrobe_items` table) lacked `wash_count`, `last_washed_date`, and `active_batch_id` columns.
- Result: Updating laundry status (`CLEAN -> WORN` or completing a wash) left `LocalWardrobeDB` stale, causing `GET /api/v1/wardrobe/items/{id}` to return `CLEAN` even after transitions and causing 5 test failures (`test_wardrobe_laundry.py`, `test_wardrobe_outfit.py`).

## 2. Authoritative Persistence Model Established
| Domain Entity | Authoritative Local Store | Remote Store (Optional) |
| :--- | :--- | :--- |
| **Garments (`wardrobe_items`)** | `LocalWardrobeDB` (`wardrobe.sqlite3`) via `WardrobeService.update_item_fields()` | Supabase `wardrobe_items` |
| **Capture Jobs & Candidates** | `LocalWardrobeDB` (`wardrobe_capture_jobs`, `wardrobe_garment_candidates`) | Supabase `wardrobe_capture_*` |
| **Bulk Import Batches & Files** | `LocalWardrobeDB` (`wardrobe_bulk_import_*`) | Local-first |
| **Outfit Calendar & Weather** | `LocalWardrobeDB` (`outfit_plans`, `outfit_calendar_wear_records`, `weather_cache`) | Supabase `outfit_*` |
| **Laundry Batches / History & Outfits** | In-memory session stores (`_SESSION_BATCHES_STORE`, `_SESSION_OUTFITS_STORE`) | Supabase `laundry_*`, `outfits` |

## 3. Changes Implemented
- Added safe, non-destructive `ALTER TABLE` columns (`wash_count`, `last_washed_date`, `active_batch_id`) to `LocalWardrobeDB._init_db()` and `save_item()`.
- Added `WardrobeService.update_item_fields(item_id, fields)` to atomically update `LocalWardrobeDB` and sync `_SESSION_WARDROBE_STORE`.
- Updated `LaundryService` (6 sites) and `OutfitService` (2 sites) to read/write through `WardrobeService.get_items()` and `WardrobeService.update_item_fields()`.
- Added restart-persistence regression test in `backend/tests/test_wardrobe_persistence.py`.

