# TESS Smart Wardrobe — Test & Verification Report

**Date:** 2026-12-06  
**Branch:** `feature/smart-wardrobe-pipeline`

## 1. Executed Test Suites

| Suite | Command | Result | Scope & Notes |
|---|---|---|---|
| **Smart Wardrobe Pipeline (Backend)** | `pytest tests/test_smart_wardrobe_pipeline.py -v` | **8 / 8 PASSED** (2.45s) | Covers Phase 1 ingestion/auth/SQLite durability, Phase 2 zero & multi-garment detection, Phase 3 studio framing, Phase 4 Ollama JSON + unavailable fallback, Phase 6/7 batch registration, category normalization, idempotency, cross-user block |
| **Wardrobe Core & Import (Backend)** | `pytest tests/test_wardrobe.py tests/test_wardrobe_import.py -v` | **23 / 23 PASSED** | CRUD, category normalization, Schema 1.1 import |
| **Flutter Static Analysis** | `flutter analyze --no-fatal-infos lib/features/wardrobe/` | **0 issues** (0.6s) | Clean static analysis across all wardrobe Dart files |
| **Flutter Wardrobe Tests** | `flutter test test/wardrobe_phase3_test.dart test/wardrobe_unit_test.dart test/wardrobe_phase3_4_test.dart` | **44 / 44 PASSED** | Models, controller, review grid, attribute editor, image replacement, candidate rejection, Phase 3.4 import |
| **Flutter Web Release Build** | `flutter build web --release --no-tree-shake-icons` | **PASSED** (32.9s) | Verified clean Web release compilation |
| **Live Detection Benchmark** | `U2NetSalientGarmentDetector` on real & edge-case images | **VERIFIED** | Real Kurta (1587ms, conf 0.939), Real Photo 2 (926ms, conf 0.813), Composite 2-garment (479ms, 2 detections), Dark (391ms), White on light grey (404ms), Overlapping (merged into 1 region) |
| **Live Ollama Inference** | `OllamaVisionProvider` (`moondream:latest`) | **VERIFIED** (40.8s) | Returned `SUCCESS`, `fabric=None`, classified Wine Kurta as `Dresses` (editable in review grid) |
| **Live E2E HTTP Workflow** | `uvicorn` (port 8001) + real composite 2-garment photo | **PASSED** | Upload -> 2 detected -> 401/200 image auth -> edit & exclude -> confirm `CLO-001` -> idempotent retry (`0`) -> `GET /items` verified (`Bottoms`) |

## 2. Broader Regression Notes

- `pytest tests/test_wardrobe_laundry.py tests/test_wardrobe_outfit.py` ran against offline Supabase:
  - Outfit generation, guided styling, conflict detection, and multi-tenant isolation passed (8/9 in `test_wardrobe_outfit.py`).
  - 4 tests in `test_wardrobe_laundry.py` and 1 test in `test_wardrobe_outfit.py` (`test_wear_outfit_updates_laundry_and_wear_counts`) failed due to pre-existing `laundry_service.py` session fallback not syncing `laundry_status`/`wear_count` to `LocalWardrobeDB` when Supabase is unreachable.

## 3. Known Limitations

1. **Detection Model:** Uses U2-Net salient foreground segmentation + OpenCV connected components (`u2net`, Apache-2.0/MIT) rather than a dedicated DeepFashion2/ModaNet bounding-box model (`torch`/`ultralytics` are not installed in this environment). Separated garments are detected reliably; heavily overlapping garments in a single pile may be grouped as one region and flagged for manual review/cropping.
2. **Ollama Latency on CPU:** `moondream:latest` runs on CPU in this environment (~15–30s per garment crop). When unavailable or timed out, candidates are preserved for manual review.
3. **Database Migrations:** SQLite schema in `backend/app/core/local_db.py` was extended with `wardrobe_capture_jobs` and `wardrobe_garment_candidates`; `backend/migrations/002_wardrobe_capture.sql` already defines the corresponding Supabase PostgreSQL tables.

