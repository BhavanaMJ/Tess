"""SQLite Repository for Orna Jewellery Module.

Module-owned local persistence with strict user_id isolation and idempotent schema initialization.
"""

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import os
import sqlite3
from typing import Dict, List, Optional
import uuid

from ..config import orna_settings
from ..schemas.models import (
    OrnaCategoryCount,
    OrnaCategoryCreate,
    OrnaCategoryResponse,
    OrnaCategoryUpdate,
    OrnaDashboardSummary,
    OrnaGemstoneResponse,
    OrnaItemCreate,
    OrnaItemResponse,
    OrnaItemUpdate,
    OrnaMetalResponse,
    OrnaMetalSummary,
    OrnaPhotoResponse,
)

DEFAULT_CATEGORIES = [
    ("orna_cat_rings", "Rings", "circle_outlined", 1),
    ("orna_cat_necklaces", "Necklaces", "auto_awesome", 2),
    ("orna_cat_earrings", "Earrings", "earbuds", 3),
    ("orna_cat_bracelets", "Bracelets", "watch", 4),
    ("orna_cat_bangles", "Bangles", "panorama_fish_eye", 5),
    ("orna_cat_pendants", "Pendants", "diamond_outlined", 6),
    ("orna_cat_chains", "Chains", "link", 7),
    ("orna_cat_sets", "Sets", "grid_view", 8),
    ("orna_cat_anklets", "Anklets", "flare", 9),
    ("orna_cat_other", "Other", "category_outlined", 10),
]


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _normalize_money(raw: Optional[str]) -> Optional[str]:
    if raw is None or not raw.strip():
        return None
    try:
        val = Decimal(raw.strip().replace(",", ""))
    except InvalidOperation as exc:
        raise ValueError("Invalid monetary amount.") from exc
    if val < Decimal("0"):
        raise ValueError("Monetary amount cannot be negative.")
    return f"{val:.2f}"


class OrnaSQLiteRepository:
    def __init__(self, db_path: Optional[str] = None) -> None:
        self.db_path = db_path or orna_settings.sqlite_path
        db_dir = os.path.dirname(self.db_path)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=30.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS orna_categories (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    icon_name TEXT,
                    is_default INTEGER NOT NULL DEFAULT 0,
                    order_index INTEGER NOT NULL DEFAULT 0,
                    is_deleted INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_orna_cat_user
                    ON orna_categories(user_id, is_deleted, order_index);

                CREATE TABLE IF NOT EXISTS orna_items (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    category_id TEXT,
                    notes TEXT,
                    purchase_date TEXT,
                    purchase_price TEXT,
                    estimated_value TEXT,
                    currency TEXT NOT NULL DEFAULT 'INR',
                    is_deleted INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (category_id) REFERENCES orna_categories(id) ON DELETE SET NULL
                );
                CREATE INDEX IF NOT EXISTS idx_orna_items_user
                    ON orna_items(user_id, is_deleted, updated_at DESC);

                CREATE TABLE IF NOT EXISTS orna_photos (
                    id TEXT PRIMARY KEY,
                    item_id TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    storage_key TEXT NOT NULL,
                    sort_order INTEGER NOT NULL DEFAULT 0,
                    is_deleted INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (item_id) REFERENCES orna_items(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS orna_metal_details (
                    id TEXT PRIMARY KEY,
                    item_id TEXT NOT NULL UNIQUE,
                    user_id TEXT NOT NULL,
                    metal_type TEXT NOT NULL,
                    purity TEXT,
                    weight_grams REAL,
                    hallmark TEXT,
                    finish TEXT,
                    notes TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (item_id) REFERENCES orna_items(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS orna_gemstone_details (
                    id TEXT PRIMARY KEY,
                    item_id TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    stone_type TEXT NOT NULL,
                    cut TEXT,
                    carat_weight REAL,
                    color TEXT,
                    clarity TEXT,
                    stone_count INTEGER,
                    setting TEXT,
                    notes TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (item_id) REFERENCES orna_items(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS orna_wear_events (
                    user_id TEXT NOT NULL, event_id TEXT NOT NULL, item_id TEXT NOT NULL,
                    item_name TEXT NOT NULL, worn_at TEXT NOT NULL, created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL, is_deleted INTEGER NOT NULL DEFAULT 0,
                    PRIMARY KEY(user_id, event_id, item_id)
                );
                CREATE INDEX IF NOT EXISTS idx_orna_wear_user_date ON orna_wear_events(user_id, worn_at);
                """
            )

    def seed_default_categories(self, user_id: str) -> None:
        now = _now_iso()
        with self._connect() as conn:
            for base_id, name, icon, order_idx in DEFAULT_CATEGORIES:
                row = conn.execute(
                    "SELECT id FROM orna_categories WHERE user_id = ? AND LOWER(name) = LOWER(?)",
                    (user_id, name),
                ).fetchone()
                if row is None:
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO orna_categories
                        (id, user_id, name, icon_name, is_default, order_index, is_deleted, created_at, updated_at)
                        VALUES (?, ?, ?, ?, 1, ?, 0, ?, ?)
                        """,
                        (f"{base_id}_{user_id}", user_id, name, icon, order_idx, now, now),
                    )

    def list_categories(self, user_id: str) -> List[OrnaCategoryResponse]:
        self.seed_default_categories(user_id)
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM orna_categories
                WHERE user_id = ? AND is_deleted = 0
                ORDER BY order_index ASC, name COLLATE NOCASE ASC
                """,
                (user_id,),
            ).fetchall()
            return [
                OrnaCategoryResponse(
                    id=r["id"],
                    user_id=r["user_id"],
                    name=r["name"],
                    icon_name=r["icon_name"],
                    is_default=bool(r["is_default"]),
                    order_index=r["order_index"],
                    created_at=r["created_at"],
                    updated_at=r["updated_at"],
                )
                for r in rows
            ]

    def create_category(self, user_id: str, payload: OrnaCategoryCreate) -> OrnaCategoryResponse:
        clean_name = payload.name.strip()
        if not clean_name:
            raise ValueError("Category name cannot be empty.")
        now = _now_iso()
        cat_id = f"orna_cat_{uuid.uuid4().hex[:12]}"
        with self._connect() as conn:
            dup = conn.execute(
                "SELECT id FROM orna_categories WHERE user_id = ? AND is_deleted = 0 AND LOWER(name) = LOWER(?)",
                (user_id, clean_name),
            ).fetchone()
            if dup is not None:
                raise ValueError(f"Category '{clean_name}' already exists.")
            max_order = conn.execute(
                "SELECT COALESCE(MAX(order_index), 0) AS m FROM orna_categories WHERE user_id = ?",
                (user_id,),
            ).fetchone()["m"]
            conn.execute(
                """
                INSERT INTO orna_categories
                (id, user_id, name, icon_name, is_default, order_index, is_deleted, created_at, updated_at)
                VALUES (?, ?, ?, ?, 0, ?, 0, ?, ?)
                """,
                (cat_id, user_id, clean_name, payload.icon_name or "label_outline", max_order + 1, now, now),
            )
            row = conn.execute("SELECT * FROM orna_categories WHERE id = ?", (cat_id,)).fetchone()
            return OrnaCategoryResponse(
                id=row["id"],
                user_id=row["user_id"],
                name=row["name"],
                icon_name=row["icon_name"],
                is_default=bool(row["is_default"]),
                order_index=row["order_index"],
                created_at=row["created_at"],
                updated_at=row["updated_at"],
            )

    def update_category(self, user_id: str, category_id: str, payload: OrnaCategoryUpdate) -> OrnaCategoryResponse:
        clean_name = payload.name.strip()
        if not clean_name:
            raise ValueError("Category name cannot be empty.")
        now = _now_iso()
        with self._connect() as conn:
            existing = conn.execute(
                "SELECT * FROM orna_categories WHERE id = ? AND user_id = ? AND is_deleted = 0",
                (category_id, user_id),
            ).fetchone()
            if existing is None:
                raise KeyError("Category not found.")
            dup = conn.execute(
                "SELECT id FROM orna_categories WHERE user_id = ? AND is_deleted = 0 AND LOWER(name) = LOWER(?) AND id != ?",
                (user_id, clean_name, category_id),
            ).fetchone()
            if dup is not None:
                raise ValueError(f"Category '{clean_name}' already exists.")
            conn.execute(
                "UPDATE orna_categories SET name = ?, updated_at = ? WHERE id = ? AND user_id = ?",
                (clean_name, now, category_id, user_id),
            )
            row = conn.execute("SELECT * FROM orna_categories WHERE id = ?", (category_id,)).fetchone()
            return OrnaCategoryResponse(
                id=row["id"],
                user_id=row["user_id"],
                name=row["name"],
                icon_name=row["icon_name"],
                is_default=bool(row["is_default"]),
                order_index=row["order_index"],
                created_at=row["created_at"],
                updated_at=row["updated_at"],
            )

    def delete_category(self, user_id: str, category_id: str) -> None:
        now = _now_iso()
        with self._connect() as conn:
            existing = conn.execute(
                "SELECT id FROM orna_categories WHERE id = ? AND user_id = ? AND is_deleted = 0",
                (category_id, user_id),
            ).fetchone()
            if existing is None:
                raise KeyError("Category not found.")
            conn.execute(
                "UPDATE orna_items SET category_id = NULL, updated_at = ? WHERE category_id = ? AND user_id = ?",
                (now, category_id, user_id),
            )
            conn.execute(
                "UPDATE orna_categories SET is_deleted = 1, updated_at = ? WHERE id = ? AND user_id = ?",
                (now, category_id, user_id),
            )

    def create_item(self, user_id: str, payload: OrnaItemCreate) -> OrnaItemResponse:
        clean_name = payload.name.strip()
        if not clean_name:
            raise ValueError("Jewellery name is required.")
        purchase_price = _normalize_money(payload.purchase_price)
        estimated_value = _normalize_money(payload.estimated_value)
        now = _now_iso()
        item_id = f"orna_item_{uuid.uuid4().hex[:12]}"

        with self._connect() as conn:
            if payload.category_id:
                cat = conn.execute(
                    "SELECT id FROM orna_categories WHERE id = ? AND user_id = ? AND is_deleted = 0",
                    (payload.category_id, user_id),
                ).fetchone()
                if cat is None:
                    raise ValueError("Selected category does not exist.")

            conn.execute(
                """
                INSERT INTO orna_items
                (id, user_id, name, category_id, notes, purchase_date, purchase_price, estimated_value, currency, is_deleted, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    item_id,
                    user_id,
                    clean_name,
                    payload.category_id,
                    payload.notes,
                    payload.purchase_date,
                    purchase_price,
                    estimated_value,
                    payload.currency,
                    now,
                    now,
                ),
            )

            if payload.metal_details is not None:
                m = payload.metal_details
                conn.execute(
                    """
                    INSERT INTO orna_metal_details
                    (id, item_id, user_id, metal_type, purity, weight_grams, hallmark, finish, notes, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        f"orna_metal_{uuid.uuid4().hex[:12]}",
                        item_id,
                        user_id,
                        m.metal_type.strip(),
                        m.purity,
                        m.weight_grams,
                        m.hallmark,
                        m.finish,
                        m.notes,
                        now,
                        now,
                    ),
                )

            for g in payload.gemstone_details:
                conn.execute(
                    """
                    INSERT INTO orna_gemstone_details
                    (id, item_id, user_id, stone_type, cut, carat_weight, color, clarity, stone_count, setting, notes, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        f"orna_gem_{uuid.uuid4().hex[:12]}",
                        item_id,
                        user_id,
                        g.stone_type.strip(),
                        g.cut,
                        g.carat_weight,
                        g.color,
                        g.clarity,
                        g.stone_count,
                        g.setting,
                        g.notes,
                        now,
                        now,
                    ),
                )

        return self.get_item(user_id, item_id)

    def _hydrate_item(self, conn: sqlite3.Connection, row: sqlite3.Row, user_id: str) -> OrnaItemResponse:
        item_id = row["id"]
        photos = [
            OrnaPhotoResponse(
                id=p["id"],
                item_id=p["item_id"],
                storage_key=p["storage_key"],
                sort_order=p["sort_order"],
                created_at=p["created_at"],
            )
            for p in conn.execute(
                "SELECT * FROM orna_photos WHERE item_id = ? AND user_id = ? AND is_deleted = 0 ORDER BY sort_order ASC",
                (item_id, user_id),
            ).fetchall()
        ]
        m_row = conn.execute(
            "SELECT * FROM orna_metal_details WHERE item_id = ? AND user_id = ?",
            (item_id, user_id),
        ).fetchone()
        metal = (
            OrnaMetalResponse(
                id=m_row["id"],
                item_id=m_row["item_id"],
                metal_type=m_row["metal_type"],
                purity=m_row["purity"],
                weight_grams=m_row["weight_grams"],
                hallmark=m_row["hallmark"],
                finish=m_row["finish"],
                notes=m_row["notes"],
                created_at=m_row["created_at"],
                updated_at=m_row["updated_at"],
            )
            if m_row is not None
            else None
        )
        gems = [
            OrnaGemstoneResponse(
                id=g["id"],
                item_id=g["item_id"],
                stone_type=g["stone_type"],
                cut=g["cut"],
                carat_weight=g["carat_weight"],
                color=g["color"],
                clarity=g["clarity"],
                stone_count=g["stone_count"],
                setting=g["setting"],
                notes=g["notes"],
                created_at=g["created_at"],
                updated_at=g["updated_at"],
            )
            for g in conn.execute(
                "SELECT * FROM orna_gemstone_details WHERE item_id = ? AND user_id = ? ORDER BY created_at ASC",
                (item_id, user_id),
            ).fetchall()
        ]
        return OrnaItemResponse(
            id=row["id"],
            user_id=row["user_id"],
            name=row["name"],
            category_id=row["category_id"],
            category_name=row["category_name"],
            notes=row["notes"],
            purchase_date=row["purchase_date"],
            purchase_price=row["purchase_price"],
            estimated_value=row["estimated_value"],
            currency=row["currency"],
            photos=photos,
            metal_details=metal,
            gemstone_details=gems,
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def get_item(self, user_id: str, item_id: str) -> OrnaItemResponse:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT i.*, c.name AS category_name
                FROM orna_items i
                LEFT JOIN orna_categories c ON c.id = i.category_id AND c.is_deleted = 0
                WHERE i.id = ? AND i.user_id = ? AND i.is_deleted = 0
                """,
                (item_id, user_id),
            ).fetchone()
            if row is None:
                raise KeyError("Jewellery item not found.")
            return self._hydrate_item(conn, row, user_id)

    def list_items(self, user_id: str, category_id: Optional[str] = None) -> List[OrnaItemResponse]:
        with self._connect() as conn:
            if category_id:
                rows = conn.execute(
                    """
                    SELECT i.*, c.name AS category_name
                    FROM orna_items i
                    LEFT JOIN orna_categories c ON c.id = i.category_id AND c.is_deleted = 0
                    WHERE i.user_id = ? AND i.is_deleted = 0 AND i.category_id = ?
                    ORDER BY i.updated_at DESC
                    """,
                    (user_id, category_id),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT i.*, c.name AS category_name
                    FROM orna_items i
                    LEFT JOIN orna_categories c ON c.id = i.category_id AND c.is_deleted = 0
                    WHERE i.user_id = ? AND i.is_deleted = 0
                    ORDER BY i.updated_at DESC
                    """,
                    (user_id,),
                ).fetchall()
            return [self._hydrate_item(conn, r, user_id) for r in rows]

    def update_item(self, user_id: str, item_id: str, payload: OrnaItemUpdate) -> OrnaItemResponse:
        clean_name = payload.name.strip()
        if not clean_name:
            raise ValueError("Jewellery name is required.")
        purchase_price = _normalize_money(payload.purchase_price)
        estimated_value = _normalize_money(payload.estimated_value)
        now = _now_iso()

        with self._connect() as conn:
            existing = conn.execute(
                "SELECT id FROM orna_items WHERE id = ? AND user_id = ? AND is_deleted = 0",
                (item_id, user_id),
            ).fetchone()
            if existing is None:
                raise KeyError("Jewellery item not found.")

            conn.execute(
                """
                UPDATE orna_items
                SET name = ?, category_id = ?, notes = ?, purchase_date = ?, purchase_price = ?, estimated_value = ?, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (
                    clean_name,
                    payload.category_id,
                    payload.notes,
                    payload.purchase_date,
                    purchase_price,
                    estimated_value,
                    now,
                    item_id,
                    user_id,
                ),
            )

            if payload.clear_metal_details:
                conn.execute("DELETE FROM orna_metal_details WHERE item_id = ? AND user_id = ?", (item_id, user_id))
            elif payload.metal_details is not None:
                m = payload.metal_details
                has_metal = conn.execute(
                    "SELECT id FROM orna_metal_details WHERE item_id = ? AND user_id = ?",
                    (item_id, user_id),
                ).fetchone()
                if has_metal is None:
                    conn.execute(
                        """
                        INSERT INTO orna_metal_details
                        (id, item_id, user_id, metal_type, purity, weight_grams, hallmark, finish, notes, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            f"orna_metal_{uuid.uuid4().hex[:12]}",
                            item_id,
                            user_id,
                            m.metal_type.strip(),
                            m.purity,
                            m.weight_grams,
                            m.hallmark,
                            m.finish,
                            m.notes,
                            now,
                            now,
                        ),
                    )
                else:
                    conn.execute(
                        """
                        UPDATE orna_metal_details
                        SET metal_type = ?, purity = ?, weight_grams = ?, hallmark = ?, finish = ?, notes = ?, updated_at = ?
                        WHERE item_id = ? AND user_id = ?
                        """,
                        (m.metal_type.strip(), m.purity, m.weight_grams, m.hallmark, m.finish, m.notes, now, item_id, user_id),
                    )

            if payload.replace_gemstones:
                conn.execute("DELETE FROM orna_gemstone_details WHERE item_id = ? AND user_id = ?", (item_id, user_id))
                for g in payload.gemstone_details:
                    conn.execute(
                        """
                        INSERT INTO orna_gemstone_details
                        (id, item_id, user_id, stone_type, cut, carat_weight, color, clarity, stone_count, setting, notes, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            f"orna_gem_{uuid.uuid4().hex[:12]}",
                            item_id,
                            user_id,
                            g.stone_type.strip(),
                            g.cut,
                            g.carat_weight,
                            g.color,
                            g.clarity,
                            g.stone_count,
                            g.setting,
                            g.notes,
                            now,
                            now,
                        ),
                    )

        return self.get_item(user_id, item_id)

    def delete_item(self, user_id: str, item_id: str) -> None:
        now = _now_iso()
        with self._connect() as conn:
            existing = conn.execute(
                "SELECT id FROM orna_items WHERE id = ? AND user_id = ? AND is_deleted = 0",
                (item_id, user_id),
            ).fetchone()
            if existing is None:
                raise KeyError("Jewellery item not found.")
            conn.execute(
                "UPDATE orna_photos SET is_deleted = 1 WHERE item_id = ? AND user_id = ?",
                (item_id, user_id),
            )
            conn.execute(
                "UPDATE orna_items SET is_deleted = 1, updated_at = ? WHERE id = ? AND user_id = ?",
                (now, item_id, user_id),
            )

    def add_photo_record(self, user_id: str, item_id: str, storage_key: str) -> OrnaPhotoResponse:
        now = _now_iso()
        photo_id = f"orna_photo_{uuid.uuid4().hex[:12]}"
        with self._connect() as conn:
            existing = conn.execute(
                "SELECT id FROM orna_items WHERE id = ? AND user_id = ? AND is_deleted = 0",
                (item_id, user_id),
            ).fetchone()
            if existing is None:
                raise KeyError("Jewellery item not found.")
            max_order = conn.execute(
                "SELECT COALESCE(MAX(sort_order), -1) AS m FROM orna_photos WHERE item_id = ? AND is_deleted = 0",
                (item_id,),
            ).fetchone()["m"]
            conn.execute(
                """
                INSERT INTO orna_photos (id, item_id, user_id, storage_key, sort_order, is_deleted, created_at)
                VALUES (?, ?, ?, ?, ?, 0, ?)
                """,
                (photo_id, item_id, user_id, storage_key, max_order + 1, now),
            )
            return OrnaPhotoResponse(
                id=photo_id,
                item_id=item_id,
                storage_key=storage_key,
                sort_order=max_order + 1,
                created_at=now,
            )

    def remove_photo_record(self, user_id: str, item_id: str, photo_id: str) -> Optional[str]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT storage_key FROM orna_photos WHERE id = ? AND item_id = ? AND user_id = ? AND is_deleted = 0",
                (photo_id, item_id, user_id),
            ).fetchone()
            if row is None:
                raise KeyError("Photo not found.")
            storage_key = row["storage_key"]
            conn.execute(
                "UPDATE orna_photos SET is_deleted = 1 WHERE id = ? AND item_id = ? AND user_id = ?",
                (photo_id, item_id, user_id),
            )
            remaining = conn.execute(
                "SELECT COUNT(*) AS c FROM orna_photos WHERE storage_key = ? AND user_id = ? AND is_deleted = 0",
                (storage_key, user_id),
            ).fetchone()["c"]
            return storage_key if remaining == 0 else None

    def get_dashboard_summary(self, user_id: str) -> OrnaDashboardSummary:
        items = self.list_items(user_id)
        cat_counts: Dict[str, OrnaCategoryCount] = {}
        uncategorized = 0
        p_count = 0
        p_total = Decimal("0")
        e_count = 0
        e_total = Decimal("0")
        photos_count = 0
        gems_count = 0
        metal_counts: Dict[str, int] = {}
        metal_weights: Dict[str, float] = {}

        for item in items:
            if item.category_id and item.category_name:
                prev = cat_counts.get(item.category_id)
                cat_counts[item.category_id] = OrnaCategoryCount(
                    category_id=item.category_id,
                    category_name=item.category_name,
                    count=(prev.count if prev else 0) + 1,
                )
            else:
                uncategorized += 1

            if item.purchase_price is not None:
                p_count += 1
                p_total += Decimal(item.purchase_price)
            if item.estimated_value is not None:
                e_count += 1
                e_total += Decimal(item.estimated_value)
            if item.photos:
                photos_count += 1
            if item.gemstone_details:
                gems_count += 1
            if item.metal_details:
                m_type = item.metal_details.metal_type
                metal_counts[m_type] = metal_counts.get(m_type, 0) + 1
                if item.metal_details.weight_grams is not None:
                    metal_weights[m_type] = metal_weights.get(m_type, 0.0) + item.metal_details.weight_grams

        cats = sorted(cat_counts.values(), key=lambda c: c.count, reverse=True)
        if uncategorized:
            cats.append(OrnaCategoryCount(category_id=None, category_name="Uncategorized", count=uncategorized))

        metals = [
            OrnaMetalSummary(
                metal_type=m_type,
                item_count=cnt,
                total_weight_grams=metal_weights.get(m_type),
            )
            for m_type, cnt in sorted(metal_counts.items(), key=lambda kv: kv[1], reverse=True)
        ]

        return OrnaDashboardSummary(
            total_items=len(items),
            category_counts=cats,
            items_with_purchase_price_count=p_count,
            total_purchase_value=f"{p_total:.2f}" if p_count > 0 else None,
            items_with_estimated_value_count=e_count,
            total_estimated_value=f"{e_total:.2f}" if e_count > 0 else None,
            metal_summaries=metals,
            items_with_photos_count=photos_count,
            items_with_gemstones_count=gems_count,
        )



    @staticmethod
    def _wear_time(value: datetime) -> str:
        if value.tzinfo is None:
            raise ValueError("Wear timestamp must include a timezone.")
        value = value.astimezone(timezone.utc)
        if value > datetime.now(timezone.utc):
            raise ValueError("A confirmed wear cannot be in the future.")
        return value.isoformat()

    def list_wears(self, user_id: str, item_id: Optional[str] = None) -> List[dict]:
        with self._connect() as conn:
            sql = "SELECT * FROM orna_wear_events WHERE user_id = ? AND is_deleted = 0"
            args = [user_id]
            if item_id is not None:
                sql += " AND item_id = ?"
                args.append(item_id)
            return [dict(r) for r in conn.execute(sql + " ORDER BY worn_at DESC, item_name", args)]

    def record_wear(self, user_id: str, event_id: str, item_ids: List[str], worn_at: datetime) -> List[dict]:
        ids = sorted(set(item_ids))
        if not ids:
            raise ValueError("Select at least one item.")
        stamp = self._wear_time(worn_at)
        now = _now_iso()
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            existing = conn.execute(
                "SELECT * FROM orna_wear_events WHERE user_id = ? AND event_id = ?", (user_id, event_id)
            ).fetchall()
            if existing:
                if any(row["is_deleted"] or row["worn_at"] != stamp for row in existing) or sorted(row["item_id"] for row in existing) != ids:
                    raise ValueError("Wear event ID already used; refresh before retrying.")
                return [dict(row) for row in existing]
            for item_id in ids:
                item = conn.execute(
                    "SELECT name FROM orna_items WHERE user_id = ? AND id = ? AND is_deleted = 0", (user_id, item_id)
                ).fetchone()
                if item is None:
                    raise KeyError("Jewellery item not found.")
                conn.execute(
                    "INSERT INTO orna_wear_events (user_id,event_id,item_id,item_name,worn_at,created_at,updated_at) VALUES (?,?,?,?,?,?,?)",
                    (user_id,event_id,item_id,item["name"],stamp,now,now)
                )
            return [dict(row) for row in conn.execute(
                "SELECT * FROM orna_wear_events WHERE user_id = ? AND event_id = ?", (user_id,event_id)
            )]

    def update_wear(self, user_id: str, event_id: str, worn_at: datetime) -> List[dict]:
        stamp = self._wear_time(worn_at)
        with self._connect() as conn:
            updated = conn.execute(
                "UPDATE orna_wear_events SET worn_at = ?, updated_at = ? WHERE user_id = ? AND event_id = ? AND is_deleted = 0",
                (stamp, _now_iso(), user_id, event_id)
            )
            if updated.rowcount == 0:
                raise KeyError("Wear event not found.")
            return [dict(row) for row in conn.execute(
                "SELECT * FROM orna_wear_events WHERE user_id = ? AND event_id = ? AND is_deleted = 0", (user_id,event_id)
            )]

    def undo_wear(self, user_id: str, event_id: str) -> None:
        with self._connect() as conn:
            updated = conn.execute(
                "UPDATE orna_wear_events SET is_deleted = 1, updated_at = ? WHERE user_id = ? AND event_id = ? AND is_deleted = 0",
                (_now_iso(), user_id, event_id)
            )
            if updated.rowcount == 0:
                raise KeyError("Wear event not found.")
