from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
import logging
import numpy as np
import cv2
from PIL import Image, ImageOps

logger = logging.getLogger(__name__)


@dataclass
class DetectedGarmentBox:
    """Represents a single detected garment instance from a photograph."""
    bounding_box: Dict[str, float]  # normalized x, y, width, height in [0, 1]
    pixel_bbox: Tuple[int, int, int, int]  # (x1, y1, x2, y2)
    confidence: float
    is_uncertain: bool
    area_coverage_pct: float
    rgba_crop: Image.Image
    original_crop: Image.Image
    mask_crop: Optional[Image.Image] = None
    label: Optional[str] = None
    notes: Optional[str] = None


class BaseGarmentDetector(ABC):
    """
    Detector abstraction allowing clothing-specific detectors (e.g. DeepFashion2/ModaNet ONNX)
    to be swapped in without rewriting the capture pipeline.
    """

    @property
    @abstractmethod
    def model_name(self) -> str:
        pass

    @property
    @abstractmethod
    def model_license(self) -> str:
        pass

    @abstractmethod
    def detect(self, img: Image.Image) -> Tuple[Image.Image, List[DetectedGarmentBox]]:
        """Detects individual garment instances and returns (rgba_full, detected_boxes)."""
        pass


class U2NetSalientGarmentDetector(BaseGarmentDetector):
    """
    Local neural garment detector combining U2-Net salient foreground segmentation
    with OpenCV connected-component instance separation and CIELAB contrast confidence scoring.
    """

    def __init__(self, seg_service=None):
        self._seg_service = seg_service

    @property
    def model_name(self) -> str:
        return "u2net (rembg 2.0.69 + OpenCV CC)"

    @property
    def model_license(self) -> str:
        return "Apache-2.0 (U2-Net) / MIT (rembg)"

    def _get_seg_service(self):
        if self._seg_service is None:
            from app.services.wardrobe.segmentation_service import GarmentSegmentationService
            self._seg_service = GarmentSegmentationService()
        return self._seg_service

    def detect(self, img: Image.Image) -> Tuple[Image.Image, List[DetectedGarmentBox]]:
        seg_service = self._get_seg_service()
        img_oriented = ImageOps.exif_transpose(img)
        w, h = img_oriented.size
        total_pixels = float(max(1, w * h))

        rgba_full, raw_alpha = seg_service.segment_raw_alpha(img_oriented)

        # Reject completely blank/empty neutral backgrounds (e.g. blank white/grey wall)
        np_rgb = np.array(img_oriented.convert("RGB"), dtype=np.float32)
        rgb_std = float(np.std(np_rgb))
        mean_lum = float(np.mean(np_rgb))
        max_channel_diff = float(np.mean(np.max(np_rgb, axis=-1) - np.min(np_rgb, axis=-1)))
        if rgb_std < 5.0 and max_channel_diff < 10.0 and (mean_lum > 215.0 or mean_lum < 25.0):
            logger.info("[Detector] Blank uniform neutral background detected; returning 0 garments.")
            return rgba_full, []

        # Check if any meaningful foreground exists at all
        fg_pixels = int(np.sum(raw_alpha >= 45))
        fg_ratio = fg_pixels / total_pixels
        if fg_ratio < 0.015:
            logger.info(f"[Detector] No garment detected (foreground ratio={fg_ratio:.4f}).")
            return rgba_full, []

        num_labels, labels, stats, _ = cv2.connectedComponentsWithStats((raw_alpha >= 45).astype(np.uint8))

        valid_components = []
        for i in range(1, num_labels):
            area = int(stats[i, cv2.CC_STAT_AREA])
            area_pct = area / total_pixels
            if area_pct >= 0.02:
                x = int(stats[i, cv2.CC_STAT_LEFT])
                y = int(stats[i, cv2.CC_STAT_TOP])
                bw = int(stats[i, cv2.CC_STAT_WIDTH])
                bh = int(stats[i, cv2.CC_STAT_HEIGHT])
                valid_components.append({
                    "id": i,
                    "area": area,
                    "area_pct": area_pct,
                    "bbox": (x, y, bw, bh),
                })

        valid_components.sort(key=lambda c: c["area"], reverse=True)

        if not valid_components:
            return rgba_full, []

        # Decide whether multiple distinct separated garments are present
        selected_components = [valid_components[0]]
        for comp in valid_components[1:8]:
            if comp["area_pct"] < 0.035:
                continue
            b_new = comp["bbox"]
            overlaps_existing = False
            for sel in selected_components:
                b_sel = sel["bbox"]
                ox = max(0, min(b_sel[0] + b_sel[2], b_new[0] + b_new[2]) - max(b_sel[0], b_new[0]))
                oy = max(0, min(b_sel[1] + b_sel[3], b_new[1] + b_new[3]) - max(b_sel[1], b_new[1]))
                inter = ox * oy
                min_area = max(1, min(b_sel[2] * b_sel[3], b_new[2] * b_new[3]))
                if inter >= 0.15 * min_area:
                    overlaps_existing = True
                    break
            if not overlaps_existing:
                selected_components.append(comp)

        results: List[DetectedGarmentBox] = []

        if len(selected_components) == 1:
            # Single dominant garment: combine all foreground pixels so a kurta/dress isn't clipped
            pos = np.where(raw_alpha >= 30)
            if len(pos[0]) == 0:
                return rgba_full, []
            min_y, max_y = int(np.min(pos[0])), int(np.max(pos[0]))
            min_x, max_x = int(np.min(pos[1])), int(np.max(pos[1]))
            min_x = max(0, min_x - 5)
            min_y = max(0, min_y - 5)
            max_x = min(w, max_x + 5)
            max_y = min(h, max_y + 5)
            boxes_to_build = [((min_x, min_y, max_x - min_x, max_y - min_y), fg_ratio)]
        else:
            # Multiple separated garments
            boxes_to_build = []
            for comp in selected_components:
                x, y, bw, bh = comp["bbox"]
                pad_x = int(bw * 0.04)
                pad_y = int(bh * 0.04)
                cx1 = max(0, x - pad_x)
                cy1 = max(0, y - pad_y)
                cx2 = min(w, x + bw + pad_x)
                cy2 = min(h, y + bh + pad_y)
                boxes_to_build.append(((cx1, cy1, cx2 - cx1, cy2 - cy1), comp["area_pct"]))

        for (cx, cy, cbw, cbh), area_pct in boxes_to_build:
            cx2, cy2 = cx + cbw, cy + cbh
            crop_rgba = rgba_full.crop((cx, cy, cx2, cy2))
            crop_orig = img_oriented.crop((cx, cy, cx2, cy2))
            alpha_slice = raw_alpha[cy:cy2, cx:cx2]
            mask_crop = Image.fromarray(alpha_slice)

            # Compute honest detection confidence
            crop_fg_ratio = float(np.sum(alpha_slice >= 45)) / float(max(1, cbw * cbh))
            mean_alpha = float(np.mean(alpha_slice[alpha_slice >= 45])) / 255.0 if np.any(alpha_slice >= 45) else 0.0
            confidence = round(min(0.98, max(0.25, 0.55 * mean_alpha + 0.45 * min(1.0, crop_fg_ratio * 1.4))), 3)
            is_uncertain = confidence < 0.55 or area_pct < 0.04

            # Phase 3 safety: if alpha mask is nearly empty inside crop, preserve original crop on studio card
            if crop_fg_ratio < 0.03:
                is_uncertain = True
                confidence = min(confidence, 0.4)
                crop_rgba = crop_orig.convert("RGBA")

            box_dict = {
                "x": float(round(cx / float(w), 4)),
                "y": float(round(cy / float(h), 4)),
                "width": float(round(cbw / float(w), 4)),
                "height": float(round(cbh / float(h), 4)),
            }

            results.append(
                DetectedGarmentBox(
                    bounding_box=box_dict,
                    pixel_bbox=(cx, cy, cx2, cy2),
                    confidence=confidence,
                    is_uncertain=is_uncertain,
                    area_coverage_pct=float(round(area_pct, 4)),
                    rgba_crop=crop_rgba,
                    original_crop=crop_orig,
                    mask_crop=mask_crop,
                    notes="Low segmentation confidence; original crop preserved for manual review." if is_uncertain else None,
                )
            )

        return rgba_full, results
