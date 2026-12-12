"""Feature 10: Challenges Service — read-only with respect to piggy_transactions."""

from __future__ import annotations

import json
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional

from ..domain.calculations import ZERO, to_decimal
from ..repositories.sqlite_repo import PiggySQLiteRepository
from ..schemas.models import (
    ChallengeCatalogItem,
    ChallengeCreate,
    ChallengeMilestoneResponse,
    ChallengeResponse,
    ChallengeType,
    ChallengeUpdate,
)


def _fmt(val: Decimal) -> str:
    return f"{val.quantize(Decimal('0.01')):.2f}"


_CATALOG: List[ChallengeCatalogItem] = [
    ChallengeCatalogItem(
        template_key="save_5k_30d",
        title="₹5,000 in 30 Days",
        description="Save ₹5,000 over the next 30 days through consistent jar contributions.",
        challenge_type=ChallengeType.SAVINGS_TARGET,
        suggested_target_amount="5000.00",
        suggested_days=30,
    ),
    ChallengeCatalogItem(
        template_key="no_spend_weekend",
        title="No-Spend Weekend",
        description="Avoid discretionary spending for 3 days while keeping essentials covered.",
        challenge_type=ChallengeType.NO_SPEND,
        suggested_target_amount="0.00",
        suggested_days=3,
    ),
    ChallengeCatalogItem(
        template_key="food_cap_14d",
        title="Dining Cap (14 Days)",
        description="Keep Food & Dining expenses under ₹2,500 over 14 days.",
        challenge_type=ChallengeType.CATEGORY_SPENDING,
        suggested_target_amount="2500.00",
        suggested_days=14,
        category="Food & Dining",
    ),
]


class PiggyChallengesService:
    """Deterministic, non-judgmental financial challenges."""

    def __init__(self, repository: PiggySQLiteRepository, dashboard_service: Any) -> None:
        self._repo = repository
        self._dash = dashboard_service

    def get_catalog(self) -> List[ChallengeCatalogItem]:
        return _CATALOG

    def _compute_progress(
        self, user_id: str, row: Dict[str, Any], ref_date: date
    ) -> ChallengeResponse:
        s_date = date.fromisoformat(row["start_date"])
        e_date = date.fromisoformat(row["end_date"])
        total_days = max(1, (e_date - s_date).days + 1)
        elapsed = max(0, min(total_days, (ref_date - s_date).days + 1))
        remaining_days = max(0, (e_date - ref_date).days)

        ctype = row["challenge_type"]
        target = to_decimal(row.get("target_amount", "0.00"))
        excl = []
        if row.get("excluded_categories_json"):
            try:
                excl = json.loads(row["excluded_categories_json"])
            except Exception:
                excl = []

        all_txs = [
            t.model_dump()
            for t in self._dash.list_transactions(user_id, limit=500, offset=0)
        ]
        in_window = [
            t
            for t in all_txs
            if not t.get("is_deleted")
            and not t.get("is_reversed")
            and not t.get("is_simulated")
            and row["start_date"] <= t.get("transaction_date", "") <= row["end_date"]
        ]

        current = ZERO
        remaining = ZERO
        pct = ZERO

        if ctype in ("SAVINGS_TARGET", "JAR_CONTRIBUTION"):
            if row.get("linked_jar_id"):
                jar = self._repo.get_savings_jar(user_id, row["linked_jar_id"])
                if jar:
                    current = to_decimal(jar.get("saved_amount", "0.00"))
            else:
                current = sum(
                    (
                        to_decimal(t["amount"])
                        for t in in_window
                        if t.get("transaction_type") == "SAVINGS_ALLOCATION"
                    ),
                    ZERO,
                )
            remaining = max(ZERO, target - current)
            pct = (
                min(Decimal("100.00"), (current / target) * Decimal("100"))
                if target > ZERO
                else ZERO
            )
            if row["status"] == "ACTIVE" and target > ZERO and current >= target:
                now_iso = datetime.now(timezone.utc).isoformat()
                row = self._repo.update_challenge(
                    user_id,
                    row["id"],
                    {"status": "COMPLETED", "completed_at": now_iso},
                ) or row

        elif ctype == "NO_SPEND":
            qualifying_expenses = [
                t
                for t in in_window
                if t.get("transaction_type") == "EXPENSE"
                and t.get("category") not in excl
            ]
            current = sum((to_decimal(t["amount"]) for t in qualifying_expenses), ZERO)
            remaining = ZERO
            pct = (
                min(Decimal("100.00"), (Decimal(elapsed) / Decimal(total_days)) * Decimal("100"))
                if current == ZERO
                else ZERO
            )
            if row["status"] == "ACTIVE" and ref_date > e_date and current == ZERO:
                now_iso = datetime.now(timezone.utc).isoformat()
                row = self._repo.update_challenge(
                    user_id,
                    row["id"],
                    {"status": "COMPLETED", "completed_at": now_iso},
                ) or row

        elif ctype == "CATEGORY_SPENDING":
            cat = row.get("category") or ""
            cat_expenses = [
                t
                for t in in_window
                if t.get("transaction_type") == "EXPENSE" and t.get("category") == cat
            ]
            current = sum((to_decimal(t["amount"]) for t in cat_expenses), ZERO)
            remaining = max(ZERO, target - current)
            pct = (
                min(Decimal("100.00"), (current / target) * Decimal("100"))
                if target > ZERO
                else ZERO
            )

        elif ctype == "BUDGET_ADHERENCE":
            expenses = [
                t for t in in_window if t.get("transaction_type") == "EXPENSE"
            ]
            current = sum((to_decimal(t["amount"]) for t in expenses), ZERO)
            remaining = max(ZERO, target - current)
            pct = (
                min(Decimal("100.00"), (current / target) * Decimal("100"))
                if target > ZERO
                else ZERO
            )

        # Expire if past end_date and still ACTIVE
        if row["status"] == "ACTIVE" and ref_date > e_date:
            row = self._repo.update_challenge(
                user_id, row["id"], {"status": "EXPIRED"}
            ) or row

        # Milestone detection (25, 50, 75, 100) for savings/no-spend completion
        if ctype in ("SAVINGS_TARGET", "JAR_CONTRIBUTION", "NO_SPEND"):
            for m in (25, 50, 75, 100):
                if pct >= Decimal(m):
                    self._repo.upsert_challenge_milestone(user_id, row["id"], m)

        milestones = [
            ChallengeMilestoneResponse(**m)
            for m in self._repo.list_challenge_milestones(user_id, row["id"])
        ]

        return ChallengeResponse(
            id=row["id"],
            user_id=row["user_id"],
            template_key=row.get("template_key"),
            title=row["title"],
            description=row.get("description"),
            challenge_type=row["challenge_type"],
            target_amount=_fmt(target),
            current_value=_fmt(current),
            remaining_value=_fmt(remaining),
            progress_pct=_fmt(pct),
            category=row.get("category"),
            excluded_categories=excl,
            linked_jar_id=row.get("linked_jar_id"),
            linked_budget_plan_id=row.get("linked_budget_plan_id"),
            start_date=row["start_date"],
            end_date=row["end_date"],
            days_elapsed=elapsed,
            days_remaining=remaining_days,
            status=row["status"],
            milestones=milestones,
            completed_at=row.get("completed_at"),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def list_challenges(
        self,
        user_id: str,
        status: Optional[str] = None,
        reference_date: Optional[date] = None,
    ) -> List[ChallengeResponse]:
        ref = reference_date or date.today()
        rows = self._repo.list_challenges(user_id, status=status)
        return [self._compute_progress(user_id, r, ref) for r in rows]

    def get_challenge(
        self,
        user_id: str,
        challenge_id: str,
        reference_date: Optional[date] = None,
    ) -> Optional[ChallengeResponse]:
        row = self._repo.get_challenge(user_id, challenge_id)
        if not row:
            return None
        return self._compute_progress(user_id, row, reference_date or date.today())

    def create_challenge(
        self, user_id: str, payload: ChallengeCreate
    ) -> ChallengeResponse:
        s_date = date.fromisoformat(payload.start_date)
        e_date = date.fromisoformat(payload.end_date)
        if e_date < s_date:
            raise ValueError("End date must be on or after start date.")
        target = to_decimal(payload.target_amount)
        if target < ZERO:
            raise ValueError("Target amount cannot be negative.")
        row = self._repo.create_challenge(
            user_id,
            {
                "template_key": payload.template_key,
                "title": payload.title.strip(),
                "description": payload.description.strip() if payload.description else None,
                "challenge_type": payload.challenge_type.value,
                "target_amount": _fmt(target),
                "category": payload.category,
                "excluded_categories": payload.excluded_categories,
                "linked_jar_id": payload.linked_jar_id,
                "linked_budget_plan_id": payload.linked_budget_plan_id,
                "start_date": payload.start_date,
                "end_date": payload.end_date,
            },
        )
        return self._compute_progress(user_id, row, date.today())

    def update_challenge(
        self, user_id: str, challenge_id: str, payload: ChallengeUpdate
    ) -> Optional[ChallengeResponse]:
        updates: Dict[str, Any] = {}
        if payload.title is not None:
            updates["title"] = payload.title.strip()
        if payload.description is not None:
            updates["description"] = payload.description.strip() or None
        if payload.target_amount is not None:
            t = to_decimal(payload.target_amount)
            if t < ZERO:
                raise ValueError("Target amount cannot be negative.")
            updates["target_amount"] = _fmt(t)
        if payload.end_date is not None:
            updates["end_date"] = payload.end_date
        row = self._repo.update_challenge(user_id, challenge_id, updates)
        return self._compute_progress(user_id, row, date.today()) if row else None

    def transition_status(
        self, user_id: str, challenge_id: str, target_status: str
    ) -> Optional[ChallengeResponse]:
        row = self._repo.get_challenge(user_id, challenge_id)
        if not row:
            return None
        cur = row["status"]
        if cur in ("COMPLETED", "ABANDONED", "EXPIRED"):
            raise ValueError(f"Cannot transition challenge from {cur} to {target_status}.")
        if target_status == "PAUSED" and cur != "ACTIVE":
            raise ValueError("Only ACTIVE challenges can be paused.")
        if target_status == "ACTIVE" and cur != "PAUSED":
            raise ValueError("Only PAUSED challenges can be resumed.")

        now_iso = datetime.now(timezone.utc).isoformat()
        updates: Dict[str, Any] = {"status": target_status}
        if target_status == "PAUSED":
            updates["paused_at"] = now_iso
        elif target_status == "ABANDONED":
            updates["abandoned_at"] = now_iso
        updated = self._repo.update_challenge(user_id, challenge_id, updates)
        return self._compute_progress(user_id, updated, date.today()) if updated else None

