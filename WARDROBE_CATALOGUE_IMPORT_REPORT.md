# TESS — Wardrobe Catalogue Pack Import Report

**Branch:** `feature/wardrobe-catalogue-inventory-import`  
**Source Package:** `TESS_Wardrobe_Individual_Catalogue_Pack/` (`20` items: `WRD-001` – `WRD-020`)

## 1. Files Inspected & Modified
- **Inspected:** `TESS_Wardrobe_Individual_Catalogue_Pack/README.md`, `wardrobe_metadata.json`, `wardrobe_metadata.csv`, `catalogue_images/*.jpg`, `backend/app/services/wardrobe/service.py`, `backend/app/core/local_db.py`, `flutter_app/lib/features/wardrobe/presentation/widgets/garment_image_placeholder.dart`.
- **Created:** `backend/app/services/wardrobe/catalogue_pack_importer.py`
- **Modified:** `backend/tests/test_smart_wardrobe_pipeline.py`

## 2. Database Fields & Metadata Mapping
All 20 items were registered through canonical `WardrobeService.create_item` into `wardrobe_items` (`LocalWardrobeDB` SQLite + best-effort Supabase):
- `id`: Sequential `CLO-xxx` (preserving existing records)
- `name`: Mapped from `name`
- `main_category` & `subcategory`: Mapped canonically from `category` (`Top`→`Tops`, `Kurta`/`Dupatta`→`Ethnic wear`, `Shrug`/`Jacket`→`Outerwear`, `Jeans`/`Leggings`/`Trousers`→`Bottoms`, `Panty`→`Innerwear`, `Sports Bra`→`Activewear`, `Dress`→`Dresses`)
- `primary_color`, `secondary_colors`, `pattern`: Parsed from `color_and_pattern`
- `sleeve_length`, `garment_length`: Parsed from `confirmed_details`
- `fabric_material`, `size`, `brand`: `null` (not invented)
- `notes`: Preserves `confirmed_details` and `notes`
- `metadata_payload`: Full original JSON record (`item_id`: `WRD-001`..`WRD-020`)
- `import_provenance`: `CATALOGUE_PACK_IMPORT`

## 3. Image Storage & Duplicate Handling
- Each of the 20 JPEGs was verified with Pillow and copied intact (unmodified) to `backend/app/media/wardrobe/{user_id}/processed/pack_{item_id}.jpg`, referenced via `/api/v1/wardrobe/capture/images/{user_id}/processed/pack_{item_id}.jpg`.
- Idempotency checks `metadata_payload.item_id` in `LocalWardrobeDB` before inserting; re-running skips all 20 items (`imported_count: 0`, `skipped_duplicates_count: 20`).

## 4. Known Limitations
- Supabase `public.wardrobe_items` table was not found in the remote schema cache (`PGRST205`), so records are durably persisted in SQLite (`LocalWardrobeDB`).

