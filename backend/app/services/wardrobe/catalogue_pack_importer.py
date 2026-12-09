import os
import io
import json
import shutil
import logging
from typing import Dict, Any, List, Optional, Tuple
from PIL import Image
from supabase import Client

from app.schemas.wardrobe import GarmentCreate
from app.services.wardrobe.service import WardrobeService
from app.services.wardrobe.capture_service import MEDIA_ROOT

logger = logging.getLogger(__name__)

CATEGORY_MAP: Dict[str, Tuple[str, str]] = {
    "top": ("Tops", "Top"),
    "kurta": ("Ethnic wear", "Kurta"),
    "shrug": ("Outerwear", "Shrug"),
    "jeans": ("Bottoms", "Jeans"),
    "panty": ("Innerwear", "Briefs"),
    "jacket": ("Outerwear", "Jacket"),
    "sports bra": ("Activewear", "Sports Bras"),
    "dress": ("Dresses", "Dress"),
    "dupatta": ("Ethnic wear", "Dupatta"),
    "leggings": ("Bottoms", "Leggings"),
    "trousers": ("Bottoms", "Trousers"),
}


def _parse_color_and_pattern(text: str) -> Tuple[str, List[str], Optional[str]]:
    low = (text or "").lower()
    pattern = None
    if "embroider" in low:
        pattern = "Embroidered"
    elif "floral" in low and "geometric" in low:
        pattern = "Geometric Floral"
    elif "floral" in low:
        pattern = "Floral"
    elif "geometric" in low:
        pattern = "Geometric"
    elif "check" in low:
        pattern = "Checked"
    elif "abstract" in low:
        pattern = "Abstract"
    elif "heart" in low:
        pattern = "Printed"

    known_colors = [
        ("royal blue", "Royal Blue"),
        ("light/medium blue", "Light Blue"),
        ("rust orange", "Rust Orange"),
        ("rust-orange", "Rust Orange"),
        ("yellow", "Yellow"),
        ("red", "Red"),
        ("black", "Black"),
        ("gold", "Gold"),
        ("white", "White"),
        ("blue", "Blue"),
        ("pink", "Pink"),
        ("cream", "Cream"),
        ("green", "Green"),
        ("teal", "Teal"),
        ("orange", "Orange"),
        ("grey", "Grey"),
        ("brown", "Brown"),
    ]
    found: List[str] = []
    for needle, label in known_colors:
        if needle in low and label not in found:
            found.append(label)

    primary = found[0] if found else "Unknown"
    secondary = found[1:] if len(found) > 1 else []
    return primary, secondary, pattern


def _parse_confirmed_details(details: Optional[str]) -> Dict[str, Optional[str]]:
    low = (details or "").lower()
    sleeve = None
    if "3/4 sleeve" in low:
        sleeve = "3/4 Sleeves"
    elif "short sleeve" in low:
        sleeve = "Short Sleeves"
    elif "sleeveless" in low:
        sleeve = "Sleeveless"
    elif "full sleeve" in low or "long sleeve" in low:
        sleeve = "Full Sleeves"

    length = None
    if "full length" in low:
        length = "Full Length"
    elif "ankle length" in low:
        length = "Ankle Length"
    elif "cropped" in low or "crop" in low:
        length = "Cropped"

    return {"sleeve_length": sleeve, "garment_length": length}


class CataloguePackImporter:
    """
    Idempotent importer for TESS_Wardrobe_Individual_Catalogue_Pack/
    using the canonical WardrobeService.create_item registration path.
    """

    def __init__(self, supabase: Client, user_id: str):
        self.supabase = supabase
        self.user_id = user_id
        self.wardrobe_service = WardrobeService(supabase, user_id)

    def _next_clo_id(self) -> str:
        max_num = self.wardrobe_service.local_db.get_max_clo_id(self.user_id)
        return f"CLO-{max_num + 1:03d}"

    def import_pack(self, pack_dir: str) -> Dict[str, Any]:
        meta_path = os.path.join(pack_dir, "wardrobe_metadata.json")
        if not os.path.exists(meta_path):
            raise FileNotFoundError(f"Metadata file not found: {meta_path}")

        with open(meta_path, "r", encoding="utf-8") as f:
            records = json.load(f)

        existing_items = self.wardrobe_service.local_db.get_items(self.user_id, include_archived=True)
        existing_pack_ids = set()
        for it in existing_items:
            mp = it.get("metadata_payload") or {}
            if isinstance(mp, dict) and mp.get("item_id"):
                existing_pack_ids.add(mp["item_id"])

        dest_dir = os.path.join(MEDIA_ROOT, self.user_id, "processed")
        os.makedirs(dest_dir, exist_ok=True)

        imported_ids: List[str] = []
        skipped_ids: List[str] = []
        failed: List[Dict[str, str]] = []
        valid_images = 0

        for rec in records:
            item_id = rec.get("item_id")
            if not item_id:
                failed.append({"item_id": "unknown", "error": "Missing item_id"})
                continue

            if item_id in existing_pack_ids:
                skipped_ids.append(item_id)
                continue

            rel_img = rec.get("catalogue_image")
            if not rel_img:
                failed.append({"item_id": item_id, "error": "Missing catalogue_image"})
                continue

            src_img_path = os.path.realpath(os.path.join(pack_dir, rel_img))
            if not os.path.exists(src_img_path):
                failed.append({"item_id": item_id, "error": f"Image not found: {rel_img}"})
                continue

            try:
                with Image.open(src_img_path) as im:
                    im.verify()
                valid_images += 1
            except Exception as e:
                failed.append({"item_id": item_id, "error": f"Invalid image '{rel_img}': {e}"})
                continue

            # Copy image intact to user-scoped private processed storage
            dest_filename = f"pack_{item_id}.jpg"
            dest_path = os.path.join(dest_dir, dest_filename)
            shutil.copy2(src_img_path, dest_path)
            image_ref = f"/api/v1/wardrobe/capture/images/{self.user_id}/processed/{dest_filename}"

            raw_cat = (rec.get("category") or "").strip().lower()
            main_cat, subcat = CATEGORY_MAP.get(raw_cat, ("Tops", rec.get("category")))
            primary_col, secondary_cols, pattern = _parse_color_and_pattern(rec.get("color_and_pattern") or "")
            parsed_details = _parse_confirmed_details(rec.get("confirmed_details"))

            notes_parts = []
            if rec.get("confirmed_details"):
                notes_parts.append(f"Confirmed details: {rec['confirmed_details']}")
            if rec.get("notes"):
                notes_parts.append(rec["notes"])

            clo_id = self._next_clo_id()
            dto = GarmentCreate(
                id=clo_id,
                name=rec["name"],
                main_category=main_cat,
                subcategory=subcat,
                processed_image_ref=image_ref,
                thumbnail_ref=image_ref,
                primary_color=primary_col,
                secondary_colors=secondary_cols,
                pattern=pattern,
                fabric_material=rec.get("fabric"),
                sleeve_length=parsed_details["sleeve_length"],
                garment_length=parsed_details["garment_length"],
                size=rec.get("size"),
                brand=rec.get("brand"),
                laundry_status=None,
                is_favorite=False,
                notes=" | ".join(notes_parts) if notes_parts else None,
            )

            created = self.wardrobe_service.create_item(dto)
            # Persist full original package metadata for provenance & idempotency
            self.wardrobe_service.local_db.update_item_fields(
                created.id,
                self.user_id,
                {
                    "metadata_payload": rec,
                    "metadata_version": "1.1",
                    "import_provenance": "CATALOGUE_PACK_IMPORT",
                },
            )
            verified = self.wardrobe_service.get_item(created.id)
            if not verified or not verified.processed_image_ref:
                failed.append({"item_id": item_id, "error": "Persistence verification failed"})
                continue

            existing_pack_ids.add(item_id)
            imported_ids.append(created.id)

        return {
            "total_records": len(records),
            "valid_images": valid_images,
            "imported_count": len(imported_ids),
            "imported_ids": imported_ids,
            "skipped_duplicates_count": len(skipped_ids),
            "skipped_ids": skipped_ids,
            "failed_count": len(failed),
            "failed": failed,
        }

