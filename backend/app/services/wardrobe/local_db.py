import os
import json
import sqlite3
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone, date

logger = logging.getLogger(__name__)

APP_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DB_DIR = os.path.join(APP_DIR, "data")
DB_PATH = os.path.join(DB_DIR, "wardrobe.sqlite3")

class LocalWardrobeDB:
    _instance: Optional["LocalWardrobeDB"] = None

    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._init_db()
        self._migrate_legacy_json()

    @classmethod
    def get_instance(cls) -> "LocalWardrobeDB":
        if cls._instance is None:
            cls._instance = LocalWardrobeDB()
        return cls._instance

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=30.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        return conn

    def _init_db(self) -> None:
        with self._get_connection() as conn:
            conn.execute("""
            CREATE TABLE IF NOT EXISTS wardrobe_categories (
                id TEXT PRIMARY KEY,
                user_id TEXT,
                name TEXT NOT NULL,
                icon_name TEXT,
                parent_category_id TEXT,
                subcategories TEXT DEFAULT '[]',
                order_index INTEGER DEFAULT 0,
                created_at TEXT
            );
            """)

            conn.execute("""
            CREATE TABLE IF NOT EXISTS wardrobe_items (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                name TEXT NOT NULL,
                main_category TEXT NOT NULL,
                subcategory TEXT,
                original_image_ref TEXT,
                processed_image_ref TEXT,
                thumbnail_ref TEXT,
                primary_color TEXT NOT NULL DEFAULT 'Unknown',
                secondary_colors TEXT DEFAULT '[]',
                pattern TEXT,
                fabric_material TEXT,
                neckline TEXT,
                sleeve_length TEXT,
                fit TEXT,
                silhouette TEXT,
                garment_length TEXT,
                size TEXT,
                brand TEXT,
                purchase_date TEXT,
                purchase_price REAL,
                purchase_currency TEXT DEFAULT 'INR',
                occasions TEXT DEFAULT '[]',
                seasons TEXT DEFAULT '[]',
                laundry_status TEXT,
                is_favorite INTEGER DEFAULT 0,
                notes TEXT,
                is_archived INTEGER DEFAULT 0,
                metadata_payload TEXT DEFAULT '{}',
                metadata_version TEXT DEFAULT '1.1',
                import_provenance TEXT DEFAULT 'CHATGPT_IMPORT',
                created_at TEXT,
                updated_at TEXT
            );
            """)

            # Indexes
            conn.execute("CREATE INDEX IF NOT EXISTS idx_wardrobe_items_user_id ON wardrobe_items(user_id);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_wardrobe_items_category ON wardrobe_items(user_id, main_category);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_wardrobe_items_laundry ON wardrobe_items(user_id, laundry_status);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_wardrobe_items_archived ON wardrobe_items(user_id, is_archived);")

            # Safe additive columns for wear tracking on existing wardrobe_items tables
            existing_cols = {r[1] for r in conn.execute("PRAGMA table_info(wardrobe_items);").fetchall()}
            if "wear_count" not in existing_cols:
                conn.execute("ALTER TABLE wardrobe_items ADD COLUMN wear_count INTEGER DEFAULT 0;")
            if "last_worn_date" not in existing_cols:
                conn.execute("ALTER TABLE wardrobe_items ADD COLUMN last_worn_date TEXT;")
            if "wash_count" not in existing_cols:
                conn.execute("ALTER TABLE wardrobe_items ADD COLUMN wash_count INTEGER DEFAULT 0;")
            if "last_washed_date" not in existing_cols:
                conn.execute("ALTER TABLE wardrobe_items ADD COLUMN last_washed_date TEXT;")
            if "active_batch_id" not in existing_cols:
                conn.execute("ALTER TABLE wardrobe_items ADD COLUMN active_batch_id TEXT;")

            # Durable Smart Capture Jobs & Candidates
            conn.execute("""
            CREATE TABLE IF NOT EXISTS wardrobe_capture_jobs (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                original_image_ref TEXT NOT NULL,
                content_hash TEXT,
                status TEXT NOT NULL DEFAULT 'PENDING',
                current_stage TEXT NOT NULL DEFAULT 'Validating photograph',
                progress_percent INTEGER NOT NULL DEFAULT 0,
                total_detected INTEGER NOT NULL DEFAULT 0,
                provider_type TEXT NOT NULL DEFAULT 'LOCAL_NEURAL_U2NET',
                quality_state TEXT DEFAULT 'LOCAL_NEURAL_PROCESSING',
                processing_time_ms INTEGER DEFAULT 0,
                diagnostic_info TEXT,
                error_message TEXT,
                created_at TEXT,
                updated_at TEXT
            );
            """)

            conn.execute("""
            CREATE TABLE IF NOT EXISTS wardrobe_garment_candidates (
                id TEXT PRIMARY KEY,
                job_id TEXT NOT NULL,
                user_id TEXT NOT NULL,
                suggested_name TEXT NOT NULL,
                main_category TEXT NOT NULL,
                subcategory TEXT,
                primary_color TEXT NOT NULL,
                secondary_colors TEXT DEFAULT '[]',
                pattern TEXT,
                fabric_material TEXT,
                sleeve_length TEXT,
                neckline TEXT,
                fit TEXT,
                silhouette TEXT,
                garment_length TEXT,
                size TEXT,
                brand TEXT,
                confidence_scores TEXT DEFAULT '{}',
                bounding_box TEXT DEFAULT '{}',
                processed_image_ref TEXT,
                original_crop_ref TEXT,
                is_included INTEGER NOT NULL DEFAULT 1,
                is_approved INTEGER NOT NULL DEFAULT 0,
                registered_garment_id TEXT,
                uncertainty_notes TEXT,
                created_at TEXT,
                updated_at TEXT
            );
            """)

            conn.execute("CREATE INDEX IF NOT EXISTS idx_capture_jobs_user ON wardrobe_capture_jobs(user_id, created_at DESC);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_capture_jobs_hash ON wardrobe_capture_jobs(user_id, content_hash);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_capture_candidates_job ON wardrobe_garment_candidates(job_id, user_id);")

            # Durable Bulk Import Batches & Per-File Tracking
            conn.execute("""
            CREATE TABLE IF NOT EXISTS wardrobe_bulk_import_batches (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                source_folder TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'PENDING',
                current_stage TEXT NOT NULL DEFAULT 'Scanning folder',
                total_discovered INTEGER NOT NULL DEFAULT 0,
                images_processed INTEGER NOT NULL DEFAULT 0,
                images_failed INTEGER NOT NULL DEFAULT 0,
                garments_detected INTEGER NOT NULL DEFAULT 0,
                duplicates_flagged INTEGER NOT NULL DEFAULT 0,
                candidates_approved INTEGER NOT NULL DEFAULT 0,
                candidates_registered INTEGER NOT NULL DEFAULT 0,
                error_details TEXT DEFAULT '[]',
                created_at TEXT,
                updated_at TEXT
            );
            """)

            conn.execute("""
            CREATE TABLE IF NOT EXISTS wardrobe_bulk_import_files (
                id TEXT PRIMARY KEY,
                batch_id TEXT NOT NULL,
                user_id TEXT NOT NULL,
                relative_path TEXT NOT NULL,
                content_hash TEXT,
                perceptual_hash TEXT,
                status TEXT NOT NULL DEFAULT 'PENDING',
                job_id TEXT,
                error_message TEXT,
                created_at TEXT,
                updated_at TEXT
            );
            """)

            conn.execute("CREATE INDEX IF NOT EXISTS idx_bulk_batches_user ON wardrobe_bulk_import_batches(user_id, created_at DESC);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_bulk_files_batch ON wardrobe_bulk_import_files(batch_id, user_id);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_bulk_files_hash ON wardrobe_bulk_import_files(user_id, content_hash);")

            # Durable Outfit Calendar Plans & Actual Wear Records
            conn.execute("""
            CREATE TABLE IF NOT EXISTS outfit_plans (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                outfit_id TEXT NOT NULL,
                outfit_name TEXT NOT NULL,
                planned_date TEXT NOT NULL,
                occasion TEXT NOT NULL DEFAULT 'Casual',
                notes TEXT,
                is_worn INTEGER NOT NULL DEFAULT 0,
                is_available INTEGER NOT NULL DEFAULT 1,
                repetition_warning TEXT,
                created_at TEXT,
                updated_at TEXT
            );
            """)

            conn.execute("""
            CREATE TABLE IF NOT EXISTS outfit_calendar_wear_records (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                outfit_id TEXT NOT NULL,
                outfit_name TEXT NOT NULL,
                plan_id TEXT,
                actual_worn_date TEXT NOT NULL,
                worn_at TEXT NOT NULL,
                idempotency_key TEXT,
                garments_updated TEXT DEFAULT '[]',
                wear_count INTEGER NOT NULL DEFAULT 1,
                notes TEXT,
                created_at TEXT
            );
            """)

            conn.execute("CREATE INDEX IF NOT EXISTS idx_cal_plans_user_date ON outfit_plans(user_id, planned_date);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_cal_wear_user_date ON outfit_calendar_wear_records(user_id, actual_worn_date);")
            conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_cal_wear_idempotency ON outfit_calendar_wear_records(user_id, idempotency_key) WHERE idempotency_key IS NOT NULL;")
            conn.commit()

    def _migrate_legacy_json(self) -> None:
        """Migrate any existing records from local_wardrobe_store.json into SQLite DB."""
        legacy_path = os.path.join(
            APP_DIR,
            "media",
            "wardrobe",
            "local_wardrobe_store.json",
        )
        if not os.path.exists(legacy_path):
            return

        try:
            with open(legacy_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                count = 0
                for user_id, items in data.items():
                    if user_id.startswith("test-") or user_id.startswith("user-test-"):
                        continue  # Skip transient test fixtures
                    if isinstance(items, dict):
                        for gid, record in items.items():
                            if isinstance(record, dict):
                                self.save_item(record)
                                count += 1
                if count > 0:
                    logger.info(f"[LocalWardrobeDB] Migrated {count} records from legacy JSON to SQLite DB.")
            # Rename legacy file to avoid re-importing test fixtures
            os.rename(legacy_path, legacy_path + ".migrated")
        except Exception as e:
            logger.warning(f"[LocalWardrobeDB] Legacy JSON migration check warning: {e}")

    def save_item(self, record: Dict[str, Any]) -> None:
        rec = dict(record)
        # Serialize lists & dicts to JSON strings for SQLite
        for field in ("secondary_colors", "occasions", "seasons"):
            val = rec.get(field)
            if isinstance(val, (list, tuple)):
                rec[field] = json.dumps(list(val))
            elif val is None:
                rec[field] = "[]"

        val_meta = rec.get("metadata_payload")
        if isinstance(val_meta, dict):
            rec["metadata_payload"] = json.dumps(val_meta)
        elif val_meta is None:
            rec["metadata_payload"] = "{}"

        # Booleans
        if "is_favorite" in rec:
            rec["is_favorite"] = 1 if rec["is_favorite"] else 0
        if "is_archived" in rec:
            rec["is_archived"] = 1 if rec["is_archived"] else 0

        # Purchase date
        p_date = rec.get("purchase_date")
        if isinstance(p_date, (datetime, date)):
            rec["purchase_date"] = p_date.isoformat()

        columns = [
            "id", "user_id", "name", "main_category", "subcategory",
            "original_image_ref", "processed_image_ref", "thumbnail_ref",
            "primary_color", "secondary_colors", "pattern", "fabric_material",
            "neckline", "sleeve_length", "fit", "silhouette", "garment_length",
            "size", "brand", "purchase_date", "purchase_price", "purchase_currency",
            "occasions", "seasons", "laundry_status", "wear_count", "last_worn_date",
            "wash_count", "last_washed_date", "active_batch_id", "is_favorite", "notes",
            "is_archived", "metadata_payload", "metadata_version", "import_provenance",
            "created_at", "updated_at"
        ]

        values = [rec.get(col) for col in columns]
        placeholders = ", ".join(["?"] * len(columns))
        col_names = ", ".join(columns)
        update_clauses = ", ".join([f"{col} = excluded.{col}" for col in columns if col != "id"])

        sql = f"""
        INSERT INTO wardrobe_items ({col_names})
        VALUES ({placeholders})
        ON CONFLICT(id) DO UPDATE SET {update_clauses};
        """

        with self._get_connection() as conn:
            conn.execute(sql, values)
            conn.commit()

    def get_item(self, item_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM wardrobe_items WHERE id = ? AND user_id = ? LIMIT 1;",
                (item_id, user_id),
            )
            row = cursor.fetchone()
            if not row:
                return None
            return self._row_to_dict(row)

    def get_items(
        self,
        user_id: str,
        category: Optional[str] = None,
        laundry_status: Optional[str] = None,
        is_favorite: Optional[bool] = None,
        include_archived: bool = False,
    ) -> List[Dict[str, Any]]:
        query = "SELECT * FROM wardrobe_items WHERE user_id = ?"
        params: List[Any] = [user_id]

        if not include_archived:
            query += " AND is_archived = 0"
        if category:
            query += " AND LOWER(main_category) = LOWER(?)"
            params.append(category)
        if laundry_status is not None:
            query += " AND laundry_status = ?"
            params.append(laundry_status)
        if is_favorite is not None:
            query += " AND is_favorite = ?"
            params.append(1 if is_favorite else 0)

        query += " ORDER BY created_at DESC;"

        with self._get_connection() as conn:
            cursor = conn.execute(query, params)
            rows = cursor.fetchall()
            return [self._row_to_dict(r) for r in rows]

    def update_item_fields(self, item_id: str, user_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        existing = self.get_item(item_id, user_id)
        if not existing:
            return None

        merged = dict(existing)
        merged.update(updates)
        merged["updated_at"] = datetime.now(timezone.utc).isoformat()
        self.save_item(merged)
        return self.get_item(item_id, user_id)

    def delete_item(self, item_id: str, user_id: str, hard_delete: bool = False) -> bool:
        with self._get_connection() as conn:
            if hard_delete:
                cursor = conn.execute("DELETE FROM wardrobe_items WHERE id = ? AND user_id = ?;", (item_id, user_id))
            else:
                now = datetime.now(timezone.utc).isoformat()
                cursor = conn.execute(
                    "UPDATE wardrobe_items SET is_archived = 1, is_favorite = 0, updated_at = ? WHERE id = ? AND user_id = ?;",
                    (now, item_id, user_id),
                )
            conn.commit()
            return cursor.rowcount > 0

    def get_max_clo_id(self, user_id: str) -> int:
        with self._get_connection() as conn:
            cursor = conn.execute("SELECT id FROM wardrobe_items WHERE user_id = ? AND id LIKE 'CLO-%';", (user_id,))
            rows = cursor.fetchall()
            max_num = 0
            for row in rows:
                gid = str(row["id"])
                try:
                    num = int(gid.split("-")[1])
                    if num > max_num:
                        max_num = num
                except Exception:
                    continue
            return max_num

    def _row_to_dict(self, row: sqlite3.Row) -> Dict[str, Any]:
        d = dict(row)
        # Deserialize JSON arrays
        for field in ("secondary_colors", "occasions", "seasons"):
            val = d.get(field)
            if isinstance(val, str):
                try:
                    d[field] = json.loads(val)
                except Exception:
                    d[field] = []
            elif val is None:
                d[field] = []

        # Deserialize metadata_payload
        val_meta = d.get("metadata_payload")
        if isinstance(val_meta, str):
            try:
                d[field_meta := "metadata_payload"] = json.loads(val_meta)
            except Exception:
                d["metadata_payload"] = {}
        elif val_meta is None:
            d["metadata_payload"] = {}

        # Defaults for non-nullable schema fields
        if not d.get("purchase_currency"):
            d["purchase_currency"] = "INR"
        d["wear_count"] = d.get("wear_count") if d.get("wear_count") is not None else 0
        d["wash_count"] = d.get("wash_count") if d.get("wash_count") is not None else 0

        # Booleans
        d["is_favorite"] = bool(d.get("is_favorite", 0))
        d["is_archived"] = bool(d.get("is_archived", 0))

        return d

    # ------------------------------------------------------------------
    # Durable Capture Jobs & Candidates Persistence
    # ------------------------------------------------------------------

    def save_capture_job(self, job: Dict[str, Any]) -> None:
        rec = dict(job)
        diag = rec.get("diagnostic_info")
        if isinstance(diag, dict):
            rec["diagnostic_info"] = json.dumps(diag)
        elif diag is not None and not isinstance(diag, str):
            rec["diagnostic_info"] = json.dumps(diag)

        columns = [
            "id", "user_id", "original_image_ref", "content_hash",
            "status", "current_stage", "progress_percent", "total_detected",
            "provider_type", "quality_state", "processing_time_ms",
            "diagnostic_info", "error_message", "created_at", "updated_at",
        ]
        values = [rec.get(col) for col in columns]
        placeholders = ", ".join(["?"] * len(columns))
        col_names = ", ".join(columns)
        update_clauses = ", ".join([f"{col} = excluded.{col}" for col in columns if col != "id"])

        sql = f"""
        INSERT INTO wardrobe_capture_jobs ({col_names})
        VALUES ({placeholders})
        ON CONFLICT(id) DO UPDATE SET {update_clauses};
        """
        with self._get_connection() as conn:
            conn.execute(sql, values)
            conn.commit()

    def _job_row_to_dict(self, row: sqlite3.Row) -> Dict[str, Any]:
        d = dict(row)
        diag = d.get("diagnostic_info")
        if isinstance(diag, str) and diag:
            try:
                d["diagnostic_info"] = json.loads(diag)
            except Exception:
                d["diagnostic_info"] = None
        return d

    def get_capture_job(self, job_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM wardrobe_capture_jobs WHERE id = ? AND user_id = ? LIMIT 1;",
                (job_id, user_id),
            )
            row = cursor.fetchone()
            return self._job_row_to_dict(row) if row else None

    def list_capture_jobs(self, user_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM wardrobe_capture_jobs WHERE user_id = ? ORDER BY created_at DESC LIMIT ?;",
                (user_id, limit),
            )
            return [self._job_row_to_dict(r) for r in cursor.fetchall()]

    def find_capture_job_by_hash(self, user_id: str, content_hash: str) -> Optional[Dict[str, Any]]:
        if not content_hash:
            return None
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM wardrobe_capture_jobs WHERE user_id = ? AND content_hash = ? AND status != 'FAILED' ORDER BY created_at DESC LIMIT 1;",
                (user_id, content_hash),
            )
            row = cursor.fetchone()
            return self._job_row_to_dict(row) if row else None

    def save_capture_candidate(self, cand: Dict[str, Any]) -> None:
        rec = dict(cand)
        sec = rec.get("secondary_colors")
        rec["secondary_colors"] = json.dumps(list(sec)) if isinstance(sec, (list, tuple)) else (sec if isinstance(sec, str) else "[]")

        for json_field in ("confidence_scores", "bounding_box"):
            val = rec.get(json_field)
            if isinstance(val, dict):
                rec[json_field] = json.dumps(val)
            elif val is None:
                rec[json_field] = "{}"

        rec["is_included"] = 1 if rec.get("is_included", True) else 0
        rec["is_approved"] = 1 if rec.get("is_approved", False) else 0

        columns = [
            "id", "job_id", "user_id", "suggested_name", "main_category", "subcategory",
            "primary_color", "secondary_colors", "pattern", "fabric_material",
            "sleeve_length", "neckline", "fit", "silhouette", "garment_length",
            "size", "brand", "confidence_scores", "bounding_box",
            "processed_image_ref", "original_crop_ref", "is_included", "is_approved",
            "registered_garment_id", "uncertainty_notes", "created_at", "updated_at",
        ]
        values = [rec.get(col) for col in columns]
        placeholders = ", ".join(["?"] * len(columns))
        col_names = ", ".join(columns)
        update_clauses = ", ".join([f"{col} = excluded.{col}" for col in columns if col != "id"])

        sql = f"""
        INSERT INTO wardrobe_garment_candidates ({col_names})
        VALUES ({placeholders})
        ON CONFLICT(id) DO UPDATE SET {update_clauses};
        """
        with self._get_connection() as conn:
            conn.execute(sql, values)
            conn.commit()

    def _cand_row_to_dict(self, row: sqlite3.Row) -> Dict[str, Any]:
        d = dict(row)
        sec = d.get("secondary_colors")
        if isinstance(sec, str):
            try:
                d["secondary_colors"] = json.loads(sec)
            except Exception:
                d["secondary_colors"] = []
        elif sec is None:
            d["secondary_colors"] = []

        for json_field in ("confidence_scores", "bounding_box"):
            val = d.get(json_field)
            if isinstance(val, str):
                try:
                    d[json_field] = json.loads(val)
                except Exception:
                    d[json_field] = {}
            elif val is None:
                d[json_field] = {}

        d["is_included"] = bool(d.get("is_included", 1))
        d["is_approved"] = bool(d.get("is_approved", 0))
        return d

    def get_capture_candidates(self, job_id: str, user_id: str) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM wardrobe_garment_candidates WHERE job_id = ? AND user_id = ? ORDER BY created_at ASC;",
                (job_id, user_id),
            )
            return [self._cand_row_to_dict(r) for r in cursor.fetchall()]

    def get_capture_candidate(self, candidate_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM wardrobe_garment_candidates WHERE id = ? AND user_id = ? LIMIT 1;",
                (candidate_id, user_id),
            )
            row = cursor.fetchone()
            return self._cand_row_to_dict(row) if row else None

    def delete_capture_candidates_for_job(self, job_id: str, user_id: str) -> None:
        with self._get_connection() as conn:
            conn.execute(
                "DELETE FROM wardrobe_garment_candidates WHERE job_id = ? AND user_id = ?;",
                (job_id, user_id),
            )
            conn.commit()

    # ------------------------------------------------------------------
    # Durable Bulk Import Batches & Files Persistence
    # ------------------------------------------------------------------

    def save_bulk_batch(self, batch: Dict[str, Any]) -> None:
        rec = dict(batch)
        err = rec.get("error_details")
        if isinstance(err, list):
            rec["error_details"] = json.dumps(err)
        elif err is None:
            rec["error_details"] = "[]"

        columns = [
            "id", "user_id", "source_folder", "status", "current_stage",
            "total_discovered", "images_processed", "images_failed",
            "garments_detected", "duplicates_flagged", "candidates_approved",
            "candidates_registered", "error_details", "created_at", "updated_at",
        ]
        values = [rec.get(col) for col in columns]
        placeholders = ", ".join(["?"] * len(columns))
        col_names = ", ".join(columns)
        update_clauses = ", ".join([f"{col} = excluded.{col}" for col in columns if col != "id"])

        sql = f"""
        INSERT INTO wardrobe_bulk_import_batches ({col_names})
        VALUES ({placeholders})
        ON CONFLICT(id) DO UPDATE SET {update_clauses};
        """
        with self._get_connection() as conn:
            conn.execute(sql, values)
            conn.commit()

    def _batch_row_to_dict(self, row: sqlite3.Row) -> Dict[str, Any]:
        d = dict(row)
        err = d.get("error_details")
        if isinstance(err, str):
            try:
                d["error_details"] = json.loads(err)
            except Exception:
                d["error_details"] = []
        elif err is None:
            d["error_details"] = []
        return d

    def get_bulk_batch(self, batch_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM wardrobe_bulk_import_batches WHERE id = ? AND user_id = ? LIMIT 1;",
                (batch_id, user_id),
            )
            row = cursor.fetchone()
            return self._batch_row_to_dict(row) if row else None

    def list_bulk_batches(self, user_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM wardrobe_bulk_import_batches WHERE user_id = ? ORDER BY created_at DESC LIMIT ?;",
                (user_id, limit),
            )
            return [self._batch_row_to_dict(r) for r in cursor.fetchall()]

    def save_bulk_file(self, f_rec: Dict[str, Any]) -> None:
        columns = [
            "id", "batch_id", "user_id", "relative_path", "content_hash",
            "perceptual_hash", "status", "job_id", "error_message",
            "created_at", "updated_at",
        ]
        values = [f_rec.get(col) for col in columns]
        placeholders = ", ".join(["?"] * len(columns))
        col_names = ", ".join(columns)
        update_clauses = ", ".join([f"{col} = excluded.{col}" for col in columns if col != "id"])

        sql = f"""
        INSERT INTO wardrobe_bulk_import_files ({col_names})
        VALUES ({placeholders})
        ON CONFLICT(id) DO UPDATE SET {update_clauses};
        """
        with self._get_connection() as conn:
            conn.execute(sql, values)
            conn.commit()

    def get_bulk_files(self, batch_id: str, user_id: str) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM wardrobe_bulk_import_files WHERE batch_id = ? AND user_id = ? ORDER BY relative_path ASC;",
                (batch_id, user_id),
            )
            return [dict(r) for r in cursor.fetchall()]

    def find_processed_bulk_file_by_hash(self, user_id: str, content_hash: str) -> Optional[Dict[str, Any]]:
        if not content_hash:
            return None
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM wardrobe_bulk_import_files WHERE user_id = ? AND content_hash = ? AND status = 'PROCESSED' AND job_id IS NOT NULL ORDER BY created_at DESC LIMIT 1;",
                (user_id, content_hash),
            )
            row = cursor.fetchone()
            return dict(row) if row else None

    # ------------------------------------------------------------------
    # Durable Outfit Calendar Plans & Actual Wear Records
    # ------------------------------------------------------------------

    def save_outfit_plan(self, plan: Dict[str, Any]) -> None:
        rec = dict(plan)
        rec["is_worn"] = 1 if rec.get("is_worn") else 0
        rec["is_available"] = 1 if rec.get("is_available", True) else 0
        for dt_col in ("created_at", "updated_at"):
            val = rec.get(dt_col)
            if isinstance(val, datetime):
                rec[dt_col] = val.isoformat()

        columns = [
            "id", "user_id", "outfit_id", "outfit_name", "planned_date",
            "occasion", "notes", "is_worn", "is_available", "repetition_warning",
            "created_at", "updated_at",
        ]
        values = [rec.get(col) for col in columns]
        placeholders = ", ".join(["?"] * len(columns))
        col_names = ", ".join(columns)
        update_clauses = ", ".join([f"{col} = excluded.{col}" for col in columns if col != "id"])

        sql = f"""
        INSERT INTO outfit_plans ({col_names})
        VALUES ({placeholders})
        ON CONFLICT(id) DO UPDATE SET {update_clauses};
        """
        with self._get_connection() as conn:
            conn.execute(sql, values)
            conn.commit()

    def _plan_row_to_dict(self, row: sqlite3.Row) -> Dict[str, Any]:
        d = dict(row)
        d["is_worn"] = bool(d.get("is_worn", 0))
        d["is_available"] = bool(d.get("is_available", 1))
        return d

    def get_outfit_plan(self, plan_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM outfit_plans WHERE id = ? AND user_id = ? LIMIT 1;",
                (plan_id, user_id),
            )
            row = cursor.fetchone()
            return self._plan_row_to_dict(row) if row else None

    def list_outfit_plans(self, user_id: str) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM outfit_plans WHERE user_id = ? ORDER BY planned_date ASC, created_at ASC;",
                (user_id,),
            )
            return [self._plan_row_to_dict(r) for r in cursor.fetchall()]

    def delete_outfit_plan(self, plan_id: str, user_id: str) -> bool:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "DELETE FROM outfit_plans WHERE id = ? AND user_id = ?;",
                (plan_id, user_id),
            )
            conn.commit()
            return cursor.rowcount > 0

    def save_calendar_wear(self, wear: Dict[str, Any]) -> None:
        rec = dict(wear)
        gu = rec.get("garments_updated")
        rec["garments_updated"] = json.dumps(list(gu)) if isinstance(gu, (list, tuple)) else (gu if isinstance(gu, str) else "[]")
        for dt_col in ("worn_at", "created_at"):
            val = rec.get(dt_col)
            if isinstance(val, datetime):
                rec[dt_col] = val.isoformat()

        columns = [
            "id", "user_id", "outfit_id", "outfit_name", "plan_id",
            "actual_worn_date", "worn_at", "idempotency_key",
            "garments_updated", "wear_count", "notes", "created_at",
        ]
        values = [rec.get(col) for col in columns]
        placeholders = ", ".join(["?"] * len(columns))
        col_names = ", ".join(columns)
        update_clauses = ", ".join([f"{col} = excluded.{col}" for col in columns if col != "id"])

        sql = f"""
        INSERT INTO outfit_calendar_wear_records ({col_names})
        VALUES ({placeholders})
        ON CONFLICT(id) DO UPDATE SET {update_clauses};
        """
        with self._get_connection() as conn:
            conn.execute(sql, values)
            conn.commit()

    def _wear_row_to_dict(self, row: sqlite3.Row) -> Dict[str, Any]:
        d = dict(row)
        gu = d.get("garments_updated")
        if isinstance(gu, str):
            try:
                d["garments_updated"] = json.loads(gu)
            except Exception:
                d["garments_updated"] = []
        elif gu is None:
            d["garments_updated"] = []
        return d

    def get_calendar_wear_by_idempotency(self, user_id: str, idempotency_key: str) -> Optional[Dict[str, Any]]:
        if not idempotency_key:
            return None
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM outfit_calendar_wear_records WHERE user_id = ? AND idempotency_key = ? LIMIT 1;",
                (user_id, idempotency_key),
            )
            row = cursor.fetchone()
            return self._wear_row_to_dict(row) if row else None

    def list_calendar_wears(self, user_id: str) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM outfit_calendar_wear_records WHERE user_id = ? ORDER BY actual_worn_date DESC, worn_at DESC;",
                (user_id,),
            )
            return [self._wear_row_to_dict(r) for r in cursor.fetchall()]

    def get_calendar_wear(self, wear_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM outfit_calendar_wear_records WHERE id = ? AND user_id = ? LIMIT 1;",
                (wear_id, user_id),
            )
            row = cursor.fetchone()
            return self._wear_row_to_dict(row) if row else None

    def delete_calendar_wear(self, wear_id: str, user_id: str) -> bool:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "DELETE FROM outfit_calendar_wear_records WHERE id = ? AND user_id = ?;",
                (wear_id, user_id),
            )
            conn.commit()
            return cursor.rowcount > 0
