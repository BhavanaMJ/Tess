# TESS Test Baseline & Failure Categorization

> **Baseline Date:** 2026-12-11 (prior to Stage 2 code changes)  
> **Branch:** `feature/modular-monolith-foundation`

---

## 1. Suite Totals

| Suite | Command | Passed | Failed | Duration |
| :--- | :--- | :---: | :---: | :---: |
| **Backend (`pytest`)** | `cd backend && python3 -m pytest -q` | **140** | **10** | 345.48s |
| **Flutter (`flutter test`)** | `cd flutter_app && flutter test --no-pub` | **231** | **0** | 28s |
| **Desktop (`vitest`)** | `cd desktop && npm test` | **113** (12 files) | **0** | 12.16s |

---

## 2. Categorized Backend Failures (10 Total)

### Category A: Test-Design & Environmental Coupling (`test_wardrobe_capture.py` — 5 failures)
- `test_create_capture_job_single_garment_never_split`
- `test_get_job_and_candidates`
- `test_update_candidate_attributes_and_exclusion`
- `test_confirm_and_register_approved_garments`
- `test_retry_capture_job`
- **Observed Error:** `assert data["total_detected"] == 1` -> `0 == 1`, and `assert len(cand_res.json()) >= 1` -> `0 >= 1`.
- **Root Cause:**
  1. **Synthetic Image vs Real Neural Detector (Test Design):** Tests generate uniform solid-color JPEGs (`_generate_test_image`) and pass them to the live `U2NetSalientGarmentDetector`, which returns `foreground ratio=0.0000` (no foreground object).
  2. **Live External Dependencies (Environmental):** Tests make real HTTP requests to `supabase.co` (`404 PGRST205` fallback to SQLite) and `OllamaVisionProvider` (`moondream:latest`) without test doubles.

### Category B: Split-Brain Persistence Drift (`test_wardrobe_laundry.py` — 4, `test_wardrobe_outfit.py` — 1)
- `test_individual_status_transition_and_wear_count` (`assert 'CLEAN' == 'WORN'`)
- `test_wash_count_increment_on_completed_wash`
- `test_create_and_manage_laundry_batch`
- `test_batch_individual_override_preservation`
- `test_wear_outfit_updates_laundry_and_wear_counts`
- **Root Cause (Pre-Existing Implementation Issue):** `WardrobeService` reads/writes `LocalWardrobeDB` (SQLite) when Supabase tables are absent (`PGRST205`), while `LaundryService` and `OutfitService` update in-memory `_SESSION_WARDROBE_STORE` without updating `LocalWardrobeDB.wardrobe_items`, causing `GET /api/v1/wardrobe/items/{id}` to return stale `CLEAN` state.
- **Stage 2 Disposition:** Explicitly documented as pre-existing; not modified in Stage 2 per the prohibition on rewriting Smart Wardrobe internals.

