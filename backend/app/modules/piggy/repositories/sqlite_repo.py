"""SQLite Repository for Piggy Financial Module.

Local-first persistence with strict user_id isolation and idempotent migration loading.
"""

from datetime import date, datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
from typing import Any, Dict, List, Optional
import uuid

from ..config import piggy_settings
from ..domain.calculations import format_decimal_str, to_decimal

_MIGRATION_PATH = (
    Path(__file__).resolve().parent.parent.parent.parent.parent
    / "migrations"
    / "009_piggy_dashboard.sql"
)
_MIGRATION_010_PATH = (
    Path(__file__).resolve().parent.parent.parent.parent.parent
    / "migrations"
    / "010_piggy_expense_manager.sql"
)
_MIGRATION_011_PATH = (
    Path(__file__).resolve().parent.parent.parent.parent.parent
    / "migrations"
    / "011_piggy_savings_jars_v2.sql"
)
_MIGRATION_012_PATH = (
    Path(__file__).resolve().parent.parent.parent.parent.parent
    / "migrations"
    / "012_piggy_budget_planner.sql"
)
_MIGRATION_013_PATH = (
    Path(__file__).resolve().parent.parent.parent.parent.parent
    / "migrations"
    / "013_piggy_financial_calendar.sql"
)
_MIGRATION_014_PATH = (
    Path(__file__).resolve().parent.parent.parent.parent.parent
    / "migrations"
    / "014_piggy_recurring_transactions.sql"
)
_MIGRATION_015_PATH = (
    Path(__file__).resolve().parent.parent.parent.parent.parent
    / "migrations"
    / "015_piggy_financial_intelligence.sql"
)
_MIGRATION_016_PATH = (
    Path(__file__).resolve().parent.parent.parent.parent.parent
    / "migrations"
    / "016_piggy_wishlist_purchase_planner.sql"
)
_MIGRATION_017_PATH = (
    Path(__file__).resolve().parent.parent.parent.parent.parent
    / "migrations"
    / "017_piggy_challenges.sql"
)
_MIGRATION_018_PATH = (
    Path(__file__).resolve().parent.parent.parent.parent.parent
    / "migrations"
    / "018_piggy_savings_streaks.sql"
)
_MIGRATION_019_PATH = (
    Path(__file__).resolve().parent.parent.parent.parent.parent
    / "migrations"
    / "019_piggy_financial_health_score.sql"
)
_MIGRATION_020_PATH = (
    Path(__file__).resolve().parent.parent.parent.parent.parent
    / "migrations"
    / "020_piggy_what_if_simulator.sql"
)
_MIGRATION_021_PATH = (
    Path(__file__).resolve().parent.parent.parent.parent.parent
    / "migrations"
    / "021_piggy_emergency_fund_tracker.sql"
)
_MIGRATION_022_PATH = (
    Path(__file__).resolve().parent.parent.parent.parent.parent
    / "migrations"
    / "022_piggy_financial_journal.sql"
)

_BUILTIN_EXPENSE_CATEGORIES = [
    ("cat_exp_food", "Food & Dining", "restaurant", "#ED8298"),
    ("cat_exp_groceries", "Groceries", "shopping_cart", "#269B78"),
    ("cat_exp_transport", "Transportation", "directions_car", "#5689C7"),
    ("cat_exp_shopping", "Shopping", "shopping_bag", "#F4A6B7"),
    ("cat_exp_bills", "Bills & Utilities", "receipt_long", "#D99532"),
    ("cat_exp_rent", "Rent", "home", "#82777C"),
    ("cat_exp_health", "Healthcare", "medical_services", "#D96570"),
    ("cat_exp_edu", "Education", "school", "#5689C7"),
    ("cat_exp_ent", "Entertainment", "movie", "#DCD2F5"),
    ("cat_exp_travel", "Travel", "flight", "#FFD6C2"),
    ("cat_exp_care", "Personal Care", "spa", "#F4A6B7"),
    ("cat_exp_home", "Home", "chair", "#FFE7A3"),
    ("cat_exp_subs", "Subscriptions", "autorenew", "#DCD2F5"),
    ("cat_exp_gifts", "Gifts & Donations", "card_giftcard", "#ED8298"),
    ("cat_exp_other", "Other", "category", "#82777C"),
]

_BUILTIN_INCOME_CATEGORIES = [
    ("cat_inc_salary", "Salary", "payments", "#269B78"),
    ("cat_inc_freelance", "Freelance", "laptop_mac", "#5689C7"),
    ("cat_inc_business", "Business", "storefront", "#D99532"),
    ("cat_inc_interest", "Interest", "trending_up", "#269B78"),
    ("cat_inc_refund", "Refund", "replay", "#5689C7"),
    ("cat_inc_gift", "Gift", "redeem", "#ED8298"),
    ("cat_inc_other", "Other Income", "attach_money", "#269B78"),
]


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class PiggySQLiteRepository:
    def __init__(self, db_path: Optional[str] = None) -> None:
        self.db_path = db_path or piggy_settings.sqlite_db_path
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._init_schema()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=30.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        return conn

    def _init_schema(self) -> None:
        sql = _MIGRATION_PATH.read_text(encoding="utf-8")
        sql_010 = _MIGRATION_010_PATH.read_text(encoding="utf-8")
        sql_011 = _MIGRATION_011_PATH.read_text(encoding="utf-8")
        sql_012 = _MIGRATION_012_PATH.read_text(encoding="utf-8")
        sql_013 = _MIGRATION_013_PATH.read_text(encoding="utf-8")
        sql_014 = _MIGRATION_014_PATH.read_text(encoding="utf-8")
        sql_015 = _MIGRATION_015_PATH.read_text(encoding="utf-8")
        sql_016 = _MIGRATION_016_PATH.read_text(encoding="utf-8")
        sql_017 = _MIGRATION_017_PATH.read_text(encoding="utf-8")
        sql_018 = _MIGRATION_018_PATH.read_text(encoding="utf-8")
        sql_019 = _MIGRATION_019_PATH.read_text(encoding="utf-8")
        sql_020 = _MIGRATION_020_PATH.read_text(encoding="utf-8")
        sql_021 = _MIGRATION_021_PATH.read_text(encoding="utf-8")
        sql_022 = _MIGRATION_022_PATH.read_text(encoding="utf-8")
        with self._get_connection() as conn:
            conn.executescript(sql)
            conn.executescript(sql_010)
            conn.executescript(sql_011)
            conn.executescript(sql_012)
            conn.executescript(sql_013)
            conn.executescript(sql_014)
            conn.executescript(sql_015)
            conn.executescript(sql_016)
            conn.executescript(sql_017)
            conn.executescript(sql_018)
            conn.executescript(sql_019)
            conn.executescript(sql_020)
            conn.executescript(sql_021)
            conn.executescript(sql_022)
            cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(piggy_transactions)").fetchall()
            }
            for col_name, col_def in (
                ("category_id", "TEXT"),
                ("subcategory_id", "TEXT"),
                ("subcategory", "TEXT"),
                ("transaction_time", "TEXT"),
            ):
                if col_name not in cols:
                    conn.execute(f"ALTER TABLE piggy_transactions ADD COLUMN {col_name} {col_def};")
            jar_cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(piggy_savings_jars)").fetchall()
            }
            for col_name, col_def in (
                ("description", "TEXT"),
                ("jar_style", "TEXT DEFAULT 'classic'"),
                ("paused_at", "TEXT"),
                ("goal_reached_at", "TEXT"),
                ("completed_at", "TEXT"),
                ("archived_at", "TEXT"),
            ):
                if col_name not in jar_cols:
                    conn.execute(f"ALTER TABLE piggy_savings_jars ADD COLUMN {col_name} {col_def};")
            self._seed_builtin_categories(conn)

    def _seed_builtin_categories(self, conn: sqlite3.Connection) -> None:
        now = _now_iso()
        for cid, name, icon, color in _BUILTIN_EXPENSE_CATEGORIES:
            conn.execute(
                """
                INSERT OR IGNORE INTO piggy_categories (
                    id, user_id, name, transaction_type, icon_name, color_hex,
                    is_builtin, created_at, updated_at
                ) VALUES (?, '__BUILTIN__', ?, 'EXPENSE', ?, ?, 1, ?, ?)
                """,
                (cid, name, icon, color, now, now),
            )
        for cid, name, icon, color in _BUILTIN_INCOME_CATEGORIES:
            conn.execute(
                """
                INSERT OR IGNORE INTO piggy_categories (
                    id, user_id, name, transaction_type, icon_name, color_hex,
                    is_builtin, created_at, updated_at
                ) VALUES (?, '__BUILTIN__', ?, 'INCOME', ?, ?, 1, ?, ?)
                """,
                (cid, name, icon, color, now, now),
            )

    # ── Accounts ─────────────────────────────────────────────────────────────

    def list_accounts(self, user_id: str) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_accounts
                WHERE user_id = ? AND is_active = 1
                ORDER BY is_emergency_fund ASC, created_at ASC
                """,
                (user_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def create_account(self, user_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        now = _now_iso()
        acc_id = f"acc_{uuid.uuid4().hex[:12]}"
        opening = format_decimal_str(to_decimal(data.get("opening_balance")))
        is_emg = 1 if (data.get("is_emergency_fund") or data.get("account_type") == "EMERGENCY_FUND") else 0
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_accounts (
                    id, user_id, name, account_type, opening_balance,
                    currency, decimal_places, is_emergency_fund, is_active,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
                """,
                (
                    acc_id,
                    user_id,
                    data["name"].strip(),
                    data.get("account_type", "CHECKING"),
                    opening,
                    data.get("currency", "INR"),
                    int(data.get("decimal_places", 2)),
                    is_emg,
                    now,
                    now,
                ),
            )
            row = conn.execute(
                "SELECT * FROM piggy_accounts WHERE id = ? AND user_id = ?",
                (acc_id, user_id),
            ).fetchone()
            return dict(row)

    # ── Transactions ─────────────────────────────────────────────────────────

    def list_all_transactions(self, user_id: str, include_deleted: bool = False) -> List[Dict[str, Any]]:
        where_deleted = "" if include_deleted else "AND is_deleted = 0"
        with self._get_connection() as conn:
            rows = conn.execute(
                f"""
                SELECT * FROM piggy_transactions
                WHERE user_id = ? {where_deleted}
                ORDER BY transaction_date DESC, created_at DESC
                """,
                (user_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def query_transactions(
        self,
        user_id: str,
        q: Optional[str] = None,
        tx_type: Optional[str] = None,
        category: Optional[str] = None,
        category_id: Optional[str] = None,
        subcategory: Optional[str] = None,
        payment_method: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        sort_by: str = "newest",
        limit: int = 50,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        clauses = ["t.user_id = ?", "t.is_deleted = 0"]
        params: List[Any] = [user_id]
        if q and q.strip():
            like = f"%{q.strip()}%"
            clauses.append(
                "(t.title LIKE ? OR COALESCE(t.notes, '') LIKE ? OR t.category LIKE ? OR COALESCE(t.subcategory, '') LIKE ?)"
            )
            params.extend([like, like, like, like])
        if tx_type:
            clauses.append("t.transaction_type = ?")
            params.append(tx_type)
        if category:
            clauses.append("t.category = ?")
            params.append(category)
        if category_id:
            clauses.append("t.category_id = ?")
            params.append(category_id)
        if subcategory:
            clauses.append("t.subcategory = ?")
            params.append(subcategory)
        if payment_method:
            clauses.append("t.payment_method = ?")
            params.append(payment_method)
        if start_date:
            clauses.append("t.transaction_date >= ?")
            params.append(start_date)
        if end_date:
            clauses.append("t.transaction_date <= ?")
            params.append(end_date)

        order_clause = {
            "newest": "t.transaction_date DESC, t.created_at DESC",
            "oldest": "t.transaction_date ASC, t.created_at ASC",
            "highest_amount": "CAST(t.amount AS REAL) DESC, t.transaction_date DESC",
            "lowest_amount": "CAST(t.amount AS REAL) ASC, t.transaction_date DESC",
        }.get(sort_by, "t.transaction_date DESC, t.created_at DESC")

        sql = (
            "SELECT t.*, "
            "(SELECT COUNT(*) FROM piggy_transaction_attachments a WHERE a.transaction_id = t.id AND a.user_id = t.user_id) AS attachment_count "
            "FROM piggy_transactions t WHERE "
            + " AND ".join(clauses)
            + f" ORDER BY {order_clause} LIMIT ? OFFSET ?"
        )
        params.extend([limit, offset])
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_transaction(self, user_id: str, tx_id: str) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_transactions WHERE id = ? AND user_id = ? AND is_deleted = 0",
                (tx_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_transaction(self, user_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        now = _now_iso()
        tx_id = f"tx_{uuid.uuid4().hex[:12]}"
        amt = format_decimal_str(to_decimal(data["amount"]))
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_transactions (
                    id, user_id, account_id, target_account_id, title,
                    amount, currency, decimal_places, transaction_type,
                    category, category_id, subcategory_id, subcategory,
                    payment_method, transaction_date, transaction_time, notes,
                    is_simulated, is_reversed, is_deleted, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, ?, ?)
                """,
                (
                    tx_id,
                    user_id,
                    data.get("account_id"),
                    data.get("target_account_id"),
                    data["title"].strip(),
                    amt,
                    data.get("currency", "INR"),
                    int(data.get("decimal_places", 2)),
                    data["transaction_type"],
                    data["category"].strip(),
                    data.get("category_id"),
                    data.get("subcategory_id"),
                    data.get("subcategory"),
                    data.get("payment_method"),
                    data["transaction_date"],
                    data.get("transaction_time"),
                    data.get("notes"),
                    1 if data.get("is_simulated") else 0,
                    now,
                    now,
                ),
            )
            row = conn.execute(
                "SELECT *, 0 AS attachment_count FROM piggy_transactions WHERE id = ? AND user_id = ?",
                (tx_id, user_id),
            ).fetchone()
            return dict(row)

    def update_transaction(
        self, user_id: str, tx_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        existing = self.get_transaction(user_id, tx_id)
        if not existing:
            return None

        allowed = {
            "title",
            "amount",
            "transaction_type",
            "category",
            "category_id",
            "subcategory_id",
            "subcategory",
            "payment_method",
            "transaction_date",
            "transaction_time",
            "account_id",
            "target_account_id",
            "notes",
            "is_reversed",
        }
        fields: List[str] = []
        values: List[Any] = []
        for k, v in updates.items():
            if k not in allowed or v is None:
                continue
            if k == "amount":
                v = format_decimal_str(to_decimal(v))
            elif k == "is_reversed":
                v = 1 if v else 0
            elif isinstance(v, str):
                v = v.strip()
            fields.append(f"{k} = ?")
            values.append(v)

        if not fields:
            return existing

        fields.append("updated_at = ?")
        values.append(_now_iso())
        values.extend([tx_id, user_id])

        with self._get_connection() as conn:
            conn.execute(
                f"UPDATE piggy_transactions SET {', '.join(fields)} WHERE id = ? AND user_id = ?",
                tuple(values),
            )
            row = conn.execute(
                "SELECT * FROM piggy_transactions WHERE id = ? AND user_id = ?",
                (tx_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def soft_delete_transaction(self, user_id: str, tx_id: str) -> bool:
        with self._get_connection() as conn:
            cur = conn.execute(
                """
                UPDATE piggy_transactions
                SET is_deleted = 1, updated_at = ?
                WHERE id = ? AND user_id = ? AND is_deleted = 0
                """,
                (_now_iso(), tx_id, user_id),
            )
            return cur.rowcount > 0

    # ── Savings Jars ─────────────────────────────────────────────────────────

    def list_savings_jars(self, user_id: str) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_savings_jars
                WHERE user_id = ?
                ORDER BY CASE status WHEN 'ACTIVE' THEN 0 WHEN 'PAUSED' THEN 1 ELSE 2 END, created_at DESC
                """,
                (user_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def create_savings_jar(self, user_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        now = _now_iso()
        jar_id = f"jar_{uuid.uuid4().hex[:12]}"
        target = format_decimal_str(to_decimal(data["target_amount"]))
        saved = format_decimal_str(to_decimal(data.get("saved_amount", "0.00")))
        reached = to_decimal(saved) >= to_decimal(target) and to_decimal(target) > 0
        status = "GOAL_REACHED" if reached else "ACTIVE"
        goal_reached_at = now if reached else None
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_savings_jars (
                    id, user_id, name, description, target_amount, saved_amount, currency,
                    decimal_places, target_date, color_hex, icon_name, jar_style, status,
                    goal_reached_at, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    jar_id,
                    user_id,
                    data["name"].strip(),
                    data.get("description"),
                    target,
                    saved,
                    data.get("currency", "INR"),
                    int(data.get("decimal_places", 2)),
                    data.get("target_date"),
                    data.get("color_hex"),
                    data.get("icon_name"),
                    data.get("jar_style", "classic"),
                    status,
                    goal_reached_at,
                    now,
                    now,
                ),
            )
            row = conn.execute(
                "SELECT * FROM piggy_savings_jars WHERE id = ? AND user_id = ?",
                (jar_id, user_id),
            ).fetchone()
            return dict(row)

    def get_savings_jar(self, user_id: str, jar_id: str) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_savings_jars WHERE id = ? AND user_id = ?",
                (jar_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def update_savings_jar(
        self, user_id: str, jar_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        existing = self.get_savings_jar(user_id, jar_id)
        if not existing:
            return None

        allowed = {
            "name",
            "description",
            "target_amount",
            "saved_amount",
            "target_date",
            "color_hex",
            "jar_style",
            "status",
            "paused_at",
            "goal_reached_at",
            "completed_at",
            "archived_at",
        }
        fields: List[str] = []
        values: List[Any] = []
        for k, v in updates.items():
            if k not in allowed or v is None:
                continue
            if k in ("target_amount", "saved_amount"):
                v = format_decimal_str(to_decimal(v))
            elif isinstance(v, str):
                v = v.strip()
            fields.append(f"{k} = ?")
            values.append(v)

        if not fields:
            return existing

        fields.append("updated_at = ?")
        values.append(_now_iso())
        values.extend([jar_id, user_id])

        with self._get_connection() as conn:
            conn.execute(
                f"UPDATE piggy_savings_jars SET {', '.join(fields)} WHERE id = ? AND user_id = ?",
                tuple(values),
            )
            row = conn.execute(
                "SELECT * FROM piggy_savings_jars WHERE id = ? AND user_id = ?",
                (jar_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def delete_savings_jar(self, user_id: str, jar_id: str) -> bool:
        with self._get_connection() as conn:
            cur = conn.execute(
                "DELETE FROM piggy_savings_jars WHERE id = ? AND user_id = ?",
                (jar_id, user_id),
            )
            return cur.rowcount > 0

    # ── Budgets ──────────────────────────────────────────────────────────────

    def list_budgets(self, user_id: str, period_month: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            if period_month:
                rows = conn.execute(
                    "SELECT * FROM piggy_budgets WHERE user_id = ? AND period_month = ? ORDER BY category ASC",
                    (user_id, period_month),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM piggy_budgets WHERE user_id = ? ORDER BY period_month DESC, category ASC",
                    (user_id,),
                ).fetchall()
            return [dict(r) for r in rows]

    def upsert_budget(self, user_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        now = _now_iso()
        period_month = data["period_month"]
        category = data.get("category", "OVERALL").strip()
        amount = format_decimal_str(to_decimal(data["budget_amount"]))
        threshold = int(data.get("warning_threshold_pct", 80))

        with self._get_connection() as conn:
            existing = conn.execute(
                "SELECT id FROM piggy_budgets WHERE user_id = ? AND period_month = ? AND category = ?",
                (user_id, period_month, category),
            ).fetchone()
            if existing:
                budget_id = existing["id"]
                conn.execute(
                    """
                    UPDATE piggy_budgets
                    SET budget_amount = ?, warning_threshold_pct = ?, updated_at = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (amount, threshold, now, budget_id, user_id),
                )
            else:
                budget_id = f"bud_{uuid.uuid4().hex[:12]}"
                conn.execute(
                    """
                    INSERT INTO piggy_budgets (
                        id, user_id, period_month, category, budget_amount,
                        currency, decimal_places, warning_threshold_pct,
                        created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        budget_id,
                        user_id,
                        period_month,
                        category,
                        amount,
                        data.get("currency", "INR"),
                        int(data.get("decimal_places", 2)),
                        threshold,
                        now,
                        now,
                    ),
                )
            row = conn.execute(
                "SELECT * FROM piggy_budgets WHERE id = ? AND user_id = ?",
                (budget_id, user_id),
            ).fetchone()
            return dict(row)

    # ── Bills ────────────────────────────────────────────────────────────────

    def list_bills(self, user_id: str) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM piggy_bills WHERE user_id = ? ORDER BY due_date ASC, created_at DESC",
                (user_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def create_bill(self, user_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        now = _now_iso()
        bill_id = f"bill_{uuid.uuid4().hex[:12]}"
        amount = format_decimal_str(to_decimal(data["amount"]))
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_bills (
                    id, user_id, name, amount, currency, decimal_places,
                    due_date, status, category, notes, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    bill_id,
                    user_id,
                    data["name"].strip(),
                    amount,
                    data.get("currency", "INR"),
                    int(data.get("decimal_places", 2)),
                    data["due_date"],
                    data.get("status", "SCHEDULED"),
                    data.get("category"),
                    data.get("notes"),
                    now,
                    now,
                ),
            )
            row = conn.execute(
                "SELECT * FROM piggy_bills WHERE id = ? AND user_id = ?",
                (bill_id, user_id),
            ).fetchone()
            return dict(row)

    def update_bill(
        self, user_id: str, bill_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            existing = conn.execute(
                "SELECT * FROM piggy_bills WHERE id = ? AND user_id = ?",
                (bill_id, user_id),
            ).fetchone()
            if not existing:
                return None

            allowed = {"name", "amount", "due_date", "status", "category", "notes"}
            fields: List[str] = []
            values: List[Any] = []
            for k, v in updates.items():
                if k not in allowed or v is None:
                    continue
                if k == "amount":
                    v = format_decimal_str(to_decimal(v))
                elif isinstance(v, str):
                    v = v.strip()
                fields.append(f"{k} = ?")
                values.append(v)

            if not fields:
                return dict(existing)

            fields.append("updated_at = ?")
            values.append(_now_iso())
            values.extend([bill_id, user_id])
            conn.execute(
                f"UPDATE piggy_bills SET {', '.join(fields)} WHERE id = ? AND user_id = ?",
                tuple(values),
            )
            row = conn.execute(
                "SELECT * FROM piggy_bills WHERE id = ? AND user_id = ?",
                (bill_id, user_id),
            ).fetchone()
            return dict(row) if row else None


    # ── Categories & Subcategories ───────────────────────────────────────────

    def list_categories(
        self, user_id: str, tx_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            if tx_type:
                rows = conn.execute(
                    """
                    SELECT * FROM piggy_categories
                    WHERE user_id IN ('__BUILTIN__', ?) AND transaction_type = ?
                    ORDER BY is_builtin DESC, name ASC
                    """,
                    (user_id, tx_type),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT * FROM piggy_categories
                    WHERE user_id IN ('__BUILTIN__', ?)
                    ORDER BY transaction_type ASC, is_builtin DESC, name ASC
                    """,
                    (user_id,),
                ).fetchall()
            cats = [dict(r) for r in rows]
            sub_rows = conn.execute(
                """
                SELECT * FROM piggy_subcategories
                WHERE user_id IN ('__BUILTIN__', ?)
                ORDER BY name ASC
                """,
                (user_id,),
            ).fetchall()
            subs_by_cat: Dict[str, List[Dict[str, Any]]] = {}
            for sr in sub_rows:
                d = dict(sr)
                subs_by_cat.setdefault(d["category_id"], []).append(d)
            for c in cats:
                c["subcategories"] = subs_by_cat.get(c["id"], [])
            return cats

    def get_category(self, user_id: str, category_id: str) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                """
                SELECT * FROM piggy_categories
                WHERE id = ? AND user_id IN ('__BUILTIN__', ?)
                """,
                (category_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_category(self, user_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        now = _now_iso()
        cat_id = f"cat_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_categories (
                    id, user_id, name, transaction_type, icon_name, color_hex,
                    is_builtin, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    cat_id,
                    user_id,
                    data["name"].strip(),
                    data["transaction_type"],
                    data.get("icon_name", "category"),
                    data.get("color_hex", "#F4A6B7"),
                    now,
                    now,
                ),
            )
            row = conn.execute(
                "SELECT * FROM piggy_categories WHERE id = ?", (cat_id,)
            ).fetchone()
            res = dict(row)
            res["subcategories"] = []
            return res

    def update_category(
        self, user_id: str, category_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            existing = conn.execute(
                "SELECT * FROM piggy_categories WHERE id = ? AND user_id = ? AND is_builtin = 0",
                (category_id, user_id),
            ).fetchone()
            if not existing:
                return None
            allowed = {"name", "icon_name", "color_hex"}
            fields: List[str] = []
            values: List[Any] = []
            for k, v in updates.items():
                if k in allowed and v is not None:
                    fields.append(f"{k} = ?")
                    values.append(v.strip() if isinstance(v, str) else v)
            if fields:
                fields.append("updated_at = ?")
                values.append(_now_iso())
                values.extend([category_id, user_id])
                conn.execute(
                    f"UPDATE piggy_categories SET {', '.join(fields)} WHERE id = ? AND user_id = ?",
                    tuple(values),
                )
            row = conn.execute(
                "SELECT * FROM piggy_categories WHERE id = ?", (category_id,)
            ).fetchone()
            res = dict(row)
            sub_rows = conn.execute(
                "SELECT * FROM piggy_subcategories WHERE category_id = ? AND user_id IN ('__BUILTIN__', ?)",
                (category_id, user_id),
            ).fetchall()
            res["subcategories"] = [dict(s) for s in sub_rows]
            return res

    def delete_category(self, user_id: str, category_id: str) -> str:
        """Delete a custom category without orphaning existing transactions.

        Returns 'DELETED', 'BUILTIN', or 'NOT_FOUND'.
        """
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_categories WHERE id = ? AND user_id IN ('__BUILTIN__', ?)",
                (category_id, user_id),
            ).fetchone()
            if not row:
                return "NOT_FOUND"
            if int(row["is_builtin"]) != 0:
                return "BUILTIN"
            # Preserve transaction category text; clear category_id reference
            conn.execute(
                "UPDATE piggy_transactions SET category_id = NULL WHERE category_id = ? AND user_id = ?",
                (category_id, user_id),
            )
            conn.execute(
                "DELETE FROM piggy_subcategories WHERE category_id = ? AND user_id = ?",
                (category_id, user_id),
            )
            conn.execute(
                "DELETE FROM piggy_categories WHERE id = ? AND user_id = ?",
                (category_id, user_id),
            )
            return "DELETED"

    def create_subcategory(
        self, user_id: str, category_id: str, name: str
    ) -> Optional[Dict[str, Any]]:
        cat = self.get_category(user_id, category_id)
        if not cat:
            return None
        sub_id = f"sub_{uuid.uuid4().hex[:12]}"
        now = _now_iso()
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_subcategories (id, category_id, user_id, name, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (sub_id, category_id, user_id, name.strip(), now),
            )
            row = conn.execute(
                "SELECT * FROM piggy_subcategories WHERE id = ?", (sub_id,)
            ).fetchone()
            return dict(row)

    def update_subcategory(
        self, user_id: str, sub_id: str, name: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            existing = conn.execute(
                "SELECT * FROM piggy_subcategories WHERE id = ? AND user_id = ?",
                (sub_id, user_id),
            ).fetchone()
            if not existing:
                return None
            conn.execute(
                "UPDATE piggy_subcategories SET name = ? WHERE id = ? AND user_id = ?",
                (name.strip(), sub_id, user_id),
            )
            row = conn.execute(
                "SELECT * FROM piggy_subcategories WHERE id = ?", (sub_id,)
            ).fetchone()
            return dict(row) if row else None

    def delete_subcategory(self, user_id: str, sub_id: str) -> bool:
        with self._get_connection() as conn:
            existing = conn.execute(
                "SELECT id FROM piggy_subcategories WHERE id = ? AND user_id = ?",
                (sub_id, user_id),
            ).fetchone()
            if not existing:
                return False
            conn.execute(
                "UPDATE piggy_transactions SET subcategory_id = NULL WHERE subcategory_id = ? AND user_id = ?",
                (sub_id, user_id),
            )
            conn.execute(
                "DELETE FROM piggy_subcategories WHERE id = ? AND user_id = ?",
                (sub_id, user_id),
            )
            return True

    # ── Attachments ──────────────────────────────────────────────────────────

    def create_attachment(
        self,
        user_id: str,
        tx_id: str,
        storage_key: str,
        filename: str,
        content_type: str,
        size_bytes: int,
    ) -> Dict[str, Any]:
        att_id = f"att_{uuid.uuid4().hex[:12]}"
        now = _now_iso()
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_transaction_attachments (
                    id, transaction_id, user_id, storage_key, filename,
                    content_type, size_bytes, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (att_id, tx_id, user_id, storage_key, filename, content_type, size_bytes, now),
            )
            row = conn.execute(
                "SELECT * FROM piggy_transaction_attachments WHERE id = ?", (att_id,)
            ).fetchone()
            return dict(row)

    def list_attachments(self, user_id: str, tx_id: str) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_transaction_attachments
                WHERE transaction_id = ? AND user_id = ?
                ORDER BY created_at DESC
                """,
                (tx_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_attachment(self, user_id: str, att_id: str) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_transaction_attachments WHERE id = ? AND user_id = ?",
                (att_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def delete_attachment(self, user_id: str, att_id: str) -> Optional[Dict[str, Any]]:
        existing = self.get_attachment(user_id, att_id)
        if not existing:
            return None
        with self._get_connection() as conn:
            conn.execute(
                "DELETE FROM piggy_transaction_attachments WHERE id = ? AND user_id = ?",
                (att_id, user_id),
            )
        return existing

    # ── Savings Jar Atomic Activities ────────────────────────────────────────

    def list_jar_activities(
        self, user_id: str, jar_id: str, limit: int = 50, offset: int = 0
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_jar_activities
                WHERE jar_id = ? AND user_id = ?
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
                """,
                (jar_id, user_id, limit, offset),
            ).fetchall()
            return [dict(r) for r in rows]

    def contribute_to_jar(
        self,
        user_id: str,
        jar_id: str,
        amount_str: str,
        note: Optional[str] = None,
        source_account_id: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = _now_iso()
        today_str = now[:10]
        amt = to_decimal(amount_str)
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            if idempotency_key:
                dup = conn.execute(
                    "SELECT * FROM piggy_jar_activities WHERE user_id = ? AND idempotency_key = ?",
                    (user_id, idempotency_key),
                ).fetchone()
                if dup:
                    jar = conn.execute(
                        "SELECT * FROM piggy_savings_jars WHERE id = ? AND user_id = ?",
                        (jar_id, user_id),
                    ).fetchone()
                    conn.commit()
                    return {"jar": dict(jar), "activity": dict(dup), "deduplicated": True}

            jar_row = conn.execute(
                "SELECT * FROM piggy_savings_jars WHERE id = ? AND user_id = ?",
                (jar_id, user_id),
            ).fetchone()
            if not jar_row:
                conn.rollback()
                raise LookupError("Savings jar not found")
            jar = dict(jar_row)
            if jar["status"] in ("PAUSED", "ARCHIVED", "COMPLETED", "PURCHASE_CONFIRMED"):
                conn.rollback()
                raise ValueError(f"Cannot contribute to a jar in '{jar['status']}' state.")

            new_saved = to_decimal(jar["saved_amount"]) + amt
            target = to_decimal(jar["target_amount"])
            new_status = "GOAL_REACHED" if new_saved >= target and target > 0 else jar["status"]
            goal_reached_at = jar.get("goal_reached_at") or (now if new_status == "GOAL_REACHED" else None)

            # Record SAVINGS_ALLOCATION in piggy_transactions (reduces available_balance, not income/expense)
            tx_id = f"tx_{uuid.uuid4().hex[:12]}"
            conn.execute(
                """
                INSERT INTO piggy_transactions (
                    id, user_id, account_id, target_account_id, title,
                    amount, currency, decimal_places, transaction_type,
                    category, transaction_date, notes,
                    is_simulated, is_reversed, is_deleted, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, 'INR', 2, 'SAVINGS_ALLOCATION', 'Savings', ?, ?, 0, 0, 0, ?, ?)
                """,
                (
                    tx_id,
                    user_id,
                    source_account_id,
                    jar_id,
                    f"Saved to {jar['name']}",
                    format_decimal_str(amt),
                    today_str,
                    note,
                    now,
                    now,
                ),
            )

            act_id = f"jact_{uuid.uuid4().hex[:12]}"
            conn.execute(
                """
                INSERT INTO piggy_jar_activities (
                    id, user_id, jar_id, activity_type, amount, currency, decimal_places,
                    note, source_account_id, linked_transaction_id, idempotency_key, created_at
                ) VALUES (?, ?, ?, 'CONTRIBUTION', ?, 'INR', 2, ?, ?, ?, ?, ?)
                """,
                (
                    act_id,
                    user_id,
                    jar_id,
                    format_decimal_str(amt),
                    note,
                    source_account_id,
                    tx_id,
                    idempotency_key,
                    now,
                ),
            )

            conn.execute(
                """
                UPDATE piggy_savings_jars
                SET saved_amount = ?, status = ?, goal_reached_at = ?, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (format_decimal_str(new_saved), new_status, goal_reached_at, now, jar_id, user_id),
            )
            conn.commit()
            updated_jar = dict(
                conn.execute(
                    "SELECT * FROM piggy_savings_jars WHERE id = ? AND user_id = ?",
                    (jar_id, user_id),
                ).fetchone()
            )
            act = dict(
                conn.execute("SELECT * FROM piggy_jar_activities WHERE id = ?", (act_id,)).fetchone()
            )
            return {"jar": updated_jar, "activity": act, "deduplicated": False}
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()

    def withdraw_from_jar(
        self,
        user_id: str,
        jar_id: str,
        amount_str: str,
        note: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = _now_iso()
        today_str = now[:10]
        amt = to_decimal(amount_str)
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            if idempotency_key:
                dup = conn.execute(
                    "SELECT * FROM piggy_jar_activities WHERE user_id = ? AND idempotency_key = ?",
                    (user_id, idempotency_key),
                ).fetchone()
                if dup:
                    jar = conn.execute(
                        "SELECT * FROM piggy_savings_jars WHERE id = ? AND user_id = ?",
                        (jar_id, user_id),
                    ).fetchone()
                    conn.commit()
                    return {"jar": dict(jar), "activity": dict(dup), "deduplicated": True}

            jar_row = conn.execute(
                "SELECT * FROM piggy_savings_jars WHERE id = ? AND user_id = ?",
                (jar_id, user_id),
            ).fetchone()
            if not jar_row:
                conn.rollback()
                raise LookupError("Savings jar not found")
            jar = dict(jar_row)
            if jar["status"] in ("PAUSED", "ARCHIVED", "COMPLETED"):
                conn.rollback()
                raise ValueError(f"Cannot withdraw from a jar in '{jar['status']}' state.")

            current_saved = to_decimal(jar["saved_amount"])
            if amt > current_saved:
                conn.rollback()
                raise ValueError("Insufficient jar balance for withdrawal.")

            new_saved = current_saved - amt
            target = to_decimal(jar["target_amount"])
            new_status = jar["status"]
            if jar["status"] == "GOAL_REACHED" and new_saved < target:
                new_status = "ACTIVE"

            tx_id = f"tx_{uuid.uuid4().hex[:12]}"
            conn.execute(
                """
                INSERT INTO piggy_transactions (
                    id, user_id, account_id, target_account_id, title,
                    amount, currency, decimal_places, transaction_type,
                    category, transaction_date, notes,
                    is_simulated, is_reversed, is_deleted, created_at, updated_at
                ) VALUES (?, ?, ?, '__AVAILABLE__', ?, ?, 'INR', 2, 'SAVINGS_ALLOCATION', 'Savings', ?, ?, 0, 0, 0, ?, ?)
                """,
                (
                    tx_id,
                    user_id,
                    jar_id,
                    f"Withdrawn from {jar['name']}",
                    format_decimal_str(amt),
                    today_str,
                    note,
                    now,
                    now,
                ),
            )

            act_id = f"jact_{uuid.uuid4().hex[:12]}"
            conn.execute(
                """
                INSERT INTO piggy_jar_activities (
                    id, user_id, jar_id, activity_type, amount, currency, decimal_places,
                    note, linked_transaction_id, idempotency_key, created_at
                ) VALUES (?, ?, ?, 'WITHDRAWAL', ?, 'INR', 2, ?, ?, ?, ?)
                """,
                (act_id, user_id, jar_id, format_decimal_str(amt), note, tx_id, idempotency_key, now),
            )

            conn.execute(
                """
                UPDATE piggy_savings_jars
                SET saved_amount = ?, status = ?, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (format_decimal_str(new_saved), new_status, now, jar_id, user_id),
            )
            conn.commit()
            updated_jar = dict(
                conn.execute(
                    "SELECT * FROM piggy_savings_jars WHERE id = ? AND user_id = ?",
                    (jar_id, user_id),
                ).fetchone()
            )
            act = dict(
                conn.execute("SELECT * FROM piggy_jar_activities WHERE id = ?", (act_id,)).fetchone()
            )
            return {"jar": updated_jar, "activity": act, "deduplicated": False}
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()

    def confirm_jar_purchase(
        self,
        user_id: str,
        jar_id: str,
        purchase_amount_str: str,
        purchase_date: str,
        description: str,
        category: str,
        payment_method: Optional[str],
        complete_jar: bool,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = _now_iso()
        amt = to_decimal(purchase_amount_str)
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            if idempotency_key:
                dup = conn.execute(
                    "SELECT * FROM piggy_jar_activities WHERE user_id = ? AND idempotency_key = ?",
                    (user_id, idempotency_key),
                ).fetchone()
                if dup:
                    jar = dict(
                        conn.execute(
                            "SELECT * FROM piggy_savings_jars WHERE id = ? AND user_id = ?",
                            (jar_id, user_id),
                        ).fetchone()
                    )
                    tx = dict(
                        conn.execute(
                            "SELECT *, 0 AS attachment_count FROM piggy_transactions WHERE id = ?",
                            (dup["linked_transaction_id"],),
                        ).fetchone()
                    )
                    conn.commit()
                    return {"jar": jar, "transaction": tx, "remaining_amount": jar["saved_amount"]}

            jar_row = conn.execute(
                "SELECT * FROM piggy_savings_jars WHERE id = ? AND user_id = ?",
                (jar_id, user_id),
            ).fetchone()
            if not jar_row:
                conn.rollback()
                raise LookupError("Savings jar not found")
            jar = dict(jar_row)
            if jar["status"] in ("ARCHIVED", "COMPLETED", "PURCHASE_CONFIRMED"):
                conn.rollback()
                raise ValueError(f"Purchase already confirmed or jar is '{jar['status']}'.")

            current_saved = to_decimal(jar["saved_amount"])
            if amt > current_saved:
                conn.rollback()
                raise ValueError("Purchase amount exceeds current jar balance.")

            remaining = current_saved - amt
            tx_id = f"tx_{uuid.uuid4().hex[:12]}"
            conn.execute(
                """
                INSERT INTO piggy_transactions (
                    id, user_id, account_id, title,
                    amount, currency, decimal_places, transaction_type,
                    category, payment_method, transaction_date, notes,
                    is_simulated, is_reversed, is_deleted, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, 'INR', 2, 'EXPENSE', ?, ?, ?, ?, 0, 0, 0, ?, ?)
                """,
                (
                    tx_id,
                    user_id,
                    jar_id,
                    description.strip(),
                    format_decimal_str(amt),
                    category.strip(),
                    payment_method,
                    purchase_date,
                    f"Confirmed purchase from jar: {jar['name']}",
                    now,
                    now,
                ),
            )

            act_id = f"jact_{uuid.uuid4().hex[:12]}"
            conn.execute(
                """
                INSERT INTO piggy_jar_activities (
                    id, user_id, jar_id, activity_type, amount, currency, decimal_places,
                    note, linked_transaction_id, idempotency_key, created_at
                ) VALUES (?, ?, ?, 'PURCHASE_SPENDING', ?, 'INR', 2, ?, ?, ?, ?)
                """,
                (act_id, user_id, jar_id, format_decimal_str(amt), description.strip(), tx_id, idempotency_key, now),
            )

            new_status = "COMPLETED" if complete_jar else "PURCHASE_CONFIRMED"
            completed_at = now if new_status == "COMPLETED" else None
            conn.execute(
                """
                UPDATE piggy_savings_jars
                SET saved_amount = ?, status = ?, completed_at = ?, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (format_decimal_str(remaining), new_status, completed_at, now, jar_id, user_id),
            )
            conn.commit()
            updated_jar = dict(
                conn.execute(
                    "SELECT * FROM piggy_savings_jars WHERE id = ? AND user_id = ?",
                    (jar_id, user_id),
                ).fetchone()
            )
            tx = dict(
                conn.execute(
                    "SELECT *, 0 AS attachment_count FROM piggy_transactions WHERE id = ?",
                    (tx_id,),
                ).fetchone()
            )
            return {
                "jar": updated_jar,
                "transaction": tx,
                "remaining_amount": format_decimal_str(remaining),
            }
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()

    def reverse_jar_activity(
        self, user_id: str, jar_id: str, activity_id: str
    ) -> Dict[str, Any]:
        now = _now_iso()
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            act_row = conn.execute(
                "SELECT * FROM piggy_jar_activities WHERE id = ? AND jar_id = ? AND user_id = ?",
                (activity_id, jar_id, user_id),
            ).fetchone()
            if not act_row:
                conn.rollback()
                raise LookupError("Jar activity not found")
            act = dict(act_row)
            if int(act.get("is_reversed", 0)) != 0:
                conn.rollback()
                raise ValueError("Activity has already been reversed.")
            if act["activity_type"] not in ("CONTRIBUTION", "WITHDRAWAL", "PURCHASE_SPENDING"):
                conn.rollback()
                raise ValueError(f"Cannot reverse activity of type '{act['activity_type']}'.")

            jar_row = conn.execute(
                "SELECT * FROM piggy_savings_jars WHERE id = ? AND user_id = ?",
                (jar_id, user_id),
            ).fetchone()
            if not jar_row:
                conn.rollback()
                raise LookupError("Savings jar not found")
            jar = dict(jar_row)
            amt = to_decimal(act["amount"])
            current_saved = to_decimal(jar["saved_amount"])

            if act["activity_type"] == "CONTRIBUTION":
                if amt > current_saved:
                    conn.rollback()
                    raise ValueError("Cannot reverse contribution: insufficient jar balance.")
                new_saved = current_saved - amt
            else:
                # WITHDRAWAL or PURCHASE_SPENDING: restore funds to jar
                new_saved = current_saved + amt

            conn.execute(
                "UPDATE piggy_jar_activities SET is_reversed = 1 WHERE id = ?",
                (activity_id,),
            )
            if act.get("linked_transaction_id"):
                conn.execute(
                    "UPDATE piggy_transactions SET is_reversed = 1, updated_at = ? WHERE id = ? AND user_id = ?",
                    (now, act["linked_transaction_id"], user_id),
                )

            rev_id = f"jact_{uuid.uuid4().hex[:12]}"
            conn.execute(
                """
                INSERT INTO piggy_jar_activities (
                    id, user_id, jar_id, activity_type, amount, currency, decimal_places,
                    note, reversal_of_id, created_at
                ) VALUES (?, ?, ?, 'REVERSAL', ?, 'INR', 2, ?, ?, ?)
                """,
                (
                    rev_id,
                    user_id,
                    jar_id,
                    format_decimal_str(amt),
                    f"Reversal of {act['activity_type']}",
                    activity_id,
                    now,
                ),
            )

            target = to_decimal(jar["target_amount"])
            new_status = jar["status"]
            if new_status == "GOAL_REACHED" and new_saved < target:
                new_status = "ACTIVE"
            elif new_status == "ACTIVE" and new_saved >= target and target > 0:
                new_status = "GOAL_REACHED"

            conn.execute(
                """
                UPDATE piggy_savings_jars
                SET saved_amount = ?, status = ?, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (format_decimal_str(new_saved), new_status, now, jar_id, user_id),
            )
            conn.commit()
            updated_jar = dict(
                conn.execute(
                    "SELECT * FROM piggy_savings_jars WHERE id = ? AND user_id = ?",
                    (jar_id, user_id),
                ).fetchone()
            )
            rev_act = dict(
                conn.execute("SELECT * FROM piggy_jar_activities WHERE id = ?", (rev_id,)).fetchone()
            )
            return {"jar": updated_jar, "activity": rev_act}
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()

    # ── Feature 04: Budget Planner ───────────────────────────────────────────

    def list_budget_plans(self, user_id: str) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_budget_plans
                WHERE user_id = ?
                ORDER BY CASE status WHEN 'ACTIVE' THEN 0 WHEN 'PAUSED' THEN 1 ELSE 2 END, start_date DESC
                """,
                (user_id,),
            ).fetchall()
            plans = [dict(r) for r in rows]
            cat_rows = conn.execute(
                "SELECT * FROM piggy_budget_category_limits WHERE user_id = ?",
                (user_id,),
            ).fetchall()
            cats_by_budget: Dict[str, List[Dict[str, Any]]] = {}
            for cr in cat_rows:
                d = dict(cr)
                cats_by_budget.setdefault(d["budget_id"], []).append(d)
            for p in plans:
                p["category_limits"] = cats_by_budget.get(p["id"], [])
            return plans

    def get_budget_plan(self, user_id: str, budget_id: str) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_budget_plans WHERE id = ? AND user_id = ?",
                (budget_id, user_id),
            ).fetchone()
            if not row:
                return None
            plan = dict(row)
            cat_rows = conn.execute(
                "SELECT * FROM piggy_budget_category_limits WHERE budget_id = ? AND user_id = ?",
                (budget_id, user_id),
            ).fetchall()
            plan["category_limits"] = [dict(c) for c in cat_rows]
            return plan

    def create_budget_plan(
        self,
        user_id: str,
        data: Dict[str, Any],
        category_limits: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        now = _now_iso()
        budget_id = f"bplan_{uuid.uuid4().hex[:12]}"
        thresholds_json = json.dumps(data.get("alert_thresholds", [50, 75, 90, 100]))
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            conn.execute(
                """
                INSERT INTO piggy_budget_plans (
                    id, user_id, name, budget_type, period_type, period_month,
                    start_date, end_date, overall_limit, rollover_policy,
                    rollover_amount, alert_thresholds, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '0.00', ?, 'ACTIVE', ?, ?)
                """,
                (
                    budget_id,
                    user_id,
                    data["name"].strip(),
                    data["budget_type"],
                    data["period_type"],
                    data.get("period_month"),
                    data["start_date"],
                    data["end_date"],
                    format_decimal_str(to_decimal(data.get("overall_limit", "0.00"))),
                    data.get("rollover_policy", "NONE"),
                    thresholds_json,
                    now,
                    now,
                ),
            )
            for cl in category_limits:
                cl_id = f"bcat_{uuid.uuid4().hex[:12]}"
                conn.execute(
                    """
                    INSERT INTO piggy_budget_category_limits (
                        id, budget_id, user_id, category_id, category,
                        limit_amount, rollover_amount, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, '0.00', ?, ?)
                    """,
                    (
                        cl_id,
                        budget_id,
                        user_id,
                        cl.get("category_id"),
                        cl["category"].strip(),
                        format_decimal_str(to_decimal(cl["limit_amount"])),
                        now,
                        now,
                    ),
                )
            conn.commit()
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()
        return self.get_budget_plan(user_id, budget_id)  # type: ignore[return-value]

    def update_budget_plan(
        self,
        user_id: str,
        budget_id: str,
        updates: Dict[str, Any],
        category_limits: Optional[List[Dict[str, Any]]] = None,
    ) -> Optional[Dict[str, Any]]:
        existing = self.get_budget_plan(user_id, budget_id)
        if not existing:
            return None
        now = _now_iso()
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            fields: List[str] = []
            values: List[Any] = []
            for k in ("name", "overall_limit", "rollover_policy", "alert_thresholds"):
                if k in updates and updates[k] is not None:
                    v = updates[k]
                    if k == "overall_limit":
                        v = format_decimal_str(to_decimal(v))
                    elif k == "alert_thresholds":
                        v = json.dumps(v)
                    elif isinstance(v, str):
                        v = v.strip()
                    fields.append(f"{k} = ?")
                    values.append(v)
            if fields:
                fields.append("updated_at = ?")
                values.append(now)
                values.extend([budget_id, user_id])
                conn.execute(
                    f"UPDATE piggy_budget_plans SET {', '.join(fields)} WHERE id = ? AND user_id = ?",
                    tuple(values),
                )
            if category_limits is not None:
                conn.execute(
                    "DELETE FROM piggy_budget_category_limits WHERE budget_id = ? AND user_id = ?",
                    (budget_id, user_id),
                )
                for cl in category_limits:
                    cl_id = f"bcat_{uuid.uuid4().hex[:12]}"
                    conn.execute(
                        """
                        INSERT INTO piggy_budget_category_limits (
                            id, budget_id, user_id, category_id, category,
                            limit_amount, rollover_amount, created_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, '0.00', ?, ?)
                        """,
                        (
                            cl_id,
                            budget_id,
                            user_id,
                            cl.get("category_id"),
                            cl["category"].strip(),
                            format_decimal_str(to_decimal(cl["limit_amount"])),
                            now,
                            now,
                        ),
                    )
            conn.commit()
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()
        return self.get_budget_plan(user_id, budget_id)

    def set_budget_plan_status(
        self,
        user_id: str,
        budget_id: str,
        status: str,
        timestamp_col: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        now = _now_iso()
        with self._get_connection() as conn:
            if timestamp_col:
                conn.execute(
                    f"UPDATE piggy_budget_plans SET status = ?, {timestamp_col} = ?, updated_at = ? WHERE id = ? AND user_id = ?",
                    (status, now, now, budget_id, user_id),
                )
            else:
                conn.execute(
                    "UPDATE piggy_budget_plans SET status = ?, updated_at = ? WHERE id = ? AND user_id = ?",
                    (status, now, budget_id, user_id),
                )
        return self.get_budget_plan(user_id, budget_id)

    def record_budget_alert(
        self,
        user_id: str,
        budget_id: str,
        category: str,
        threshold_pct: int,
        period_key: str,
        message: str,
    ) -> Optional[Dict[str, Any]]:
        alert_id = f"balert_{uuid.uuid4().hex[:12]}"
        now = _now_iso()
        with self._get_connection() as conn:
            cur = conn.execute(
                """
                INSERT OR IGNORE INTO piggy_budget_alerts (
                    id, budget_id, user_id, category, threshold_pct,
                    period_key, message, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (alert_id, budget_id, user_id, category, threshold_pct, period_key, message, now),
            )
            if cur.rowcount == 0:
                return None
            row = conn.execute(
                "SELECT * FROM piggy_budget_alerts WHERE id = ?", (alert_id,)
            ).fetchone()
            return dict(row) if row else None

    def list_budget_alerts(self, user_id: str, budget_id: str) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_budget_alerts
                WHERE budget_id = ? AND user_id = ?
                ORDER BY created_at DESC
                """,
                (budget_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    def finalize_budget_period(
        self,
        user_id: str,
        budget_id: str,
        history_data: Dict[str, Any],
        new_rollover_amount: str,
        cat_rollovers: Dict[str, str],
    ) -> Dict[str, Any]:
        now = _now_iso()
        hist_id = f"bhist_{uuid.uuid4().hex[:12]}"
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            plan_row = conn.execute(
                "SELECT * FROM piggy_budget_plans WHERE id = ? AND user_id = ?",
                (budget_id, user_id),
            ).fetchone()
            if not plan_row:
                conn.rollback()
                raise LookupError("Budget plan not found")
            if plan_row["finalized_at"] is not None:
                conn.rollback()
                raise ValueError("Budget period has already been finalized.")

            conn.execute(
                """
                INSERT INTO piggy_budget_history (
                    id, budget_id, user_id, period_key, start_date, end_date,
                    original_limit, rollover_amount, effective_limit,
                    actual_spending, remaining_amount, overspending, status, finalized_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    hist_id,
                    budget_id,
                    user_id,
                    history_data["period_key"],
                    history_data["start_date"],
                    history_data["end_date"],
                    history_data["original_limit"],
                    history_data["rollover_amount"],
                    history_data["effective_limit"],
                    history_data["actual_spending"],
                    history_data["remaining_amount"],
                    history_data["overspending"],
                    history_data["status"],
                    now,
                ),
            )
            conn.execute(
                """
                UPDATE piggy_budget_plans
                SET rollover_amount = ?, finalized_at = ?, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (new_rollover_amount, now, now, budget_id, user_id),
            )
            for cat, r_amt in cat_rollovers.items():
                conn.execute(
                    """
                    UPDATE piggy_budget_category_limits
                    SET rollover_amount = ?, updated_at = ?
                    WHERE budget_id = ? AND user_id = ? AND category = ?
                    """,
                    (r_amt, now, budget_id, user_id, cat),
                )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_budget_history WHERE id = ?", (hist_id,)
            ).fetchone()
            return dict(row)
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()

    def list_budget_history(self, user_id: str, budget_id: str) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_budget_history
                WHERE budget_id = ? AND user_id = ?
                ORDER BY finalized_at DESC
                """,
                (budget_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    # ── Feature 05: Financial Calendar Reminders ─────────────────────────────

    def list_reminders(
        self,
        user_id: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if start_date:
            clauses.append("reminder_date >= ?")
            params.append(start_date)
        if end_date:
            clauses.append("reminder_date <= ?")
            params.append(end_date)
        sql = (
            "SELECT * FROM piggy_reminders WHERE "
            + " AND ".join(clauses)
            + " ORDER BY reminder_date ASC, created_at DESC"
        )
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_reminder(self, user_id: str, reminder_id: str) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_reminders WHERE id = ? AND user_id = ?",
                (reminder_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_reminder(self, user_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        now = _now_iso()
        rem_id = f"rem_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_reminders (
                    id, user_id, title, description, reminder_date, reminder_time,
                    reminder_type, related_entity_type, related_entity_id,
                    notify_enabled, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'PENDING', ?, ?)
                """,
                (
                    rem_id,
                    user_id,
                    data["title"].strip(),
                    data.get("description"),
                    data["reminder_date"],
                    data.get("reminder_time"),
                    data.get("reminder_type", "CUSTOM"),
                    data.get("related_entity_type"),
                    data.get("related_entity_id"),
                    1 if data.get("notify_enabled", True) else 0,
                    now,
                    now,
                ),
            )
            row = conn.execute(
                "SELECT * FROM piggy_reminders WHERE id = ?", (rem_id,)
            ).fetchone()
            return dict(row)

    def update_reminder(
        self, user_id: str, reminder_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        existing = self.get_reminder(user_id, reminder_id)
        if not existing:
            return None
        now = _now_iso()
        allowed = {"title", "description", "reminder_date", "reminder_time", "status", "notify_enabled"}
        fields: List[str] = []
        values: List[Any] = []
        for k, v in updates.items():
            if k not in allowed or v is None:
                continue
            if k == "notify_enabled":
                v = 1 if v else 0
            elif isinstance(v, str):
                v = v.strip()
            fields.append(f"{k} = ?")
            values.append(v)
        if updates.get("status") == "COMPLETED":
            fields.append("completed_at = ?")
            values.append(now)
        if not fields:
            return existing
        fields.append("updated_at = ?")
        values.append(now)
        values.extend([reminder_id, user_id])
        with self._get_connection() as conn:
            conn.execute(
                f"UPDATE piggy_reminders SET {', '.join(fields)} WHERE id = ? AND user_id = ?",
                tuple(values),
            )
            row = conn.execute(
                "SELECT * FROM piggy_reminders WHERE id = ? AND user_id = ?",
                (reminder_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def delete_reminder(self, user_id: str, reminder_id: str) -> bool:
        with self._get_connection() as conn:
            cur = conn.execute(
                "DELETE FROM piggy_reminders WHERE id = ? AND user_id = ?",
                (reminder_id, user_id),
            )
            return cur.rowcount > 0

    def list_recurring_schedules(self, user_id: str) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_recurring_schedules
                WHERE user_id = ?
                ORDER BY CASE status WHEN 'ACTIVE' THEN 0 WHEN 'PAUSED' THEN 1 ELSE 2 END, next_occurrence_date ASC
                """,
                (user_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_recurring_schedule(self, user_id: str, schedule_id: str) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_recurring_schedules WHERE id = ? AND user_id = ?",
                (schedule_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_recurring_schedule(self, user_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        now = _now_iso()
        sched_id = f"rec_{uuid.uuid4().hex[:12]}"
        start_d = date.fromisoformat(data["start_date"])
        amt = format_decimal_str(to_decimal(data["amount"]))
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_recurring_schedules (
                    id, user_id, title, transaction_type, amount, currency, decimal_places,
                    category, category_id, subcategory, account_id, payment_method, notes,
                    frequency, start_date, anchor_day, next_occurrence_date, end_date,
                    max_occurrences, generated_count, posting_mode, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, 'INR', 2, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, 'ACTIVE', ?, ?)
                """,
                (
                    sched_id,
                    user_id,
                    data["title"].strip(),
                    data["transaction_type"],
                    amt,
                    data["category"].strip(),
                    data.get("category_id"),
                    data.get("subcategory"),
                    data.get("account_id"),
                    data.get("payment_method"),
                    data.get("notes"),
                    data["frequency"],
                    data["start_date"],
                    start_d.day,
                    data["start_date"],
                    data.get("end_date"),
                    data.get("max_occurrences"),
                    data.get("posting_mode", "REQUIRE_CONFIRMATION"),
                    now,
                    now,
                ),
            )
            row = conn.execute(
                "SELECT * FROM piggy_recurring_schedules WHERE id = ?", (sched_id,)
            ).fetchone()
            return dict(row)

    def update_recurring_schedule(
        self, user_id: str, schedule_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        existing = self.get_recurring_schedule(user_id, schedule_id)
        if not existing:
            return None
        allowed = {
            "title", "amount", "category", "payment_method", "notes",
            "frequency", "end_date", "max_occurrences", "posting_mode",
        }
        fields: List[str] = []
        values: List[Any] = []
        for k, v in updates.items():
            if k not in allowed or v is None:
                continue
            if k == "amount":
                v = format_decimal_str(to_decimal(v))
            elif isinstance(v, str):
                v = v.strip()
            fields.append(f"{k} = ?")
            values.append(v)
        if not fields:
            return existing
        fields.append("updated_at = ?")
        values.append(_now_iso())
        values.extend([schedule_id, user_id])
        with self._get_connection() as conn:
            conn.execute(
                f"UPDATE piggy_recurring_schedules SET {', '.join(fields)} WHERE id = ? AND user_id = ?",
                tuple(values),
            )
        return self.get_recurring_schedule(user_id, schedule_id)

    def set_recurring_schedule_status(
        self, user_id: str, schedule_id: str, status: str, ts_col: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        now = _now_iso()
        with self._get_connection() as conn:
            if ts_col:
                conn.execute(
                    f"UPDATE piggy_recurring_schedules SET status = ?, {ts_col} = ?, updated_at = ? WHERE id = ? AND user_id = ?",
                    (status, now, now, schedule_id, user_id),
                )
            else:
                conn.execute(
                    "UPDATE piggy_recurring_schedules SET status = ?, updated_at = ? WHERE id = ? AND user_id = ?",
                    (status, now, schedule_id, user_id),
                )
        return self.get_recurring_schedule(user_id, schedule_id)

    def list_recurring_occurrences(
        self,
        user_id: str,
        schedule_id: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        clauses = ["o.user_id = ?"]
        params: List[Any] = [user_id]
        if schedule_id:
            clauses.append("o.schedule_id = ?")
            params.append(schedule_id)
        if status:
            clauses.append("o.status = ?")
            params.append(status)
        sql = (
            "SELECT o.*, s.title AS schedule_title, s.transaction_type, s.category "
            "FROM piggy_recurring_occurrences o "
            "LEFT JOIN piggy_recurring_schedules s ON o.schedule_id = s.id "
            "WHERE " + " AND ".join(clauses) +
            " ORDER BY o.occurrence_date DESC, o.created_at DESC LIMIT ? OFFSET ?"
        )
        params.extend([limit, offset])
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def process_due_occurrences(
        self, user_id: str, ref_date: date, max_per_schedule: int = 12
    ) -> Dict[str, Any]:
        from ..domain.calculations import compute_next_occurrence

        now = _now_iso()
        ref_str = ref_date.isoformat()
        created_occs: List[Dict[str, Any]] = []
        posted_count = 0
        pending_count = 0

        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            schedules = conn.execute(
                """
                SELECT * FROM piggy_recurring_schedules
                WHERE user_id = ? AND status = 'ACTIVE' AND next_occurrence_date <= ?
                """,
                (user_id, ref_str),
            ).fetchall()

            for s_row in schedules:
                s = dict(s_row)
                cur_d = date.fromisoformat(s["next_occurrence_date"])
                gen_count = int(s["generated_count"])
                max_occ = s["max_occurrences"]
                end_d = date.fromisoformat(s["end_date"]) if s.get("end_date") else None
                steps = 0

                while cur_d <= ref_date and steps < max_per_schedule:
                    if end_d and cur_d > end_d:
                        break
                    if max_occ is not None and gen_count >= int(max_occ):
                        break

                    occ_date_str = cur_d.isoformat()
                    dup = conn.execute(
                        "SELECT id FROM piggy_recurring_occurrences WHERE schedule_id = ? AND occurrence_date = ?",
                        (s["id"], occ_date_str),
                    ).fetchone()
                    if not dup:
                        occ_id = f"rocc_{uuid.uuid4().hex[:12]}"
                        linked_tx_id: Optional[str] = None
                        occ_status = "PENDING_APPROVAL"
                        posted_at: Optional[str] = None

                        if s["posting_mode"] == "AUTOMATIC":
                            linked_tx_id = f"tx_{uuid.uuid4().hex[:12]}"
                            conn.execute(
                                """
                                INSERT INTO piggy_transactions (
                                    id, user_id, account_id, title, amount, currency, decimal_places,
                                    transaction_type, category, category_id, subcategory, payment_method,
                                    transaction_date, notes, is_simulated, is_reversed, is_deleted,
                                    created_at, updated_at
                                ) VALUES (?, ?, ?, ?, ?, 'INR', 2, ?, ?, ?, ?, ?, ?, ?, 0, 0, 0, ?, ?)
                                """,
                                (
                                    linked_tx_id,
                                    user_id,
                                    s.get("account_id"),
                                    s["title"],
                                    s["amount"],
                                    s["transaction_type"],
                                    s["category"],
                                    s.get("category_id"),
                                    s.get("subcategory"),
                                    s.get("payment_method"),
                                    occ_date_str,
                                    s.get("notes"),
                                    now,
                                    now,
                                ),
                            )
                            occ_status = "POSTED"
                            posted_at = now
                            posted_count += 1
                        else:
                            pending_count += 1

                        conn.execute(
                            """
                            INSERT INTO piggy_recurring_occurrences (
                                id, schedule_id, user_id, occurrence_date, amount, status,
                                linked_transaction_id, posted_at, created_at, updated_at
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                occ_id,
                                s["id"],
                                user_id,
                                occ_date_str,
                                s["amount"],
                                occ_status,
                                linked_tx_id,
                                posted_at,
                                now,
                                now,
                            ),
                        )
                        occ_row = conn.execute(
                            """
                            SELECT o.*, s.title AS schedule_title, s.transaction_type, s.category
                            FROM piggy_recurring_occurrences o
                            LEFT JOIN piggy_recurring_schedules s ON o.schedule_id = s.id
                            WHERE o.id = ?
                            """,
                            (occ_id,),
                        ).fetchone()
                        if occ_row:
                            created_occs.append(dict(occ_row))

                    gen_count += 1
                    steps += 1
                    cur_d = compute_next_occurrence(cur_d, int(s["anchor_day"]), s["frequency"])

                new_status = s["status"]
                if (end_d and cur_d > end_d) or (max_occ is not None and gen_count >= int(max_occ)):
                    new_status = "CANCELLED"

                conn.execute(
                    """
                    UPDATE piggy_recurring_schedules
                    SET next_occurrence_date = ?, generated_count = ?, status = ?, updated_at = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (cur_d.isoformat(), gen_count, new_status, now, s["id"], user_id),
                )

            conn.commit()
            return {
                "processed_count": len(created_occs),
                "posted_count": posted_count,
                "pending_count": pending_count,
                "occurrences": created_occs,
            }
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()


    # ------------------------------------------------------------------
    # Feature 08: Financial Intelligence
    # ------------------------------------------------------------------

    def list_intelligence_insights(
        self,
        user_id: str,
        include_dismissed: bool = False,
        category: Optional[str] = None,
        severity: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if not include_dismissed:
            clauses.append("status = 'ACTIVE'")
        if category:
            clauses.append("category = ?")
            params.append(category.upper())
        if severity:
            clauses.append("severity = ?")
            params.append(severity.upper())

        sql = f"""
            SELECT * FROM piggy_intelligence_insights
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE severity
                    WHEN 'CRITICAL' THEN 0
                    WHEN 'WARNING' THEN 1
                    WHEN 'POSITIVE' THEN 2
                    ELSE 3
                END ASC,
                created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_intelligence_insight(
        self, user_id: str, insight_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_intelligence_insights WHERE id = ? AND user_id = ?",
                (insight_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    # ------------------------------------------------------------------
    # Feature 09: Wishlist & Purchase Planner
    # ------------------------------------------------------------------

    def list_wishlist_items(
        self,
        user_id: str,
        search: Optional[str] = None,
        category: Optional[str] = None,
        priority: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if search:
            clauses.append("(LOWER(name) LIKE ? OR LOWER(COALESCE(notes, '')) LIKE ?)")
            q = f"%{search.strip().lower()}%"
            params.extend([q, q])
        if category:
            clauses.append("category = ?")
            params.append(category)
        if priority:
            clauses.append("priority = ?")
            params.append(priority.upper())
        if status:
            clauses.append("status = ?")
            params.append(status.upper())

        sql = f"""
            SELECT * FROM piggy_wishlist_items
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE priority
                    WHEN 'ESSENTIAL' THEN 0
                    WHEN 'HIGH' THEN 1
                    WHEN 'MEDIUM' THEN 2
                    ELSE 3
                END ASC,
                created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_wishlist_item(
        self, user_id: str, item_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_wishlist_item(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        item_id = f"wish_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_wishlist_items (
                    id, user_id, name, description, product_url, image_url,
                    estimated_price, currency, decimal_places, category, priority,
                    desired_purchase_date, notes, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'INR', 2, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item_id,
                    user_id,
                    data["name"],
                    data.get("description"),
                    data.get("product_url"),
                    data.get("image_url"),
                    data["estimated_price"],
                    data.get("category", "Shopping"),
                    data.get("priority", "MEDIUM"),
                    data.get("desired_purchase_date"),
                    data.get("notes"),
                    data.get("status", "WISHLIST"),
                    now,
                    now,
                ),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ?", (item_id,)
            ).fetchone()
            return dict(row)

    def update_wishlist_item(
        self, user_id: str, item_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {
            "name",
            "description",
            "product_url",
            "image_url",
            "estimated_price",
            "category",
            "priority",
            "desired_purchase_date",
            "notes",
            "status",
        }
        fields = {k: v for k, v in updates.items() if k in allowed and v is not None}
        if not fields:
            return self.get_wishlist_item(user_id, item_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [item_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_wishlist_items SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
            row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def delete_wishlist_item(self, user_id: str, item_id: str) -> bool:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT status, linked_transaction_id FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            if not row:
                return False
            if row["status"] == "PURCHASED" or row["linked_transaction_id"]:
                raise ValueError("Cannot delete a purchased wishlist item with a linked transaction; archive or cancel it instead.")
            conn.execute(
                "DELETE FROM piggy_purchase_plans WHERE wishlist_item_id = ? AND user_id = ?",
                (item_id, user_id),
            )
            conn.execute(
                "DELETE FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            )
            conn.commit()
            return True

    def list_purchase_plans(
        self, user_id: str, status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = ["p.user_id = ?"]
        params: List[Any] = [user_id]
        if status:
            clauses.append("p.status = ?")
            params.append(status.upper())
        sql = f"""
            SELECT p.*, w.name AS item_name, w.category AS item_category
            FROM piggy_purchase_plans p
            LEFT JOIN piggy_wishlist_items w ON p.wishlist_item_id = w.id
            WHERE {' AND '.join(clauses)}
            ORDER BY p.created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_purchase_plan(
        self, user_id: str, plan_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                """
                SELECT p.*, w.name AS item_name, w.category AS item_category
                FROM piggy_purchase_plans p
                LEFT JOIN piggy_wishlist_items w ON p.wishlist_item_id = w.id
                WHERE p.id = ? AND p.user_id = ?
                """,
                (plan_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_purchase_plan(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        plan_id = f"plan_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_purchase_plans (
                    id, user_id, wishlist_item_id, target_amount, planned_date,
                    priority, linked_jar_id, notes, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
                """,
                (
                    plan_id,
                    user_id,
                    data["wishlist_item_id"],
                    data["target_amount"],
                    data.get("planned_date"),
                    data.get("priority", "MEDIUM"),
                    data.get("linked_jar_id"),
                    data.get("notes"),
                    now,
                    now,
                ),
            )
            conn.execute(
                "UPDATE piggy_wishlist_items SET status = 'PLANNED', updated_at = ? WHERE id = ? AND user_id = ? AND status = 'WISHLIST'",
                (now, data["wishlist_item_id"], user_id),
            )
            conn.commit()
        return self.get_purchase_plan(user_id, plan_id)  # type: ignore[return-value]

    def update_purchase_plan(
        self, user_id: str, plan_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {"target_amount", "planned_date", "priority", "linked_jar_id", "notes", "status"}
        fields = {k: v for k, v in updates.items() if k in allowed}
        if not fields:
            return self.get_purchase_plan(user_id, plan_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [plan_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_purchase_plans SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_purchase_plan(user_id, plan_id)

    def mark_purchase_completed(
        self,
        user_id: str,
        item_id: str,
        tx_id: str,
        actual_price: str,
        plan_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = _now_iso()
        with self._get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE;")
            item_row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            if not item_row:
                conn.rollback()
                raise LookupError("Wishlist item not found")
            if item_row["status"] == "PURCHASED" or item_row["linked_transaction_id"]:
                conn.rollback()
                raise ValueError("Wishlist item has already been purchased.")
            conn.execute(
                """
                UPDATE piggy_wishlist_items
                SET status = 'PURCHASED', actual_price = ?, linked_transaction_id = ?,
                    purchased_at = ?, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (actual_price, tx_id, now, now, item_id, user_id),
            )
            if plan_id:
                conn.execute(
                    """
                    UPDATE piggy_purchase_plans
                    SET status = 'COMPLETED', linked_transaction_id = ?,
                        completed_at = ?, updated_at = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (tx_id, now, now, plan_id, user_id),
                )
            else:
                conn.execute(
                    """
                    UPDATE piggy_purchase_plans
                    SET status = 'COMPLETED', linked_transaction_id = ?,
                        completed_at = ?, updated_at = ?
                    WHERE wishlist_item_id = ? AND user_id = ? AND status IN ('ACTIVE', 'PAUSED')
                    """,
                    (tx_id, now, now, item_id, user_id),
                )
            conn.commit()
        return self.get_wishlist_item(user_id, item_id)  # type: ignore[return-value]

    # ------------------------------------------------------------------
    # Feature 10: Challenges
    # ------------------------------------------------------------------

    def list_challenges(
        self, user_id: str, status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if status:
            clauses.append("status = ?")
            params.append(status.upper())
        sql = f"""
            SELECT * FROM piggy_challenges
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE status WHEN 'ACTIVE' THEN 0 WHEN 'PAUSED' THEN 1 ELSE 2 END ASC,
                end_date ASC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_challenge(
        self, user_id: str, challenge_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_challenges WHERE id = ? AND user_id = ?",
                (challenge_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_challenge(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        chal_id = f"chal_{uuid.uuid4().hex[:12]}"
        excl_json = _json.dumps(data.get("excluded_categories") or [])
        with self._get_connection() as conn:
            if data.get("template_key"):
                dup = conn.execute(
                    "SELECT id FROM piggy_challenges WHERE user_id = ? AND template_key = ? AND status IN ('ACTIVE', 'PAUSED')",
                    (user_id, data["template_key"]),
                ).fetchone()
                if dup:
                    raise ValueError("An active or paused challenge from this template already exists.")
            conn.execute(
                """
                INSERT INTO piggy_challenges (
                    id, user_id, template_key, title, description, challenge_type,
                    target_amount, category, excluded_categories_json, linked_jar_id,
                    linked_budget_plan_id, start_date, end_date, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
                """,
                (
                    chal_id,
                    user_id,
                    data.get("template_key"),
                    data["title"],
                    data.get("description"),
                    data["challenge_type"],
                    data.get("target_amount", "0.00"),
                    data.get("category"),
                    excl_json,
                    data.get("linked_jar_id"),
                    data.get("linked_budget_plan_id"),
                    data["start_date"],
                    data["end_date"],
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_challenge(user_id, chal_id)  # type: ignore[return-value]

    def update_challenge(
        self, user_id: str, challenge_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {
            "title",
            "description",
            "target_amount",
            "end_date",
            "status",
            "completed_at",
            "paused_at",
            "abandoned_at",
        }
        fields = {k: v for k, v in updates.items() if k in allowed}
        if not fields:
            return self.get_challenge(user_id, challenge_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [challenge_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_challenges SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_challenge(user_id, challenge_id)

    def upsert_challenge_milestone(
        self, user_id: str, challenge_id: str, milestone_pct: int
    ) -> None:
        now = _now_iso()
        ms_id = f"cms_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO piggy_challenge_milestones (
                    id, challenge_id, user_id, milestone_pct, achieved_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (ms_id, challenge_id, user_id, milestone_pct, now),
            )
            conn.commit()

    def list_challenge_milestones(
        self, user_id: str, challenge_id: str
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_challenge_milestones
                WHERE challenge_id = ? AND user_id = ?
                ORDER BY milestone_pct ASC
                """,
                (challenge_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Feature 11: Savings Streaks
    # ------------------------------------------------------------------

    def list_savings_streaks(
        self, user_id: str, status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if status:
            clauses.append("status = ?")
            params.append(status.upper())
        sql = f"""
            SELECT * FROM piggy_savings_streaks
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE status WHEN 'ACTIVE' THEN 0 WHEN 'PAUSED' THEN 1 ELSE 2 END ASC,
                created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_savings_streak(
        self, user_id: str, streak_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_savings_streaks WHERE id = ? AND user_id = ?",
                (streak_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_savings_streak(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        streak_id = f"strk_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_savings_streaks (
                    id, user_id, name, cadence, min_amount, start_date,
                    linked_jar_id, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
                """,
                (
                    streak_id,
                    user_id,
                    data["name"],
                    data["cadence"],
                    data["min_amount"],
                    data["start_date"],
                    data.get("linked_jar_id"),
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_savings_streak(user_id, streak_id)  # type: ignore[return-value]

    def update_savings_streak(
        self, user_id: str, streak_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {"name", "min_amount", "status", "paused_at", "ended_at"}
        fields = {k: v for k, v in updates.items() if k in allowed}
        if not fields:
            return self.get_savings_streak(user_id, streak_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [streak_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_savings_streaks SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_savings_streak(user_id, streak_id)

    def upsert_streak_milestone(
        self, user_id: str, streak_id: str, milestone_count: int
    ) -> None:
        now = _now_iso()
        ms_id = f"sms_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO piggy_savings_streak_milestones (
                    id, streak_id, user_id, milestone_count, achieved_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (ms_id, streak_id, user_id, milestone_count, now),
            )
            conn.commit()

    def list_streak_milestones(
        self, user_id: str, streak_id: str
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_savings_streak_milestones
                WHERE streak_id = ? AND user_id = ?
                ORDER BY milestone_count ASC
                """,
                (streak_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    def list_eligible_jar_contributions(
        self, user_id: str, linked_jar_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = [
            "user_id = ?",
            "activity_type = 'CONTRIBUTION'",
            "COALESCE(is_reversed, 0) = 0",
        ]
        params: List[Any] = [user_id]
        if linked_jar_id:
            clauses.append("jar_id = ?")
            params.append(linked_jar_id)
        sql = f"""
            SELECT id, jar_id, amount, created_at
            FROM piggy_jar_activities
            WHERE {' AND '.join(clauses)}
            ORDER BY created_at ASC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Feature 12: Financial Health Score
    # ------------------------------------------------------------------

    def upsert_health_snapshot(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        dims_json = _json.dumps(data["dimensions"])
        recs_json = _json.dumps(data["recommendations"])
        with self._get_connection() as conn:
            existing = conn.execute(
                """
                SELECT id FROM piggy_financial_health_snapshots
                WHERE user_id = ? AND period_label = ? AND formula_version = ?
                """,
                (user_id, data["period_label"], data["formula_version"]),
            ).fetchone()
            if existing:
                snap_id = existing["id"]
                conn.execute(
                    """
                    UPDATE piggy_financial_health_snapshots
                    SET overall_score = ?, band = ?, is_provisional = ?,
                        confidence_level = ?, data_coverage_pct = ?,
                        dimensions_json = ?, recommendations_json = ?, updated_at = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (
                        data["overall_score"],
                        data["band"],
                        1 if data["is_provisional"] else 0,
                        data["confidence_level"],
                        data["data_coverage_pct"],
                        dims_json,
                        recs_json,
                        now,
                        snap_id,
                        user_id,
                    ),
                )
            else:
                snap_id = f"fhs_{uuid.uuid4().hex[:12]}"
                conn.execute(
                    """
                    INSERT INTO piggy_financial_health_snapshots (
                        id, user_id, period_label, formula_version, overall_score,
                        band, is_provisional, confidence_level, data_coverage_pct,
                        dimensions_json, recommendations_json, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        snap_id,
                        user_id,
                        data["period_label"],
                        data["formula_version"],
                        data["overall_score"],
                        data["band"],
                        1 if data["is_provisional"] else 0,
                        data["confidence_level"],
                        data["data_coverage_pct"],
                        dims_json,
                        recs_json,
                        now,
                        now,
                    ),
                )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_financial_health_snapshots WHERE id = ?",
                (snap_id,),
            ).fetchone()
            return dict(row)

    def list_health_snapshots(
        self, user_id: str, limit: int = 12
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_financial_health_snapshots
                WHERE user_id = ?
                ORDER BY period_label DESC, created_at DESC
                LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Feature 13: What-if Simulator
    # ------------------------------------------------------------------

    def list_simulations(
        self, user_id: str, include_archived: bool = False
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        if not include_archived:
            clauses.append("is_archived = 0")
        sql = f"""
            SELECT * FROM piggy_simulations
            WHERE {' AND '.join(clauses)}
            ORDER BY created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, (user_id,)).fetchall()
            return [dict(r) for r in rows]

    def get_simulation(
        self, user_id: str, sim_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_simulations WHERE id = ? AND user_id = ?",
                (sim_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_simulation(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        sim_id = f"sim_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_simulations (
                    id, user_id, name, scenario_type, duration_months,
                    assumptions_json, results_json, baseline_date,
                    calculation_version, is_archived, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    sim_id,
                    user_id,
                    data["name"],
                    data["scenario_type"],
                    data["duration_months"],
                    _json.dumps(data["assumptions"]),
                    _json.dumps(data["results"]),
                    data["baseline_date"],
                    data["calculation_version"],
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_simulation(user_id, sim_id)  # type: ignore[return-value]

    def update_simulation(
        self, user_id: str, sim_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        import json as _json

        fields: Dict[str, Any] = {}
        if "name" in updates and updates["name"] is not None:
            fields["name"] = updates["name"]
        if "duration_months" in updates and updates["duration_months"] is not None:
            fields["duration_months"] = updates["duration_months"]
        if "assumptions" in updates and updates["assumptions"] is not None:
            fields["assumptions_json"] = _json.dumps(updates["assumptions"])
        if "results" in updates and updates["results"] is not None:
            fields["results_json"] = _json.dumps(updates["results"])
        if "is_archived" in updates and updates["is_archived"] is not None:
            fields["is_archived"] = 1 if updates["is_archived"] else 0
        if not fields:
            return self.get_simulation(user_id, sim_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [sim_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_simulations SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_simulation(user_id, sim_id)

    def delete_simulation(self, user_id: str, sim_id: str) -> bool:
        with self._get_connection() as conn:
            cur = conn.execute(
                "DELETE FROM piggy_simulations WHERE id = ? AND user_id = ?",
                (sim_id, user_id),
            )
            conn.commit()
            return cur.rowcount > 0

    # ------------------------------------------------------------------
    # Feature 15: Emergency Fund Tracker
    # ------------------------------------------------------------------

    def get_emergency_fund(self, user_id: str) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_emergency_funds WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            return dict(row) if row else None

    def upsert_emergency_fund(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        with self._get_connection() as conn:
            existing = conn.execute(
                "SELECT id FROM piggy_emergency_funds WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE piggy_emergency_funds
                    SET name = ?, target_coverage_months = ?, monthly_essential_expenses = ?,
                        target_amount = ?, linked_jar_id = ?, monthly_contribution_target = ?,
                        status = ?, updated_at = ?
                    WHERE user_id = ?
                    """,
                    (
                        data["name"],
                        data["target_coverage_months"],
                        data["monthly_essential_expenses"],
                        data["target_amount"],
                        data.get("linked_jar_id"),
                        data.get("monthly_contribution_target"),
                        data.get("status", "ACTIVE"),
                        now,
                        user_id,
                    ),
                )
            else:
                ef_id = f"ef_{uuid.uuid4().hex[:12]}"
                conn.execute(
                    """
                    INSERT INTO piggy_emergency_funds (
                        id, user_id, name, target_coverage_months, monthly_essential_expenses,
                        target_amount, protected_balance, linked_jar_id,
                        monthly_contribution_target, status, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, '0.00', ?, ?, ?, ?, ?)
                    """,
                    (
                        ef_id,
                        user_id,
                        data["name"],
                        data["target_coverage_months"],
                        data["monthly_essential_expenses"],
                        data["target_amount"],
                        data.get("linked_jar_id"),
                        data.get("monthly_contribution_target"),
                        data.get("status", "ACTIVE"),
                        now,
                        now,
                    ),
                )
            conn.commit()
        return self.get_emergency_fund(user_id)  # type: ignore[return-value]

    def record_emergency_fund_activity(
        self,
        user_id: str,
        fund_id: str,
        activity_type: str,
        amount: str,
        activity_date: str,
        reason: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Dict[str, Any]:
        from decimal import Decimal

        now = _now_iso()
        act_id = f"efa_{uuid.uuid4().hex[:12]}"
        amt_d = Decimal(amount)
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            f_row = conn.execute(
                "SELECT protected_balance FROM piggy_emergency_funds WHERE id = ? AND user_id = ?",
                (fund_id, user_id),
            ).fetchone()
            if not f_row:
                conn.rollback()
                raise LookupError("Emergency fund not found")
            cur_bal = Decimal(f_row["protected_balance"])
            if activity_type == "WITHDRAWAL":
                if amt_d > cur_bal:
                    conn.rollback()
                    raise ValueError("Withdrawal amount exceeds protected emergency fund balance.")
                new_bal = cur_bal - amt_d
            else:
                new_bal = cur_bal + amt_d

            conn.execute(
                "UPDATE piggy_emergency_funds SET protected_balance = ?, updated_at = ? WHERE id = ? AND user_id = ?",
                (f"{new_bal.quantize(Decimal('0.01')):.2f}", now, fund_id, user_id),
            )
            conn.execute(
                """
                INSERT INTO piggy_emergency_fund_activities (
                    id, fund_id, user_id, activity_type, amount, reason, notes,
                    activity_date, is_reversed, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
                """,
                (act_id, fund_id, user_id, activity_type, amount, reason, notes, activity_date, now),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_emergency_fund_activities WHERE id = ?",
                (act_id,),
            ).fetchone()
            return dict(row)
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Feature 16: Financial Journal
    # ------------------------------------------------------------------

    def list_journal_entries(
        self,
        user_id: str,
        search: Optional[str] = None,
        entry_type: Optional[str] = None,
        tag: Optional[str] = None,
        include_archived: bool = False,
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if not include_archived:
            clauses.append("is_archived = 0")
        if search:
            clauses.append("(LOWER(title) LIKE ? OR LOWER(body) LIKE ?)")
            q = f"%{search.strip().lower()}%"
            params.extend([q, q])
        if entry_type:
            clauses.append("entry_type = ?")
            params.append(entry_type.upper())
        if tag:
            clauses.append("LOWER(tags_json) LIKE ?")
            params.append(f'%"{tag.strip().lower()}"%')

        sql = f"""
            SELECT * FROM piggy_journal_entries
            WHERE {' AND '.join(clauses)}
            ORDER BY entry_date DESC, created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_journal_entry(
        self, user_id: str, entry_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_journal_entry(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        entry_id = f"jrn_{uuid.uuid4().hex[:12]}"
        tags_json = _json.dumps(data.get("tags") or [])
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_journal_entries (
                    id, user_id, title, body, entry_type, entry_date, tags_json,
                    mood, amount, category, linked_record_type, linked_record_id,
                    is_archived, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    entry_id,
                    user_id,
                    data["title"],
                    data["body"],
                    data["entry_type"],
                    data["entry_date"],
                    tags_json,
                    data.get("mood"),
                    data.get("amount"),
                    data.get("category"),
                    data.get("linked_record_type"),
                    data.get("linked_record_id"),
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_journal_entry(user_id, entry_id)  # type: ignore[return-value]

    def update_journal_entry(
        self, user_id: str, entry_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        import json as _json

        fields: Dict[str, Any] = {}
        for k in ("title", "body", "entry_type", "entry_date", "mood", "amount", "category"):
            if k in updates and updates[k] is not None:
                fields[k] = updates[k]
        if "tags" in updates and updates["tags"] is not None:
            fields["tags_json"] = _json.dumps(updates["tags"])
        if "is_archived" in updates and updates["is_archived"] is not None:
            fields["is_archived"] = 1 if updates["is_archived"] else 0
        if not fields:
            return self.get_journal_entry(user_id, entry_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [entry_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_journal_entries SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_journal_entry(user_id, entry_id)

    def delete_journal_entry(self, user_id: str, entry_id: str) -> bool:
        with self._get_connection() as conn:
            cur = conn.execute(
                "DELETE FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            )
            conn.commit()
            return cur.rowcount > 0

    def list_emergency_fund_activities(
        self, user_id: str, fund_id: str
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_emergency_fund_activities
                WHERE fund_id = ? AND user_id = ?
                ORDER BY created_at DESC
                """,
                (fund_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    def reverse_emergency_fund_activity(
        self, user_id: str, fund_id: str, act_id: str
    ) -> Dict[str, Any]:
        from decimal import Decimal

        now = _now_iso()
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            act = conn.execute(
                "SELECT * FROM piggy_emergency_fund_activities WHERE id = ? AND fund_id = ? AND user_id = ?",
                (act_id, fund_id, user_id),
            ).fetchone()
            if not act:
                conn.rollback()
                raise LookupError("Activity not found")
            if act["is_reversed"]:
                conn.rollback()
                raise ValueError("Activity has already been reversed.")
            f_row = conn.execute(
                "SELECT protected_balance FROM piggy_emergency_funds WHERE id = ? AND user_id = ?",
                (fund_id, user_id),
            ).fetchone()
            cur_bal = Decimal(f_row["protected_balance"])
            amt_d = Decimal(act["amount"])
            if act["activity_type"] == "CONTRIBUTION":
                if amt_d > cur_bal:
                    conn.rollback()
                    raise ValueError("Cannot reverse contribution: insufficient balance.")
                new_bal = cur_bal - amt_d
            else:
                new_bal = cur_bal + amt_d

            conn.execute(
                "UPDATE piggy_emergency_funds SET protected_balance = ?, updated_at = ? WHERE id = ? AND user_id = ?",
                (f"{new_bal.quantize(Decimal('0.01')):.2f}", now, fund_id, user_id),
            )
            conn.execute(
                "UPDATE piggy_emergency_fund_activities SET is_reversed = 1, reversed_at = ? WHERE id = ?",
                (now, act_id),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_emergency_fund_activities WHERE id = ?",
                (act_id,),
            ).fetchone()
            return dict(row)
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Feature 16: Financial Journal
    # ------------------------------------------------------------------

    def list_journal_entries(
        self,
        user_id: str,
        search: Optional[str] = None,
        entry_type: Optional[str] = None,
        tag: Optional[str] = None,
        include_archived: bool = False,
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if not include_archived:
            clauses.append("is_archived = 0")
        if search:
            clauses.append("(LOWER(title) LIKE ? OR LOWER(body) LIKE ?)")
            q = f"%{search.strip().lower()}%"
            params.extend([q, q])
        if entry_type:
            clauses.append("entry_type = ?")
            params.append(entry_type.upper())
        if tag:
            clauses.append("LOWER(tags_json) LIKE ?")
            params.append(f'%"{tag.strip().lower()}"%')

        sql = f"""
            SELECT * FROM piggy_journal_entries
            WHERE {' AND '.join(clauses)}
            ORDER BY entry_date DESC, created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_journal_entry(
        self, user_id: str, entry_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_journal_entry(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        entry_id = f"jrn_{uuid.uuid4().hex[:12]}"
        tags_json = _json.dumps(data.get("tags") or [])
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_journal_entries (
                    id, user_id, title, body, entry_type, entry_date, tags_json,
                    mood, amount, category, linked_record_type, linked_record_id,
                    is_archived, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    entry_id,
                    user_id,
                    data["title"],
                    data["body"],
                    data["entry_type"],
                    data["entry_date"],
                    tags_json,
                    data.get("mood"),
                    data.get("amount"),
                    data.get("category"),
                    data.get("linked_record_type"),
                    data.get("linked_record_id"),
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_journal_entry(user_id, entry_id)  # type: ignore[return-value]

    def update_journal_entry(
        self, user_id: str, entry_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        import json as _json

        fields: Dict[str, Any] = {}
        for k in ("title", "body", "entry_type", "entry_date", "mood", "amount", "category"):
            if k in updates and updates[k] is not None:
                fields[k] = updates[k]
        if "tags" in updates and updates["tags"] is not None:
            fields["tags_json"] = _json.dumps(updates["tags"])
        if "is_archived" in updates and updates["is_archived"] is not None:
            fields["is_archived"] = 1 if updates["is_archived"] else 0
        if not fields:
            return self.get_journal_entry(user_id, entry_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [entry_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_journal_entries SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_journal_entry(user_id, entry_id)

    def delete_journal_entry(self, user_id: str, entry_id: str) -> bool:
        with self._get_connection() as conn:
            cur = conn.execute(
                "DELETE FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            )
            conn.commit()
            return cur.rowcount > 0

    def upsert_intelligence_insights(
        self, user_id: str, insights: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        import json as _json

        now = _now_iso()
        with self._get_connection() as conn:
            for item in insights:
                dedup_key = item["dedup_key"]
                existing = conn.execute(
                    "SELECT id, status FROM piggy_intelligence_insights WHERE user_id = ? AND dedup_key = ?",
                    (user_id, dedup_key),
                ).fetchone()
                metrics_json = _json.dumps(item.get("supporting_metrics", {}))
                if existing:
                    if existing["status"] == "DISMISSED":
                        continue
                    conn.execute(
                        """
                        UPDATE piggy_intelligence_insights
                        SET insight_type = ?, category = ?, severity = ?, title = ?,
                            description = ?, supporting_metrics_json = ?, recommendation = ?,
                            period_label = ?, confidence = ?, updated_at = ?
                        WHERE id = ? AND user_id = ?
                        """,
                        (
                            item["insight_type"],
                            item["category"],
                            item["severity"],
                            item["title"],
                            item["description"],
                            metrics_json,
                            item["recommendation"],
                            item["period_label"],
                            item.get("confidence", "HIGH"),
                            now,
                            existing["id"],
                            user_id,
                        ),
                    )
                else:
                    ins_id = f"intel_{uuid.uuid4().hex[:12]}"
                    conn.execute(
                        """
                        INSERT INTO piggy_intelligence_insights (
                            id, user_id, dedup_key, insight_type, category, severity,
                            title, description, supporting_metrics_json, recommendation,
                            period_label, confidence, status, is_read, created_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE', 0, ?, ?)
                        """,
                        (
                            ins_id,
                            user_id,
                            dedup_key,
                            item["insight_type"],
                            item["category"],
                            item["severity"],
                            item["title"],
                            item["description"],
                            metrics_json,
                            item["recommendation"],
                            item["period_label"],
                            item.get("confidence", "HIGH"),
                            now,
                            now,
                        ),
                    )
            conn.commit()
        return self.list_intelligence_insights(user_id, include_dismissed=False)

    def dismiss_intelligence_insight(
        self, user_id: str, insight_id: str
    ) -> Optional[Dict[str, Any]]:
        now = _now_iso()
        with self._get_connection() as conn:
            cur = conn.execute(
                """
                UPDATE piggy_intelligence_insights
                SET status = 'DISMISSED', dismissed_at = ?, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (now, now, insight_id, user_id),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
            row = conn.execute(
                "SELECT * FROM piggy_intelligence_insights WHERE id = ? AND user_id = ?",
                (insight_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    # ------------------------------------------------------------------
    # Feature 09: Wishlist & Purchase Planner
    # ------------------------------------------------------------------

    def list_wishlist_items(
        self,
        user_id: str,
        search: Optional[str] = None,
        category: Optional[str] = None,
        priority: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if search:
            clauses.append("(LOWER(name) LIKE ? OR LOWER(COALESCE(notes, '')) LIKE ?)")
            q = f"%{search.strip().lower()}%"
            params.extend([q, q])
        if category:
            clauses.append("category = ?")
            params.append(category)
        if priority:
            clauses.append("priority = ?")
            params.append(priority.upper())
        if status:
            clauses.append("status = ?")
            params.append(status.upper())

        sql = f"""
            SELECT * FROM piggy_wishlist_items
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE priority
                    WHEN 'ESSENTIAL' THEN 0
                    WHEN 'HIGH' THEN 1
                    WHEN 'MEDIUM' THEN 2
                    ELSE 3
                END ASC,
                created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_wishlist_item(
        self, user_id: str, item_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_wishlist_item(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        item_id = f"wish_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_wishlist_items (
                    id, user_id, name, description, product_url, image_url,
                    estimated_price, currency, decimal_places, category, priority,
                    desired_purchase_date, notes, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'INR', 2, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item_id,
                    user_id,
                    data["name"],
                    data.get("description"),
                    data.get("product_url"),
                    data.get("image_url"),
                    data["estimated_price"],
                    data.get("category", "Shopping"),
                    data.get("priority", "MEDIUM"),
                    data.get("desired_purchase_date"),
                    data.get("notes"),
                    data.get("status", "WISHLIST"),
                    now,
                    now,
                ),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ?", (item_id,)
            ).fetchone()
            return dict(row)

    def update_wishlist_item(
        self, user_id: str, item_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {
            "name",
            "description",
            "product_url",
            "image_url",
            "estimated_price",
            "category",
            "priority",
            "desired_purchase_date",
            "notes",
            "status",
        }
        fields = {k: v for k, v in updates.items() if k in allowed and v is not None}
        if not fields:
            return self.get_wishlist_item(user_id, item_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [item_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_wishlist_items SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
            row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def delete_wishlist_item(self, user_id: str, item_id: str) -> bool:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT status, linked_transaction_id FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            if not row:
                return False
            if row["status"] == "PURCHASED" or row["linked_transaction_id"]:
                raise ValueError("Cannot delete a purchased wishlist item with a linked transaction; archive or cancel it instead.")
            conn.execute(
                "DELETE FROM piggy_purchase_plans WHERE wishlist_item_id = ? AND user_id = ?",
                (item_id, user_id),
            )
            conn.execute(
                "DELETE FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            )
            conn.commit()
            return True

    def list_purchase_plans(
        self, user_id: str, status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = ["p.user_id = ?"]
        params: List[Any] = [user_id]
        if status:
            clauses.append("p.status = ?")
            params.append(status.upper())
        sql = f"""
            SELECT p.*, w.name AS item_name, w.category AS item_category
            FROM piggy_purchase_plans p
            LEFT JOIN piggy_wishlist_items w ON p.wishlist_item_id = w.id
            WHERE {' AND '.join(clauses)}
            ORDER BY p.created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_purchase_plan(
        self, user_id: str, plan_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                """
                SELECT p.*, w.name AS item_name, w.category AS item_category
                FROM piggy_purchase_plans p
                LEFT JOIN piggy_wishlist_items w ON p.wishlist_item_id = w.id
                WHERE p.id = ? AND p.user_id = ?
                """,
                (plan_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_purchase_plan(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        plan_id = f"plan_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_purchase_plans (
                    id, user_id, wishlist_item_id, target_amount, planned_date,
                    priority, linked_jar_id, notes, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
                """,
                (
                    plan_id,
                    user_id,
                    data["wishlist_item_id"],
                    data["target_amount"],
                    data.get("planned_date"),
                    data.get("priority", "MEDIUM"),
                    data.get("linked_jar_id"),
                    data.get("notes"),
                    now,
                    now,
                ),
            )
            conn.execute(
                "UPDATE piggy_wishlist_items SET status = 'PLANNED', updated_at = ? WHERE id = ? AND user_id = ? AND status = 'WISHLIST'",
                (now, data["wishlist_item_id"], user_id),
            )
            conn.commit()
        return self.get_purchase_plan(user_id, plan_id)  # type: ignore[return-value]

    def update_purchase_plan(
        self, user_id: str, plan_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {"target_amount", "planned_date", "priority", "linked_jar_id", "notes", "status"}
        fields = {k: v for k, v in updates.items() if k in allowed}
        if not fields:
            return self.get_purchase_plan(user_id, plan_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [plan_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_purchase_plans SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_purchase_plan(user_id, plan_id)

    def mark_purchase_completed(
        self,
        user_id: str,
        item_id: str,
        tx_id: str,
        actual_price: str,
        plan_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = _now_iso()
        with self._get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE;")
            item_row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            if not item_row:
                conn.rollback()
                raise LookupError("Wishlist item not found")
            if item_row["status"] == "PURCHASED" or item_row["linked_transaction_id"]:
                conn.rollback()
                raise ValueError("Wishlist item has already been purchased.")
            conn.execute(
                """
                UPDATE piggy_wishlist_items
                SET status = 'PURCHASED', actual_price = ?, linked_transaction_id = ?,
                    purchased_at = ?, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (actual_price, tx_id, now, now, item_id, user_id),
            )
            if plan_id:
                conn.execute(
                    """
                    UPDATE piggy_purchase_plans
                    SET status = 'COMPLETED', linked_transaction_id = ?,
                        completed_at = ?, updated_at = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (tx_id, now, now, plan_id, user_id),
                )
            else:
                conn.execute(
                    """
                    UPDATE piggy_purchase_plans
                    SET status = 'COMPLETED', linked_transaction_id = ?,
                        completed_at = ?, updated_at = ?
                    WHERE wishlist_item_id = ? AND user_id = ? AND status IN ('ACTIVE', 'PAUSED')
                    """,
                    (tx_id, now, now, item_id, user_id),
                )
            conn.commit()
        return self.get_wishlist_item(user_id, item_id)  # type: ignore[return-value]

    # ------------------------------------------------------------------
    # Feature 10: Challenges
    # ------------------------------------------------------------------

    def list_challenges(
        self, user_id: str, status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if status:
            clauses.append("status = ?")
            params.append(status.upper())
        sql = f"""
            SELECT * FROM piggy_challenges
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE status WHEN 'ACTIVE' THEN 0 WHEN 'PAUSED' THEN 1 ELSE 2 END ASC,
                end_date ASC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_challenge(
        self, user_id: str, challenge_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_challenges WHERE id = ? AND user_id = ?",
                (challenge_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_challenge(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        chal_id = f"chal_{uuid.uuid4().hex[:12]}"
        excl_json = _json.dumps(data.get("excluded_categories") or [])
        with self._get_connection() as conn:
            if data.get("template_key"):
                dup = conn.execute(
                    "SELECT id FROM piggy_challenges WHERE user_id = ? AND template_key = ? AND status IN ('ACTIVE', 'PAUSED')",
                    (user_id, data["template_key"]),
                ).fetchone()
                if dup:
                    raise ValueError("An active or paused challenge from this template already exists.")
            conn.execute(
                """
                INSERT INTO piggy_challenges (
                    id, user_id, template_key, title, description, challenge_type,
                    target_amount, category, excluded_categories_json, linked_jar_id,
                    linked_budget_plan_id, start_date, end_date, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
                """,
                (
                    chal_id,
                    user_id,
                    data.get("template_key"),
                    data["title"],
                    data.get("description"),
                    data["challenge_type"],
                    data.get("target_amount", "0.00"),
                    data.get("category"),
                    excl_json,
                    data.get("linked_jar_id"),
                    data.get("linked_budget_plan_id"),
                    data["start_date"],
                    data["end_date"],
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_challenge(user_id, chal_id)  # type: ignore[return-value]

    def update_challenge(
        self, user_id: str, challenge_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {
            "title",
            "description",
            "target_amount",
            "end_date",
            "status",
            "completed_at",
            "paused_at",
            "abandoned_at",
        }
        fields = {k: v for k, v in updates.items() if k in allowed}
        if not fields:
            return self.get_challenge(user_id, challenge_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [challenge_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_challenges SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_challenge(user_id, challenge_id)

    def upsert_challenge_milestone(
        self, user_id: str, challenge_id: str, milestone_pct: int
    ) -> None:
        now = _now_iso()
        ms_id = f"cms_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO piggy_challenge_milestones (
                    id, challenge_id, user_id, milestone_pct, achieved_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (ms_id, challenge_id, user_id, milestone_pct, now),
            )
            conn.commit()

    def list_challenge_milestones(
        self, user_id: str, challenge_id: str
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_challenge_milestones
                WHERE challenge_id = ? AND user_id = ?
                ORDER BY milestone_pct ASC
                """,
                (challenge_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Feature 11: Savings Streaks
    # ------------------------------------------------------------------

    def list_savings_streaks(
        self, user_id: str, status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if status:
            clauses.append("status = ?")
            params.append(status.upper())
        sql = f"""
            SELECT * FROM piggy_savings_streaks
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE status WHEN 'ACTIVE' THEN 0 WHEN 'PAUSED' THEN 1 ELSE 2 END ASC,
                created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_savings_streak(
        self, user_id: str, streak_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_savings_streaks WHERE id = ? AND user_id = ?",
                (streak_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_savings_streak(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        streak_id = f"strk_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_savings_streaks (
                    id, user_id, name, cadence, min_amount, start_date,
                    linked_jar_id, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
                """,
                (
                    streak_id,
                    user_id,
                    data["name"],
                    data["cadence"],
                    data["min_amount"],
                    data["start_date"],
                    data.get("linked_jar_id"),
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_savings_streak(user_id, streak_id)  # type: ignore[return-value]

    def update_savings_streak(
        self, user_id: str, streak_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {"name", "min_amount", "status", "paused_at", "ended_at"}
        fields = {k: v for k, v in updates.items() if k in allowed}
        if not fields:
            return self.get_savings_streak(user_id, streak_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [streak_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_savings_streaks SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_savings_streak(user_id, streak_id)

    def upsert_streak_milestone(
        self, user_id: str, streak_id: str, milestone_count: int
    ) -> None:
        now = _now_iso()
        ms_id = f"sms_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO piggy_savings_streak_milestones (
                    id, streak_id, user_id, milestone_count, achieved_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (ms_id, streak_id, user_id, milestone_count, now),
            )
            conn.commit()

    def list_streak_milestones(
        self, user_id: str, streak_id: str
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_savings_streak_milestones
                WHERE streak_id = ? AND user_id = ?
                ORDER BY milestone_count ASC
                """,
                (streak_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    def list_eligible_jar_contributions(
        self, user_id: str, linked_jar_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = [
            "user_id = ?",
            "activity_type = 'CONTRIBUTION'",
            "COALESCE(is_reversed, 0) = 0",
        ]
        params: List[Any] = [user_id]
        if linked_jar_id:
            clauses.append("jar_id = ?")
            params.append(linked_jar_id)
        sql = f"""
            SELECT id, jar_id, amount, created_at
            FROM piggy_jar_activities
            WHERE {' AND '.join(clauses)}
            ORDER BY created_at ASC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Feature 12: Financial Health Score
    # ------------------------------------------------------------------

    def upsert_health_snapshot(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        dims_json = _json.dumps(data["dimensions"])
        recs_json = _json.dumps(data["recommendations"])
        with self._get_connection() as conn:
            existing = conn.execute(
                """
                SELECT id FROM piggy_financial_health_snapshots
                WHERE user_id = ? AND period_label = ? AND formula_version = ?
                """,
                (user_id, data["period_label"], data["formula_version"]),
            ).fetchone()
            if existing:
                snap_id = existing["id"]
                conn.execute(
                    """
                    UPDATE piggy_financial_health_snapshots
                    SET overall_score = ?, band = ?, is_provisional = ?,
                        confidence_level = ?, data_coverage_pct = ?,
                        dimensions_json = ?, recommendations_json = ?, updated_at = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (
                        data["overall_score"],
                        data["band"],
                        1 if data["is_provisional"] else 0,
                        data["confidence_level"],
                        data["data_coverage_pct"],
                        dims_json,
                        recs_json,
                        now,
                        snap_id,
                        user_id,
                    ),
                )
            else:
                snap_id = f"fhs_{uuid.uuid4().hex[:12]}"
                conn.execute(
                    """
                    INSERT INTO piggy_financial_health_snapshots (
                        id, user_id, period_label, formula_version, overall_score,
                        band, is_provisional, confidence_level, data_coverage_pct,
                        dimensions_json, recommendations_json, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        snap_id,
                        user_id,
                        data["period_label"],
                        data["formula_version"],
                        data["overall_score"],
                        data["band"],
                        1 if data["is_provisional"] else 0,
                        data["confidence_level"],
                        data["data_coverage_pct"],
                        dims_json,
                        recs_json,
                        now,
                        now,
                    ),
                )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_financial_health_snapshots WHERE id = ?",
                (snap_id,),
            ).fetchone()
            return dict(row)

    def list_health_snapshots(
        self, user_id: str, limit: int = 12
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_financial_health_snapshots
                WHERE user_id = ?
                ORDER BY period_label DESC, created_at DESC
                LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Feature 13: What-if Simulator
    # ------------------------------------------------------------------

    def list_simulations(
        self, user_id: str, include_archived: bool = False
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        if not include_archived:
            clauses.append("is_archived = 0")
        sql = f"""
            SELECT * FROM piggy_simulations
            WHERE {' AND '.join(clauses)}
            ORDER BY created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, (user_id,)).fetchall()
            return [dict(r) for r in rows]

    def get_simulation(
        self, user_id: str, sim_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_simulations WHERE id = ? AND user_id = ?",
                (sim_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_simulation(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        sim_id = f"sim_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_simulations (
                    id, user_id, name, scenario_type, duration_months,
                    assumptions_json, results_json, baseline_date,
                    calculation_version, is_archived, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    sim_id,
                    user_id,
                    data["name"],
                    data["scenario_type"],
                    data["duration_months"],
                    _json.dumps(data["assumptions"]),
                    _json.dumps(data["results"]),
                    data["baseline_date"],
                    data["calculation_version"],
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_simulation(user_id, sim_id)  # type: ignore[return-value]

    def update_simulation(
        self, user_id: str, sim_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        import json as _json

        fields: Dict[str, Any] = {}
        if "name" in updates and updates["name"] is not None:
            fields["name"] = updates["name"]
        if "duration_months" in updates and updates["duration_months"] is not None:
            fields["duration_months"] = updates["duration_months"]
        if "assumptions" in updates and updates["assumptions"] is not None:
            fields["assumptions_json"] = _json.dumps(updates["assumptions"])
        if "results" in updates and updates["results"] is not None:
            fields["results_json"] = _json.dumps(updates["results"])
        if "is_archived" in updates and updates["is_archived"] is not None:
            fields["is_archived"] = 1 if updates["is_archived"] else 0
        if not fields:
            return self.get_simulation(user_id, sim_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [sim_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_simulations SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_simulation(user_id, sim_id)

    def delete_simulation(self, user_id: str, sim_id: str) -> bool:
        with self._get_connection() as conn:
            cur = conn.execute(
                "DELETE FROM piggy_simulations WHERE id = ? AND user_id = ?",
                (sim_id, user_id),
            )
            conn.commit()
            return cur.rowcount > 0

    # ------------------------------------------------------------------
    # Feature 15: Emergency Fund Tracker
    # ------------------------------------------------------------------

    def get_emergency_fund(self, user_id: str) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_emergency_funds WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            return dict(row) if row else None

    def upsert_emergency_fund(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        with self._get_connection() as conn:
            existing = conn.execute(
                "SELECT id FROM piggy_emergency_funds WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE piggy_emergency_funds
                    SET name = ?, target_coverage_months = ?, monthly_essential_expenses = ?,
                        target_amount = ?, linked_jar_id = ?, monthly_contribution_target = ?,
                        status = ?, updated_at = ?
                    WHERE user_id = ?
                    """,
                    (
                        data["name"],
                        data["target_coverage_months"],
                        data["monthly_essential_expenses"],
                        data["target_amount"],
                        data.get("linked_jar_id"),
                        data.get("monthly_contribution_target"),
                        data.get("status", "ACTIVE"),
                        now,
                        user_id,
                    ),
                )
            else:
                ef_id = f"ef_{uuid.uuid4().hex[:12]}"
                conn.execute(
                    """
                    INSERT INTO piggy_emergency_funds (
                        id, user_id, name, target_coverage_months, monthly_essential_expenses,
                        target_amount, protected_balance, linked_jar_id,
                        monthly_contribution_target, status, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, '0.00', ?, ?, ?, ?, ?)
                    """,
                    (
                        ef_id,
                        user_id,
                        data["name"],
                        data["target_coverage_months"],
                        data["monthly_essential_expenses"],
                        data["target_amount"],
                        data.get("linked_jar_id"),
                        data.get("monthly_contribution_target"),
                        data.get("status", "ACTIVE"),
                        now,
                        now,
                    ),
                )
            conn.commit()
        return self.get_emergency_fund(user_id)  # type: ignore[return-value]

    def record_emergency_fund_activity(
        self,
        user_id: str,
        fund_id: str,
        activity_type: str,
        amount: str,
        activity_date: str,
        reason: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Dict[str, Any]:
        from decimal import Decimal

        now = _now_iso()
        act_id = f"efa_{uuid.uuid4().hex[:12]}"
        amt_d = Decimal(amount)
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            f_row = conn.execute(
                "SELECT protected_balance FROM piggy_emergency_funds WHERE id = ? AND user_id = ?",
                (fund_id, user_id),
            ).fetchone()
            if not f_row:
                conn.rollback()
                raise LookupError("Emergency fund not found")
            cur_bal = Decimal(f_row["protected_balance"])
            if activity_type == "WITHDRAWAL":
                if amt_d > cur_bal:
                    conn.rollback()
                    raise ValueError("Withdrawal amount exceeds protected emergency fund balance.")
                new_bal = cur_bal - amt_d
            else:
                new_bal = cur_bal + amt_d

            conn.execute(
                "UPDATE piggy_emergency_funds SET protected_balance = ?, updated_at = ? WHERE id = ? AND user_id = ?",
                (f"{new_bal.quantize(Decimal('0.01')):.2f}", now, fund_id, user_id),
            )
            conn.execute(
                """
                INSERT INTO piggy_emergency_fund_activities (
                    id, fund_id, user_id, activity_type, amount, reason, notes,
                    activity_date, is_reversed, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
                """,
                (act_id, fund_id, user_id, activity_type, amount, reason, notes, activity_date, now),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_emergency_fund_activities WHERE id = ?",
                (act_id,),
            ).fetchone()
            return dict(row)
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Feature 16: Financial Journal
    # ------------------------------------------------------------------

    def list_journal_entries(
        self,
        user_id: str,
        search: Optional[str] = None,
        entry_type: Optional[str] = None,
        tag: Optional[str] = None,
        include_archived: bool = False,
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if not include_archived:
            clauses.append("is_archived = 0")
        if search:
            clauses.append("(LOWER(title) LIKE ? OR LOWER(body) LIKE ?)")
            q = f"%{search.strip().lower()}%"
            params.extend([q, q])
        if entry_type:
            clauses.append("entry_type = ?")
            params.append(entry_type.upper())
        if tag:
            clauses.append("LOWER(tags_json) LIKE ?")
            params.append(f'%"{tag.strip().lower()}"%')

        sql = f"""
            SELECT * FROM piggy_journal_entries
            WHERE {' AND '.join(clauses)}
            ORDER BY entry_date DESC, created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_journal_entry(
        self, user_id: str, entry_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_journal_entry(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        entry_id = f"jrn_{uuid.uuid4().hex[:12]}"
        tags_json = _json.dumps(data.get("tags") or [])
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_journal_entries (
                    id, user_id, title, body, entry_type, entry_date, tags_json,
                    mood, amount, category, linked_record_type, linked_record_id,
                    is_archived, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    entry_id,
                    user_id,
                    data["title"],
                    data["body"],
                    data["entry_type"],
                    data["entry_date"],
                    tags_json,
                    data.get("mood"),
                    data.get("amount"),
                    data.get("category"),
                    data.get("linked_record_type"),
                    data.get("linked_record_id"),
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_journal_entry(user_id, entry_id)  # type: ignore[return-value]

    def update_journal_entry(
        self, user_id: str, entry_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        import json as _json

        fields: Dict[str, Any] = {}
        for k in ("title", "body", "entry_type", "entry_date", "mood", "amount", "category"):
            if k in updates and updates[k] is not None:
                fields[k] = updates[k]
        if "tags" in updates and updates["tags"] is not None:
            fields["tags_json"] = _json.dumps(updates["tags"])
        if "is_archived" in updates and updates["is_archived"] is not None:
            fields["is_archived"] = 1 if updates["is_archived"] else 0
        if not fields:
            return self.get_journal_entry(user_id, entry_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [entry_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_journal_entries SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_journal_entry(user_id, entry_id)

    def delete_journal_entry(self, user_id: str, entry_id: str) -> bool:
        with self._get_connection() as conn:
            cur = conn.execute(
                "DELETE FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            )
            conn.commit()
            return cur.rowcount > 0

    def list_emergency_fund_activities(
        self, user_id: str, fund_id: str
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_emergency_fund_activities
                WHERE fund_id = ? AND user_id = ?
                ORDER BY created_at DESC
                """,
                (fund_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    def reverse_emergency_fund_activity(
        self, user_id: str, fund_id: str, act_id: str
    ) -> Dict[str, Any]:
        from decimal import Decimal

        now = _now_iso()
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            act = conn.execute(
                "SELECT * FROM piggy_emergency_fund_activities WHERE id = ? AND fund_id = ? AND user_id = ?",
                (act_id, fund_id, user_id),
            ).fetchone()
            if not act:
                conn.rollback()
                raise LookupError("Activity not found")
            if act["is_reversed"]:
                conn.rollback()
                raise ValueError("Activity has already been reversed.")
            f_row = conn.execute(
                "SELECT protected_balance FROM piggy_emergency_funds WHERE id = ? AND user_id = ?",
                (fund_id, user_id),
            ).fetchone()
            cur_bal = Decimal(f_row["protected_balance"])
            amt_d = Decimal(act["amount"])
            if act["activity_type"] == "CONTRIBUTION":
                if amt_d > cur_bal:
                    conn.rollback()
                    raise ValueError("Cannot reverse contribution: insufficient balance.")
                new_bal = cur_bal - amt_d
            else:
                new_bal = cur_bal + amt_d

            conn.execute(
                "UPDATE piggy_emergency_funds SET protected_balance = ?, updated_at = ? WHERE id = ? AND user_id = ?",
                (f"{new_bal.quantize(Decimal('0.01')):.2f}", now, fund_id, user_id),
            )
            conn.execute(
                "UPDATE piggy_emergency_fund_activities SET is_reversed = 1, reversed_at = ? WHERE id = ?",
                (now, act_id),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_emergency_fund_activities WHERE id = ?",
                (act_id,),
            ).fetchone()
            return dict(row)
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Feature 16: Financial Journal
    # ------------------------------------------------------------------

    def list_journal_entries(
        self,
        user_id: str,
        search: Optional[str] = None,
        entry_type: Optional[str] = None,
        tag: Optional[str] = None,
        include_archived: bool = False,
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if not include_archived:
            clauses.append("is_archived = 0")
        if search:
            clauses.append("(LOWER(title) LIKE ? OR LOWER(body) LIKE ?)")
            q = f"%{search.strip().lower()}%"
            params.extend([q, q])
        if entry_type:
            clauses.append("entry_type = ?")
            params.append(entry_type.upper())
        if tag:
            clauses.append("LOWER(tags_json) LIKE ?")
            params.append(f'%"{tag.strip().lower()}"%')

        sql = f"""
            SELECT * FROM piggy_journal_entries
            WHERE {' AND '.join(clauses)}
            ORDER BY entry_date DESC, created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_journal_entry(
        self, user_id: str, entry_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_journal_entry(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        entry_id = f"jrn_{uuid.uuid4().hex[:12]}"
        tags_json = _json.dumps(data.get("tags") or [])
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_journal_entries (
                    id, user_id, title, body, entry_type, entry_date, tags_json,
                    mood, amount, category, linked_record_type, linked_record_id,
                    is_archived, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    entry_id,
                    user_id,
                    data["title"],
                    data["body"],
                    data["entry_type"],
                    data["entry_date"],
                    tags_json,
                    data.get("mood"),
                    data.get("amount"),
                    data.get("category"),
                    data.get("linked_record_type"),
                    data.get("linked_record_id"),
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_journal_entry(user_id, entry_id)  # type: ignore[return-value]

    def update_journal_entry(
        self, user_id: str, entry_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        import json as _json

        fields: Dict[str, Any] = {}
        for k in ("title", "body", "entry_type", "entry_date", "mood", "amount", "category"):
            if k in updates and updates[k] is not None:
                fields[k] = updates[k]
        if "tags" in updates and updates["tags"] is not None:
            fields["tags_json"] = _json.dumps(updates["tags"])
        if "is_archived" in updates and updates["is_archived"] is not None:
            fields["is_archived"] = 1 if updates["is_archived"] else 0
        if not fields:
            return self.get_journal_entry(user_id, entry_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [entry_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_journal_entries SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_journal_entry(user_id, entry_id)

    def delete_journal_entry(self, user_id: str, entry_id: str) -> bool:
        with self._get_connection() as conn:
            cur = conn.execute(
                "DELETE FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            )
            conn.commit()
            return cur.rowcount > 0

    def mark_intelligence_insight_read(
        self, user_id: str, insight_id: str
    ) -> Optional[Dict[str, Any]]:
        now = _now_iso()
        with self._get_connection() as conn:
            cur = conn.execute(
                """
                UPDATE piggy_intelligence_insights
                SET is_read = 1, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (now, insight_id, user_id),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
            row = conn.execute(
                "SELECT * FROM piggy_intelligence_insights WHERE id = ? AND user_id = ?",
                (insight_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    # ------------------------------------------------------------------
    # Feature 09: Wishlist & Purchase Planner
    # ------------------------------------------------------------------

    def list_wishlist_items(
        self,
        user_id: str,
        search: Optional[str] = None,
        category: Optional[str] = None,
        priority: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if search:
            clauses.append("(LOWER(name) LIKE ? OR LOWER(COALESCE(notes, '')) LIKE ?)")
            q = f"%{search.strip().lower()}%"
            params.extend([q, q])
        if category:
            clauses.append("category = ?")
            params.append(category)
        if priority:
            clauses.append("priority = ?")
            params.append(priority.upper())
        if status:
            clauses.append("status = ?")
            params.append(status.upper())

        sql = f"""
            SELECT * FROM piggy_wishlist_items
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE priority
                    WHEN 'ESSENTIAL' THEN 0
                    WHEN 'HIGH' THEN 1
                    WHEN 'MEDIUM' THEN 2
                    ELSE 3
                END ASC,
                created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_wishlist_item(
        self, user_id: str, item_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_wishlist_item(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        item_id = f"wish_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_wishlist_items (
                    id, user_id, name, description, product_url, image_url,
                    estimated_price, currency, decimal_places, category, priority,
                    desired_purchase_date, notes, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'INR', 2, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item_id,
                    user_id,
                    data["name"],
                    data.get("description"),
                    data.get("product_url"),
                    data.get("image_url"),
                    data["estimated_price"],
                    data.get("category", "Shopping"),
                    data.get("priority", "MEDIUM"),
                    data.get("desired_purchase_date"),
                    data.get("notes"),
                    data.get("status", "WISHLIST"),
                    now,
                    now,
                ),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ?", (item_id,)
            ).fetchone()
            return dict(row)

    def update_wishlist_item(
        self, user_id: str, item_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {
            "name",
            "description",
            "product_url",
            "image_url",
            "estimated_price",
            "category",
            "priority",
            "desired_purchase_date",
            "notes",
            "status",
        }
        fields = {k: v for k, v in updates.items() if k in allowed and v is not None}
        if not fields:
            return self.get_wishlist_item(user_id, item_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [item_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_wishlist_items SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
            row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def delete_wishlist_item(self, user_id: str, item_id: str) -> bool:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT status, linked_transaction_id FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            if not row:
                return False
            if row["status"] == "PURCHASED" or row["linked_transaction_id"]:
                raise ValueError("Cannot delete a purchased wishlist item with a linked transaction; archive or cancel it instead.")
            conn.execute(
                "DELETE FROM piggy_purchase_plans WHERE wishlist_item_id = ? AND user_id = ?",
                (item_id, user_id),
            )
            conn.execute(
                "DELETE FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            )
            conn.commit()
            return True

    def list_purchase_plans(
        self, user_id: str, status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = ["p.user_id = ?"]
        params: List[Any] = [user_id]
        if status:
            clauses.append("p.status = ?")
            params.append(status.upper())
        sql = f"""
            SELECT p.*, w.name AS item_name, w.category AS item_category
            FROM piggy_purchase_plans p
            LEFT JOIN piggy_wishlist_items w ON p.wishlist_item_id = w.id
            WHERE {' AND '.join(clauses)}
            ORDER BY p.created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_purchase_plan(
        self, user_id: str, plan_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                """
                SELECT p.*, w.name AS item_name, w.category AS item_category
                FROM piggy_purchase_plans p
                LEFT JOIN piggy_wishlist_items w ON p.wishlist_item_id = w.id
                WHERE p.id = ? AND p.user_id = ?
                """,
                (plan_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_purchase_plan(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        plan_id = f"plan_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_purchase_plans (
                    id, user_id, wishlist_item_id, target_amount, planned_date,
                    priority, linked_jar_id, notes, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
                """,
                (
                    plan_id,
                    user_id,
                    data["wishlist_item_id"],
                    data["target_amount"],
                    data.get("planned_date"),
                    data.get("priority", "MEDIUM"),
                    data.get("linked_jar_id"),
                    data.get("notes"),
                    now,
                    now,
                ),
            )
            conn.execute(
                "UPDATE piggy_wishlist_items SET status = 'PLANNED', updated_at = ? WHERE id = ? AND user_id = ? AND status = 'WISHLIST'",
                (now, data["wishlist_item_id"], user_id),
            )
            conn.commit()
        return self.get_purchase_plan(user_id, plan_id)  # type: ignore[return-value]

    def update_purchase_plan(
        self, user_id: str, plan_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {"target_amount", "planned_date", "priority", "linked_jar_id", "notes", "status"}
        fields = {k: v for k, v in updates.items() if k in allowed}
        if not fields:
            return self.get_purchase_plan(user_id, plan_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [plan_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_purchase_plans SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_purchase_plan(user_id, plan_id)

    def mark_purchase_completed(
        self,
        user_id: str,
        item_id: str,
        tx_id: str,
        actual_price: str,
        plan_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = _now_iso()
        with self._get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE;")
            item_row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            if not item_row:
                conn.rollback()
                raise LookupError("Wishlist item not found")
            if item_row["status"] == "PURCHASED" or item_row["linked_transaction_id"]:
                conn.rollback()
                raise ValueError("Wishlist item has already been purchased.")
            conn.execute(
                """
                UPDATE piggy_wishlist_items
                SET status = 'PURCHASED', actual_price = ?, linked_transaction_id = ?,
                    purchased_at = ?, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (actual_price, tx_id, now, now, item_id, user_id),
            )
            if plan_id:
                conn.execute(
                    """
                    UPDATE piggy_purchase_plans
                    SET status = 'COMPLETED', linked_transaction_id = ?,
                        completed_at = ?, updated_at = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (tx_id, now, now, plan_id, user_id),
                )
            else:
                conn.execute(
                    """
                    UPDATE piggy_purchase_plans
                    SET status = 'COMPLETED', linked_transaction_id = ?,
                        completed_at = ?, updated_at = ?
                    WHERE wishlist_item_id = ? AND user_id = ? AND status IN ('ACTIVE', 'PAUSED')
                    """,
                    (tx_id, now, now, item_id, user_id),
                )
            conn.commit()
        return self.get_wishlist_item(user_id, item_id)  # type: ignore[return-value]

    # ------------------------------------------------------------------
    # Feature 10: Challenges
    # ------------------------------------------------------------------

    def list_challenges(
        self, user_id: str, status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if status:
            clauses.append("status = ?")
            params.append(status.upper())
        sql = f"""
            SELECT * FROM piggy_challenges
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE status WHEN 'ACTIVE' THEN 0 WHEN 'PAUSED' THEN 1 ELSE 2 END ASC,
                end_date ASC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_challenge(
        self, user_id: str, challenge_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_challenges WHERE id = ? AND user_id = ?",
                (challenge_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_challenge(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        chal_id = f"chal_{uuid.uuid4().hex[:12]}"
        excl_json = _json.dumps(data.get("excluded_categories") or [])
        with self._get_connection() as conn:
            if data.get("template_key"):
                dup = conn.execute(
                    "SELECT id FROM piggy_challenges WHERE user_id = ? AND template_key = ? AND status IN ('ACTIVE', 'PAUSED')",
                    (user_id, data["template_key"]),
                ).fetchone()
                if dup:
                    raise ValueError("An active or paused challenge from this template already exists.")
            conn.execute(
                """
                INSERT INTO piggy_challenges (
                    id, user_id, template_key, title, description, challenge_type,
                    target_amount, category, excluded_categories_json, linked_jar_id,
                    linked_budget_plan_id, start_date, end_date, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
                """,
                (
                    chal_id,
                    user_id,
                    data.get("template_key"),
                    data["title"],
                    data.get("description"),
                    data["challenge_type"],
                    data.get("target_amount", "0.00"),
                    data.get("category"),
                    excl_json,
                    data.get("linked_jar_id"),
                    data.get("linked_budget_plan_id"),
                    data["start_date"],
                    data["end_date"],
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_challenge(user_id, chal_id)  # type: ignore[return-value]

    def update_challenge(
        self, user_id: str, challenge_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {
            "title",
            "description",
            "target_amount",
            "end_date",
            "status",
            "completed_at",
            "paused_at",
            "abandoned_at",
        }
        fields = {k: v for k, v in updates.items() if k in allowed}
        if not fields:
            return self.get_challenge(user_id, challenge_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [challenge_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_challenges SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_challenge(user_id, challenge_id)

    def upsert_challenge_milestone(
        self, user_id: str, challenge_id: str, milestone_pct: int
    ) -> None:
        now = _now_iso()
        ms_id = f"cms_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO piggy_challenge_milestones (
                    id, challenge_id, user_id, milestone_pct, achieved_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (ms_id, challenge_id, user_id, milestone_pct, now),
            )
            conn.commit()

    def list_challenge_milestones(
        self, user_id: str, challenge_id: str
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_challenge_milestones
                WHERE challenge_id = ? AND user_id = ?
                ORDER BY milestone_pct ASC
                """,
                (challenge_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Feature 11: Savings Streaks
    # ------------------------------------------------------------------

    def list_savings_streaks(
        self, user_id: str, status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if status:
            clauses.append("status = ?")
            params.append(status.upper())
        sql = f"""
            SELECT * FROM piggy_savings_streaks
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE status WHEN 'ACTIVE' THEN 0 WHEN 'PAUSED' THEN 1 ELSE 2 END ASC,
                created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_savings_streak(
        self, user_id: str, streak_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_savings_streaks WHERE id = ? AND user_id = ?",
                (streak_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_savings_streak(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        streak_id = f"strk_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_savings_streaks (
                    id, user_id, name, cadence, min_amount, start_date,
                    linked_jar_id, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
                """,
                (
                    streak_id,
                    user_id,
                    data["name"],
                    data["cadence"],
                    data["min_amount"],
                    data["start_date"],
                    data.get("linked_jar_id"),
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_savings_streak(user_id, streak_id)  # type: ignore[return-value]

    def update_savings_streak(
        self, user_id: str, streak_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {"name", "min_amount", "status", "paused_at", "ended_at"}
        fields = {k: v for k, v in updates.items() if k in allowed}
        if not fields:
            return self.get_savings_streak(user_id, streak_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [streak_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_savings_streaks SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_savings_streak(user_id, streak_id)

    def upsert_streak_milestone(
        self, user_id: str, streak_id: str, milestone_count: int
    ) -> None:
        now = _now_iso()
        ms_id = f"sms_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO piggy_savings_streak_milestones (
                    id, streak_id, user_id, milestone_count, achieved_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (ms_id, streak_id, user_id, milestone_count, now),
            )
            conn.commit()

    def list_streak_milestones(
        self, user_id: str, streak_id: str
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_savings_streak_milestones
                WHERE streak_id = ? AND user_id = ?
                ORDER BY milestone_count ASC
                """,
                (streak_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    def list_eligible_jar_contributions(
        self, user_id: str, linked_jar_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = [
            "user_id = ?",
            "activity_type = 'CONTRIBUTION'",
            "COALESCE(is_reversed, 0) = 0",
        ]
        params: List[Any] = [user_id]
        if linked_jar_id:
            clauses.append("jar_id = ?")
            params.append(linked_jar_id)
        sql = f"""
            SELECT id, jar_id, amount, created_at
            FROM piggy_jar_activities
            WHERE {' AND '.join(clauses)}
            ORDER BY created_at ASC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Feature 12: Financial Health Score
    # ------------------------------------------------------------------

    def upsert_health_snapshot(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        dims_json = _json.dumps(data["dimensions"])
        recs_json = _json.dumps(data["recommendations"])
        with self._get_connection() as conn:
            existing = conn.execute(
                """
                SELECT id FROM piggy_financial_health_snapshots
                WHERE user_id = ? AND period_label = ? AND formula_version = ?
                """,
                (user_id, data["period_label"], data["formula_version"]),
            ).fetchone()
            if existing:
                snap_id = existing["id"]
                conn.execute(
                    """
                    UPDATE piggy_financial_health_snapshots
                    SET overall_score = ?, band = ?, is_provisional = ?,
                        confidence_level = ?, data_coverage_pct = ?,
                        dimensions_json = ?, recommendations_json = ?, updated_at = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (
                        data["overall_score"],
                        data["band"],
                        1 if data["is_provisional"] else 0,
                        data["confidence_level"],
                        data["data_coverage_pct"],
                        dims_json,
                        recs_json,
                        now,
                        snap_id,
                        user_id,
                    ),
                )
            else:
                snap_id = f"fhs_{uuid.uuid4().hex[:12]}"
                conn.execute(
                    """
                    INSERT INTO piggy_financial_health_snapshots (
                        id, user_id, period_label, formula_version, overall_score,
                        band, is_provisional, confidence_level, data_coverage_pct,
                        dimensions_json, recommendations_json, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        snap_id,
                        user_id,
                        data["period_label"],
                        data["formula_version"],
                        data["overall_score"],
                        data["band"],
                        1 if data["is_provisional"] else 0,
                        data["confidence_level"],
                        data["data_coverage_pct"],
                        dims_json,
                        recs_json,
                        now,
                        now,
                    ),
                )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_financial_health_snapshots WHERE id = ?",
                (snap_id,),
            ).fetchone()
            return dict(row)

    def list_health_snapshots(
        self, user_id: str, limit: int = 12
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_financial_health_snapshots
                WHERE user_id = ?
                ORDER BY period_label DESC, created_at DESC
                LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Feature 13: What-if Simulator
    # ------------------------------------------------------------------

    def list_simulations(
        self, user_id: str, include_archived: bool = False
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        if not include_archived:
            clauses.append("is_archived = 0")
        sql = f"""
            SELECT * FROM piggy_simulations
            WHERE {' AND '.join(clauses)}
            ORDER BY created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, (user_id,)).fetchall()
            return [dict(r) for r in rows]

    def get_simulation(
        self, user_id: str, sim_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_simulations WHERE id = ? AND user_id = ?",
                (sim_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_simulation(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        sim_id = f"sim_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_simulations (
                    id, user_id, name, scenario_type, duration_months,
                    assumptions_json, results_json, baseline_date,
                    calculation_version, is_archived, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    sim_id,
                    user_id,
                    data["name"],
                    data["scenario_type"],
                    data["duration_months"],
                    _json.dumps(data["assumptions"]),
                    _json.dumps(data["results"]),
                    data["baseline_date"],
                    data["calculation_version"],
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_simulation(user_id, sim_id)  # type: ignore[return-value]

    def update_simulation(
        self, user_id: str, sim_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        import json as _json

        fields: Dict[str, Any] = {}
        if "name" in updates and updates["name"] is not None:
            fields["name"] = updates["name"]
        if "duration_months" in updates and updates["duration_months"] is not None:
            fields["duration_months"] = updates["duration_months"]
        if "assumptions" in updates and updates["assumptions"] is not None:
            fields["assumptions_json"] = _json.dumps(updates["assumptions"])
        if "results" in updates and updates["results"] is not None:
            fields["results_json"] = _json.dumps(updates["results"])
        if "is_archived" in updates and updates["is_archived"] is not None:
            fields["is_archived"] = 1 if updates["is_archived"] else 0
        if not fields:
            return self.get_simulation(user_id, sim_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [sim_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_simulations SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_simulation(user_id, sim_id)

    def delete_simulation(self, user_id: str, sim_id: str) -> bool:
        with self._get_connection() as conn:
            cur = conn.execute(
                "DELETE FROM piggy_simulations WHERE id = ? AND user_id = ?",
                (sim_id, user_id),
            )
            conn.commit()
            return cur.rowcount > 0

    # ------------------------------------------------------------------
    # Feature 15: Emergency Fund Tracker
    # ------------------------------------------------------------------

    def get_emergency_fund(self, user_id: str) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_emergency_funds WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            return dict(row) if row else None

    def upsert_emergency_fund(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        with self._get_connection() as conn:
            existing = conn.execute(
                "SELECT id FROM piggy_emergency_funds WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE piggy_emergency_funds
                    SET name = ?, target_coverage_months = ?, monthly_essential_expenses = ?,
                        target_amount = ?, linked_jar_id = ?, monthly_contribution_target = ?,
                        status = ?, updated_at = ?
                    WHERE user_id = ?
                    """,
                    (
                        data["name"],
                        data["target_coverage_months"],
                        data["monthly_essential_expenses"],
                        data["target_amount"],
                        data.get("linked_jar_id"),
                        data.get("monthly_contribution_target"),
                        data.get("status", "ACTIVE"),
                        now,
                        user_id,
                    ),
                )
            else:
                ef_id = f"ef_{uuid.uuid4().hex[:12]}"
                conn.execute(
                    """
                    INSERT INTO piggy_emergency_funds (
                        id, user_id, name, target_coverage_months, monthly_essential_expenses,
                        target_amount, protected_balance, linked_jar_id,
                        monthly_contribution_target, status, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, '0.00', ?, ?, ?, ?, ?)
                    """,
                    (
                        ef_id,
                        user_id,
                        data["name"],
                        data["target_coverage_months"],
                        data["monthly_essential_expenses"],
                        data["target_amount"],
                        data.get("linked_jar_id"),
                        data.get("monthly_contribution_target"),
                        data.get("status", "ACTIVE"),
                        now,
                        now,
                    ),
                )
            conn.commit()
        return self.get_emergency_fund(user_id)  # type: ignore[return-value]

    def record_emergency_fund_activity(
        self,
        user_id: str,
        fund_id: str,
        activity_type: str,
        amount: str,
        activity_date: str,
        reason: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Dict[str, Any]:
        from decimal import Decimal

        now = _now_iso()
        act_id = f"efa_{uuid.uuid4().hex[:12]}"
        amt_d = Decimal(amount)
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            f_row = conn.execute(
                "SELECT protected_balance FROM piggy_emergency_funds WHERE id = ? AND user_id = ?",
                (fund_id, user_id),
            ).fetchone()
            if not f_row:
                conn.rollback()
                raise LookupError("Emergency fund not found")
            cur_bal = Decimal(f_row["protected_balance"])
            if activity_type == "WITHDRAWAL":
                if amt_d > cur_bal:
                    conn.rollback()
                    raise ValueError("Withdrawal amount exceeds protected emergency fund balance.")
                new_bal = cur_bal - amt_d
            else:
                new_bal = cur_bal + amt_d

            conn.execute(
                "UPDATE piggy_emergency_funds SET protected_balance = ?, updated_at = ? WHERE id = ? AND user_id = ?",
                (f"{new_bal.quantize(Decimal('0.01')):.2f}", now, fund_id, user_id),
            )
            conn.execute(
                """
                INSERT INTO piggy_emergency_fund_activities (
                    id, fund_id, user_id, activity_type, amount, reason, notes,
                    activity_date, is_reversed, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
                """,
                (act_id, fund_id, user_id, activity_type, amount, reason, notes, activity_date, now),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_emergency_fund_activities WHERE id = ?",
                (act_id,),
            ).fetchone()
            return dict(row)
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Feature 16: Financial Journal
    # ------------------------------------------------------------------

    def list_journal_entries(
        self,
        user_id: str,
        search: Optional[str] = None,
        entry_type: Optional[str] = None,
        tag: Optional[str] = None,
        include_archived: bool = False,
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if not include_archived:
            clauses.append("is_archived = 0")
        if search:
            clauses.append("(LOWER(title) LIKE ? OR LOWER(body) LIKE ?)")
            q = f"%{search.strip().lower()}%"
            params.extend([q, q])
        if entry_type:
            clauses.append("entry_type = ?")
            params.append(entry_type.upper())
        if tag:
            clauses.append("LOWER(tags_json) LIKE ?")
            params.append(f'%"{tag.strip().lower()}"%')

        sql = f"""
            SELECT * FROM piggy_journal_entries
            WHERE {' AND '.join(clauses)}
            ORDER BY entry_date DESC, created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_journal_entry(
        self, user_id: str, entry_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_journal_entry(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        entry_id = f"jrn_{uuid.uuid4().hex[:12]}"
        tags_json = _json.dumps(data.get("tags") or [])
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_journal_entries (
                    id, user_id, title, body, entry_type, entry_date, tags_json,
                    mood, amount, category, linked_record_type, linked_record_id,
                    is_archived, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    entry_id,
                    user_id,
                    data["title"],
                    data["body"],
                    data["entry_type"],
                    data["entry_date"],
                    tags_json,
                    data.get("mood"),
                    data.get("amount"),
                    data.get("category"),
                    data.get("linked_record_type"),
                    data.get("linked_record_id"),
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_journal_entry(user_id, entry_id)  # type: ignore[return-value]

    def update_journal_entry(
        self, user_id: str, entry_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        import json as _json

        fields: Dict[str, Any] = {}
        for k in ("title", "body", "entry_type", "entry_date", "mood", "amount", "category"):
            if k in updates and updates[k] is not None:
                fields[k] = updates[k]
        if "tags" in updates and updates["tags"] is not None:
            fields["tags_json"] = _json.dumps(updates["tags"])
        if "is_archived" in updates and updates["is_archived"] is not None:
            fields["is_archived"] = 1 if updates["is_archived"] else 0
        if not fields:
            return self.get_journal_entry(user_id, entry_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [entry_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_journal_entries SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_journal_entry(user_id, entry_id)

    def delete_journal_entry(self, user_id: str, entry_id: str) -> bool:
        with self._get_connection() as conn:
            cur = conn.execute(
                "DELETE FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            )
            conn.commit()
            return cur.rowcount > 0

    def list_emergency_fund_activities(
        self, user_id: str, fund_id: str
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_emergency_fund_activities
                WHERE fund_id = ? AND user_id = ?
                ORDER BY created_at DESC
                """,
                (fund_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    def reverse_emergency_fund_activity(
        self, user_id: str, fund_id: str, act_id: str
    ) -> Dict[str, Any]:
        from decimal import Decimal

        now = _now_iso()
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            act = conn.execute(
                "SELECT * FROM piggy_emergency_fund_activities WHERE id = ? AND fund_id = ? AND user_id = ?",
                (act_id, fund_id, user_id),
            ).fetchone()
            if not act:
                conn.rollback()
                raise LookupError("Activity not found")
            if act["is_reversed"]:
                conn.rollback()
                raise ValueError("Activity has already been reversed.")
            f_row = conn.execute(
                "SELECT protected_balance FROM piggy_emergency_funds WHERE id = ? AND user_id = ?",
                (fund_id, user_id),
            ).fetchone()
            cur_bal = Decimal(f_row["protected_balance"])
            amt_d = Decimal(act["amount"])
            if act["activity_type"] == "CONTRIBUTION":
                if amt_d > cur_bal:
                    conn.rollback()
                    raise ValueError("Cannot reverse contribution: insufficient balance.")
                new_bal = cur_bal - amt_d
            else:
                new_bal = cur_bal + amt_d

            conn.execute(
                "UPDATE piggy_emergency_funds SET protected_balance = ?, updated_at = ? WHERE id = ? AND user_id = ?",
                (f"{new_bal.quantize(Decimal('0.01')):.2f}", now, fund_id, user_id),
            )
            conn.execute(
                "UPDATE piggy_emergency_fund_activities SET is_reversed = 1, reversed_at = ? WHERE id = ?",
                (now, act_id),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_emergency_fund_activities WHERE id = ?",
                (act_id,),
            ).fetchone()
            return dict(row)
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Feature 16: Financial Journal
    # ------------------------------------------------------------------

    def list_journal_entries(
        self,
        user_id: str,
        search: Optional[str] = None,
        entry_type: Optional[str] = None,
        tag: Optional[str] = None,
        include_archived: bool = False,
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if not include_archived:
            clauses.append("is_archived = 0")
        if search:
            clauses.append("(LOWER(title) LIKE ? OR LOWER(body) LIKE ?)")
            q = f"%{search.strip().lower()}%"
            params.extend([q, q])
        if entry_type:
            clauses.append("entry_type = ?")
            params.append(entry_type.upper())
        if tag:
            clauses.append("LOWER(tags_json) LIKE ?")
            params.append(f'%"{tag.strip().lower()}"%')

        sql = f"""
            SELECT * FROM piggy_journal_entries
            WHERE {' AND '.join(clauses)}
            ORDER BY entry_date DESC, created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_journal_entry(
        self, user_id: str, entry_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_journal_entry(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        entry_id = f"jrn_{uuid.uuid4().hex[:12]}"
        tags_json = _json.dumps(data.get("tags") or [])
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_journal_entries (
                    id, user_id, title, body, entry_type, entry_date, tags_json,
                    mood, amount, category, linked_record_type, linked_record_id,
                    is_archived, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    entry_id,
                    user_id,
                    data["title"],
                    data["body"],
                    data["entry_type"],
                    data["entry_date"],
                    tags_json,
                    data.get("mood"),
                    data.get("amount"),
                    data.get("category"),
                    data.get("linked_record_type"),
                    data.get("linked_record_id"),
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_journal_entry(user_id, entry_id)  # type: ignore[return-value]

    def update_journal_entry(
        self, user_id: str, entry_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        import json as _json

        fields: Dict[str, Any] = {}
        for k in ("title", "body", "entry_type", "entry_date", "mood", "amount", "category"):
            if k in updates and updates[k] is not None:
                fields[k] = updates[k]
        if "tags" in updates and updates["tags"] is not None:
            fields["tags_json"] = _json.dumps(updates["tags"])
        if "is_archived" in updates and updates["is_archived"] is not None:
            fields["is_archived"] = 1 if updates["is_archived"] else 0
        if not fields:
            return self.get_journal_entry(user_id, entry_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [entry_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_journal_entries SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_journal_entry(user_id, entry_id)

    def delete_journal_entry(self, user_id: str, entry_id: str) -> bool:
        with self._get_connection() as conn:
            cur = conn.execute(
                "DELETE FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            )
            conn.commit()
            return cur.rowcount > 0

    def approve_occurrence(self, user_id: str, occ_id: str) -> Dict[str, Any]:
        now = _now_iso()
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            occ_row = conn.execute(
                "SELECT * FROM piggy_recurring_occurrences WHERE id = ? AND user_id = ?",
                (occ_id, user_id),
            ).fetchone()
            if not occ_row:
                conn.rollback()
                raise LookupError("Occurrence not found")
            occ = dict(occ_row)
            if occ["status"] == "POSTED":
                conn.rollback()
                raise ValueError("Occurrence has already been posted.")
            if occ["status"] == "SKIPPED":
                conn.rollback()
                raise ValueError("Cannot approve a skipped occurrence.")

            sched_row = conn.execute(
                "SELECT * FROM piggy_recurring_schedules WHERE id = ? AND user_id = ?",
                (occ["schedule_id"], user_id),
            ).fetchone()
            if not sched_row:
                conn.rollback()
                raise LookupError("Originating schedule not found")
            s = dict(sched_row)

            tx_id = f"tx_{uuid.uuid4().hex[:12]}"
            conn.execute(
                """
                INSERT INTO piggy_transactions (
                    id, user_id, account_id, title, amount, currency, decimal_places,
                    transaction_type, category, category_id, subcategory, payment_method,
                    transaction_date, notes, is_simulated, is_reversed, is_deleted,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, 'INR', 2, ?, ?, ?, ?, ?, ?, ?, 0, 0, 0, ?, ?)
                """,
                (
                    tx_id,
                    user_id,
                    s.get("account_id"),
                    s["title"],
                    occ["amount"],
                    s["transaction_type"],
                    s["category"],
                    s.get("category_id"),
                    s.get("subcategory"),
                    s.get("payment_method"),
                    occ["occurrence_date"],
                    s.get("notes"),
                    now,
                    now,
                ),
            )
            conn.execute(
                """
                UPDATE piggy_recurring_occurrences
                SET status = 'POSTED', linked_transaction_id = ?, posted_at = ?, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (tx_id, now, now, occ_id, user_id),
            )
            conn.commit()
            updated = conn.execute(
                """
                SELECT o.*, s.title AS schedule_title, s.transaction_type, s.category
                FROM piggy_recurring_occurrences o
                LEFT JOIN piggy_recurring_schedules s ON o.schedule_id = s.id
                WHERE o.id = ?
                """,
                (occ_id,),
            ).fetchone()
            return dict(updated)
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()


    # ------------------------------------------------------------------
    # Feature 08: Financial Intelligence
    # ------------------------------------------------------------------

    def list_intelligence_insights(
        self,
        user_id: str,
        include_dismissed: bool = False,
        category: Optional[str] = None,
        severity: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if not include_dismissed:
            clauses.append("status = 'ACTIVE'")
        if category:
            clauses.append("category = ?")
            params.append(category.upper())
        if severity:
            clauses.append("severity = ?")
            params.append(severity.upper())

        sql = f"""
            SELECT * FROM piggy_intelligence_insights
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE severity
                    WHEN 'CRITICAL' THEN 0
                    WHEN 'WARNING' THEN 1
                    WHEN 'POSITIVE' THEN 2
                    ELSE 3
                END ASC,
                created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_intelligence_insight(
        self, user_id: str, insight_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_intelligence_insights WHERE id = ? AND user_id = ?",
                (insight_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    # ------------------------------------------------------------------
    # Feature 09: Wishlist & Purchase Planner
    # ------------------------------------------------------------------

    def list_wishlist_items(
        self,
        user_id: str,
        search: Optional[str] = None,
        category: Optional[str] = None,
        priority: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if search:
            clauses.append("(LOWER(name) LIKE ? OR LOWER(COALESCE(notes, '')) LIKE ?)")
            q = f"%{search.strip().lower()}%"
            params.extend([q, q])
        if category:
            clauses.append("category = ?")
            params.append(category)
        if priority:
            clauses.append("priority = ?")
            params.append(priority.upper())
        if status:
            clauses.append("status = ?")
            params.append(status.upper())

        sql = f"""
            SELECT * FROM piggy_wishlist_items
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE priority
                    WHEN 'ESSENTIAL' THEN 0
                    WHEN 'HIGH' THEN 1
                    WHEN 'MEDIUM' THEN 2
                    ELSE 3
                END ASC,
                created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_wishlist_item(
        self, user_id: str, item_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_wishlist_item(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        item_id = f"wish_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_wishlist_items (
                    id, user_id, name, description, product_url, image_url,
                    estimated_price, currency, decimal_places, category, priority,
                    desired_purchase_date, notes, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'INR', 2, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item_id,
                    user_id,
                    data["name"],
                    data.get("description"),
                    data.get("product_url"),
                    data.get("image_url"),
                    data["estimated_price"],
                    data.get("category", "Shopping"),
                    data.get("priority", "MEDIUM"),
                    data.get("desired_purchase_date"),
                    data.get("notes"),
                    data.get("status", "WISHLIST"),
                    now,
                    now,
                ),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ?", (item_id,)
            ).fetchone()
            return dict(row)

    def update_wishlist_item(
        self, user_id: str, item_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {
            "name",
            "description",
            "product_url",
            "image_url",
            "estimated_price",
            "category",
            "priority",
            "desired_purchase_date",
            "notes",
            "status",
        }
        fields = {k: v for k, v in updates.items() if k in allowed and v is not None}
        if not fields:
            return self.get_wishlist_item(user_id, item_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [item_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_wishlist_items SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
            row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def delete_wishlist_item(self, user_id: str, item_id: str) -> bool:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT status, linked_transaction_id FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            if not row:
                return False
            if row["status"] == "PURCHASED" or row["linked_transaction_id"]:
                raise ValueError("Cannot delete a purchased wishlist item with a linked transaction; archive or cancel it instead.")
            conn.execute(
                "DELETE FROM piggy_purchase_plans WHERE wishlist_item_id = ? AND user_id = ?",
                (item_id, user_id),
            )
            conn.execute(
                "DELETE FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            )
            conn.commit()
            return True

    def list_purchase_plans(
        self, user_id: str, status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = ["p.user_id = ?"]
        params: List[Any] = [user_id]
        if status:
            clauses.append("p.status = ?")
            params.append(status.upper())
        sql = f"""
            SELECT p.*, w.name AS item_name, w.category AS item_category
            FROM piggy_purchase_plans p
            LEFT JOIN piggy_wishlist_items w ON p.wishlist_item_id = w.id
            WHERE {' AND '.join(clauses)}
            ORDER BY p.created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_purchase_plan(
        self, user_id: str, plan_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                """
                SELECT p.*, w.name AS item_name, w.category AS item_category
                FROM piggy_purchase_plans p
                LEFT JOIN piggy_wishlist_items w ON p.wishlist_item_id = w.id
                WHERE p.id = ? AND p.user_id = ?
                """,
                (plan_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_purchase_plan(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        plan_id = f"plan_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_purchase_plans (
                    id, user_id, wishlist_item_id, target_amount, planned_date,
                    priority, linked_jar_id, notes, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
                """,
                (
                    plan_id,
                    user_id,
                    data["wishlist_item_id"],
                    data["target_amount"],
                    data.get("planned_date"),
                    data.get("priority", "MEDIUM"),
                    data.get("linked_jar_id"),
                    data.get("notes"),
                    now,
                    now,
                ),
            )
            conn.execute(
                "UPDATE piggy_wishlist_items SET status = 'PLANNED', updated_at = ? WHERE id = ? AND user_id = ? AND status = 'WISHLIST'",
                (now, data["wishlist_item_id"], user_id),
            )
            conn.commit()
        return self.get_purchase_plan(user_id, plan_id)  # type: ignore[return-value]

    def update_purchase_plan(
        self, user_id: str, plan_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {"target_amount", "planned_date", "priority", "linked_jar_id", "notes", "status"}
        fields = {k: v for k, v in updates.items() if k in allowed}
        if not fields:
            return self.get_purchase_plan(user_id, plan_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [plan_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_purchase_plans SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_purchase_plan(user_id, plan_id)

    def mark_purchase_completed(
        self,
        user_id: str,
        item_id: str,
        tx_id: str,
        actual_price: str,
        plan_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = _now_iso()
        with self._get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE;")
            item_row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            if not item_row:
                conn.rollback()
                raise LookupError("Wishlist item not found")
            if item_row["status"] == "PURCHASED" or item_row["linked_transaction_id"]:
                conn.rollback()
                raise ValueError("Wishlist item has already been purchased.")
            conn.execute(
                """
                UPDATE piggy_wishlist_items
                SET status = 'PURCHASED', actual_price = ?, linked_transaction_id = ?,
                    purchased_at = ?, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (actual_price, tx_id, now, now, item_id, user_id),
            )
            if plan_id:
                conn.execute(
                    """
                    UPDATE piggy_purchase_plans
                    SET status = 'COMPLETED', linked_transaction_id = ?,
                        completed_at = ?, updated_at = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (tx_id, now, now, plan_id, user_id),
                )
            else:
                conn.execute(
                    """
                    UPDATE piggy_purchase_plans
                    SET status = 'COMPLETED', linked_transaction_id = ?,
                        completed_at = ?, updated_at = ?
                    WHERE wishlist_item_id = ? AND user_id = ? AND status IN ('ACTIVE', 'PAUSED')
                    """,
                    (tx_id, now, now, item_id, user_id),
                )
            conn.commit()
        return self.get_wishlist_item(user_id, item_id)  # type: ignore[return-value]

    # ------------------------------------------------------------------
    # Feature 10: Challenges
    # ------------------------------------------------------------------

    def list_challenges(
        self, user_id: str, status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if status:
            clauses.append("status = ?")
            params.append(status.upper())
        sql = f"""
            SELECT * FROM piggy_challenges
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE status WHEN 'ACTIVE' THEN 0 WHEN 'PAUSED' THEN 1 ELSE 2 END ASC,
                end_date ASC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_challenge(
        self, user_id: str, challenge_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_challenges WHERE id = ? AND user_id = ?",
                (challenge_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_challenge(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        chal_id = f"chal_{uuid.uuid4().hex[:12]}"
        excl_json = _json.dumps(data.get("excluded_categories") or [])
        with self._get_connection() as conn:
            if data.get("template_key"):
                dup = conn.execute(
                    "SELECT id FROM piggy_challenges WHERE user_id = ? AND template_key = ? AND status IN ('ACTIVE', 'PAUSED')",
                    (user_id, data["template_key"]),
                ).fetchone()
                if dup:
                    raise ValueError("An active or paused challenge from this template already exists.")
            conn.execute(
                """
                INSERT INTO piggy_challenges (
                    id, user_id, template_key, title, description, challenge_type,
                    target_amount, category, excluded_categories_json, linked_jar_id,
                    linked_budget_plan_id, start_date, end_date, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
                """,
                (
                    chal_id,
                    user_id,
                    data.get("template_key"),
                    data["title"],
                    data.get("description"),
                    data["challenge_type"],
                    data.get("target_amount", "0.00"),
                    data.get("category"),
                    excl_json,
                    data.get("linked_jar_id"),
                    data.get("linked_budget_plan_id"),
                    data["start_date"],
                    data["end_date"],
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_challenge(user_id, chal_id)  # type: ignore[return-value]

    def update_challenge(
        self, user_id: str, challenge_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {
            "title",
            "description",
            "target_amount",
            "end_date",
            "status",
            "completed_at",
            "paused_at",
            "abandoned_at",
        }
        fields = {k: v for k, v in updates.items() if k in allowed}
        if not fields:
            return self.get_challenge(user_id, challenge_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [challenge_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_challenges SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_challenge(user_id, challenge_id)

    def upsert_challenge_milestone(
        self, user_id: str, challenge_id: str, milestone_pct: int
    ) -> None:
        now = _now_iso()
        ms_id = f"cms_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO piggy_challenge_milestones (
                    id, challenge_id, user_id, milestone_pct, achieved_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (ms_id, challenge_id, user_id, milestone_pct, now),
            )
            conn.commit()

    def list_challenge_milestones(
        self, user_id: str, challenge_id: str
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_challenge_milestones
                WHERE challenge_id = ? AND user_id = ?
                ORDER BY milestone_pct ASC
                """,
                (challenge_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Feature 11: Savings Streaks
    # ------------------------------------------------------------------

    def list_savings_streaks(
        self, user_id: str, status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if status:
            clauses.append("status = ?")
            params.append(status.upper())
        sql = f"""
            SELECT * FROM piggy_savings_streaks
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE status WHEN 'ACTIVE' THEN 0 WHEN 'PAUSED' THEN 1 ELSE 2 END ASC,
                created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_savings_streak(
        self, user_id: str, streak_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_savings_streaks WHERE id = ? AND user_id = ?",
                (streak_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_savings_streak(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        streak_id = f"strk_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_savings_streaks (
                    id, user_id, name, cadence, min_amount, start_date,
                    linked_jar_id, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
                """,
                (
                    streak_id,
                    user_id,
                    data["name"],
                    data["cadence"],
                    data["min_amount"],
                    data["start_date"],
                    data.get("linked_jar_id"),
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_savings_streak(user_id, streak_id)  # type: ignore[return-value]

    def update_savings_streak(
        self, user_id: str, streak_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {"name", "min_amount", "status", "paused_at", "ended_at"}
        fields = {k: v for k, v in updates.items() if k in allowed}
        if not fields:
            return self.get_savings_streak(user_id, streak_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [streak_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_savings_streaks SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_savings_streak(user_id, streak_id)

    def upsert_streak_milestone(
        self, user_id: str, streak_id: str, milestone_count: int
    ) -> None:
        now = _now_iso()
        ms_id = f"sms_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO piggy_savings_streak_milestones (
                    id, streak_id, user_id, milestone_count, achieved_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (ms_id, streak_id, user_id, milestone_count, now),
            )
            conn.commit()

    def list_streak_milestones(
        self, user_id: str, streak_id: str
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_savings_streak_milestones
                WHERE streak_id = ? AND user_id = ?
                ORDER BY milestone_count ASC
                """,
                (streak_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    def list_eligible_jar_contributions(
        self, user_id: str, linked_jar_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = [
            "user_id = ?",
            "activity_type = 'CONTRIBUTION'",
            "COALESCE(is_reversed, 0) = 0",
        ]
        params: List[Any] = [user_id]
        if linked_jar_id:
            clauses.append("jar_id = ?")
            params.append(linked_jar_id)
        sql = f"""
            SELECT id, jar_id, amount, created_at
            FROM piggy_jar_activities
            WHERE {' AND '.join(clauses)}
            ORDER BY created_at ASC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Feature 12: Financial Health Score
    # ------------------------------------------------------------------

    def upsert_health_snapshot(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        dims_json = _json.dumps(data["dimensions"])
        recs_json = _json.dumps(data["recommendations"])
        with self._get_connection() as conn:
            existing = conn.execute(
                """
                SELECT id FROM piggy_financial_health_snapshots
                WHERE user_id = ? AND period_label = ? AND formula_version = ?
                """,
                (user_id, data["period_label"], data["formula_version"]),
            ).fetchone()
            if existing:
                snap_id = existing["id"]
                conn.execute(
                    """
                    UPDATE piggy_financial_health_snapshots
                    SET overall_score = ?, band = ?, is_provisional = ?,
                        confidence_level = ?, data_coverage_pct = ?,
                        dimensions_json = ?, recommendations_json = ?, updated_at = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (
                        data["overall_score"],
                        data["band"],
                        1 if data["is_provisional"] else 0,
                        data["confidence_level"],
                        data["data_coverage_pct"],
                        dims_json,
                        recs_json,
                        now,
                        snap_id,
                        user_id,
                    ),
                )
            else:
                snap_id = f"fhs_{uuid.uuid4().hex[:12]}"
                conn.execute(
                    """
                    INSERT INTO piggy_financial_health_snapshots (
                        id, user_id, period_label, formula_version, overall_score,
                        band, is_provisional, confidence_level, data_coverage_pct,
                        dimensions_json, recommendations_json, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        snap_id,
                        user_id,
                        data["period_label"],
                        data["formula_version"],
                        data["overall_score"],
                        data["band"],
                        1 if data["is_provisional"] else 0,
                        data["confidence_level"],
                        data["data_coverage_pct"],
                        dims_json,
                        recs_json,
                        now,
                        now,
                    ),
                )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_financial_health_snapshots WHERE id = ?",
                (snap_id,),
            ).fetchone()
            return dict(row)

    def list_health_snapshots(
        self, user_id: str, limit: int = 12
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_financial_health_snapshots
                WHERE user_id = ?
                ORDER BY period_label DESC, created_at DESC
                LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Feature 13: What-if Simulator
    # ------------------------------------------------------------------

    def list_simulations(
        self, user_id: str, include_archived: bool = False
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        if not include_archived:
            clauses.append("is_archived = 0")
        sql = f"""
            SELECT * FROM piggy_simulations
            WHERE {' AND '.join(clauses)}
            ORDER BY created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, (user_id,)).fetchall()
            return [dict(r) for r in rows]

    def get_simulation(
        self, user_id: str, sim_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_simulations WHERE id = ? AND user_id = ?",
                (sim_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_simulation(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        sim_id = f"sim_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_simulations (
                    id, user_id, name, scenario_type, duration_months,
                    assumptions_json, results_json, baseline_date,
                    calculation_version, is_archived, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    sim_id,
                    user_id,
                    data["name"],
                    data["scenario_type"],
                    data["duration_months"],
                    _json.dumps(data["assumptions"]),
                    _json.dumps(data["results"]),
                    data["baseline_date"],
                    data["calculation_version"],
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_simulation(user_id, sim_id)  # type: ignore[return-value]

    def update_simulation(
        self, user_id: str, sim_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        import json as _json

        fields: Dict[str, Any] = {}
        if "name" in updates and updates["name"] is not None:
            fields["name"] = updates["name"]
        if "duration_months" in updates and updates["duration_months"] is not None:
            fields["duration_months"] = updates["duration_months"]
        if "assumptions" in updates and updates["assumptions"] is not None:
            fields["assumptions_json"] = _json.dumps(updates["assumptions"])
        if "results" in updates and updates["results"] is not None:
            fields["results_json"] = _json.dumps(updates["results"])
        if "is_archived" in updates and updates["is_archived"] is not None:
            fields["is_archived"] = 1 if updates["is_archived"] else 0
        if not fields:
            return self.get_simulation(user_id, sim_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [sim_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_simulations SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_simulation(user_id, sim_id)

    def delete_simulation(self, user_id: str, sim_id: str) -> bool:
        with self._get_connection() as conn:
            cur = conn.execute(
                "DELETE FROM piggy_simulations WHERE id = ? AND user_id = ?",
                (sim_id, user_id),
            )
            conn.commit()
            return cur.rowcount > 0

    # ------------------------------------------------------------------
    # Feature 15: Emergency Fund Tracker
    # ------------------------------------------------------------------

    def get_emergency_fund(self, user_id: str) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_emergency_funds WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            return dict(row) if row else None

    def upsert_emergency_fund(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        with self._get_connection() as conn:
            existing = conn.execute(
                "SELECT id FROM piggy_emergency_funds WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE piggy_emergency_funds
                    SET name = ?, target_coverage_months = ?, monthly_essential_expenses = ?,
                        target_amount = ?, linked_jar_id = ?, monthly_contribution_target = ?,
                        status = ?, updated_at = ?
                    WHERE user_id = ?
                    """,
                    (
                        data["name"],
                        data["target_coverage_months"],
                        data["monthly_essential_expenses"],
                        data["target_amount"],
                        data.get("linked_jar_id"),
                        data.get("monthly_contribution_target"),
                        data.get("status", "ACTIVE"),
                        now,
                        user_id,
                    ),
                )
            else:
                ef_id = f"ef_{uuid.uuid4().hex[:12]}"
                conn.execute(
                    """
                    INSERT INTO piggy_emergency_funds (
                        id, user_id, name, target_coverage_months, monthly_essential_expenses,
                        target_amount, protected_balance, linked_jar_id,
                        monthly_contribution_target, status, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, '0.00', ?, ?, ?, ?, ?)
                    """,
                    (
                        ef_id,
                        user_id,
                        data["name"],
                        data["target_coverage_months"],
                        data["monthly_essential_expenses"],
                        data["target_amount"],
                        data.get("linked_jar_id"),
                        data.get("monthly_contribution_target"),
                        data.get("status", "ACTIVE"),
                        now,
                        now,
                    ),
                )
            conn.commit()
        return self.get_emergency_fund(user_id)  # type: ignore[return-value]

    def record_emergency_fund_activity(
        self,
        user_id: str,
        fund_id: str,
        activity_type: str,
        amount: str,
        activity_date: str,
        reason: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Dict[str, Any]:
        from decimal import Decimal

        now = _now_iso()
        act_id = f"efa_{uuid.uuid4().hex[:12]}"
        amt_d = Decimal(amount)
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            f_row = conn.execute(
                "SELECT protected_balance FROM piggy_emergency_funds WHERE id = ? AND user_id = ?",
                (fund_id, user_id),
            ).fetchone()
            if not f_row:
                conn.rollback()
                raise LookupError("Emergency fund not found")
            cur_bal = Decimal(f_row["protected_balance"])
            if activity_type == "WITHDRAWAL":
                if amt_d > cur_bal:
                    conn.rollback()
                    raise ValueError("Withdrawal amount exceeds protected emergency fund balance.")
                new_bal = cur_bal - amt_d
            else:
                new_bal = cur_bal + amt_d

            conn.execute(
                "UPDATE piggy_emergency_funds SET protected_balance = ?, updated_at = ? WHERE id = ? AND user_id = ?",
                (f"{new_bal.quantize(Decimal('0.01')):.2f}", now, fund_id, user_id),
            )
            conn.execute(
                """
                INSERT INTO piggy_emergency_fund_activities (
                    id, fund_id, user_id, activity_type, amount, reason, notes,
                    activity_date, is_reversed, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
                """,
                (act_id, fund_id, user_id, activity_type, amount, reason, notes, activity_date, now),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_emergency_fund_activities WHERE id = ?",
                (act_id,),
            ).fetchone()
            return dict(row)
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Feature 16: Financial Journal
    # ------------------------------------------------------------------

    def list_journal_entries(
        self,
        user_id: str,
        search: Optional[str] = None,
        entry_type: Optional[str] = None,
        tag: Optional[str] = None,
        include_archived: bool = False,
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if not include_archived:
            clauses.append("is_archived = 0")
        if search:
            clauses.append("(LOWER(title) LIKE ? OR LOWER(body) LIKE ?)")
            q = f"%{search.strip().lower()}%"
            params.extend([q, q])
        if entry_type:
            clauses.append("entry_type = ?")
            params.append(entry_type.upper())
        if tag:
            clauses.append("LOWER(tags_json) LIKE ?")
            params.append(f'%"{tag.strip().lower()}"%')

        sql = f"""
            SELECT * FROM piggy_journal_entries
            WHERE {' AND '.join(clauses)}
            ORDER BY entry_date DESC, created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_journal_entry(
        self, user_id: str, entry_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_journal_entry(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        entry_id = f"jrn_{uuid.uuid4().hex[:12]}"
        tags_json = _json.dumps(data.get("tags") or [])
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_journal_entries (
                    id, user_id, title, body, entry_type, entry_date, tags_json,
                    mood, amount, category, linked_record_type, linked_record_id,
                    is_archived, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    entry_id,
                    user_id,
                    data["title"],
                    data["body"],
                    data["entry_type"],
                    data["entry_date"],
                    tags_json,
                    data.get("mood"),
                    data.get("amount"),
                    data.get("category"),
                    data.get("linked_record_type"),
                    data.get("linked_record_id"),
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_journal_entry(user_id, entry_id)  # type: ignore[return-value]

    def update_journal_entry(
        self, user_id: str, entry_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        import json as _json

        fields: Dict[str, Any] = {}
        for k in ("title", "body", "entry_type", "entry_date", "mood", "amount", "category"):
            if k in updates and updates[k] is not None:
                fields[k] = updates[k]
        if "tags" in updates and updates["tags"] is not None:
            fields["tags_json"] = _json.dumps(updates["tags"])
        if "is_archived" in updates and updates["is_archived"] is not None:
            fields["is_archived"] = 1 if updates["is_archived"] else 0
        if not fields:
            return self.get_journal_entry(user_id, entry_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [entry_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_journal_entries SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_journal_entry(user_id, entry_id)

    def delete_journal_entry(self, user_id: str, entry_id: str) -> bool:
        with self._get_connection() as conn:
            cur = conn.execute(
                "DELETE FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            )
            conn.commit()
            return cur.rowcount > 0

    def list_emergency_fund_activities(
        self, user_id: str, fund_id: str
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_emergency_fund_activities
                WHERE fund_id = ? AND user_id = ?
                ORDER BY created_at DESC
                """,
                (fund_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    def reverse_emergency_fund_activity(
        self, user_id: str, fund_id: str, act_id: str
    ) -> Dict[str, Any]:
        from decimal import Decimal

        now = _now_iso()
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            act = conn.execute(
                "SELECT * FROM piggy_emergency_fund_activities WHERE id = ? AND fund_id = ? AND user_id = ?",
                (act_id, fund_id, user_id),
            ).fetchone()
            if not act:
                conn.rollback()
                raise LookupError("Activity not found")
            if act["is_reversed"]:
                conn.rollback()
                raise ValueError("Activity has already been reversed.")
            f_row = conn.execute(
                "SELECT protected_balance FROM piggy_emergency_funds WHERE id = ? AND user_id = ?",
                (fund_id, user_id),
            ).fetchone()
            cur_bal = Decimal(f_row["protected_balance"])
            amt_d = Decimal(act["amount"])
            if act["activity_type"] == "CONTRIBUTION":
                if amt_d > cur_bal:
                    conn.rollback()
                    raise ValueError("Cannot reverse contribution: insufficient balance.")
                new_bal = cur_bal - amt_d
            else:
                new_bal = cur_bal + amt_d

            conn.execute(
                "UPDATE piggy_emergency_funds SET protected_balance = ?, updated_at = ? WHERE id = ? AND user_id = ?",
                (f"{new_bal.quantize(Decimal('0.01')):.2f}", now, fund_id, user_id),
            )
            conn.execute(
                "UPDATE piggy_emergency_fund_activities SET is_reversed = 1, reversed_at = ? WHERE id = ?",
                (now, act_id),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_emergency_fund_activities WHERE id = ?",
                (act_id,),
            ).fetchone()
            return dict(row)
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Feature 16: Financial Journal
    # ------------------------------------------------------------------

    def list_journal_entries(
        self,
        user_id: str,
        search: Optional[str] = None,
        entry_type: Optional[str] = None,
        tag: Optional[str] = None,
        include_archived: bool = False,
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if not include_archived:
            clauses.append("is_archived = 0")
        if search:
            clauses.append("(LOWER(title) LIKE ? OR LOWER(body) LIKE ?)")
            q = f"%{search.strip().lower()}%"
            params.extend([q, q])
        if entry_type:
            clauses.append("entry_type = ?")
            params.append(entry_type.upper())
        if tag:
            clauses.append("LOWER(tags_json) LIKE ?")
            params.append(f'%"{tag.strip().lower()}"%')

        sql = f"""
            SELECT * FROM piggy_journal_entries
            WHERE {' AND '.join(clauses)}
            ORDER BY entry_date DESC, created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_journal_entry(
        self, user_id: str, entry_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_journal_entry(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        entry_id = f"jrn_{uuid.uuid4().hex[:12]}"
        tags_json = _json.dumps(data.get("tags") or [])
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_journal_entries (
                    id, user_id, title, body, entry_type, entry_date, tags_json,
                    mood, amount, category, linked_record_type, linked_record_id,
                    is_archived, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    entry_id,
                    user_id,
                    data["title"],
                    data["body"],
                    data["entry_type"],
                    data["entry_date"],
                    tags_json,
                    data.get("mood"),
                    data.get("amount"),
                    data.get("category"),
                    data.get("linked_record_type"),
                    data.get("linked_record_id"),
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_journal_entry(user_id, entry_id)  # type: ignore[return-value]

    def update_journal_entry(
        self, user_id: str, entry_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        import json as _json

        fields: Dict[str, Any] = {}
        for k in ("title", "body", "entry_type", "entry_date", "mood", "amount", "category"):
            if k in updates and updates[k] is not None:
                fields[k] = updates[k]
        if "tags" in updates and updates["tags"] is not None:
            fields["tags_json"] = _json.dumps(updates["tags"])
        if "is_archived" in updates and updates["is_archived"] is not None:
            fields["is_archived"] = 1 if updates["is_archived"] else 0
        if not fields:
            return self.get_journal_entry(user_id, entry_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [entry_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_journal_entries SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_journal_entry(user_id, entry_id)

    def delete_journal_entry(self, user_id: str, entry_id: str) -> bool:
        with self._get_connection() as conn:
            cur = conn.execute(
                "DELETE FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            )
            conn.commit()
            return cur.rowcount > 0

    def upsert_intelligence_insights(
        self, user_id: str, insights: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        import json as _json

        now = _now_iso()
        with self._get_connection() as conn:
            for item in insights:
                dedup_key = item["dedup_key"]
                existing = conn.execute(
                    "SELECT id, status FROM piggy_intelligence_insights WHERE user_id = ? AND dedup_key = ?",
                    (user_id, dedup_key),
                ).fetchone()
                metrics_json = _json.dumps(item.get("supporting_metrics", {}))
                if existing:
                    if existing["status"] == "DISMISSED":
                        continue
                    conn.execute(
                        """
                        UPDATE piggy_intelligence_insights
                        SET insight_type = ?, category = ?, severity = ?, title = ?,
                            description = ?, supporting_metrics_json = ?, recommendation = ?,
                            period_label = ?, confidence = ?, updated_at = ?
                        WHERE id = ? AND user_id = ?
                        """,
                        (
                            item["insight_type"],
                            item["category"],
                            item["severity"],
                            item["title"],
                            item["description"],
                            metrics_json,
                            item["recommendation"],
                            item["period_label"],
                            item.get("confidence", "HIGH"),
                            now,
                            existing["id"],
                            user_id,
                        ),
                    )
                else:
                    ins_id = f"intel_{uuid.uuid4().hex[:12]}"
                    conn.execute(
                        """
                        INSERT INTO piggy_intelligence_insights (
                            id, user_id, dedup_key, insight_type, category, severity,
                            title, description, supporting_metrics_json, recommendation,
                            period_label, confidence, status, is_read, created_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE', 0, ?, ?)
                        """,
                        (
                            ins_id,
                            user_id,
                            dedup_key,
                            item["insight_type"],
                            item["category"],
                            item["severity"],
                            item["title"],
                            item["description"],
                            metrics_json,
                            item["recommendation"],
                            item["period_label"],
                            item.get("confidence", "HIGH"),
                            now,
                            now,
                        ),
                    )
            conn.commit()
        return self.list_intelligence_insights(user_id, include_dismissed=False)

    def dismiss_intelligence_insight(
        self, user_id: str, insight_id: str
    ) -> Optional[Dict[str, Any]]:
        now = _now_iso()
        with self._get_connection() as conn:
            cur = conn.execute(
                """
                UPDATE piggy_intelligence_insights
                SET status = 'DISMISSED', dismissed_at = ?, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (now, now, insight_id, user_id),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
            row = conn.execute(
                "SELECT * FROM piggy_intelligence_insights WHERE id = ? AND user_id = ?",
                (insight_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    # ------------------------------------------------------------------
    # Feature 09: Wishlist & Purchase Planner
    # ------------------------------------------------------------------

    def list_wishlist_items(
        self,
        user_id: str,
        search: Optional[str] = None,
        category: Optional[str] = None,
        priority: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if search:
            clauses.append("(LOWER(name) LIKE ? OR LOWER(COALESCE(notes, '')) LIKE ?)")
            q = f"%{search.strip().lower()}%"
            params.extend([q, q])
        if category:
            clauses.append("category = ?")
            params.append(category)
        if priority:
            clauses.append("priority = ?")
            params.append(priority.upper())
        if status:
            clauses.append("status = ?")
            params.append(status.upper())

        sql = f"""
            SELECT * FROM piggy_wishlist_items
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE priority
                    WHEN 'ESSENTIAL' THEN 0
                    WHEN 'HIGH' THEN 1
                    WHEN 'MEDIUM' THEN 2
                    ELSE 3
                END ASC,
                created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_wishlist_item(
        self, user_id: str, item_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_wishlist_item(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        item_id = f"wish_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_wishlist_items (
                    id, user_id, name, description, product_url, image_url,
                    estimated_price, currency, decimal_places, category, priority,
                    desired_purchase_date, notes, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'INR', 2, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item_id,
                    user_id,
                    data["name"],
                    data.get("description"),
                    data.get("product_url"),
                    data.get("image_url"),
                    data["estimated_price"],
                    data.get("category", "Shopping"),
                    data.get("priority", "MEDIUM"),
                    data.get("desired_purchase_date"),
                    data.get("notes"),
                    data.get("status", "WISHLIST"),
                    now,
                    now,
                ),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ?", (item_id,)
            ).fetchone()
            return dict(row)

    def update_wishlist_item(
        self, user_id: str, item_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {
            "name",
            "description",
            "product_url",
            "image_url",
            "estimated_price",
            "category",
            "priority",
            "desired_purchase_date",
            "notes",
            "status",
        }
        fields = {k: v for k, v in updates.items() if k in allowed and v is not None}
        if not fields:
            return self.get_wishlist_item(user_id, item_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [item_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_wishlist_items SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
            row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def delete_wishlist_item(self, user_id: str, item_id: str) -> bool:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT status, linked_transaction_id FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            if not row:
                return False
            if row["status"] == "PURCHASED" or row["linked_transaction_id"]:
                raise ValueError("Cannot delete a purchased wishlist item with a linked transaction; archive or cancel it instead.")
            conn.execute(
                "DELETE FROM piggy_purchase_plans WHERE wishlist_item_id = ? AND user_id = ?",
                (item_id, user_id),
            )
            conn.execute(
                "DELETE FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            )
            conn.commit()
            return True

    def list_purchase_plans(
        self, user_id: str, status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = ["p.user_id = ?"]
        params: List[Any] = [user_id]
        if status:
            clauses.append("p.status = ?")
            params.append(status.upper())
        sql = f"""
            SELECT p.*, w.name AS item_name, w.category AS item_category
            FROM piggy_purchase_plans p
            LEFT JOIN piggy_wishlist_items w ON p.wishlist_item_id = w.id
            WHERE {' AND '.join(clauses)}
            ORDER BY p.created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_purchase_plan(
        self, user_id: str, plan_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                """
                SELECT p.*, w.name AS item_name, w.category AS item_category
                FROM piggy_purchase_plans p
                LEFT JOIN piggy_wishlist_items w ON p.wishlist_item_id = w.id
                WHERE p.id = ? AND p.user_id = ?
                """,
                (plan_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_purchase_plan(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        plan_id = f"plan_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_purchase_plans (
                    id, user_id, wishlist_item_id, target_amount, planned_date,
                    priority, linked_jar_id, notes, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
                """,
                (
                    plan_id,
                    user_id,
                    data["wishlist_item_id"],
                    data["target_amount"],
                    data.get("planned_date"),
                    data.get("priority", "MEDIUM"),
                    data.get("linked_jar_id"),
                    data.get("notes"),
                    now,
                    now,
                ),
            )
            conn.execute(
                "UPDATE piggy_wishlist_items SET status = 'PLANNED', updated_at = ? WHERE id = ? AND user_id = ? AND status = 'WISHLIST'",
                (now, data["wishlist_item_id"], user_id),
            )
            conn.commit()
        return self.get_purchase_plan(user_id, plan_id)  # type: ignore[return-value]

    def update_purchase_plan(
        self, user_id: str, plan_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {"target_amount", "planned_date", "priority", "linked_jar_id", "notes", "status"}
        fields = {k: v for k, v in updates.items() if k in allowed}
        if not fields:
            return self.get_purchase_plan(user_id, plan_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [plan_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_purchase_plans SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_purchase_plan(user_id, plan_id)

    def mark_purchase_completed(
        self,
        user_id: str,
        item_id: str,
        tx_id: str,
        actual_price: str,
        plan_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = _now_iso()
        with self._get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE;")
            item_row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            if not item_row:
                conn.rollback()
                raise LookupError("Wishlist item not found")
            if item_row["status"] == "PURCHASED" or item_row["linked_transaction_id"]:
                conn.rollback()
                raise ValueError("Wishlist item has already been purchased.")
            conn.execute(
                """
                UPDATE piggy_wishlist_items
                SET status = 'PURCHASED', actual_price = ?, linked_transaction_id = ?,
                    purchased_at = ?, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (actual_price, tx_id, now, now, item_id, user_id),
            )
            if plan_id:
                conn.execute(
                    """
                    UPDATE piggy_purchase_plans
                    SET status = 'COMPLETED', linked_transaction_id = ?,
                        completed_at = ?, updated_at = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (tx_id, now, now, plan_id, user_id),
                )
            else:
                conn.execute(
                    """
                    UPDATE piggy_purchase_plans
                    SET status = 'COMPLETED', linked_transaction_id = ?,
                        completed_at = ?, updated_at = ?
                    WHERE wishlist_item_id = ? AND user_id = ? AND status IN ('ACTIVE', 'PAUSED')
                    """,
                    (tx_id, now, now, item_id, user_id),
                )
            conn.commit()
        return self.get_wishlist_item(user_id, item_id)  # type: ignore[return-value]

    # ------------------------------------------------------------------
    # Feature 10: Challenges
    # ------------------------------------------------------------------

    def list_challenges(
        self, user_id: str, status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if status:
            clauses.append("status = ?")
            params.append(status.upper())
        sql = f"""
            SELECT * FROM piggy_challenges
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE status WHEN 'ACTIVE' THEN 0 WHEN 'PAUSED' THEN 1 ELSE 2 END ASC,
                end_date ASC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_challenge(
        self, user_id: str, challenge_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_challenges WHERE id = ? AND user_id = ?",
                (challenge_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_challenge(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        chal_id = f"chal_{uuid.uuid4().hex[:12]}"
        excl_json = _json.dumps(data.get("excluded_categories") or [])
        with self._get_connection() as conn:
            if data.get("template_key"):
                dup = conn.execute(
                    "SELECT id FROM piggy_challenges WHERE user_id = ? AND template_key = ? AND status IN ('ACTIVE', 'PAUSED')",
                    (user_id, data["template_key"]),
                ).fetchone()
                if dup:
                    raise ValueError("An active or paused challenge from this template already exists.")
            conn.execute(
                """
                INSERT INTO piggy_challenges (
                    id, user_id, template_key, title, description, challenge_type,
                    target_amount, category, excluded_categories_json, linked_jar_id,
                    linked_budget_plan_id, start_date, end_date, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
                """,
                (
                    chal_id,
                    user_id,
                    data.get("template_key"),
                    data["title"],
                    data.get("description"),
                    data["challenge_type"],
                    data.get("target_amount", "0.00"),
                    data.get("category"),
                    excl_json,
                    data.get("linked_jar_id"),
                    data.get("linked_budget_plan_id"),
                    data["start_date"],
                    data["end_date"],
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_challenge(user_id, chal_id)  # type: ignore[return-value]

    def update_challenge(
        self, user_id: str, challenge_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {
            "title",
            "description",
            "target_amount",
            "end_date",
            "status",
            "completed_at",
            "paused_at",
            "abandoned_at",
        }
        fields = {k: v for k, v in updates.items() if k in allowed}
        if not fields:
            return self.get_challenge(user_id, challenge_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [challenge_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_challenges SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_challenge(user_id, challenge_id)

    def upsert_challenge_milestone(
        self, user_id: str, challenge_id: str, milestone_pct: int
    ) -> None:
        now = _now_iso()
        ms_id = f"cms_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO piggy_challenge_milestones (
                    id, challenge_id, user_id, milestone_pct, achieved_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (ms_id, challenge_id, user_id, milestone_pct, now),
            )
            conn.commit()

    def list_challenge_milestones(
        self, user_id: str, challenge_id: str
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_challenge_milestones
                WHERE challenge_id = ? AND user_id = ?
                ORDER BY milestone_pct ASC
                """,
                (challenge_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Feature 11: Savings Streaks
    # ------------------------------------------------------------------

    def list_savings_streaks(
        self, user_id: str, status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if status:
            clauses.append("status = ?")
            params.append(status.upper())
        sql = f"""
            SELECT * FROM piggy_savings_streaks
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE status WHEN 'ACTIVE' THEN 0 WHEN 'PAUSED' THEN 1 ELSE 2 END ASC,
                created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_savings_streak(
        self, user_id: str, streak_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_savings_streaks WHERE id = ? AND user_id = ?",
                (streak_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_savings_streak(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        streak_id = f"strk_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_savings_streaks (
                    id, user_id, name, cadence, min_amount, start_date,
                    linked_jar_id, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
                """,
                (
                    streak_id,
                    user_id,
                    data["name"],
                    data["cadence"],
                    data["min_amount"],
                    data["start_date"],
                    data.get("linked_jar_id"),
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_savings_streak(user_id, streak_id)  # type: ignore[return-value]

    def update_savings_streak(
        self, user_id: str, streak_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {"name", "min_amount", "status", "paused_at", "ended_at"}
        fields = {k: v for k, v in updates.items() if k in allowed}
        if not fields:
            return self.get_savings_streak(user_id, streak_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [streak_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_savings_streaks SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_savings_streak(user_id, streak_id)

    def upsert_streak_milestone(
        self, user_id: str, streak_id: str, milestone_count: int
    ) -> None:
        now = _now_iso()
        ms_id = f"sms_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO piggy_savings_streak_milestones (
                    id, streak_id, user_id, milestone_count, achieved_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (ms_id, streak_id, user_id, milestone_count, now),
            )
            conn.commit()

    def list_streak_milestones(
        self, user_id: str, streak_id: str
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_savings_streak_milestones
                WHERE streak_id = ? AND user_id = ?
                ORDER BY milestone_count ASC
                """,
                (streak_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    def list_eligible_jar_contributions(
        self, user_id: str, linked_jar_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = [
            "user_id = ?",
            "activity_type = 'CONTRIBUTION'",
            "COALESCE(is_reversed, 0) = 0",
        ]
        params: List[Any] = [user_id]
        if linked_jar_id:
            clauses.append("jar_id = ?")
            params.append(linked_jar_id)
        sql = f"""
            SELECT id, jar_id, amount, created_at
            FROM piggy_jar_activities
            WHERE {' AND '.join(clauses)}
            ORDER BY created_at ASC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Feature 12: Financial Health Score
    # ------------------------------------------------------------------

    def upsert_health_snapshot(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        dims_json = _json.dumps(data["dimensions"])
        recs_json = _json.dumps(data["recommendations"])
        with self._get_connection() as conn:
            existing = conn.execute(
                """
                SELECT id FROM piggy_financial_health_snapshots
                WHERE user_id = ? AND period_label = ? AND formula_version = ?
                """,
                (user_id, data["period_label"], data["formula_version"]),
            ).fetchone()
            if existing:
                snap_id = existing["id"]
                conn.execute(
                    """
                    UPDATE piggy_financial_health_snapshots
                    SET overall_score = ?, band = ?, is_provisional = ?,
                        confidence_level = ?, data_coverage_pct = ?,
                        dimensions_json = ?, recommendations_json = ?, updated_at = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (
                        data["overall_score"],
                        data["band"],
                        1 if data["is_provisional"] else 0,
                        data["confidence_level"],
                        data["data_coverage_pct"],
                        dims_json,
                        recs_json,
                        now,
                        snap_id,
                        user_id,
                    ),
                )
            else:
                snap_id = f"fhs_{uuid.uuid4().hex[:12]}"
                conn.execute(
                    """
                    INSERT INTO piggy_financial_health_snapshots (
                        id, user_id, period_label, formula_version, overall_score,
                        band, is_provisional, confidence_level, data_coverage_pct,
                        dimensions_json, recommendations_json, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        snap_id,
                        user_id,
                        data["period_label"],
                        data["formula_version"],
                        data["overall_score"],
                        data["band"],
                        1 if data["is_provisional"] else 0,
                        data["confidence_level"],
                        data["data_coverage_pct"],
                        dims_json,
                        recs_json,
                        now,
                        now,
                    ),
                )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_financial_health_snapshots WHERE id = ?",
                (snap_id,),
            ).fetchone()
            return dict(row)

    def list_health_snapshots(
        self, user_id: str, limit: int = 12
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_financial_health_snapshots
                WHERE user_id = ?
                ORDER BY period_label DESC, created_at DESC
                LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Feature 13: What-if Simulator
    # ------------------------------------------------------------------

    def list_simulations(
        self, user_id: str, include_archived: bool = False
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        if not include_archived:
            clauses.append("is_archived = 0")
        sql = f"""
            SELECT * FROM piggy_simulations
            WHERE {' AND '.join(clauses)}
            ORDER BY created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, (user_id,)).fetchall()
            return [dict(r) for r in rows]

    def get_simulation(
        self, user_id: str, sim_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_simulations WHERE id = ? AND user_id = ?",
                (sim_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_simulation(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        sim_id = f"sim_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_simulations (
                    id, user_id, name, scenario_type, duration_months,
                    assumptions_json, results_json, baseline_date,
                    calculation_version, is_archived, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    sim_id,
                    user_id,
                    data["name"],
                    data["scenario_type"],
                    data["duration_months"],
                    _json.dumps(data["assumptions"]),
                    _json.dumps(data["results"]),
                    data["baseline_date"],
                    data["calculation_version"],
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_simulation(user_id, sim_id)  # type: ignore[return-value]

    def update_simulation(
        self, user_id: str, sim_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        import json as _json

        fields: Dict[str, Any] = {}
        if "name" in updates and updates["name"] is not None:
            fields["name"] = updates["name"]
        if "duration_months" in updates and updates["duration_months"] is not None:
            fields["duration_months"] = updates["duration_months"]
        if "assumptions" in updates and updates["assumptions"] is not None:
            fields["assumptions_json"] = _json.dumps(updates["assumptions"])
        if "results" in updates and updates["results"] is not None:
            fields["results_json"] = _json.dumps(updates["results"])
        if "is_archived" in updates and updates["is_archived"] is not None:
            fields["is_archived"] = 1 if updates["is_archived"] else 0
        if not fields:
            return self.get_simulation(user_id, sim_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [sim_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_simulations SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_simulation(user_id, sim_id)

    def delete_simulation(self, user_id: str, sim_id: str) -> bool:
        with self._get_connection() as conn:
            cur = conn.execute(
                "DELETE FROM piggy_simulations WHERE id = ? AND user_id = ?",
                (sim_id, user_id),
            )
            conn.commit()
            return cur.rowcount > 0

    # ------------------------------------------------------------------
    # Feature 15: Emergency Fund Tracker
    # ------------------------------------------------------------------

    def get_emergency_fund(self, user_id: str) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_emergency_funds WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            return dict(row) if row else None

    def upsert_emergency_fund(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        with self._get_connection() as conn:
            existing = conn.execute(
                "SELECT id FROM piggy_emergency_funds WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE piggy_emergency_funds
                    SET name = ?, target_coverage_months = ?, monthly_essential_expenses = ?,
                        target_amount = ?, linked_jar_id = ?, monthly_contribution_target = ?,
                        status = ?, updated_at = ?
                    WHERE user_id = ?
                    """,
                    (
                        data["name"],
                        data["target_coverage_months"],
                        data["monthly_essential_expenses"],
                        data["target_amount"],
                        data.get("linked_jar_id"),
                        data.get("monthly_contribution_target"),
                        data.get("status", "ACTIVE"),
                        now,
                        user_id,
                    ),
                )
            else:
                ef_id = f"ef_{uuid.uuid4().hex[:12]}"
                conn.execute(
                    """
                    INSERT INTO piggy_emergency_funds (
                        id, user_id, name, target_coverage_months, monthly_essential_expenses,
                        target_amount, protected_balance, linked_jar_id,
                        monthly_contribution_target, status, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, '0.00', ?, ?, ?, ?, ?)
                    """,
                    (
                        ef_id,
                        user_id,
                        data["name"],
                        data["target_coverage_months"],
                        data["monthly_essential_expenses"],
                        data["target_amount"],
                        data.get("linked_jar_id"),
                        data.get("monthly_contribution_target"),
                        data.get("status", "ACTIVE"),
                        now,
                        now,
                    ),
                )
            conn.commit()
        return self.get_emergency_fund(user_id)  # type: ignore[return-value]

    def record_emergency_fund_activity(
        self,
        user_id: str,
        fund_id: str,
        activity_type: str,
        amount: str,
        activity_date: str,
        reason: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Dict[str, Any]:
        from decimal import Decimal

        now = _now_iso()
        act_id = f"efa_{uuid.uuid4().hex[:12]}"
        amt_d = Decimal(amount)
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            f_row = conn.execute(
                "SELECT protected_balance FROM piggy_emergency_funds WHERE id = ? AND user_id = ?",
                (fund_id, user_id),
            ).fetchone()
            if not f_row:
                conn.rollback()
                raise LookupError("Emergency fund not found")
            cur_bal = Decimal(f_row["protected_balance"])
            if activity_type == "WITHDRAWAL":
                if amt_d > cur_bal:
                    conn.rollback()
                    raise ValueError("Withdrawal amount exceeds protected emergency fund balance.")
                new_bal = cur_bal - amt_d
            else:
                new_bal = cur_bal + amt_d

            conn.execute(
                "UPDATE piggy_emergency_funds SET protected_balance = ?, updated_at = ? WHERE id = ? AND user_id = ?",
                (f"{new_bal.quantize(Decimal('0.01')):.2f}", now, fund_id, user_id),
            )
            conn.execute(
                """
                INSERT INTO piggy_emergency_fund_activities (
                    id, fund_id, user_id, activity_type, amount, reason, notes,
                    activity_date, is_reversed, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
                """,
                (act_id, fund_id, user_id, activity_type, amount, reason, notes, activity_date, now),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_emergency_fund_activities WHERE id = ?",
                (act_id,),
            ).fetchone()
            return dict(row)
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Feature 16: Financial Journal
    # ------------------------------------------------------------------

    def list_journal_entries(
        self,
        user_id: str,
        search: Optional[str] = None,
        entry_type: Optional[str] = None,
        tag: Optional[str] = None,
        include_archived: bool = False,
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if not include_archived:
            clauses.append("is_archived = 0")
        if search:
            clauses.append("(LOWER(title) LIKE ? OR LOWER(body) LIKE ?)")
            q = f"%{search.strip().lower()}%"
            params.extend([q, q])
        if entry_type:
            clauses.append("entry_type = ?")
            params.append(entry_type.upper())
        if tag:
            clauses.append("LOWER(tags_json) LIKE ?")
            params.append(f'%"{tag.strip().lower()}"%')

        sql = f"""
            SELECT * FROM piggy_journal_entries
            WHERE {' AND '.join(clauses)}
            ORDER BY entry_date DESC, created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_journal_entry(
        self, user_id: str, entry_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_journal_entry(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        entry_id = f"jrn_{uuid.uuid4().hex[:12]}"
        tags_json = _json.dumps(data.get("tags") or [])
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_journal_entries (
                    id, user_id, title, body, entry_type, entry_date, tags_json,
                    mood, amount, category, linked_record_type, linked_record_id,
                    is_archived, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    entry_id,
                    user_id,
                    data["title"],
                    data["body"],
                    data["entry_type"],
                    data["entry_date"],
                    tags_json,
                    data.get("mood"),
                    data.get("amount"),
                    data.get("category"),
                    data.get("linked_record_type"),
                    data.get("linked_record_id"),
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_journal_entry(user_id, entry_id)  # type: ignore[return-value]

    def update_journal_entry(
        self, user_id: str, entry_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        import json as _json

        fields: Dict[str, Any] = {}
        for k in ("title", "body", "entry_type", "entry_date", "mood", "amount", "category"):
            if k in updates and updates[k] is not None:
                fields[k] = updates[k]
        if "tags" in updates and updates["tags"] is not None:
            fields["tags_json"] = _json.dumps(updates["tags"])
        if "is_archived" in updates and updates["is_archived"] is not None:
            fields["is_archived"] = 1 if updates["is_archived"] else 0
        if not fields:
            return self.get_journal_entry(user_id, entry_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [entry_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_journal_entries SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_journal_entry(user_id, entry_id)

    def delete_journal_entry(self, user_id: str, entry_id: str) -> bool:
        with self._get_connection() as conn:
            cur = conn.execute(
                "DELETE FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            )
            conn.commit()
            return cur.rowcount > 0

    def list_emergency_fund_activities(
        self, user_id: str, fund_id: str
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_emergency_fund_activities
                WHERE fund_id = ? AND user_id = ?
                ORDER BY created_at DESC
                """,
                (fund_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    def reverse_emergency_fund_activity(
        self, user_id: str, fund_id: str, act_id: str
    ) -> Dict[str, Any]:
        from decimal import Decimal

        now = _now_iso()
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            act = conn.execute(
                "SELECT * FROM piggy_emergency_fund_activities WHERE id = ? AND fund_id = ? AND user_id = ?",
                (act_id, fund_id, user_id),
            ).fetchone()
            if not act:
                conn.rollback()
                raise LookupError("Activity not found")
            if act["is_reversed"]:
                conn.rollback()
                raise ValueError("Activity has already been reversed.")
            f_row = conn.execute(
                "SELECT protected_balance FROM piggy_emergency_funds WHERE id = ? AND user_id = ?",
                (fund_id, user_id),
            ).fetchone()
            cur_bal = Decimal(f_row["protected_balance"])
            amt_d = Decimal(act["amount"])
            if act["activity_type"] == "CONTRIBUTION":
                if amt_d > cur_bal:
                    conn.rollback()
                    raise ValueError("Cannot reverse contribution: insufficient balance.")
                new_bal = cur_bal - amt_d
            else:
                new_bal = cur_bal + amt_d

            conn.execute(
                "UPDATE piggy_emergency_funds SET protected_balance = ?, updated_at = ? WHERE id = ? AND user_id = ?",
                (f"{new_bal.quantize(Decimal('0.01')):.2f}", now, fund_id, user_id),
            )
            conn.execute(
                "UPDATE piggy_emergency_fund_activities SET is_reversed = 1, reversed_at = ? WHERE id = ?",
                (now, act_id),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_emergency_fund_activities WHERE id = ?",
                (act_id,),
            ).fetchone()
            return dict(row)
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Feature 16: Financial Journal
    # ------------------------------------------------------------------

    def list_journal_entries(
        self,
        user_id: str,
        search: Optional[str] = None,
        entry_type: Optional[str] = None,
        tag: Optional[str] = None,
        include_archived: bool = False,
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if not include_archived:
            clauses.append("is_archived = 0")
        if search:
            clauses.append("(LOWER(title) LIKE ? OR LOWER(body) LIKE ?)")
            q = f"%{search.strip().lower()}%"
            params.extend([q, q])
        if entry_type:
            clauses.append("entry_type = ?")
            params.append(entry_type.upper())
        if tag:
            clauses.append("LOWER(tags_json) LIKE ?")
            params.append(f'%"{tag.strip().lower()}"%')

        sql = f"""
            SELECT * FROM piggy_journal_entries
            WHERE {' AND '.join(clauses)}
            ORDER BY entry_date DESC, created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_journal_entry(
        self, user_id: str, entry_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_journal_entry(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        entry_id = f"jrn_{uuid.uuid4().hex[:12]}"
        tags_json = _json.dumps(data.get("tags") or [])
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_journal_entries (
                    id, user_id, title, body, entry_type, entry_date, tags_json,
                    mood, amount, category, linked_record_type, linked_record_id,
                    is_archived, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    entry_id,
                    user_id,
                    data["title"],
                    data["body"],
                    data["entry_type"],
                    data["entry_date"],
                    tags_json,
                    data.get("mood"),
                    data.get("amount"),
                    data.get("category"),
                    data.get("linked_record_type"),
                    data.get("linked_record_id"),
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_journal_entry(user_id, entry_id)  # type: ignore[return-value]

    def update_journal_entry(
        self, user_id: str, entry_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        import json as _json

        fields: Dict[str, Any] = {}
        for k in ("title", "body", "entry_type", "entry_date", "mood", "amount", "category"):
            if k in updates and updates[k] is not None:
                fields[k] = updates[k]
        if "tags" in updates and updates["tags"] is not None:
            fields["tags_json"] = _json.dumps(updates["tags"])
        if "is_archived" in updates and updates["is_archived"] is not None:
            fields["is_archived"] = 1 if updates["is_archived"] else 0
        if not fields:
            return self.get_journal_entry(user_id, entry_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [entry_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_journal_entries SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_journal_entry(user_id, entry_id)

    def delete_journal_entry(self, user_id: str, entry_id: str) -> bool:
        with self._get_connection() as conn:
            cur = conn.execute(
                "DELETE FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            )
            conn.commit()
            return cur.rowcount > 0

    def mark_intelligence_insight_read(
        self, user_id: str, insight_id: str
    ) -> Optional[Dict[str, Any]]:
        now = _now_iso()
        with self._get_connection() as conn:
            cur = conn.execute(
                """
                UPDATE piggy_intelligence_insights
                SET is_read = 1, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (now, insight_id, user_id),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
            row = conn.execute(
                "SELECT * FROM piggy_intelligence_insights WHERE id = ? AND user_id = ?",
                (insight_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    # ------------------------------------------------------------------
    # Feature 09: Wishlist & Purchase Planner
    # ------------------------------------------------------------------

    def list_wishlist_items(
        self,
        user_id: str,
        search: Optional[str] = None,
        category: Optional[str] = None,
        priority: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if search:
            clauses.append("(LOWER(name) LIKE ? OR LOWER(COALESCE(notes, '')) LIKE ?)")
            q = f"%{search.strip().lower()}%"
            params.extend([q, q])
        if category:
            clauses.append("category = ?")
            params.append(category)
        if priority:
            clauses.append("priority = ?")
            params.append(priority.upper())
        if status:
            clauses.append("status = ?")
            params.append(status.upper())

        sql = f"""
            SELECT * FROM piggy_wishlist_items
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE priority
                    WHEN 'ESSENTIAL' THEN 0
                    WHEN 'HIGH' THEN 1
                    WHEN 'MEDIUM' THEN 2
                    ELSE 3
                END ASC,
                created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_wishlist_item(
        self, user_id: str, item_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_wishlist_item(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        item_id = f"wish_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_wishlist_items (
                    id, user_id, name, description, product_url, image_url,
                    estimated_price, currency, decimal_places, category, priority,
                    desired_purchase_date, notes, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'INR', 2, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item_id,
                    user_id,
                    data["name"],
                    data.get("description"),
                    data.get("product_url"),
                    data.get("image_url"),
                    data["estimated_price"],
                    data.get("category", "Shopping"),
                    data.get("priority", "MEDIUM"),
                    data.get("desired_purchase_date"),
                    data.get("notes"),
                    data.get("status", "WISHLIST"),
                    now,
                    now,
                ),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ?", (item_id,)
            ).fetchone()
            return dict(row)

    def update_wishlist_item(
        self, user_id: str, item_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {
            "name",
            "description",
            "product_url",
            "image_url",
            "estimated_price",
            "category",
            "priority",
            "desired_purchase_date",
            "notes",
            "status",
        }
        fields = {k: v for k, v in updates.items() if k in allowed and v is not None}
        if not fields:
            return self.get_wishlist_item(user_id, item_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [item_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_wishlist_items SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
            row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def delete_wishlist_item(self, user_id: str, item_id: str) -> bool:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT status, linked_transaction_id FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            if not row:
                return False
            if row["status"] == "PURCHASED" or row["linked_transaction_id"]:
                raise ValueError("Cannot delete a purchased wishlist item with a linked transaction; archive or cancel it instead.")
            conn.execute(
                "DELETE FROM piggy_purchase_plans WHERE wishlist_item_id = ? AND user_id = ?",
                (item_id, user_id),
            )
            conn.execute(
                "DELETE FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            )
            conn.commit()
            return True

    def list_purchase_plans(
        self, user_id: str, status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = ["p.user_id = ?"]
        params: List[Any] = [user_id]
        if status:
            clauses.append("p.status = ?")
            params.append(status.upper())
        sql = f"""
            SELECT p.*, w.name AS item_name, w.category AS item_category
            FROM piggy_purchase_plans p
            LEFT JOIN piggy_wishlist_items w ON p.wishlist_item_id = w.id
            WHERE {' AND '.join(clauses)}
            ORDER BY p.created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_purchase_plan(
        self, user_id: str, plan_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                """
                SELECT p.*, w.name AS item_name, w.category AS item_category
                FROM piggy_purchase_plans p
                LEFT JOIN piggy_wishlist_items w ON p.wishlist_item_id = w.id
                WHERE p.id = ? AND p.user_id = ?
                """,
                (plan_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_purchase_plan(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        plan_id = f"plan_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_purchase_plans (
                    id, user_id, wishlist_item_id, target_amount, planned_date,
                    priority, linked_jar_id, notes, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
                """,
                (
                    plan_id,
                    user_id,
                    data["wishlist_item_id"],
                    data["target_amount"],
                    data.get("planned_date"),
                    data.get("priority", "MEDIUM"),
                    data.get("linked_jar_id"),
                    data.get("notes"),
                    now,
                    now,
                ),
            )
            conn.execute(
                "UPDATE piggy_wishlist_items SET status = 'PLANNED', updated_at = ? WHERE id = ? AND user_id = ? AND status = 'WISHLIST'",
                (now, data["wishlist_item_id"], user_id),
            )
            conn.commit()
        return self.get_purchase_plan(user_id, plan_id)  # type: ignore[return-value]

    def update_purchase_plan(
        self, user_id: str, plan_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {"target_amount", "planned_date", "priority", "linked_jar_id", "notes", "status"}
        fields = {k: v for k, v in updates.items() if k in allowed}
        if not fields:
            return self.get_purchase_plan(user_id, plan_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [plan_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_purchase_plans SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_purchase_plan(user_id, plan_id)

    def mark_purchase_completed(
        self,
        user_id: str,
        item_id: str,
        tx_id: str,
        actual_price: str,
        plan_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = _now_iso()
        with self._get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE;")
            item_row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            if not item_row:
                conn.rollback()
                raise LookupError("Wishlist item not found")
            if item_row["status"] == "PURCHASED" or item_row["linked_transaction_id"]:
                conn.rollback()
                raise ValueError("Wishlist item has already been purchased.")
            conn.execute(
                """
                UPDATE piggy_wishlist_items
                SET status = 'PURCHASED', actual_price = ?, linked_transaction_id = ?,
                    purchased_at = ?, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (actual_price, tx_id, now, now, item_id, user_id),
            )
            if plan_id:
                conn.execute(
                    """
                    UPDATE piggy_purchase_plans
                    SET status = 'COMPLETED', linked_transaction_id = ?,
                        completed_at = ?, updated_at = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (tx_id, now, now, plan_id, user_id),
                )
            else:
                conn.execute(
                    """
                    UPDATE piggy_purchase_plans
                    SET status = 'COMPLETED', linked_transaction_id = ?,
                        completed_at = ?, updated_at = ?
                    WHERE wishlist_item_id = ? AND user_id = ? AND status IN ('ACTIVE', 'PAUSED')
                    """,
                    (tx_id, now, now, item_id, user_id),
                )
            conn.commit()
        return self.get_wishlist_item(user_id, item_id)  # type: ignore[return-value]

    # ------------------------------------------------------------------
    # Feature 10: Challenges
    # ------------------------------------------------------------------

    def list_challenges(
        self, user_id: str, status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if status:
            clauses.append("status = ?")
            params.append(status.upper())
        sql = f"""
            SELECT * FROM piggy_challenges
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE status WHEN 'ACTIVE' THEN 0 WHEN 'PAUSED' THEN 1 ELSE 2 END ASC,
                end_date ASC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_challenge(
        self, user_id: str, challenge_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_challenges WHERE id = ? AND user_id = ?",
                (challenge_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_challenge(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        chal_id = f"chal_{uuid.uuid4().hex[:12]}"
        excl_json = _json.dumps(data.get("excluded_categories") or [])
        with self._get_connection() as conn:
            if data.get("template_key"):
                dup = conn.execute(
                    "SELECT id FROM piggy_challenges WHERE user_id = ? AND template_key = ? AND status IN ('ACTIVE', 'PAUSED')",
                    (user_id, data["template_key"]),
                ).fetchone()
                if dup:
                    raise ValueError("An active or paused challenge from this template already exists.")
            conn.execute(
                """
                INSERT INTO piggy_challenges (
                    id, user_id, template_key, title, description, challenge_type,
                    target_amount, category, excluded_categories_json, linked_jar_id,
                    linked_budget_plan_id, start_date, end_date, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
                """,
                (
                    chal_id,
                    user_id,
                    data.get("template_key"),
                    data["title"],
                    data.get("description"),
                    data["challenge_type"],
                    data.get("target_amount", "0.00"),
                    data.get("category"),
                    excl_json,
                    data.get("linked_jar_id"),
                    data.get("linked_budget_plan_id"),
                    data["start_date"],
                    data["end_date"],
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_challenge(user_id, chal_id)  # type: ignore[return-value]

    def update_challenge(
        self, user_id: str, challenge_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {
            "title",
            "description",
            "target_amount",
            "end_date",
            "status",
            "completed_at",
            "paused_at",
            "abandoned_at",
        }
        fields = {k: v for k, v in updates.items() if k in allowed}
        if not fields:
            return self.get_challenge(user_id, challenge_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [challenge_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_challenges SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_challenge(user_id, challenge_id)

    def upsert_challenge_milestone(
        self, user_id: str, challenge_id: str, milestone_pct: int
    ) -> None:
        now = _now_iso()
        ms_id = f"cms_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO piggy_challenge_milestones (
                    id, challenge_id, user_id, milestone_pct, achieved_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (ms_id, challenge_id, user_id, milestone_pct, now),
            )
            conn.commit()

    def list_challenge_milestones(
        self, user_id: str, challenge_id: str
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_challenge_milestones
                WHERE challenge_id = ? AND user_id = ?
                ORDER BY milestone_pct ASC
                """,
                (challenge_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Feature 11: Savings Streaks
    # ------------------------------------------------------------------

    def list_savings_streaks(
        self, user_id: str, status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if status:
            clauses.append("status = ?")
            params.append(status.upper())
        sql = f"""
            SELECT * FROM piggy_savings_streaks
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE status WHEN 'ACTIVE' THEN 0 WHEN 'PAUSED' THEN 1 ELSE 2 END ASC,
                created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_savings_streak(
        self, user_id: str, streak_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_savings_streaks WHERE id = ? AND user_id = ?",
                (streak_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_savings_streak(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        streak_id = f"strk_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_savings_streaks (
                    id, user_id, name, cadence, min_amount, start_date,
                    linked_jar_id, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
                """,
                (
                    streak_id,
                    user_id,
                    data["name"],
                    data["cadence"],
                    data["min_amount"],
                    data["start_date"],
                    data.get("linked_jar_id"),
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_savings_streak(user_id, streak_id)  # type: ignore[return-value]

    def update_savings_streak(
        self, user_id: str, streak_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {"name", "min_amount", "status", "paused_at", "ended_at"}
        fields = {k: v for k, v in updates.items() if k in allowed}
        if not fields:
            return self.get_savings_streak(user_id, streak_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [streak_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_savings_streaks SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_savings_streak(user_id, streak_id)

    def upsert_streak_milestone(
        self, user_id: str, streak_id: str, milestone_count: int
    ) -> None:
        now = _now_iso()
        ms_id = f"sms_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO piggy_savings_streak_milestones (
                    id, streak_id, user_id, milestone_count, achieved_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (ms_id, streak_id, user_id, milestone_count, now),
            )
            conn.commit()

    def list_streak_milestones(
        self, user_id: str, streak_id: str
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_savings_streak_milestones
                WHERE streak_id = ? AND user_id = ?
                ORDER BY milestone_count ASC
                """,
                (streak_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    def list_eligible_jar_contributions(
        self, user_id: str, linked_jar_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = [
            "user_id = ?",
            "activity_type = 'CONTRIBUTION'",
            "COALESCE(is_reversed, 0) = 0",
        ]
        params: List[Any] = [user_id]
        if linked_jar_id:
            clauses.append("jar_id = ?")
            params.append(linked_jar_id)
        sql = f"""
            SELECT id, jar_id, amount, created_at
            FROM piggy_jar_activities
            WHERE {' AND '.join(clauses)}
            ORDER BY created_at ASC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Feature 12: Financial Health Score
    # ------------------------------------------------------------------

    def upsert_health_snapshot(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        dims_json = _json.dumps(data["dimensions"])
        recs_json = _json.dumps(data["recommendations"])
        with self._get_connection() as conn:
            existing = conn.execute(
                """
                SELECT id FROM piggy_financial_health_snapshots
                WHERE user_id = ? AND period_label = ? AND formula_version = ?
                """,
                (user_id, data["period_label"], data["formula_version"]),
            ).fetchone()
            if existing:
                snap_id = existing["id"]
                conn.execute(
                    """
                    UPDATE piggy_financial_health_snapshots
                    SET overall_score = ?, band = ?, is_provisional = ?,
                        confidence_level = ?, data_coverage_pct = ?,
                        dimensions_json = ?, recommendations_json = ?, updated_at = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (
                        data["overall_score"],
                        data["band"],
                        1 if data["is_provisional"] else 0,
                        data["confidence_level"],
                        data["data_coverage_pct"],
                        dims_json,
                        recs_json,
                        now,
                        snap_id,
                        user_id,
                    ),
                )
            else:
                snap_id = f"fhs_{uuid.uuid4().hex[:12]}"
                conn.execute(
                    """
                    INSERT INTO piggy_financial_health_snapshots (
                        id, user_id, period_label, formula_version, overall_score,
                        band, is_provisional, confidence_level, data_coverage_pct,
                        dimensions_json, recommendations_json, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        snap_id,
                        user_id,
                        data["period_label"],
                        data["formula_version"],
                        data["overall_score"],
                        data["band"],
                        1 if data["is_provisional"] else 0,
                        data["confidence_level"],
                        data["data_coverage_pct"],
                        dims_json,
                        recs_json,
                        now,
                        now,
                    ),
                )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_financial_health_snapshots WHERE id = ?",
                (snap_id,),
            ).fetchone()
            return dict(row)

    def list_health_snapshots(
        self, user_id: str, limit: int = 12
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_financial_health_snapshots
                WHERE user_id = ?
                ORDER BY period_label DESC, created_at DESC
                LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Feature 13: What-if Simulator
    # ------------------------------------------------------------------

    def list_simulations(
        self, user_id: str, include_archived: bool = False
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        if not include_archived:
            clauses.append("is_archived = 0")
        sql = f"""
            SELECT * FROM piggy_simulations
            WHERE {' AND '.join(clauses)}
            ORDER BY created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, (user_id,)).fetchall()
            return [dict(r) for r in rows]

    def get_simulation(
        self, user_id: str, sim_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_simulations WHERE id = ? AND user_id = ?",
                (sim_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_simulation(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        sim_id = f"sim_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_simulations (
                    id, user_id, name, scenario_type, duration_months,
                    assumptions_json, results_json, baseline_date,
                    calculation_version, is_archived, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    sim_id,
                    user_id,
                    data["name"],
                    data["scenario_type"],
                    data["duration_months"],
                    _json.dumps(data["assumptions"]),
                    _json.dumps(data["results"]),
                    data["baseline_date"],
                    data["calculation_version"],
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_simulation(user_id, sim_id)  # type: ignore[return-value]

    def update_simulation(
        self, user_id: str, sim_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        import json as _json

        fields: Dict[str, Any] = {}
        if "name" in updates and updates["name"] is not None:
            fields["name"] = updates["name"]
        if "duration_months" in updates and updates["duration_months"] is not None:
            fields["duration_months"] = updates["duration_months"]
        if "assumptions" in updates and updates["assumptions"] is not None:
            fields["assumptions_json"] = _json.dumps(updates["assumptions"])
        if "results" in updates and updates["results"] is not None:
            fields["results_json"] = _json.dumps(updates["results"])
        if "is_archived" in updates and updates["is_archived"] is not None:
            fields["is_archived"] = 1 if updates["is_archived"] else 0
        if not fields:
            return self.get_simulation(user_id, sim_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [sim_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_simulations SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_simulation(user_id, sim_id)

    def delete_simulation(self, user_id: str, sim_id: str) -> bool:
        with self._get_connection() as conn:
            cur = conn.execute(
                "DELETE FROM piggy_simulations WHERE id = ? AND user_id = ?",
                (sim_id, user_id),
            )
            conn.commit()
            return cur.rowcount > 0

    # ------------------------------------------------------------------
    # Feature 15: Emergency Fund Tracker
    # ------------------------------------------------------------------

    def get_emergency_fund(self, user_id: str) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_emergency_funds WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            return dict(row) if row else None

    def upsert_emergency_fund(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        with self._get_connection() as conn:
            existing = conn.execute(
                "SELECT id FROM piggy_emergency_funds WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE piggy_emergency_funds
                    SET name = ?, target_coverage_months = ?, monthly_essential_expenses = ?,
                        target_amount = ?, linked_jar_id = ?, monthly_contribution_target = ?,
                        status = ?, updated_at = ?
                    WHERE user_id = ?
                    """,
                    (
                        data["name"],
                        data["target_coverage_months"],
                        data["monthly_essential_expenses"],
                        data["target_amount"],
                        data.get("linked_jar_id"),
                        data.get("monthly_contribution_target"),
                        data.get("status", "ACTIVE"),
                        now,
                        user_id,
                    ),
                )
            else:
                ef_id = f"ef_{uuid.uuid4().hex[:12]}"
                conn.execute(
                    """
                    INSERT INTO piggy_emergency_funds (
                        id, user_id, name, target_coverage_months, monthly_essential_expenses,
                        target_amount, protected_balance, linked_jar_id,
                        monthly_contribution_target, status, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, '0.00', ?, ?, ?, ?, ?)
                    """,
                    (
                        ef_id,
                        user_id,
                        data["name"],
                        data["target_coverage_months"],
                        data["monthly_essential_expenses"],
                        data["target_amount"],
                        data.get("linked_jar_id"),
                        data.get("monthly_contribution_target"),
                        data.get("status", "ACTIVE"),
                        now,
                        now,
                    ),
                )
            conn.commit()
        return self.get_emergency_fund(user_id)  # type: ignore[return-value]

    def record_emergency_fund_activity(
        self,
        user_id: str,
        fund_id: str,
        activity_type: str,
        amount: str,
        activity_date: str,
        reason: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Dict[str, Any]:
        from decimal import Decimal

        now = _now_iso()
        act_id = f"efa_{uuid.uuid4().hex[:12]}"
        amt_d = Decimal(amount)
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            f_row = conn.execute(
                "SELECT protected_balance FROM piggy_emergency_funds WHERE id = ? AND user_id = ?",
                (fund_id, user_id),
            ).fetchone()
            if not f_row:
                conn.rollback()
                raise LookupError("Emergency fund not found")
            cur_bal = Decimal(f_row["protected_balance"])
            if activity_type == "WITHDRAWAL":
                if amt_d > cur_bal:
                    conn.rollback()
                    raise ValueError("Withdrawal amount exceeds protected emergency fund balance.")
                new_bal = cur_bal - amt_d
            else:
                new_bal = cur_bal + amt_d

            conn.execute(
                "UPDATE piggy_emergency_funds SET protected_balance = ?, updated_at = ? WHERE id = ? AND user_id = ?",
                (f"{new_bal.quantize(Decimal('0.01')):.2f}", now, fund_id, user_id),
            )
            conn.execute(
                """
                INSERT INTO piggy_emergency_fund_activities (
                    id, fund_id, user_id, activity_type, amount, reason, notes,
                    activity_date, is_reversed, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
                """,
                (act_id, fund_id, user_id, activity_type, amount, reason, notes, activity_date, now),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_emergency_fund_activities WHERE id = ?",
                (act_id,),
            ).fetchone()
            return dict(row)
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Feature 16: Financial Journal
    # ------------------------------------------------------------------

    def list_journal_entries(
        self,
        user_id: str,
        search: Optional[str] = None,
        entry_type: Optional[str] = None,
        tag: Optional[str] = None,
        include_archived: bool = False,
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if not include_archived:
            clauses.append("is_archived = 0")
        if search:
            clauses.append("(LOWER(title) LIKE ? OR LOWER(body) LIKE ?)")
            q = f"%{search.strip().lower()}%"
            params.extend([q, q])
        if entry_type:
            clauses.append("entry_type = ?")
            params.append(entry_type.upper())
        if tag:
            clauses.append("LOWER(tags_json) LIKE ?")
            params.append(f'%"{tag.strip().lower()}"%')

        sql = f"""
            SELECT * FROM piggy_journal_entries
            WHERE {' AND '.join(clauses)}
            ORDER BY entry_date DESC, created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_journal_entry(
        self, user_id: str, entry_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_journal_entry(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        entry_id = f"jrn_{uuid.uuid4().hex[:12]}"
        tags_json = _json.dumps(data.get("tags") or [])
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_journal_entries (
                    id, user_id, title, body, entry_type, entry_date, tags_json,
                    mood, amount, category, linked_record_type, linked_record_id,
                    is_archived, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    entry_id,
                    user_id,
                    data["title"],
                    data["body"],
                    data["entry_type"],
                    data["entry_date"],
                    tags_json,
                    data.get("mood"),
                    data.get("amount"),
                    data.get("category"),
                    data.get("linked_record_type"),
                    data.get("linked_record_id"),
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_journal_entry(user_id, entry_id)  # type: ignore[return-value]

    def update_journal_entry(
        self, user_id: str, entry_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        import json as _json

        fields: Dict[str, Any] = {}
        for k in ("title", "body", "entry_type", "entry_date", "mood", "amount", "category"):
            if k in updates and updates[k] is not None:
                fields[k] = updates[k]
        if "tags" in updates and updates["tags"] is not None:
            fields["tags_json"] = _json.dumps(updates["tags"])
        if "is_archived" in updates and updates["is_archived"] is not None:
            fields["is_archived"] = 1 if updates["is_archived"] else 0
        if not fields:
            return self.get_journal_entry(user_id, entry_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [entry_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_journal_entries SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_journal_entry(user_id, entry_id)

    def delete_journal_entry(self, user_id: str, entry_id: str) -> bool:
        with self._get_connection() as conn:
            cur = conn.execute(
                "DELETE FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            )
            conn.commit()
            return cur.rowcount > 0

    def list_emergency_fund_activities(
        self, user_id: str, fund_id: str
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_emergency_fund_activities
                WHERE fund_id = ? AND user_id = ?
                ORDER BY created_at DESC
                """,
                (fund_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    def reverse_emergency_fund_activity(
        self, user_id: str, fund_id: str, act_id: str
    ) -> Dict[str, Any]:
        from decimal import Decimal

        now = _now_iso()
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            act = conn.execute(
                "SELECT * FROM piggy_emergency_fund_activities WHERE id = ? AND fund_id = ? AND user_id = ?",
                (act_id, fund_id, user_id),
            ).fetchone()
            if not act:
                conn.rollback()
                raise LookupError("Activity not found")
            if act["is_reversed"]:
                conn.rollback()
                raise ValueError("Activity has already been reversed.")
            f_row = conn.execute(
                "SELECT protected_balance FROM piggy_emergency_funds WHERE id = ? AND user_id = ?",
                (fund_id, user_id),
            ).fetchone()
            cur_bal = Decimal(f_row["protected_balance"])
            amt_d = Decimal(act["amount"])
            if act["activity_type"] == "CONTRIBUTION":
                if amt_d > cur_bal:
                    conn.rollback()
                    raise ValueError("Cannot reverse contribution: insufficient balance.")
                new_bal = cur_bal - amt_d
            else:
                new_bal = cur_bal + amt_d

            conn.execute(
                "UPDATE piggy_emergency_funds SET protected_balance = ?, updated_at = ? WHERE id = ? AND user_id = ?",
                (f"{new_bal.quantize(Decimal('0.01')):.2f}", now, fund_id, user_id),
            )
            conn.execute(
                "UPDATE piggy_emergency_fund_activities SET is_reversed = 1, reversed_at = ? WHERE id = ?",
                (now, act_id),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_emergency_fund_activities WHERE id = ?",
                (act_id,),
            ).fetchone()
            return dict(row)
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Feature 16: Financial Journal
    # ------------------------------------------------------------------

    def list_journal_entries(
        self,
        user_id: str,
        search: Optional[str] = None,
        entry_type: Optional[str] = None,
        tag: Optional[str] = None,
        include_archived: bool = False,
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if not include_archived:
            clauses.append("is_archived = 0")
        if search:
            clauses.append("(LOWER(title) LIKE ? OR LOWER(body) LIKE ?)")
            q = f"%{search.strip().lower()}%"
            params.extend([q, q])
        if entry_type:
            clauses.append("entry_type = ?")
            params.append(entry_type.upper())
        if tag:
            clauses.append("LOWER(tags_json) LIKE ?")
            params.append(f'%"{tag.strip().lower()}"%')

        sql = f"""
            SELECT * FROM piggy_journal_entries
            WHERE {' AND '.join(clauses)}
            ORDER BY entry_date DESC, created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_journal_entry(
        self, user_id: str, entry_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_journal_entry(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        entry_id = f"jrn_{uuid.uuid4().hex[:12]}"
        tags_json = _json.dumps(data.get("tags") or [])
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_journal_entries (
                    id, user_id, title, body, entry_type, entry_date, tags_json,
                    mood, amount, category, linked_record_type, linked_record_id,
                    is_archived, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    entry_id,
                    user_id,
                    data["title"],
                    data["body"],
                    data["entry_type"],
                    data["entry_date"],
                    tags_json,
                    data.get("mood"),
                    data.get("amount"),
                    data.get("category"),
                    data.get("linked_record_type"),
                    data.get("linked_record_id"),
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_journal_entry(user_id, entry_id)  # type: ignore[return-value]

    def update_journal_entry(
        self, user_id: str, entry_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        import json as _json

        fields: Dict[str, Any] = {}
        for k in ("title", "body", "entry_type", "entry_date", "mood", "amount", "category"):
            if k in updates and updates[k] is not None:
                fields[k] = updates[k]
        if "tags" in updates and updates["tags"] is not None:
            fields["tags_json"] = _json.dumps(updates["tags"])
        if "is_archived" in updates and updates["is_archived"] is not None:
            fields["is_archived"] = 1 if updates["is_archived"] else 0
        if not fields:
            return self.get_journal_entry(user_id, entry_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [entry_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_journal_entries SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_journal_entry(user_id, entry_id)

    def delete_journal_entry(self, user_id: str, entry_id: str) -> bool:
        with self._get_connection() as conn:
            cur = conn.execute(
                "DELETE FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            )
            conn.commit()
            return cur.rowcount > 0

    def skip_occurrence(self, user_id: str, occ_id: str) -> Dict[str, Any]:
        now = _now_iso()
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            occ_row = conn.execute(
                "SELECT * FROM piggy_recurring_occurrences WHERE id = ? AND user_id = ?",
                (occ_id, user_id),
            ).fetchone()
            if not occ_row:
                conn.rollback()
                raise LookupError("Occurrence not found")
            occ = dict(occ_row)
            if occ["status"] == "POSTED":
                conn.rollback()
                raise ValueError("Cannot skip an already posted occurrence.")
            conn.execute(
                "UPDATE piggy_recurring_occurrences SET status = 'SKIPPED', updated_at = ? WHERE id = ? AND user_id = ?",
                (now, occ_id, user_id),
            )
            conn.commit()
            updated = conn.execute(
                """
                SELECT o.*, s.title AS schedule_title, s.transaction_type, s.category
                FROM piggy_recurring_occurrences o
                LEFT JOIN piggy_recurring_schedules s ON o.schedule_id = s.id
                WHERE o.id = ?
                """,
                (occ_id,),
            ).fetchone()
            return dict(updated)
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Feature 08: Financial Intelligence
    # ------------------------------------------------------------------

    def list_intelligence_insights(
        self,
        user_id: str,
        include_dismissed: bool = False,
        category: Optional[str] = None,
        severity: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if not include_dismissed:
            clauses.append("status = 'ACTIVE'")
        if category:
            clauses.append("category = ?")
            params.append(category.upper())
        if severity:
            clauses.append("severity = ?")
            params.append(severity.upper())

        sql = f"""
            SELECT * FROM piggy_intelligence_insights
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE severity
                    WHEN 'CRITICAL' THEN 0
                    WHEN 'WARNING' THEN 1
                    WHEN 'POSITIVE' THEN 2
                    ELSE 3
                END ASC,
                created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_intelligence_insight(
        self, user_id: str, insight_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_intelligence_insights WHERE id = ? AND user_id = ?",
                (insight_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    # ------------------------------------------------------------------
    # Feature 09: Wishlist & Purchase Planner
    # ------------------------------------------------------------------

    def list_wishlist_items(
        self,
        user_id: str,
        search: Optional[str] = None,
        category: Optional[str] = None,
        priority: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if search:
            clauses.append("(LOWER(name) LIKE ? OR LOWER(COALESCE(notes, '')) LIKE ?)")
            q = f"%{search.strip().lower()}%"
            params.extend([q, q])
        if category:
            clauses.append("category = ?")
            params.append(category)
        if priority:
            clauses.append("priority = ?")
            params.append(priority.upper())
        if status:
            clauses.append("status = ?")
            params.append(status.upper())

        sql = f"""
            SELECT * FROM piggy_wishlist_items
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE priority
                    WHEN 'ESSENTIAL' THEN 0
                    WHEN 'HIGH' THEN 1
                    WHEN 'MEDIUM' THEN 2
                    ELSE 3
                END ASC,
                created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_wishlist_item(
        self, user_id: str, item_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_wishlist_item(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        item_id = f"wish_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_wishlist_items (
                    id, user_id, name, description, product_url, image_url,
                    estimated_price, currency, decimal_places, category, priority,
                    desired_purchase_date, notes, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'INR', 2, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item_id,
                    user_id,
                    data["name"],
                    data.get("description"),
                    data.get("product_url"),
                    data.get("image_url"),
                    data["estimated_price"],
                    data.get("category", "Shopping"),
                    data.get("priority", "MEDIUM"),
                    data.get("desired_purchase_date"),
                    data.get("notes"),
                    data.get("status", "WISHLIST"),
                    now,
                    now,
                ),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ?", (item_id,)
            ).fetchone()
            return dict(row)

    def update_wishlist_item(
        self, user_id: str, item_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {
            "name",
            "description",
            "product_url",
            "image_url",
            "estimated_price",
            "category",
            "priority",
            "desired_purchase_date",
            "notes",
            "status",
        }
        fields = {k: v for k, v in updates.items() if k in allowed and v is not None}
        if not fields:
            return self.get_wishlist_item(user_id, item_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [item_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_wishlist_items SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
            row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def delete_wishlist_item(self, user_id: str, item_id: str) -> bool:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT status, linked_transaction_id FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            if not row:
                return False
            if row["status"] == "PURCHASED" or row["linked_transaction_id"]:
                raise ValueError("Cannot delete a purchased wishlist item with a linked transaction; archive or cancel it instead.")
            conn.execute(
                "DELETE FROM piggy_purchase_plans WHERE wishlist_item_id = ? AND user_id = ?",
                (item_id, user_id),
            )
            conn.execute(
                "DELETE FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            )
            conn.commit()
            return True

    def list_purchase_plans(
        self, user_id: str, status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = ["p.user_id = ?"]
        params: List[Any] = [user_id]
        if status:
            clauses.append("p.status = ?")
            params.append(status.upper())
        sql = f"""
            SELECT p.*, w.name AS item_name, w.category AS item_category
            FROM piggy_purchase_plans p
            LEFT JOIN piggy_wishlist_items w ON p.wishlist_item_id = w.id
            WHERE {' AND '.join(clauses)}
            ORDER BY p.created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_purchase_plan(
        self, user_id: str, plan_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                """
                SELECT p.*, w.name AS item_name, w.category AS item_category
                FROM piggy_purchase_plans p
                LEFT JOIN piggy_wishlist_items w ON p.wishlist_item_id = w.id
                WHERE p.id = ? AND p.user_id = ?
                """,
                (plan_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_purchase_plan(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        plan_id = f"plan_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_purchase_plans (
                    id, user_id, wishlist_item_id, target_amount, planned_date,
                    priority, linked_jar_id, notes, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
                """,
                (
                    plan_id,
                    user_id,
                    data["wishlist_item_id"],
                    data["target_amount"],
                    data.get("planned_date"),
                    data.get("priority", "MEDIUM"),
                    data.get("linked_jar_id"),
                    data.get("notes"),
                    now,
                    now,
                ),
            )
            conn.execute(
                "UPDATE piggy_wishlist_items SET status = 'PLANNED', updated_at = ? WHERE id = ? AND user_id = ? AND status = 'WISHLIST'",
                (now, data["wishlist_item_id"], user_id),
            )
            conn.commit()
        return self.get_purchase_plan(user_id, plan_id)  # type: ignore[return-value]

    def update_purchase_plan(
        self, user_id: str, plan_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {"target_amount", "planned_date", "priority", "linked_jar_id", "notes", "status"}
        fields = {k: v for k, v in updates.items() if k in allowed}
        if not fields:
            return self.get_purchase_plan(user_id, plan_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [plan_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_purchase_plans SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_purchase_plan(user_id, plan_id)

    def mark_purchase_completed(
        self,
        user_id: str,
        item_id: str,
        tx_id: str,
        actual_price: str,
        plan_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = _now_iso()
        with self._get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE;")
            item_row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            if not item_row:
                conn.rollback()
                raise LookupError("Wishlist item not found")
            if item_row["status"] == "PURCHASED" or item_row["linked_transaction_id"]:
                conn.rollback()
                raise ValueError("Wishlist item has already been purchased.")
            conn.execute(
                """
                UPDATE piggy_wishlist_items
                SET status = 'PURCHASED', actual_price = ?, linked_transaction_id = ?,
                    purchased_at = ?, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (actual_price, tx_id, now, now, item_id, user_id),
            )
            if plan_id:
                conn.execute(
                    """
                    UPDATE piggy_purchase_plans
                    SET status = 'COMPLETED', linked_transaction_id = ?,
                        completed_at = ?, updated_at = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (tx_id, now, now, plan_id, user_id),
                )
            else:
                conn.execute(
                    """
                    UPDATE piggy_purchase_plans
                    SET status = 'COMPLETED', linked_transaction_id = ?,
                        completed_at = ?, updated_at = ?
                    WHERE wishlist_item_id = ? AND user_id = ? AND status IN ('ACTIVE', 'PAUSED')
                    """,
                    (tx_id, now, now, item_id, user_id),
                )
            conn.commit()
        return self.get_wishlist_item(user_id, item_id)  # type: ignore[return-value]

    # ------------------------------------------------------------------
    # Feature 10: Challenges
    # ------------------------------------------------------------------

    def list_challenges(
        self, user_id: str, status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if status:
            clauses.append("status = ?")
            params.append(status.upper())
        sql = f"""
            SELECT * FROM piggy_challenges
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE status WHEN 'ACTIVE' THEN 0 WHEN 'PAUSED' THEN 1 ELSE 2 END ASC,
                end_date ASC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_challenge(
        self, user_id: str, challenge_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_challenges WHERE id = ? AND user_id = ?",
                (challenge_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_challenge(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        chal_id = f"chal_{uuid.uuid4().hex[:12]}"
        excl_json = _json.dumps(data.get("excluded_categories") or [])
        with self._get_connection() as conn:
            if data.get("template_key"):
                dup = conn.execute(
                    "SELECT id FROM piggy_challenges WHERE user_id = ? AND template_key = ? AND status IN ('ACTIVE', 'PAUSED')",
                    (user_id, data["template_key"]),
                ).fetchone()
                if dup:
                    raise ValueError("An active or paused challenge from this template already exists.")
            conn.execute(
                """
                INSERT INTO piggy_challenges (
                    id, user_id, template_key, title, description, challenge_type,
                    target_amount, category, excluded_categories_json, linked_jar_id,
                    linked_budget_plan_id, start_date, end_date, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
                """,
                (
                    chal_id,
                    user_id,
                    data.get("template_key"),
                    data["title"],
                    data.get("description"),
                    data["challenge_type"],
                    data.get("target_amount", "0.00"),
                    data.get("category"),
                    excl_json,
                    data.get("linked_jar_id"),
                    data.get("linked_budget_plan_id"),
                    data["start_date"],
                    data["end_date"],
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_challenge(user_id, chal_id)  # type: ignore[return-value]

    def update_challenge(
        self, user_id: str, challenge_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {
            "title",
            "description",
            "target_amount",
            "end_date",
            "status",
            "completed_at",
            "paused_at",
            "abandoned_at",
        }
        fields = {k: v for k, v in updates.items() if k in allowed}
        if not fields:
            return self.get_challenge(user_id, challenge_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [challenge_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_challenges SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_challenge(user_id, challenge_id)

    def upsert_challenge_milestone(
        self, user_id: str, challenge_id: str, milestone_pct: int
    ) -> None:
        now = _now_iso()
        ms_id = f"cms_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO piggy_challenge_milestones (
                    id, challenge_id, user_id, milestone_pct, achieved_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (ms_id, challenge_id, user_id, milestone_pct, now),
            )
            conn.commit()

    def list_challenge_milestones(
        self, user_id: str, challenge_id: str
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_challenge_milestones
                WHERE challenge_id = ? AND user_id = ?
                ORDER BY milestone_pct ASC
                """,
                (challenge_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Feature 11: Savings Streaks
    # ------------------------------------------------------------------

    def list_savings_streaks(
        self, user_id: str, status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if status:
            clauses.append("status = ?")
            params.append(status.upper())
        sql = f"""
            SELECT * FROM piggy_savings_streaks
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE status WHEN 'ACTIVE' THEN 0 WHEN 'PAUSED' THEN 1 ELSE 2 END ASC,
                created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_savings_streak(
        self, user_id: str, streak_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_savings_streaks WHERE id = ? AND user_id = ?",
                (streak_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_savings_streak(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        streak_id = f"strk_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_savings_streaks (
                    id, user_id, name, cadence, min_amount, start_date,
                    linked_jar_id, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
                """,
                (
                    streak_id,
                    user_id,
                    data["name"],
                    data["cadence"],
                    data["min_amount"],
                    data["start_date"],
                    data.get("linked_jar_id"),
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_savings_streak(user_id, streak_id)  # type: ignore[return-value]

    def update_savings_streak(
        self, user_id: str, streak_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {"name", "min_amount", "status", "paused_at", "ended_at"}
        fields = {k: v for k, v in updates.items() if k in allowed}
        if not fields:
            return self.get_savings_streak(user_id, streak_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [streak_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_savings_streaks SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_savings_streak(user_id, streak_id)

    def upsert_streak_milestone(
        self, user_id: str, streak_id: str, milestone_count: int
    ) -> None:
        now = _now_iso()
        ms_id = f"sms_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO piggy_savings_streak_milestones (
                    id, streak_id, user_id, milestone_count, achieved_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (ms_id, streak_id, user_id, milestone_count, now),
            )
            conn.commit()

    def list_streak_milestones(
        self, user_id: str, streak_id: str
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_savings_streak_milestones
                WHERE streak_id = ? AND user_id = ?
                ORDER BY milestone_count ASC
                """,
                (streak_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    def list_eligible_jar_contributions(
        self, user_id: str, linked_jar_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = [
            "user_id = ?",
            "activity_type = 'CONTRIBUTION'",
            "COALESCE(is_reversed, 0) = 0",
        ]
        params: List[Any] = [user_id]
        if linked_jar_id:
            clauses.append("jar_id = ?")
            params.append(linked_jar_id)
        sql = f"""
            SELECT id, jar_id, amount, created_at
            FROM piggy_jar_activities
            WHERE {' AND '.join(clauses)}
            ORDER BY created_at ASC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Feature 12: Financial Health Score
    # ------------------------------------------------------------------

    def upsert_health_snapshot(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        dims_json = _json.dumps(data["dimensions"])
        recs_json = _json.dumps(data["recommendations"])
        with self._get_connection() as conn:
            existing = conn.execute(
                """
                SELECT id FROM piggy_financial_health_snapshots
                WHERE user_id = ? AND period_label = ? AND formula_version = ?
                """,
                (user_id, data["period_label"], data["formula_version"]),
            ).fetchone()
            if existing:
                snap_id = existing["id"]
                conn.execute(
                    """
                    UPDATE piggy_financial_health_snapshots
                    SET overall_score = ?, band = ?, is_provisional = ?,
                        confidence_level = ?, data_coverage_pct = ?,
                        dimensions_json = ?, recommendations_json = ?, updated_at = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (
                        data["overall_score"],
                        data["band"],
                        1 if data["is_provisional"] else 0,
                        data["confidence_level"],
                        data["data_coverage_pct"],
                        dims_json,
                        recs_json,
                        now,
                        snap_id,
                        user_id,
                    ),
                )
            else:
                snap_id = f"fhs_{uuid.uuid4().hex[:12]}"
                conn.execute(
                    """
                    INSERT INTO piggy_financial_health_snapshots (
                        id, user_id, period_label, formula_version, overall_score,
                        band, is_provisional, confidence_level, data_coverage_pct,
                        dimensions_json, recommendations_json, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        snap_id,
                        user_id,
                        data["period_label"],
                        data["formula_version"],
                        data["overall_score"],
                        data["band"],
                        1 if data["is_provisional"] else 0,
                        data["confidence_level"],
                        data["data_coverage_pct"],
                        dims_json,
                        recs_json,
                        now,
                        now,
                    ),
                )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_financial_health_snapshots WHERE id = ?",
                (snap_id,),
            ).fetchone()
            return dict(row)

    def list_health_snapshots(
        self, user_id: str, limit: int = 12
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_financial_health_snapshots
                WHERE user_id = ?
                ORDER BY period_label DESC, created_at DESC
                LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Feature 13: What-if Simulator
    # ------------------------------------------------------------------

    def list_simulations(
        self, user_id: str, include_archived: bool = False
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        if not include_archived:
            clauses.append("is_archived = 0")
        sql = f"""
            SELECT * FROM piggy_simulations
            WHERE {' AND '.join(clauses)}
            ORDER BY created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, (user_id,)).fetchall()
            return [dict(r) for r in rows]

    def get_simulation(
        self, user_id: str, sim_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_simulations WHERE id = ? AND user_id = ?",
                (sim_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_simulation(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        sim_id = f"sim_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_simulations (
                    id, user_id, name, scenario_type, duration_months,
                    assumptions_json, results_json, baseline_date,
                    calculation_version, is_archived, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    sim_id,
                    user_id,
                    data["name"],
                    data["scenario_type"],
                    data["duration_months"],
                    _json.dumps(data["assumptions"]),
                    _json.dumps(data["results"]),
                    data["baseline_date"],
                    data["calculation_version"],
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_simulation(user_id, sim_id)  # type: ignore[return-value]

    def update_simulation(
        self, user_id: str, sim_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        import json as _json

        fields: Dict[str, Any] = {}
        if "name" in updates and updates["name"] is not None:
            fields["name"] = updates["name"]
        if "duration_months" in updates and updates["duration_months"] is not None:
            fields["duration_months"] = updates["duration_months"]
        if "assumptions" in updates and updates["assumptions"] is not None:
            fields["assumptions_json"] = _json.dumps(updates["assumptions"])
        if "results" in updates and updates["results"] is not None:
            fields["results_json"] = _json.dumps(updates["results"])
        if "is_archived" in updates and updates["is_archived"] is not None:
            fields["is_archived"] = 1 if updates["is_archived"] else 0
        if not fields:
            return self.get_simulation(user_id, sim_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [sim_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_simulations SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_simulation(user_id, sim_id)

    def delete_simulation(self, user_id: str, sim_id: str) -> bool:
        with self._get_connection() as conn:
            cur = conn.execute(
                "DELETE FROM piggy_simulations WHERE id = ? AND user_id = ?",
                (sim_id, user_id),
            )
            conn.commit()
            return cur.rowcount > 0

    # ------------------------------------------------------------------
    # Feature 15: Emergency Fund Tracker
    # ------------------------------------------------------------------

    def get_emergency_fund(self, user_id: str) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_emergency_funds WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            return dict(row) if row else None

    def upsert_emergency_fund(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        with self._get_connection() as conn:
            existing = conn.execute(
                "SELECT id FROM piggy_emergency_funds WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE piggy_emergency_funds
                    SET name = ?, target_coverage_months = ?, monthly_essential_expenses = ?,
                        target_amount = ?, linked_jar_id = ?, monthly_contribution_target = ?,
                        status = ?, updated_at = ?
                    WHERE user_id = ?
                    """,
                    (
                        data["name"],
                        data["target_coverage_months"],
                        data["monthly_essential_expenses"],
                        data["target_amount"],
                        data.get("linked_jar_id"),
                        data.get("monthly_contribution_target"),
                        data.get("status", "ACTIVE"),
                        now,
                        user_id,
                    ),
                )
            else:
                ef_id = f"ef_{uuid.uuid4().hex[:12]}"
                conn.execute(
                    """
                    INSERT INTO piggy_emergency_funds (
                        id, user_id, name, target_coverage_months, monthly_essential_expenses,
                        target_amount, protected_balance, linked_jar_id,
                        monthly_contribution_target, status, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, '0.00', ?, ?, ?, ?, ?)
                    """,
                    (
                        ef_id,
                        user_id,
                        data["name"],
                        data["target_coverage_months"],
                        data["monthly_essential_expenses"],
                        data["target_amount"],
                        data.get("linked_jar_id"),
                        data.get("monthly_contribution_target"),
                        data.get("status", "ACTIVE"),
                        now,
                        now,
                    ),
                )
            conn.commit()
        return self.get_emergency_fund(user_id)  # type: ignore[return-value]

    def record_emergency_fund_activity(
        self,
        user_id: str,
        fund_id: str,
        activity_type: str,
        amount: str,
        activity_date: str,
        reason: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Dict[str, Any]:
        from decimal import Decimal

        now = _now_iso()
        act_id = f"efa_{uuid.uuid4().hex[:12]}"
        amt_d = Decimal(amount)
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            f_row = conn.execute(
                "SELECT protected_balance FROM piggy_emergency_funds WHERE id = ? AND user_id = ?",
                (fund_id, user_id),
            ).fetchone()
            if not f_row:
                conn.rollback()
                raise LookupError("Emergency fund not found")
            cur_bal = Decimal(f_row["protected_balance"])
            if activity_type == "WITHDRAWAL":
                if amt_d > cur_bal:
                    conn.rollback()
                    raise ValueError("Withdrawal amount exceeds protected emergency fund balance.")
                new_bal = cur_bal - amt_d
            else:
                new_bal = cur_bal + amt_d

            conn.execute(
                "UPDATE piggy_emergency_funds SET protected_balance = ?, updated_at = ? WHERE id = ? AND user_id = ?",
                (f"{new_bal.quantize(Decimal('0.01')):.2f}", now, fund_id, user_id),
            )
            conn.execute(
                """
                INSERT INTO piggy_emergency_fund_activities (
                    id, fund_id, user_id, activity_type, amount, reason, notes,
                    activity_date, is_reversed, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
                """,
                (act_id, fund_id, user_id, activity_type, amount, reason, notes, activity_date, now),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_emergency_fund_activities WHERE id = ?",
                (act_id,),
            ).fetchone()
            return dict(row)
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Feature 16: Financial Journal
    # ------------------------------------------------------------------

    def list_journal_entries(
        self,
        user_id: str,
        search: Optional[str] = None,
        entry_type: Optional[str] = None,
        tag: Optional[str] = None,
        include_archived: bool = False,
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if not include_archived:
            clauses.append("is_archived = 0")
        if search:
            clauses.append("(LOWER(title) LIKE ? OR LOWER(body) LIKE ?)")
            q = f"%{search.strip().lower()}%"
            params.extend([q, q])
        if entry_type:
            clauses.append("entry_type = ?")
            params.append(entry_type.upper())
        if tag:
            clauses.append("LOWER(tags_json) LIKE ?")
            params.append(f'%"{tag.strip().lower()}"%')

        sql = f"""
            SELECT * FROM piggy_journal_entries
            WHERE {' AND '.join(clauses)}
            ORDER BY entry_date DESC, created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_journal_entry(
        self, user_id: str, entry_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_journal_entry(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        entry_id = f"jrn_{uuid.uuid4().hex[:12]}"
        tags_json = _json.dumps(data.get("tags") or [])
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_journal_entries (
                    id, user_id, title, body, entry_type, entry_date, tags_json,
                    mood, amount, category, linked_record_type, linked_record_id,
                    is_archived, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    entry_id,
                    user_id,
                    data["title"],
                    data["body"],
                    data["entry_type"],
                    data["entry_date"],
                    tags_json,
                    data.get("mood"),
                    data.get("amount"),
                    data.get("category"),
                    data.get("linked_record_type"),
                    data.get("linked_record_id"),
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_journal_entry(user_id, entry_id)  # type: ignore[return-value]

    def update_journal_entry(
        self, user_id: str, entry_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        import json as _json

        fields: Dict[str, Any] = {}
        for k in ("title", "body", "entry_type", "entry_date", "mood", "amount", "category"):
            if k in updates and updates[k] is not None:
                fields[k] = updates[k]
        if "tags" in updates and updates["tags"] is not None:
            fields["tags_json"] = _json.dumps(updates["tags"])
        if "is_archived" in updates and updates["is_archived"] is not None:
            fields["is_archived"] = 1 if updates["is_archived"] else 0
        if not fields:
            return self.get_journal_entry(user_id, entry_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [entry_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_journal_entries SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_journal_entry(user_id, entry_id)

    def delete_journal_entry(self, user_id: str, entry_id: str) -> bool:
        with self._get_connection() as conn:
            cur = conn.execute(
                "DELETE FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            )
            conn.commit()
            return cur.rowcount > 0

    def list_emergency_fund_activities(
        self, user_id: str, fund_id: str
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_emergency_fund_activities
                WHERE fund_id = ? AND user_id = ?
                ORDER BY created_at DESC
                """,
                (fund_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    def reverse_emergency_fund_activity(
        self, user_id: str, fund_id: str, act_id: str
    ) -> Dict[str, Any]:
        from decimal import Decimal

        now = _now_iso()
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            act = conn.execute(
                "SELECT * FROM piggy_emergency_fund_activities WHERE id = ? AND fund_id = ? AND user_id = ?",
                (act_id, fund_id, user_id),
            ).fetchone()
            if not act:
                conn.rollback()
                raise LookupError("Activity not found")
            if act["is_reversed"]:
                conn.rollback()
                raise ValueError("Activity has already been reversed.")
            f_row = conn.execute(
                "SELECT protected_balance FROM piggy_emergency_funds WHERE id = ? AND user_id = ?",
                (fund_id, user_id),
            ).fetchone()
            cur_bal = Decimal(f_row["protected_balance"])
            amt_d = Decimal(act["amount"])
            if act["activity_type"] == "CONTRIBUTION":
                if amt_d > cur_bal:
                    conn.rollback()
                    raise ValueError("Cannot reverse contribution: insufficient balance.")
                new_bal = cur_bal - amt_d
            else:
                new_bal = cur_bal + amt_d

            conn.execute(
                "UPDATE piggy_emergency_funds SET protected_balance = ?, updated_at = ? WHERE id = ? AND user_id = ?",
                (f"{new_bal.quantize(Decimal('0.01')):.2f}", now, fund_id, user_id),
            )
            conn.execute(
                "UPDATE piggy_emergency_fund_activities SET is_reversed = 1, reversed_at = ? WHERE id = ?",
                (now, act_id),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_emergency_fund_activities WHERE id = ?",
                (act_id,),
            ).fetchone()
            return dict(row)
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Feature 16: Financial Journal
    # ------------------------------------------------------------------

    def list_journal_entries(
        self,
        user_id: str,
        search: Optional[str] = None,
        entry_type: Optional[str] = None,
        tag: Optional[str] = None,
        include_archived: bool = False,
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if not include_archived:
            clauses.append("is_archived = 0")
        if search:
            clauses.append("(LOWER(title) LIKE ? OR LOWER(body) LIKE ?)")
            q = f"%{search.strip().lower()}%"
            params.extend([q, q])
        if entry_type:
            clauses.append("entry_type = ?")
            params.append(entry_type.upper())
        if tag:
            clauses.append("LOWER(tags_json) LIKE ?")
            params.append(f'%"{tag.strip().lower()}"%')

        sql = f"""
            SELECT * FROM piggy_journal_entries
            WHERE {' AND '.join(clauses)}
            ORDER BY entry_date DESC, created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_journal_entry(
        self, user_id: str, entry_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_journal_entry(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        entry_id = f"jrn_{uuid.uuid4().hex[:12]}"
        tags_json = _json.dumps(data.get("tags") or [])
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_journal_entries (
                    id, user_id, title, body, entry_type, entry_date, tags_json,
                    mood, amount, category, linked_record_type, linked_record_id,
                    is_archived, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    entry_id,
                    user_id,
                    data["title"],
                    data["body"],
                    data["entry_type"],
                    data["entry_date"],
                    tags_json,
                    data.get("mood"),
                    data.get("amount"),
                    data.get("category"),
                    data.get("linked_record_type"),
                    data.get("linked_record_id"),
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_journal_entry(user_id, entry_id)  # type: ignore[return-value]

    def update_journal_entry(
        self, user_id: str, entry_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        import json as _json

        fields: Dict[str, Any] = {}
        for k in ("title", "body", "entry_type", "entry_date", "mood", "amount", "category"):
            if k in updates and updates[k] is not None:
                fields[k] = updates[k]
        if "tags" in updates and updates["tags"] is not None:
            fields["tags_json"] = _json.dumps(updates["tags"])
        if "is_archived" in updates and updates["is_archived"] is not None:
            fields["is_archived"] = 1 if updates["is_archived"] else 0
        if not fields:
            return self.get_journal_entry(user_id, entry_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [entry_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_journal_entries SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_journal_entry(user_id, entry_id)

    def delete_journal_entry(self, user_id: str, entry_id: str) -> bool:
        with self._get_connection() as conn:
            cur = conn.execute(
                "DELETE FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            )
            conn.commit()
            return cur.rowcount > 0

    def upsert_intelligence_insights(
        self, user_id: str, insights: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        import json as _json

        now = _now_iso()
        with self._get_connection() as conn:
            for item in insights:
                dedup_key = item["dedup_key"]
                existing = conn.execute(
                    "SELECT id, status FROM piggy_intelligence_insights WHERE user_id = ? AND dedup_key = ?",
                    (user_id, dedup_key),
                ).fetchone()
                metrics_json = _json.dumps(item.get("supporting_metrics", {}))
                if existing:
                    if existing["status"] == "DISMISSED":
                        continue
                    conn.execute(
                        """
                        UPDATE piggy_intelligence_insights
                        SET insight_type = ?, category = ?, severity = ?, title = ?,
                            description = ?, supporting_metrics_json = ?, recommendation = ?,
                            period_label = ?, confidence = ?, updated_at = ?
                        WHERE id = ? AND user_id = ?
                        """,
                        (
                            item["insight_type"],
                            item["category"],
                            item["severity"],
                            item["title"],
                            item["description"],
                            metrics_json,
                            item["recommendation"],
                            item["period_label"],
                            item.get("confidence", "HIGH"),
                            now,
                            existing["id"],
                            user_id,
                        ),
                    )
                else:
                    ins_id = f"intel_{uuid.uuid4().hex[:12]}"
                    conn.execute(
                        """
                        INSERT INTO piggy_intelligence_insights (
                            id, user_id, dedup_key, insight_type, category, severity,
                            title, description, supporting_metrics_json, recommendation,
                            period_label, confidence, status, is_read, created_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE', 0, ?, ?)
                        """,
                        (
                            ins_id,
                            user_id,
                            dedup_key,
                            item["insight_type"],
                            item["category"],
                            item["severity"],
                            item["title"],
                            item["description"],
                            metrics_json,
                            item["recommendation"],
                            item["period_label"],
                            item.get("confidence", "HIGH"),
                            now,
                            now,
                        ),
                    )
            conn.commit()
        return self.list_intelligence_insights(user_id, include_dismissed=False)

    def dismiss_intelligence_insight(
        self, user_id: str, insight_id: str
    ) -> Optional[Dict[str, Any]]:
        now = _now_iso()
        with self._get_connection() as conn:
            cur = conn.execute(
                """
                UPDATE piggy_intelligence_insights
                SET status = 'DISMISSED', dismissed_at = ?, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (now, now, insight_id, user_id),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
            row = conn.execute(
                "SELECT * FROM piggy_intelligence_insights WHERE id = ? AND user_id = ?",
                (insight_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    # ------------------------------------------------------------------
    # Feature 09: Wishlist & Purchase Planner
    # ------------------------------------------------------------------

    def list_wishlist_items(
        self,
        user_id: str,
        search: Optional[str] = None,
        category: Optional[str] = None,
        priority: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if search:
            clauses.append("(LOWER(name) LIKE ? OR LOWER(COALESCE(notes, '')) LIKE ?)")
            q = f"%{search.strip().lower()}%"
            params.extend([q, q])
        if category:
            clauses.append("category = ?")
            params.append(category)
        if priority:
            clauses.append("priority = ?")
            params.append(priority.upper())
        if status:
            clauses.append("status = ?")
            params.append(status.upper())

        sql = f"""
            SELECT * FROM piggy_wishlist_items
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE priority
                    WHEN 'ESSENTIAL' THEN 0
                    WHEN 'HIGH' THEN 1
                    WHEN 'MEDIUM' THEN 2
                    ELSE 3
                END ASC,
                created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_wishlist_item(
        self, user_id: str, item_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_wishlist_item(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        item_id = f"wish_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_wishlist_items (
                    id, user_id, name, description, product_url, image_url,
                    estimated_price, currency, decimal_places, category, priority,
                    desired_purchase_date, notes, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'INR', 2, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item_id,
                    user_id,
                    data["name"],
                    data.get("description"),
                    data.get("product_url"),
                    data.get("image_url"),
                    data["estimated_price"],
                    data.get("category", "Shopping"),
                    data.get("priority", "MEDIUM"),
                    data.get("desired_purchase_date"),
                    data.get("notes"),
                    data.get("status", "WISHLIST"),
                    now,
                    now,
                ),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ?", (item_id,)
            ).fetchone()
            return dict(row)

    def update_wishlist_item(
        self, user_id: str, item_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {
            "name",
            "description",
            "product_url",
            "image_url",
            "estimated_price",
            "category",
            "priority",
            "desired_purchase_date",
            "notes",
            "status",
        }
        fields = {k: v for k, v in updates.items() if k in allowed and v is not None}
        if not fields:
            return self.get_wishlist_item(user_id, item_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [item_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_wishlist_items SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
            row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def delete_wishlist_item(self, user_id: str, item_id: str) -> bool:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT status, linked_transaction_id FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            if not row:
                return False
            if row["status"] == "PURCHASED" or row["linked_transaction_id"]:
                raise ValueError("Cannot delete a purchased wishlist item with a linked transaction; archive or cancel it instead.")
            conn.execute(
                "DELETE FROM piggy_purchase_plans WHERE wishlist_item_id = ? AND user_id = ?",
                (item_id, user_id),
            )
            conn.execute(
                "DELETE FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            )
            conn.commit()
            return True

    def list_purchase_plans(
        self, user_id: str, status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = ["p.user_id = ?"]
        params: List[Any] = [user_id]
        if status:
            clauses.append("p.status = ?")
            params.append(status.upper())
        sql = f"""
            SELECT p.*, w.name AS item_name, w.category AS item_category
            FROM piggy_purchase_plans p
            LEFT JOIN piggy_wishlist_items w ON p.wishlist_item_id = w.id
            WHERE {' AND '.join(clauses)}
            ORDER BY p.created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_purchase_plan(
        self, user_id: str, plan_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                """
                SELECT p.*, w.name AS item_name, w.category AS item_category
                FROM piggy_purchase_plans p
                LEFT JOIN piggy_wishlist_items w ON p.wishlist_item_id = w.id
                WHERE p.id = ? AND p.user_id = ?
                """,
                (plan_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_purchase_plan(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        plan_id = f"plan_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_purchase_plans (
                    id, user_id, wishlist_item_id, target_amount, planned_date,
                    priority, linked_jar_id, notes, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
                """,
                (
                    plan_id,
                    user_id,
                    data["wishlist_item_id"],
                    data["target_amount"],
                    data.get("planned_date"),
                    data.get("priority", "MEDIUM"),
                    data.get("linked_jar_id"),
                    data.get("notes"),
                    now,
                    now,
                ),
            )
            conn.execute(
                "UPDATE piggy_wishlist_items SET status = 'PLANNED', updated_at = ? WHERE id = ? AND user_id = ? AND status = 'WISHLIST'",
                (now, data["wishlist_item_id"], user_id),
            )
            conn.commit()
        return self.get_purchase_plan(user_id, plan_id)  # type: ignore[return-value]

    def update_purchase_plan(
        self, user_id: str, plan_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {"target_amount", "planned_date", "priority", "linked_jar_id", "notes", "status"}
        fields = {k: v for k, v in updates.items() if k in allowed}
        if not fields:
            return self.get_purchase_plan(user_id, plan_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [plan_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_purchase_plans SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_purchase_plan(user_id, plan_id)

    def mark_purchase_completed(
        self,
        user_id: str,
        item_id: str,
        tx_id: str,
        actual_price: str,
        plan_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = _now_iso()
        with self._get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE;")
            item_row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            if not item_row:
                conn.rollback()
                raise LookupError("Wishlist item not found")
            if item_row["status"] == "PURCHASED" or item_row["linked_transaction_id"]:
                conn.rollback()
                raise ValueError("Wishlist item has already been purchased.")
            conn.execute(
                """
                UPDATE piggy_wishlist_items
                SET status = 'PURCHASED', actual_price = ?, linked_transaction_id = ?,
                    purchased_at = ?, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (actual_price, tx_id, now, now, item_id, user_id),
            )
            if plan_id:
                conn.execute(
                    """
                    UPDATE piggy_purchase_plans
                    SET status = 'COMPLETED', linked_transaction_id = ?,
                        completed_at = ?, updated_at = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (tx_id, now, now, plan_id, user_id),
                )
            else:
                conn.execute(
                    """
                    UPDATE piggy_purchase_plans
                    SET status = 'COMPLETED', linked_transaction_id = ?,
                        completed_at = ?, updated_at = ?
                    WHERE wishlist_item_id = ? AND user_id = ? AND status IN ('ACTIVE', 'PAUSED')
                    """,
                    (tx_id, now, now, item_id, user_id),
                )
            conn.commit()
        return self.get_wishlist_item(user_id, item_id)  # type: ignore[return-value]

    # ------------------------------------------------------------------
    # Feature 10: Challenges
    # ------------------------------------------------------------------

    def list_challenges(
        self, user_id: str, status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if status:
            clauses.append("status = ?")
            params.append(status.upper())
        sql = f"""
            SELECT * FROM piggy_challenges
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE status WHEN 'ACTIVE' THEN 0 WHEN 'PAUSED' THEN 1 ELSE 2 END ASC,
                end_date ASC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_challenge(
        self, user_id: str, challenge_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_challenges WHERE id = ? AND user_id = ?",
                (challenge_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_challenge(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        chal_id = f"chal_{uuid.uuid4().hex[:12]}"
        excl_json = _json.dumps(data.get("excluded_categories") or [])
        with self._get_connection() as conn:
            if data.get("template_key"):
                dup = conn.execute(
                    "SELECT id FROM piggy_challenges WHERE user_id = ? AND template_key = ? AND status IN ('ACTIVE', 'PAUSED')",
                    (user_id, data["template_key"]),
                ).fetchone()
                if dup:
                    raise ValueError("An active or paused challenge from this template already exists.")
            conn.execute(
                """
                INSERT INTO piggy_challenges (
                    id, user_id, template_key, title, description, challenge_type,
                    target_amount, category, excluded_categories_json, linked_jar_id,
                    linked_budget_plan_id, start_date, end_date, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
                """,
                (
                    chal_id,
                    user_id,
                    data.get("template_key"),
                    data["title"],
                    data.get("description"),
                    data["challenge_type"],
                    data.get("target_amount", "0.00"),
                    data.get("category"),
                    excl_json,
                    data.get("linked_jar_id"),
                    data.get("linked_budget_plan_id"),
                    data["start_date"],
                    data["end_date"],
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_challenge(user_id, chal_id)  # type: ignore[return-value]

    def update_challenge(
        self, user_id: str, challenge_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {
            "title",
            "description",
            "target_amount",
            "end_date",
            "status",
            "completed_at",
            "paused_at",
            "abandoned_at",
        }
        fields = {k: v for k, v in updates.items() if k in allowed}
        if not fields:
            return self.get_challenge(user_id, challenge_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [challenge_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_challenges SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_challenge(user_id, challenge_id)

    def upsert_challenge_milestone(
        self, user_id: str, challenge_id: str, milestone_pct: int
    ) -> None:
        now = _now_iso()
        ms_id = f"cms_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO piggy_challenge_milestones (
                    id, challenge_id, user_id, milestone_pct, achieved_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (ms_id, challenge_id, user_id, milestone_pct, now),
            )
            conn.commit()

    def list_challenge_milestones(
        self, user_id: str, challenge_id: str
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_challenge_milestones
                WHERE challenge_id = ? AND user_id = ?
                ORDER BY milestone_pct ASC
                """,
                (challenge_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Feature 11: Savings Streaks
    # ------------------------------------------------------------------

    def list_savings_streaks(
        self, user_id: str, status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if status:
            clauses.append("status = ?")
            params.append(status.upper())
        sql = f"""
            SELECT * FROM piggy_savings_streaks
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE status WHEN 'ACTIVE' THEN 0 WHEN 'PAUSED' THEN 1 ELSE 2 END ASC,
                created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_savings_streak(
        self, user_id: str, streak_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_savings_streaks WHERE id = ? AND user_id = ?",
                (streak_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_savings_streak(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        streak_id = f"strk_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_savings_streaks (
                    id, user_id, name, cadence, min_amount, start_date,
                    linked_jar_id, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
                """,
                (
                    streak_id,
                    user_id,
                    data["name"],
                    data["cadence"],
                    data["min_amount"],
                    data["start_date"],
                    data.get("linked_jar_id"),
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_savings_streak(user_id, streak_id)  # type: ignore[return-value]

    def update_savings_streak(
        self, user_id: str, streak_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {"name", "min_amount", "status", "paused_at", "ended_at"}
        fields = {k: v for k, v in updates.items() if k in allowed}
        if not fields:
            return self.get_savings_streak(user_id, streak_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [streak_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_savings_streaks SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_savings_streak(user_id, streak_id)

    def upsert_streak_milestone(
        self, user_id: str, streak_id: str, milestone_count: int
    ) -> None:
        now = _now_iso()
        ms_id = f"sms_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO piggy_savings_streak_milestones (
                    id, streak_id, user_id, milestone_count, achieved_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (ms_id, streak_id, user_id, milestone_count, now),
            )
            conn.commit()

    def list_streak_milestones(
        self, user_id: str, streak_id: str
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_savings_streak_milestones
                WHERE streak_id = ? AND user_id = ?
                ORDER BY milestone_count ASC
                """,
                (streak_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    def list_eligible_jar_contributions(
        self, user_id: str, linked_jar_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = [
            "user_id = ?",
            "activity_type = 'CONTRIBUTION'",
            "COALESCE(is_reversed, 0) = 0",
        ]
        params: List[Any] = [user_id]
        if linked_jar_id:
            clauses.append("jar_id = ?")
            params.append(linked_jar_id)
        sql = f"""
            SELECT id, jar_id, amount, created_at
            FROM piggy_jar_activities
            WHERE {' AND '.join(clauses)}
            ORDER BY created_at ASC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Feature 12: Financial Health Score
    # ------------------------------------------------------------------

    def upsert_health_snapshot(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        dims_json = _json.dumps(data["dimensions"])
        recs_json = _json.dumps(data["recommendations"])
        with self._get_connection() as conn:
            existing = conn.execute(
                """
                SELECT id FROM piggy_financial_health_snapshots
                WHERE user_id = ? AND period_label = ? AND formula_version = ?
                """,
                (user_id, data["period_label"], data["formula_version"]),
            ).fetchone()
            if existing:
                snap_id = existing["id"]
                conn.execute(
                    """
                    UPDATE piggy_financial_health_snapshots
                    SET overall_score = ?, band = ?, is_provisional = ?,
                        confidence_level = ?, data_coverage_pct = ?,
                        dimensions_json = ?, recommendations_json = ?, updated_at = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (
                        data["overall_score"],
                        data["band"],
                        1 if data["is_provisional"] else 0,
                        data["confidence_level"],
                        data["data_coverage_pct"],
                        dims_json,
                        recs_json,
                        now,
                        snap_id,
                        user_id,
                    ),
                )
            else:
                snap_id = f"fhs_{uuid.uuid4().hex[:12]}"
                conn.execute(
                    """
                    INSERT INTO piggy_financial_health_snapshots (
                        id, user_id, period_label, formula_version, overall_score,
                        band, is_provisional, confidence_level, data_coverage_pct,
                        dimensions_json, recommendations_json, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        snap_id,
                        user_id,
                        data["period_label"],
                        data["formula_version"],
                        data["overall_score"],
                        data["band"],
                        1 if data["is_provisional"] else 0,
                        data["confidence_level"],
                        data["data_coverage_pct"],
                        dims_json,
                        recs_json,
                        now,
                        now,
                    ),
                )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_financial_health_snapshots WHERE id = ?",
                (snap_id,),
            ).fetchone()
            return dict(row)

    def list_health_snapshots(
        self, user_id: str, limit: int = 12
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_financial_health_snapshots
                WHERE user_id = ?
                ORDER BY period_label DESC, created_at DESC
                LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Feature 13: What-if Simulator
    # ------------------------------------------------------------------

    def list_simulations(
        self, user_id: str, include_archived: bool = False
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        if not include_archived:
            clauses.append("is_archived = 0")
        sql = f"""
            SELECT * FROM piggy_simulations
            WHERE {' AND '.join(clauses)}
            ORDER BY created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, (user_id,)).fetchall()
            return [dict(r) for r in rows]

    def get_simulation(
        self, user_id: str, sim_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_simulations WHERE id = ? AND user_id = ?",
                (sim_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_simulation(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        sim_id = f"sim_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_simulations (
                    id, user_id, name, scenario_type, duration_months,
                    assumptions_json, results_json, baseline_date,
                    calculation_version, is_archived, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    sim_id,
                    user_id,
                    data["name"],
                    data["scenario_type"],
                    data["duration_months"],
                    _json.dumps(data["assumptions"]),
                    _json.dumps(data["results"]),
                    data["baseline_date"],
                    data["calculation_version"],
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_simulation(user_id, sim_id)  # type: ignore[return-value]

    def update_simulation(
        self, user_id: str, sim_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        import json as _json

        fields: Dict[str, Any] = {}
        if "name" in updates and updates["name"] is not None:
            fields["name"] = updates["name"]
        if "duration_months" in updates and updates["duration_months"] is not None:
            fields["duration_months"] = updates["duration_months"]
        if "assumptions" in updates and updates["assumptions"] is not None:
            fields["assumptions_json"] = _json.dumps(updates["assumptions"])
        if "results" in updates and updates["results"] is not None:
            fields["results_json"] = _json.dumps(updates["results"])
        if "is_archived" in updates and updates["is_archived"] is not None:
            fields["is_archived"] = 1 if updates["is_archived"] else 0
        if not fields:
            return self.get_simulation(user_id, sim_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [sim_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_simulations SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_simulation(user_id, sim_id)

    def delete_simulation(self, user_id: str, sim_id: str) -> bool:
        with self._get_connection() as conn:
            cur = conn.execute(
                "DELETE FROM piggy_simulations WHERE id = ? AND user_id = ?",
                (sim_id, user_id),
            )
            conn.commit()
            return cur.rowcount > 0

    # ------------------------------------------------------------------
    # Feature 15: Emergency Fund Tracker
    # ------------------------------------------------------------------

    def get_emergency_fund(self, user_id: str) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_emergency_funds WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            return dict(row) if row else None

    def upsert_emergency_fund(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        with self._get_connection() as conn:
            existing = conn.execute(
                "SELECT id FROM piggy_emergency_funds WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE piggy_emergency_funds
                    SET name = ?, target_coverage_months = ?, monthly_essential_expenses = ?,
                        target_amount = ?, linked_jar_id = ?, monthly_contribution_target = ?,
                        status = ?, updated_at = ?
                    WHERE user_id = ?
                    """,
                    (
                        data["name"],
                        data["target_coverage_months"],
                        data["monthly_essential_expenses"],
                        data["target_amount"],
                        data.get("linked_jar_id"),
                        data.get("monthly_contribution_target"),
                        data.get("status", "ACTIVE"),
                        now,
                        user_id,
                    ),
                )
            else:
                ef_id = f"ef_{uuid.uuid4().hex[:12]}"
                conn.execute(
                    """
                    INSERT INTO piggy_emergency_funds (
                        id, user_id, name, target_coverage_months, monthly_essential_expenses,
                        target_amount, protected_balance, linked_jar_id,
                        monthly_contribution_target, status, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, '0.00', ?, ?, ?, ?, ?)
                    """,
                    (
                        ef_id,
                        user_id,
                        data["name"],
                        data["target_coverage_months"],
                        data["monthly_essential_expenses"],
                        data["target_amount"],
                        data.get("linked_jar_id"),
                        data.get("monthly_contribution_target"),
                        data.get("status", "ACTIVE"),
                        now,
                        now,
                    ),
                )
            conn.commit()
        return self.get_emergency_fund(user_id)  # type: ignore[return-value]

    def record_emergency_fund_activity(
        self,
        user_id: str,
        fund_id: str,
        activity_type: str,
        amount: str,
        activity_date: str,
        reason: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Dict[str, Any]:
        from decimal import Decimal

        now = _now_iso()
        act_id = f"efa_{uuid.uuid4().hex[:12]}"
        amt_d = Decimal(amount)
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            f_row = conn.execute(
                "SELECT protected_balance FROM piggy_emergency_funds WHERE id = ? AND user_id = ?",
                (fund_id, user_id),
            ).fetchone()
            if not f_row:
                conn.rollback()
                raise LookupError("Emergency fund not found")
            cur_bal = Decimal(f_row["protected_balance"])
            if activity_type == "WITHDRAWAL":
                if amt_d > cur_bal:
                    conn.rollback()
                    raise ValueError("Withdrawal amount exceeds protected emergency fund balance.")
                new_bal = cur_bal - amt_d
            else:
                new_bal = cur_bal + amt_d

            conn.execute(
                "UPDATE piggy_emergency_funds SET protected_balance = ?, updated_at = ? WHERE id = ? AND user_id = ?",
                (f"{new_bal.quantize(Decimal('0.01')):.2f}", now, fund_id, user_id),
            )
            conn.execute(
                """
                INSERT INTO piggy_emergency_fund_activities (
                    id, fund_id, user_id, activity_type, amount, reason, notes,
                    activity_date, is_reversed, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
                """,
                (act_id, fund_id, user_id, activity_type, amount, reason, notes, activity_date, now),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_emergency_fund_activities WHERE id = ?",
                (act_id,),
            ).fetchone()
            return dict(row)
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Feature 16: Financial Journal
    # ------------------------------------------------------------------

    def list_journal_entries(
        self,
        user_id: str,
        search: Optional[str] = None,
        entry_type: Optional[str] = None,
        tag: Optional[str] = None,
        include_archived: bool = False,
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if not include_archived:
            clauses.append("is_archived = 0")
        if search:
            clauses.append("(LOWER(title) LIKE ? OR LOWER(body) LIKE ?)")
            q = f"%{search.strip().lower()}%"
            params.extend([q, q])
        if entry_type:
            clauses.append("entry_type = ?")
            params.append(entry_type.upper())
        if tag:
            clauses.append("LOWER(tags_json) LIKE ?")
            params.append(f'%"{tag.strip().lower()}"%')

        sql = f"""
            SELECT * FROM piggy_journal_entries
            WHERE {' AND '.join(clauses)}
            ORDER BY entry_date DESC, created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_journal_entry(
        self, user_id: str, entry_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_journal_entry(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        entry_id = f"jrn_{uuid.uuid4().hex[:12]}"
        tags_json = _json.dumps(data.get("tags") or [])
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_journal_entries (
                    id, user_id, title, body, entry_type, entry_date, tags_json,
                    mood, amount, category, linked_record_type, linked_record_id,
                    is_archived, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    entry_id,
                    user_id,
                    data["title"],
                    data["body"],
                    data["entry_type"],
                    data["entry_date"],
                    tags_json,
                    data.get("mood"),
                    data.get("amount"),
                    data.get("category"),
                    data.get("linked_record_type"),
                    data.get("linked_record_id"),
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_journal_entry(user_id, entry_id)  # type: ignore[return-value]

    def update_journal_entry(
        self, user_id: str, entry_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        import json as _json

        fields: Dict[str, Any] = {}
        for k in ("title", "body", "entry_type", "entry_date", "mood", "amount", "category"):
            if k in updates and updates[k] is not None:
                fields[k] = updates[k]
        if "tags" in updates and updates["tags"] is not None:
            fields["tags_json"] = _json.dumps(updates["tags"])
        if "is_archived" in updates and updates["is_archived"] is not None:
            fields["is_archived"] = 1 if updates["is_archived"] else 0
        if not fields:
            return self.get_journal_entry(user_id, entry_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [entry_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_journal_entries SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_journal_entry(user_id, entry_id)

    def delete_journal_entry(self, user_id: str, entry_id: str) -> bool:
        with self._get_connection() as conn:
            cur = conn.execute(
                "DELETE FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            )
            conn.commit()
            return cur.rowcount > 0

    def list_emergency_fund_activities(
        self, user_id: str, fund_id: str
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_emergency_fund_activities
                WHERE fund_id = ? AND user_id = ?
                ORDER BY created_at DESC
                """,
                (fund_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    def reverse_emergency_fund_activity(
        self, user_id: str, fund_id: str, act_id: str
    ) -> Dict[str, Any]:
        from decimal import Decimal

        now = _now_iso()
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            act = conn.execute(
                "SELECT * FROM piggy_emergency_fund_activities WHERE id = ? AND fund_id = ? AND user_id = ?",
                (act_id, fund_id, user_id),
            ).fetchone()
            if not act:
                conn.rollback()
                raise LookupError("Activity not found")
            if act["is_reversed"]:
                conn.rollback()
                raise ValueError("Activity has already been reversed.")
            f_row = conn.execute(
                "SELECT protected_balance FROM piggy_emergency_funds WHERE id = ? AND user_id = ?",
                (fund_id, user_id),
            ).fetchone()
            cur_bal = Decimal(f_row["protected_balance"])
            amt_d = Decimal(act["amount"])
            if act["activity_type"] == "CONTRIBUTION":
                if amt_d > cur_bal:
                    conn.rollback()
                    raise ValueError("Cannot reverse contribution: insufficient balance.")
                new_bal = cur_bal - amt_d
            else:
                new_bal = cur_bal + amt_d

            conn.execute(
                "UPDATE piggy_emergency_funds SET protected_balance = ?, updated_at = ? WHERE id = ? AND user_id = ?",
                (f"{new_bal.quantize(Decimal('0.01')):.2f}", now, fund_id, user_id),
            )
            conn.execute(
                "UPDATE piggy_emergency_fund_activities SET is_reversed = 1, reversed_at = ? WHERE id = ?",
                (now, act_id),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_emergency_fund_activities WHERE id = ?",
                (act_id,),
            ).fetchone()
            return dict(row)
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Feature 16: Financial Journal
    # ------------------------------------------------------------------

    def list_journal_entries(
        self,
        user_id: str,
        search: Optional[str] = None,
        entry_type: Optional[str] = None,
        tag: Optional[str] = None,
        include_archived: bool = False,
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if not include_archived:
            clauses.append("is_archived = 0")
        if search:
            clauses.append("(LOWER(title) LIKE ? OR LOWER(body) LIKE ?)")
            q = f"%{search.strip().lower()}%"
            params.extend([q, q])
        if entry_type:
            clauses.append("entry_type = ?")
            params.append(entry_type.upper())
        if tag:
            clauses.append("LOWER(tags_json) LIKE ?")
            params.append(f'%"{tag.strip().lower()}"%')

        sql = f"""
            SELECT * FROM piggy_journal_entries
            WHERE {' AND '.join(clauses)}
            ORDER BY entry_date DESC, created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_journal_entry(
        self, user_id: str, entry_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_journal_entry(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        entry_id = f"jrn_{uuid.uuid4().hex[:12]}"
        tags_json = _json.dumps(data.get("tags") or [])
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_journal_entries (
                    id, user_id, title, body, entry_type, entry_date, tags_json,
                    mood, amount, category, linked_record_type, linked_record_id,
                    is_archived, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    entry_id,
                    user_id,
                    data["title"],
                    data["body"],
                    data["entry_type"],
                    data["entry_date"],
                    tags_json,
                    data.get("mood"),
                    data.get("amount"),
                    data.get("category"),
                    data.get("linked_record_type"),
                    data.get("linked_record_id"),
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_journal_entry(user_id, entry_id)  # type: ignore[return-value]

    def update_journal_entry(
        self, user_id: str, entry_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        import json as _json

        fields: Dict[str, Any] = {}
        for k in ("title", "body", "entry_type", "entry_date", "mood", "amount", "category"):
            if k in updates and updates[k] is not None:
                fields[k] = updates[k]
        if "tags" in updates and updates["tags"] is not None:
            fields["tags_json"] = _json.dumps(updates["tags"])
        if "is_archived" in updates and updates["is_archived"] is not None:
            fields["is_archived"] = 1 if updates["is_archived"] else 0
        if not fields:
            return self.get_journal_entry(user_id, entry_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [entry_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_journal_entries SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_journal_entry(user_id, entry_id)

    def delete_journal_entry(self, user_id: str, entry_id: str) -> bool:
        with self._get_connection() as conn:
            cur = conn.execute(
                "DELETE FROM piggy_journal_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            )
            conn.commit()
            return cur.rowcount > 0

    def mark_intelligence_insight_read(
        self, user_id: str, insight_id: str
    ) -> Optional[Dict[str, Any]]:
        now = _now_iso()
        with self._get_connection() as conn:
            cur = conn.execute(
                """
                UPDATE piggy_intelligence_insights
                SET is_read = 1, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (now, insight_id, user_id),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
            row = conn.execute(
                "SELECT * FROM piggy_intelligence_insights WHERE id = ? AND user_id = ?",
                (insight_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    # ------------------------------------------------------------------
    # Feature 09: Wishlist & Purchase Planner
    # ------------------------------------------------------------------

    def list_wishlist_items(
        self,
        user_id: str,
        search: Optional[str] = None,
        category: Optional[str] = None,
        priority: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if search:
            clauses.append("(LOWER(name) LIKE ? OR LOWER(COALESCE(notes, '')) LIKE ?)")
            q = f"%{search.strip().lower()}%"
            params.extend([q, q])
        if category:
            clauses.append("category = ?")
            params.append(category)
        if priority:
            clauses.append("priority = ?")
            params.append(priority.upper())
        if status:
            clauses.append("status = ?")
            params.append(status.upper())

        sql = f"""
            SELECT * FROM piggy_wishlist_items
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE priority
                    WHEN 'ESSENTIAL' THEN 0
                    WHEN 'HIGH' THEN 1
                    WHEN 'MEDIUM' THEN 2
                    ELSE 3
                END ASC,
                created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_wishlist_item(
        self, user_id: str, item_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_wishlist_item(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        item_id = f"wish_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_wishlist_items (
                    id, user_id, name, description, product_url, image_url,
                    estimated_price, currency, decimal_places, category, priority,
                    desired_purchase_date, notes, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'INR', 2, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item_id,
                    user_id,
                    data["name"],
                    data.get("description"),
                    data.get("product_url"),
                    data.get("image_url"),
                    data["estimated_price"],
                    data.get("category", "Shopping"),
                    data.get("priority", "MEDIUM"),
                    data.get("desired_purchase_date"),
                    data.get("notes"),
                    data.get("status", "WISHLIST"),
                    now,
                    now,
                ),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ?", (item_id,)
            ).fetchone()
            return dict(row)

    def update_wishlist_item(
        self, user_id: str, item_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {
            "name",
            "description",
            "product_url",
            "image_url",
            "estimated_price",
            "category",
            "priority",
            "desired_purchase_date",
            "notes",
            "status",
        }
        fields = {k: v for k, v in updates.items() if k in allowed and v is not None}
        if not fields:
            return self.get_wishlist_item(user_id, item_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [item_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_wishlist_items SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
            row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def delete_wishlist_item(self, user_id: str, item_id: str) -> bool:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT status, linked_transaction_id FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            if not row:
                return False
            if row["status"] == "PURCHASED" or row["linked_transaction_id"]:
                raise ValueError("Cannot delete a purchased wishlist item with a linked transaction; archive or cancel it instead.")
            conn.execute(
                "DELETE FROM piggy_purchase_plans WHERE wishlist_item_id = ? AND user_id = ?",
                (item_id, user_id),
            )
            conn.execute(
                "DELETE FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            )
            conn.commit()
            return True

    def list_purchase_plans(
        self, user_id: str, status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = ["p.user_id = ?"]
        params: List[Any] = [user_id]
        if status:
            clauses.append("p.status = ?")
            params.append(status.upper())
        sql = f"""
            SELECT p.*, w.name AS item_name, w.category AS item_category
            FROM piggy_purchase_plans p
            LEFT JOIN piggy_wishlist_items w ON p.wishlist_item_id = w.id
            WHERE {' AND '.join(clauses)}
            ORDER BY p.created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_purchase_plan(
        self, user_id: str, plan_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                """
                SELECT p.*, w.name AS item_name, w.category AS item_category
                FROM piggy_purchase_plans p
                LEFT JOIN piggy_wishlist_items w ON p.wishlist_item_id = w.id
                WHERE p.id = ? AND p.user_id = ?
                """,
                (plan_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_purchase_plan(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        plan_id = f"plan_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_purchase_plans (
                    id, user_id, wishlist_item_id, target_amount, planned_date,
                    priority, linked_jar_id, notes, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
                """,
                (
                    plan_id,
                    user_id,
                    data["wishlist_item_id"],
                    data["target_amount"],
                    data.get("planned_date"),
                    data.get("priority", "MEDIUM"),
                    data.get("linked_jar_id"),
                    data.get("notes"),
                    now,
                    now,
                ),
            )
            conn.execute(
                "UPDATE piggy_wishlist_items SET status = 'PLANNED', updated_at = ? WHERE id = ? AND user_id = ? AND status = 'WISHLIST'",
                (now, data["wishlist_item_id"], user_id),
            )
            conn.commit()
        return self.get_purchase_plan(user_id, plan_id)  # type: ignore[return-value]

    def update_purchase_plan(
        self, user_id: str, plan_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {"target_amount", "planned_date", "priority", "linked_jar_id", "notes", "status"}
        fields = {k: v for k, v in updates.items() if k in allowed}
        if not fields:
            return self.get_purchase_plan(user_id, plan_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [plan_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_purchase_plans SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_purchase_plan(user_id, plan_id)

    def mark_purchase_completed(
        self,
        user_id: str,
        item_id: str,
        tx_id: str,
        actual_price: str,
        plan_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = _now_iso()
        with self._get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE;")
            item_row = conn.execute(
                "SELECT * FROM piggy_wishlist_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            if not item_row:
                conn.rollback()
                raise LookupError("Wishlist item not found")
            if item_row["status"] == "PURCHASED" or item_row["linked_transaction_id"]:
                conn.rollback()
                raise ValueError("Wishlist item has already been purchased.")
            conn.execute(
                """
                UPDATE piggy_wishlist_items
                SET status = 'PURCHASED', actual_price = ?, linked_transaction_id = ?,
                    purchased_at = ?, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (actual_price, tx_id, now, now, item_id, user_id),
            )
            if plan_id:
                conn.execute(
                    """
                    UPDATE piggy_purchase_plans
                    SET status = 'COMPLETED', linked_transaction_id = ?,
                        completed_at = ?, updated_at = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (tx_id, now, now, plan_id, user_id),
                )
            else:
                conn.execute(
                    """
                    UPDATE piggy_purchase_plans
                    SET status = 'COMPLETED', linked_transaction_id = ?,
                        completed_at = ?, updated_at = ?
                    WHERE wishlist_item_id = ? AND user_id = ? AND status IN ('ACTIVE', 'PAUSED')
                    """,
                    (tx_id, now, now, item_id, user_id),
                )
            conn.commit()
        return self.get_wishlist_item(user_id, item_id)  # type: ignore[return-value]

    # ------------------------------------------------------------------
    # Feature 10: Challenges
    # ------------------------------------------------------------------

    def list_challenges(
        self, user_id: str, status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if status:
            clauses.append("status = ?")
            params.append(status.upper())
        sql = f"""
            SELECT * FROM piggy_challenges
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE status WHEN 'ACTIVE' THEN 0 WHEN 'PAUSED' THEN 1 ELSE 2 END ASC,
                end_date ASC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_challenge(
        self, user_id: str, challenge_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_challenges WHERE id = ? AND user_id = ?",
                (challenge_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_challenge(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        chal_id = f"chal_{uuid.uuid4().hex[:12]}"
        excl_json = _json.dumps(data.get("excluded_categories") or [])
        with self._get_connection() as conn:
            if data.get("template_key"):
                dup = conn.execute(
                    "SELECT id FROM piggy_challenges WHERE user_id = ? AND template_key = ? AND status IN ('ACTIVE', 'PAUSED')",
                    (user_id, data["template_key"]),
                ).fetchone()
                if dup:
                    raise ValueError("An active or paused challenge from this template already exists.")
            conn.execute(
                """
                INSERT INTO piggy_challenges (
                    id, user_id, template_key, title, description, challenge_type,
                    target_amount, category, excluded_categories_json, linked_jar_id,
                    linked_budget_plan_id, start_date, end_date, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
                """,
                (
                    chal_id,
                    user_id,
                    data.get("template_key"),
                    data["title"],
                    data.get("description"),
                    data["challenge_type"],
                    data.get("target_amount", "0.00"),
                    data.get("category"),
                    excl_json,
                    data.get("linked_jar_id"),
                    data.get("linked_budget_plan_id"),
                    data["start_date"],
                    data["end_date"],
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_challenge(user_id, chal_id)  # type: ignore[return-value]

    def update_challenge(
        self, user_id: str, challenge_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {
            "title",
            "description",
            "target_amount",
            "end_date",
            "status",
            "completed_at",
            "paused_at",
            "abandoned_at",
        }
        fields = {k: v for k, v in updates.items() if k in allowed}
        if not fields:
            return self.get_challenge(user_id, challenge_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [challenge_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_challenges SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_challenge(user_id, challenge_id)

    def upsert_challenge_milestone(
        self, user_id: str, challenge_id: str, milestone_pct: int
    ) -> None:
        now = _now_iso()
        ms_id = f"cms_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO piggy_challenge_milestones (
                    id, challenge_id, user_id, milestone_pct, achieved_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (ms_id, challenge_id, user_id, milestone_pct, now),
            )
            conn.commit()

    def list_challenge_milestones(
        self, user_id: str, challenge_id: str
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_challenge_milestones
                WHERE challenge_id = ? AND user_id = ?
                ORDER BY milestone_pct ASC
                """,
                (challenge_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Feature 11: Savings Streaks
    # ------------------------------------------------------------------

    def list_savings_streaks(
        self, user_id: str, status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = ["user_id = ?"]
        params: List[Any] = [user_id]
        if status:
            clauses.append("status = ?")
            params.append(status.upper())
        sql = f"""
            SELECT * FROM piggy_savings_streaks
            WHERE {' AND '.join(clauses)}
            ORDER BY
                CASE status WHEN 'ACTIVE' THEN 0 WHEN 'PAUSED' THEN 1 ELSE 2 END ASC,
                created_at DESC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    def get_savings_streak(
        self, user_id: str, streak_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM piggy_savings_streaks WHERE id = ? AND user_id = ?",
                (streak_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def create_savings_streak(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _now_iso()
        streak_id = f"strk_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO piggy_savings_streaks (
                    id, user_id, name, cadence, min_amount, start_date,
                    linked_jar_id, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
                """,
                (
                    streak_id,
                    user_id,
                    data["name"],
                    data["cadence"],
                    data["min_amount"],
                    data["start_date"],
                    data.get("linked_jar_id"),
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_savings_streak(user_id, streak_id)  # type: ignore[return-value]

    def update_savings_streak(
        self, user_id: str, streak_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {"name", "min_amount", "status", "paused_at", "ended_at"}
        fields = {k: v for k, v in updates.items() if k in allowed}
        if not fields:
            return self.get_savings_streak(user_id, streak_id)
        fields["updated_at"] = _now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params = list(fields.values()) + [streak_id, user_id]
        with self._get_connection() as conn:
            cur = conn.execute(
                f"UPDATE piggy_savings_streaks SET {set_clause} WHERE id = ? AND user_id = ?",
                tuple(params),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_savings_streak(user_id, streak_id)

    def upsert_streak_milestone(
        self, user_id: str, streak_id: str, milestone_count: int
    ) -> None:
        now = _now_iso()
        ms_id = f"sms_{uuid.uuid4().hex[:12]}"
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO piggy_savings_streak_milestones (
                    id, streak_id, user_id, milestone_count, achieved_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (ms_id, streak_id, user_id, milestone_count, now),
            )
            conn.commit()

    def list_streak_milestones(
        self, user_id: str, streak_id: str
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piggy_savings_streak_milestones
                WHERE streak_id = ? AND user_id = ?
                ORDER BY milestone_count ASC
                """,
                (streak_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    def list_eligible_jar_contributions(
        self, user_id: str, linked_jar_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        clauses = [
            "user_id = ?",
            "activity_type = 'CONTRIBUTION'",
            "COALESCE(is_reversed, 0) = 0",
        ]
        params: List[Any] = [user_id]
        if linked_jar_id:
            clauses.append("jar_id = ?")
            params.append(linked_jar_id)
        sql = f"""
            SELECT id, jar_id, amount, created_at
            FROM piggy_jar_activities
            WHERE {' AND '.join(clauses)}
            ORDER BY created_at ASC
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Feature 12: Financial Health Score
    # ------------------------------------------------------------------

    def upsert_health_snapshot(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import json as _json

        now = _now_iso()
        dims_json = _json.dumps(data["dimensions"])
        recs_json = _json.dumps(data["recommendations"])
        with self._get_connection() as conn:
            existing = conn.execute(
                """
                SELECT id FROM piggy_financial_health_snapshots
                WHERE user_id = ? AND period_label = ? AND formula_version = ?
                """,
                (user_id, data["period_label"], data["formula_version"]),
            ).fetchone()
            if existing:
                snap_id = existing["id"]
                conn.execute(
                    """
                    UPDATE piggy_financial_health_snapshots
                    SET overall_score = ?, band = ?, is_provisional = ?,
                        confidence_level = ?, data_coverage_pct = ?,
                        dimensions_json = ?, recommendations_json = ?, updated_at = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (
                        data["overall_score"],
                        data["band"],
                        1 if data["is_provisional"] else 0,
                        data["confidence_level"],
                        data["data_coverage_pct"],
                        dims_json,
                        recs_json,
                        now,
                        snap_id,
                        user_id,
                    ),
                )
            else:
                snap_id = f"fhs_{uuid.uuid4().hex[:12]}"
                conn.execute(
                    """
                    INSERT INTO piggy_financial_health_snapshots (
                        id, user_id, period_label, formula_version, overall_score,
                        band, is_provisional, confidence_level, data_coverage_pct,
                        dimensions_json, recommendations_json, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        snap_id,
                        user_id,
                        data["period_label"],
                        data["formula_version"],
                        data["overall_score"],
                        data["band"],
                        1 if data["is_provisional"] else 0,
                        data["confidence_level"],
                        data["data_coverage_pct"],
                        dims_json,
                        recs_json,
                        now,
                        now,
                    ),
                )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM piggy_financial_health_snapshots WHERE id = ?",
                (snap_id,),
            ).fetchone()
            return dict(row)

