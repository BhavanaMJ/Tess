import os
import io
import uuid
import asyncio
import hashlib
import logging
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any, Tuple
from PIL import Image, ImageOps
from supabase import Client

from app.services.wardrobe.local_db import LocalWardrobeDB
from app.schemas.wardrobe_capture import (
    BulkImportBatchResponse,
    BulkImportFileResponse,
    BulkImportConfirmResponse,
    GarmentCandidateResponse,
    GarmentCandidateUpdate,
)
from app.services.wardrobe.capture_service import WardrobeCaptureService, ALLOWED_EXTENSIONS
from app.services.wardrobe.vision_provider import GarmentVisionProvider

logger = logging.getLogger(__name__)

# Repo root: backend/app/services/wardrobe/bulk_import_service.py -> 4 levels up
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))


def _compute_dhash(image_bytes: bytes) -> Optional[str]:
    """Computes a 64-bit difference hash (dHash) for perceptual image similarity."""
    try:
        img = Image.open(io.BytesIO(image_bytes))
        img = ImageOps.exif_transpose(img).convert("L").resize((9, 8), Image.Resampling.LANCZOS)
        pixels = list(img.getdata())
        bits = []
        for row in range(8):
            offset = row * 9
            for col in range(8):
                bits.append("1" if pixels[offset + col] > pixels[offset + col + 1] else "0")
        return f"{int(''.join(bits), 2):016x}"
    except Exception:
        return None


def _hamming_distance(h1: Optional[str], h2: Optional[str]) -> int:
    if not h1 or not h2 or len(h1) != len(h2):
        return 64
    return bin(int(h1, 16) ^ int(h2, 16)).count("1")


class BulkWardrobeImportService:
    """
    Durable, resumable bulk import service for scanning a local folder (default: wardrobe_import/),
    detecting garments, generating studio catalogue images, extracting AI metadata,
    flagging exact/perceptual duplicates, and registering approved garments canonically.
    """

    def __init__(
        self,
        supabase: Client,
        user_id: str,
        vision_provider: Optional[GarmentVisionProvider] = None,
    ):
        self.supabase = supabase
        self.user_id = user_id
        self.local_db = LocalWardrobeDB.get_instance()
        self.capture_service = WardrobeCaptureService(supabase, user_id, vision_provider=vision_provider)

    def _resolve_folder(self, folder_path: str) -> str:
        if os.path.isabs(folder_path):
            return os.path.realpath(folder_path)
        return os.path.realpath(os.path.join(REPO_ROOT, folder_path))

    def _discover_images(self, abs_folder: str) -> List[str]:
        """Recursively discovers eligible image files without modifying originals."""
        discovered: List[str] = []
        for root, _, files in os.walk(abs_folder):
            for fname in sorted(files):
                _, ext = os.path.splitext(fname.lower())
                if ext in ALLOWED_EXTENSIONS:
                    full = os.path.join(root, fname)
                    rel = os.path.relpath(full, abs_folder)
                    discovered.append(rel)
        return sorted(discovered)

    async def start_or_resume_batch(
        self,
        folder_path: str = "wardrobe_import",
        batch_id: Optional[str] = None,
    ) -> BulkImportBatchResponse:
        abs_folder = self._resolve_folder(folder_path)
        if not os.path.exists(abs_folder) or not os.path.isdir(abs_folder):
            raise FileNotFoundError(
                f"Import folder '{folder_path}' not found at {abs_folder}. "
                "Please create it and add your garment photographs."
            )

        now = datetime.now(timezone.utc).isoformat()
        if batch_id:
            batch = self.local_db.get_bulk_batch(batch_id, self.user_id)
            if not batch:
                raise KeyError(f"Bulk import batch '{batch_id}' not found")
        else:
            batch_id = f"batch_{uuid.uuid4().hex[:12]}"
            batch = {
                "id": batch_id,
                "user_id": self.user_id,
                "source_folder": folder_path,
                "status": "SCANNING",
                "current_stage": "Scanning folder for garment photographs",
                "total_discovered": 0,
                "images_processed": 0,
                "images_failed": 0,
                "garments_detected": 0,
                "duplicates_flagged": 0,
                "candidates_approved": 0,
                "candidates_registered": 0,
                "error_details": [],
                "created_at": now,
                "updated_at": now,
            }
            self.local_db.save_bulk_batch(batch)

        rel_paths = self._discover_images(abs_folder)
        existing_files = {f["relative_path"]: f for f in self.local_db.get_bulk_files(batch_id, self.user_id)}

        for rel in rel_paths:
            if rel not in existing_files:
                f_rec = {
                    "id": f"bfile_{uuid.uuid4().hex[:12]}",
                    "batch_id": batch_id,
                    "user_id": self.user_id,
                    "relative_path": rel,
                    "content_hash": None,
                    "perceptual_hash": None,
                    "status": "PENDING",
                    "job_id": None,
                    "error_message": None,
                    "created_at": now,
                    "updated_at": now,
                }
                self.local_db.save_bulk_file(f_rec)
                existing_files[rel] = f_rec

        batch["total_discovered"] = len(existing_files)
        batch["status"] = "PROCESSING"
        batch["current_stage"] = f"Processing {len(existing_files)} discovered photographs"
        batch["updated_at"] = datetime.now(timezone.utc).isoformat()
        self.local_db.save_bulk_batch(batch)

        # Bounded concurrency (max 2 images processed concurrently to protect RAM/CPU)
        sem = asyncio.Semaphore(2)
        seen_hashes: Dict[str, str] = {}  # content_hash -> first relative_path
        seen_dhashes: List[Tuple[str, str]] = []  # (dhash, relative_path)
        error_details: List[Dict[str, str]] = []
        duplicates_flagged = 0

        # Pre-populate seen hashes from already-processed files in this batch
        for rel, f_rec in existing_files.items():
            if f_rec["status"] == "PROCESSED" and f_rec.get("content_hash"):
                seen_hashes.setdefault(f_rec["content_hash"], rel)
                if f_rec.get("perceptual_hash"):
                    seen_dhashes.append((f_rec["perceptual_hash"], rel))

        async def _process_one(rel: str, f_rec: Dict[str, Any]) -> None:
            nonlocal duplicates_flagged
            if f_rec["status"] == "PROCESSED" and f_rec.get("job_id"):
                return  # Resumable: skip already completed files

            async with sem:
                full_path = os.path.join(abs_folder, rel)
                try:
                    with open(full_path, "rb") as fp:
                        img_bytes = fp.read()

                    c_hash = hashlib.sha256(img_bytes).hexdigest()
                    d_hash = _compute_dhash(img_bytes)
                    f_rec["content_hash"] = c_hash
                    f_rec["perceptual_hash"] = d_hash

                    dup_reason = None
                    if c_hash in seen_hashes:
                        dup_reason = f"Exact duplicate of '{seen_hashes[c_hash]}'"
                    else:
                        for prev_dh, prev_rel in seen_dhashes:
                            if _hamming_distance(d_hash, prev_dh) <= 6:
                                dup_reason = f"Visually similar to '{prev_rel}'"
                                break

                    seen_hashes.setdefault(c_hash, rel)
                    if d_hash:
                        seen_dhashes.append((d_hash, rel))

                    # Reuse existing processed job if exact hash was already processed earlier
                    prev_global = self.local_db.find_processed_bulk_file_by_hash(self.user_id, c_hash)
                    if prev_global and prev_global.get("job_id"):
                        job = self.capture_service.get_capture_job(prev_global["job_id"])
                    else:
                        job = await self.capture_service.create_capture_job(
                            img_bytes,
                            os.path.basename(rel),
                        )

                    if dup_reason:
                        duplicates_flagged += 1
                        for cand in job.candidates:
                            note = f"Possible duplicate: {dup_reason}. " + (cand.uncertainty_notes or "")
                            cand_row = self.local_db.get_capture_candidate(cand.id, self.user_id)
                            if cand_row:
                                cand_row["uncertainty_notes"] = note.strip()
                                self.local_db.save_capture_candidate(cand_row)

                    f_rec["status"] = "PROCESSED"
                    f_rec["job_id"] = job.id
                    f_rec["error_message"] = None
                    f_rec["updated_at"] = datetime.now(timezone.utc).isoformat()
                    self.local_db.save_bulk_file(f_rec)
                except Exception as e:
                    logger.warning(f"[BulkImport] Failed processing '{rel}': {e}")
                    f_rec["status"] = "FAILED"
                    f_rec["error_message"] = str(e)
                    f_rec["updated_at"] = datetime.now(timezone.utc).isoformat()
                    self.local_db.save_bulk_file(f_rec)
                    error_details.append({"file": rel, "error": str(e)})

        await asyncio.gather(*[_process_one(rel, f_rec) for rel, f_rec in existing_files.items()])

        # Recompute batch summary from durable SQLite state
        all_files = self.local_db.get_bulk_files(batch_id, self.user_id)
        processed_cnt = sum(1 for f in all_files if f["status"] == "PROCESSED")
        failed_cnt = sum(1 for f in all_files if f["status"] == "FAILED")

        total_cands = 0
        for f in all_files:
            if f.get("job_id"):
                total_cands += len(self.local_db.get_capture_candidates(f["job_id"], self.user_id))

        batch["images_processed"] = processed_cnt
        batch["images_failed"] = failed_cnt
        batch["garments_detected"] = total_cands
        batch["duplicates_flagged"] = max(batch.get("duplicates_flagged", 0), duplicates_flagged)
        batch["error_details"] = error_details
        batch["status"] = "AWAITING_APPROVAL" if total_cands > 0 or processed_cnt > 0 else ("FAILED" if failed_cnt > 0 else "AWAITING_APPROVAL")
        batch["current_stage"] = "Ready for user review and bulk approval"
        batch["updated_at"] = datetime.now(timezone.utc).isoformat()
        self.local_db.save_bulk_batch(batch)

        return self.get_batch(batch_id)

    def get_batch(self, batch_id: str) -> BulkImportBatchResponse:
        batch = self.local_db.get_bulk_batch(batch_id, self.user_id)
        if not batch:
            raise KeyError(f"Bulk import batch '{batch_id}' not found")

        files = self.local_db.get_bulk_files(batch_id, self.user_id)
        candidates: List[GarmentCandidateResponse] = []
        seen_job_ids = set()
        for f in files:
            jid = f.get("job_id")
            if jid and jid not in seen_job_ids:
                seen_job_ids.add(jid)
                for c in self.capture_service.get_job_candidates(jid):
                    candidates.append(c)

        return BulkImportBatchResponse(
            **batch,
            files=[BulkImportFileResponse(**f) for f in files],
            candidates=candidates,
        )

    def list_batches(self, limit: int = 20) -> List[BulkImportBatchResponse]:
        rows = self.local_db.list_bulk_batches(self.user_id, limit=limit)
        return [self.get_batch(r["id"]) for r in rows]

    def confirm_batch(
        self,
        batch_id: str,
        candidate_ids: Optional[List[str]] = None,
    ) -> BulkImportConfirmResponse:
        batch = self.local_db.get_bulk_batch(batch_id, self.user_id)
        if not batch:
            raise KeyError(f"Bulk import batch '{batch_id}' not found")

        files = self.local_db.get_bulk_files(batch_id, self.user_id)
        job_ids = []
        for f in files:
            if f.get("job_id") and f["job_id"] not in job_ids:
                job_ids.append(f["job_id"])

        all_registered: List[str] = []
        all_failed: List[Dict[str, str]] = []

        for jid in job_ids:
            res = self.capture_service.confirm_and_register_garments(jid, candidate_ids=candidate_ids)
            all_registered.extend(res.registered_garment_ids)
            all_failed.extend(res.failed_candidates)

        batch["candidates_approved"] = batch.get("candidates_approved", 0) + len(all_registered)
        batch["candidates_registered"] = batch.get("candidates_registered", 0) + len(all_registered)
        batch["status"] = "COMPLETED" if not all_failed else "AWAITING_APPROVAL"
        batch["current_stage"] = (
            f"Registered {len(all_registered)} garments to My Wardrobe"
            if not all_failed
            else f"Registered {len(all_registered)} garments; {len(all_failed)} failed"
        )
        batch["updated_at"] = datetime.now(timezone.utc).isoformat()
        self.local_db.save_bulk_batch(batch)

        return BulkImportConfirmResponse(
            success=(len(all_failed) == 0),
            batch_id=batch_id,
            registered_count=len(all_registered),
            registered_garment_ids=all_registered,
            failed_count=len(all_failed),
            failed_candidates=all_failed,
            message=f"Successfully registered {len(all_registered)} garments to My Wardrobe."
            if not all_failed
            else f"Registered {len(all_registered)} garments; {len(all_failed)} failed.",
        )

