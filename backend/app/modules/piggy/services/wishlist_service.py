"""Feature 09: Wishlist & Purchase Planner Service."""

from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from ..domain.calculations import ZERO, to_decimal
from ..repositories.sqlite_repo import PiggySQLiteRepository
from ..schemas.models import (
    AffordabilityAssessmentResponse,
    AffordabilityOutcome,
    PurchaseCompleteRequest,
    PurchasePlanCreate,
    PurchasePlanResponse,
    PurchasePlanUpdate,
    TransactionCreate,
    TransactionType,
    WishlistItemCreate,
    WishlistItemResponse,
    WishlistItemUpdate,
)


def _fmt(val: Decimal) -> str:
    return f"{val.quantize(Decimal('0.01')):.2f}"


def _validate_url(url: Optional[str]) -> Optional[str]:
    if not url or not url.strip():
        return None
    cleaned = url.strip()
    parsed = urlparse(cleaned)
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        raise ValueError("URL must be a valid http or https address.")
    return cleaned


class PiggyWishlistService:
    """Deterministic wishlist, purchase planning, affordability, and completion."""

    def __init__(self, repository: PiggySQLiteRepository, dashboard_service: Any) -> None:
        self._repo = repository
        self._dash = dashboard_service

    # ------------------------------------------------------------------
    # Wishlist CRUD
    # ------------------------------------------------------------------

    def list_items(
        self,
        user_id: str,
        search: Optional[str] = None,
        category: Optional[str] = None,
        priority: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[WishlistItemResponse]:
        rows = self._repo.list_wishlist_items(
            user_id, search=search, category=category, priority=priority, status=status
        )
        return [WishlistItemResponse(**r) for r in rows]

    def get_item(self, user_id: str, item_id: str) -> Optional[WishlistItemResponse]:
        row = self._repo.get_wishlist_item(user_id, item_id)
        return WishlistItemResponse(**row) if row else None

    def create_item(self, user_id: str, payload: WishlistItemCreate) -> WishlistItemResponse:
        price = to_decimal(payload.estimated_price)
        if price <= ZERO:
            raise ValueError("Estimated price must be greater than zero.")
        data = {
            "name": payload.name.strip(),
            "description": payload.description.strip() if payload.description else None,
            "product_url": _validate_url(payload.product_url),
            "image_url": _validate_url(payload.image_url),
            "estimated_price": _fmt(price),
            "category": payload.category.strip(),
            "priority": payload.priority.value,
            "desired_purchase_date": payload.desired_purchase_date,
            "notes": payload.notes.strip() if payload.notes else None,
            "status": "WISHLIST",
        }
        row = self._repo.create_wishlist_item(user_id, data)
        return WishlistItemResponse(**row)

    def update_item(
        self, user_id: str, item_id: str, payload: WishlistItemUpdate
    ) -> Optional[WishlistItemResponse]:
        updates: Dict[str, Any] = {}
        if payload.name is not None:
            updates["name"] = payload.name.strip()
        if payload.description is not None:
            updates["description"] = payload.description.strip() or None
        if payload.product_url is not None:
            updates["product_url"] = _validate_url(payload.product_url)
        if payload.image_url is not None:
            updates["image_url"] = _validate_url(payload.image_url)
        if payload.estimated_price is not None:
            price = to_decimal(payload.estimated_price)
            if price <= ZERO:
                raise ValueError("Estimated price must be greater than zero.")
            updates["estimated_price"] = _fmt(price)
        if payload.category is not None:
            updates["category"] = payload.category.strip()
        if payload.priority is not None:
            updates["priority"] = payload.priority.value
        if payload.desired_purchase_date is not None:
            updates["desired_purchase_date"] = payload.desired_purchase_date
        if payload.notes is not None:
            updates["notes"] = payload.notes.strip() or None
        if payload.status is not None:
            updates["status"] = payload.status.value

        row = self._repo.update_wishlist_item(user_id, item_id, updates)
        return WishlistItemResponse(**row) if row else None

    def delete_item(self, user_id: str, item_id: str) -> bool:
        return self._repo.delete_wishlist_item(user_id, item_id)

    # ------------------------------------------------------------------
    # Purchase Plans
    # ------------------------------------------------------------------

    def _enrich_plan(self, user_id: str, row: Dict[str, Any]) -> PurchasePlanResponse:
        target = to_decimal(row["target_amount"])
        jar_saved = ZERO
        if row.get("linked_jar_id"):
            jar = self._repo.get_savings_jar(user_id, row["linked_jar_id"])
            if jar:
                jar_saved = to_decimal(jar.get("saved_amount", "0.00"))
        remaining = max(ZERO, target - jar_saved)
        pct = min(Decimal("100.00"), (jar_saved / target) * Decimal("100")) if target > ZERO else ZERO
        return PurchasePlanResponse(
            **row,
            jar_saved_amount=_fmt(jar_saved),
            remaining_amount=_fmt(remaining),
            progress_pct=_fmt(pct),
        )

    def list_plans(
        self, user_id: str, status: Optional[str] = None
    ) -> List[PurchasePlanResponse]:
        rows = self._repo.list_purchase_plans(user_id, status=status)
        return [self._enrich_plan(user_id, r) for r in rows]

    def create_plan(self, user_id: str, payload: PurchasePlanCreate) -> PurchasePlanResponse:
        item = self._repo.get_wishlist_item(user_id, payload.wishlist_item_id)
        if not item:
            raise LookupError("Wishlist item not found")
        target = to_decimal(payload.target_amount)
        if target <= ZERO:
            raise ValueError("Target amount must be greater than zero.")
        if payload.linked_jar_id:
            jar = self._repo.get_savings_jar(user_id, payload.linked_jar_id)
            if not jar:
                raise LookupError("Linked savings jar not found")
        row = self._repo.create_purchase_plan(
            user_id,
            {
                "wishlist_item_id": payload.wishlist_item_id,
                "target_amount": _fmt(target),
                "planned_date": payload.planned_date,
                "priority": payload.priority.value,
                "linked_jar_id": payload.linked_jar_id,
                "notes": payload.notes.strip() if payload.notes else None,
            },
        )
        return self._enrich_plan(user_id, row)

    def update_plan(
        self, user_id: str, plan_id: str, payload: PurchasePlanUpdate
    ) -> Optional[PurchasePlanResponse]:
        updates: Dict[str, Any] = {}
        if payload.target_amount is not None:
            target = to_decimal(payload.target_amount)
            if target <= ZERO:
                raise ValueError("Target amount must be greater than zero.")
            updates["target_amount"] = _fmt(target)
        if payload.planned_date is not None:
            updates["planned_date"] = payload.planned_date
        if payload.priority is not None:
            updates["priority"] = payload.priority.value
        if payload.linked_jar_id is not None:
            if payload.linked_jar_id == "":
                updates["linked_jar_id"] = None
            else:
                jar = self._repo.get_savings_jar(user_id, payload.linked_jar_id)
                if not jar:
                    raise LookupError("Linked savings jar not found")
                updates["linked_jar_id"] = payload.linked_jar_id
        if payload.notes is not None:
            updates["notes"] = payload.notes.strip() or None
        row = self._repo.update_purchase_plan(user_id, plan_id, updates)
        return self._enrich_plan(user_id, row) if row else None

    def set_plan_status(
        self, user_id: str, plan_id: str, status: str
    ) -> Optional[PurchasePlanResponse]:
        row = self._repo.update_purchase_plan(user_id, plan_id, {"status": status})
        return self._enrich_plan(user_id, row) if row else None

    # ------------------------------------------------------------------
    # Deterministic Affordability Checker
    # ------------------------------------------------------------------

    def assess_affordability(
        self,
        user_id: str,
        item_id: str,
        linked_jar_id: Optional[str] = None,
        reference_date: Optional[date] = None,
    ) -> AffordabilityAssessmentResponse:
        item = self._repo.get_wishlist_item(user_id, item_id)
        if not item:
            raise LookupError("Wishlist item not found")

        ref = reference_date or date.today()
        price = to_decimal(item["estimated_price"])
        dash = self._dash.get_dashboard(user_id, reference_date=ref)
        available = to_decimal(dash.balance.available_balance)

        jar_bal = ZERO
        if linked_jar_id:
            jar = self._repo.get_savings_jar(user_id, linked_jar_id)
            if jar:
                jar_bal = to_decimal(jar.get("saved_amount", "0.00"))

        unpaid_bills = [
            b
            for b in self._repo.list_bills(user_id)
            if b.get("status") in ("SCHEDULED", "OVERDUE")
        ]
        bills_total = sum((to_decimal(b["amount"]) for b in unpaid_bills), ZERO)

        pending_occs = self._repo.list_recurring_occurrences(
            user_id, status="PENDING_APPROVAL"
        )
        pending_total = sum((to_decimal(o["amount"]) for o in pending_occs), ZERO)

        effective_funds = available + jar_bal
        obligations = bills_total + pending_total
        remaining_projected = effective_funds - obligations - price

        accounts = self._repo.list_accounts(user_id)
        if not accounts and available <= ZERO and jar_bal <= ZERO:
            outcome = AffordabilityOutcome.INSUFFICIENT_DATA
            explanation = (
                "No account balance or savings jar data is available to assess affordability."
            )
        elif remaining_projected >= (price * Decimal("0.20")):
            outcome = AffordabilityOutcome.COMFORTABLE
            explanation = (
                f"After accounting for ₹{_fmt(obligations)} in upcoming bills/pending recurring items "
                f"and the ₹{_fmt(price)} purchase, you would have ₹{_fmt(remaining_projected)} remaining."
            )
        elif remaining_projected >= ZERO:
            outcome = AffordabilityOutcome.AFFORDABLE_WITH_CAUTION
            explanation = (
                f"You can cover the ₹{_fmt(price)} purchase and ₹{_fmt(obligations)} in upcoming obligations, "
                f"leaving a slim buffer of ₹{_fmt(remaining_projected)}."
            )
        else:
            outcome = AffordabilityOutcome.NOT_RECOMMENDED
            explanation = (
                f"Purchasing now would leave a projected shortfall of ₹{_fmt(abs(remaining_projected))} "
                f"after ₹{_fmt(obligations)} in upcoming obligations."
            )

        return AffordabilityAssessmentResponse(
            wishlist_item_id=item_id,
            estimated_price=_fmt(price),
            available_balance=_fmt(available),
            linked_jar_balance=_fmt(jar_bal),
            upcoming_bills_total=_fmt(bills_total),
            pending_recurring_total=_fmt(pending_total),
            remaining_projected_balance=_fmt(remaining_projected),
            outcome=outcome,
            explanation=explanation,
            limitations=(
                "Read-only estimate based on recorded Piggy balances, unpaid bills, and pending recurring items. "
                "Not a financial guarantee."
            ),
            assessed_at=datetime.now(timezone.utc).isoformat(),
        )

    # ------------------------------------------------------------------
    # Atomic Purchase Completion
    # ------------------------------------------------------------------

    def complete_purchase(
        self, user_id: str, item_id: str, payload: PurchaseCompleteRequest
    ) -> WishlistItemResponse:
        item = self._repo.get_wishlist_item(user_id, item_id)
        if not item:
            raise LookupError("Wishlist item not found")
        if item["status"] == "PURCHASED" or item.get("linked_transaction_id"):
            raise ValueError("Wishlist item has already been purchased.")

        actual_price = to_decimal(payload.actual_price)
        if actual_price <= ZERO:
            raise ValueError("Actual price must be greater than zero.")
        p_date = payload.purchase_date or date.today().isoformat()

        # Route through canonical transaction creation
        tx = self._dash.create_transaction(
            user_id,
            TransactionCreate(
                title=item["name"],
                amount=_fmt(actual_price),
                transaction_type=TransactionType.EXPENSE,
                category=payload.category,
                account_id=payload.account_id,
                payment_method=payload.payment_method,
                transaction_date=p_date,
                notes=payload.notes or f"Purchased from Wishlist ({item['name']})",
            ),
        )
        updated = self._repo.mark_purchase_completed(
            user_id=user_id,
            item_id=item_id,
            tx_id=tx.id,
            actual_price=_fmt(actual_price),
            plan_id=payload.plan_id,
        )
        return WishlistItemResponse(**updated)
