# TESS Smart Wardrobe — Implementation Summary

**Branch:** `feature/smart-wardrobe-pipeline`  
**Base:** `develop` (`e89098a`)

## 1. Architecture Overview

The Smart Wardrobe pipeline implements an end-to-end, approval-gated multi-garment capture workflow:

1. **Image Ingestion & Durable Jobs (Phase 1)**
   - Validates bytes, file extension (`.jpg`, `.jpeg`, `.png`, `.webp`), MIME type, dimensions (`100x100` to `8000x8000`), brightness, and EXIF orientation (`ImageOps.exif_transpose`).
   - Persists original photographs unchanged under user-scoped private storage (`backend/app/media/wardrobe/{user_id}/originals/`).
   - Persists capture jobs and garment candidates durably in SQLite (`wardrobe_capture_jobs` and `wardrobe_garment_candidates` in `backend/app/core/local_db.py`) with best-effort Supabase sync, surviving backend restarts.
   - Enforces strict `401` / `403` authentication and path traversal protection on `/api/v1/wardrobe/capture/images/{user_id}/{folder}/{filename}`.

2. **Multi-Garment Detection & Extraction (Phases 2 & 3)**
   - Introduced `BaseGarmentDetector` abstraction and `U2NetSalientGarmentDetector` in `backend/app/services/wardrobe/detector.py`.
   - **Model & License:** `u2net` via `rembg 2.0.69` (Apache-2.0 / MIT) + OpenCV connected components + CIELAB color-guided refinement.
   - Supports 0, 1, 2, 3+ separated garments per photograph, computing honest detection confidence and flagging uncertain crops (`is_uncertain=True`) without fabricating garments on blank backgrounds.
   - `CatalogueGenerator` frames each extracted garment on a neutral `#FAFAFA` `800x800` studio canvas with 14% padding while preserving original image pixels.

3. **Structured AI Metadata Extraction (Phase 4)**
   - `OllamaVisionProvider` (`moondream:latest` local VLM via `http://localhost:11434`) requests structured JSON validated by `AIMetadataSuggestion` (`backend/app/schemas/wardrobe_capture.py`).
   - Normalizes categories using `normalize_category` (`backend/app/schemas/wardrobe_import.py`).
   - Leaves unknown fields (`fabric_material`, `brand`, `size`, `fit`, unmentioned `sleeve_length`/`neckline`) as `null` rather than inventing details.
   - Preserves extracted candidates for manual review if Ollama is unavailable or times out.

4. **Flutter Review Grid & Canonical Registration (Phases 5, 6, 7)**
   - Removed synthetic offline simulation and fabricated `CLO-xxx` fallback IDs from `WardrobeCaptureRepositoryImpl`.
   - Added `replaceCandidateImage` (`POST /api/v1/wardrobe/capture/candidates/{id}/image`) and `rejectCandidate` in `WardrobeCaptureController`, `GarmentCandidateCard`, and `CaptureReviewScreen` (responsive 2-column grid on wide screens, retry button on empty results).
   - `GarmentImagePlaceholder` attaches `?token=` for private capture image URLs.
   - `WardrobeCaptureService.confirm_and_register_garments` validates ownership, normalizes categories, registers approved candidates via `WardrobeService.create_item`, verifies database persistence, enforces idempotency on repeated confirmation, and reports partial failures honestly.

## 2. SQLite vs Supabase Architecture

- **Primary Local Store (SQLite):** `LocalWardrobeDB` (`backend/app/core/local_db.py`) durably stores `wardrobe_capture_jobs`, `wardrobe_garment_candidates`, and permanent `wardrobe_items` in WAL mode. When Supabase is unreachable/offline, SQLite is the authoritative source of truth.
- **Supabase Mirroring:** `WardrobeCaptureService` and `WardrobeService` perform best-effort writes to Supabase tables (`001_wardrobe.sql`, `002_wardrobe_capture.sql`). There is currently no automatic background reconciliation queue syncing offline SQLite writes back to Supabase when connectivity resumes.

## 3. Files Modified / Added

- `backend/app/core/local_db.py`
- `backend/app/api/wardrobe_capture.py`
- `backend/app/schemas/wardrobe_capture.py`
- `backend/app/services/wardrobe/capture_service.py`
- `backend/app/services/wardrobe/detector.py` (new)
- `backend/app/services/wardrobe/segmentation_service.py`
- `backend/app/services/wardrobe/vision_provider.py`
- `backend/tests/test_smart_wardrobe_pipeline.py` (new)
- `flutter_app/lib/features/wardrobe/data/services/wardrobe_capture_api_service.dart`
- `flutter_app/lib/features/wardrobe/domain/repositories/wardrobe_capture_repository.dart`
- `flutter_app/lib/features/wardrobe/data/repositories/wardrobe_capture_repository_impl.dart`
- `flutter_app/lib/features/wardrobe/presentation/controllers/wardrobe_capture_controller.dart`
- `flutter_app/lib/features/wardrobe/presentation/widgets/garment_image_placeholder.dart`
- `flutter_app/lib/features/wardrobe/presentation/widgets/garment_candidate_card.dart`
- `flutter_app/lib/features/wardrobe/presentation/screens/capture_review_screen.dart`
- `flutter_app/test/wardrobe_phase3_test.dart`

