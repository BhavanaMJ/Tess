# TESS Wardrobe Individual Catalogue Pack

Contains 20 individually cropped catalogue tiles and matching metadata.

## Structure
- `catalogue_images/`: 20 portrait JPEG files, named by stable item order and slug.
- `wardrobe_metadata.json`: structured metadata.
- `wardrobe_metadata.csv`: spreadsheet-friendly metadata.

## Important image provenance
These 20 images are individual crops from the generated 5x4 catalogue collage approved by the user. They are not independent re-renders from the original clothing photographs. The collage illustrations may simplify or alter fine garment details. Use them as visual catalogue drafts, and retain the original photos as source/reference images.

## Metadata provenance
Garment names, categories, colors/patterns and details are based on the user's 20-item descriptions. Fabric, size and brand are left null because they were not provided or reliably visible.

## Import guidance
Use `item_id` as the stable mapping key for review/import. Do not assume these IDs are existing database IDs. Before writing to TESS, map each record to the actual wardrobe schema and existing canonical registration flow. Avoid duplicate inserts on repeated import.
