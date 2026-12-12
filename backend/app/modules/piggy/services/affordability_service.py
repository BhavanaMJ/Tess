"""Feature 14: Shared Purchase Affordability Engine (reused by Feature 09 & Feature 14)."""

from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any, Optional

from ..domain.calculations import ZERO, to_decimal
from ..repositories.sqlite_repo import PiggySQLiteRepository
from ..schemas.models import (
    AffordabilityAssessRequest,
    AffordabilityAssessmentResponse,
    AffordabilityCompareResponse,
    AffordabilityOutcome,
)


def _fmt(val: Decimal) -> str:
    return f"{val.quantize(Decimal('0.01')):.2f}"


class PiggyAffordabilityService:
    """Single authoritative deterministic affordability engine."""

    def __init__(self, repository: PiggySQLiteRepository, dashboard_service: Any) -> None:
        self._repo = repository
        self._dash = dashboard_service

    def assess(
        self,
        user_id: str,
        req: AffordabilityAssessRequest,
        reference_date: Optional[date] = None,
    ) -> AffordabilityAssessmentResponse:
        price = to_decimal(req.purchase_price)
        if price <= ZERO:
            raise ValueError("Purchase price must be greater than zero.")
        rec_cost = max(ZERO, to_decimal(req.recurring_monthly_cost))

        ref = reference_date or date.today()
        dash = self._dash.get_dashboard(user_id, reference_date=ref)
        available = to_decimal(dash.balance.available_balance)

        jar_bal = ZERO
        if req.linked_jar_id:
            jar = self._repo.get_savings_jar(user_id, req.linked_jar_id)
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
        obligations = bills_total + pending_total + rec_cost
        immediate_outlay = (
            (price / Decimal(req.installment_months))
            if req.installment_months > 1
            else price
        )
        remaining_projected = effective_funds - obligations - immediate_outlay

        accounts = self._repo.list_accounts(user_id)
        if not accounts and available <= ZERO and jar_bal <= ZERO:
            outcome = AffordabilityOutcome.INSUFFICIENT_DATA
            explanation = (
                "No account balance or savings jar data is available to assess affordability."
            )
        elif remaining_projected >= (immediate_outlay * Decimal("0.20")):
            outcome = AffordabilityOutcome.COMFORTABLE
            explanation = (
                f"After accounting for ₹{_fmt(obligations)} in upcoming bills/pending commitments "
                f"and ₹{_fmt(immediate_outlay)} outlay, you would have ₹{_fmt(remaining_projected)} remaining."
            )
        elif remaining_projected >= ZERO:
            outcome = AffordabilityOutcome.AFFORDABLE_WITH_CAUTION
            explanation = (
                f"You can cover the ₹{_fmt(immediate_outlay)} outlay and ₹{_fmt(obligations)} in commitments, "
                f"leaving a slim buffer of ₹{_fmt(remaining_projected)}."
            )
        else:
            outcome = AffordabilityOutcome.NOT_RECOMMENDED
            explanation = (
                f"Purchasing now would leave a projected shortfall of ₹{_fmt(abs(remaining_projected))} "
                f"after ₹{_fmt(obligations)} in upcoming commitments."
            )

        return AffordabilityAssessmentResponse(
            wishlist_item_id=req.wishlist_item_id or "adhoc",
            estimated_price=_fmt(price),
            available_balance=_fmt(available),
            linked_jar_balance=_fmt(jar_bal),
            upcoming_bills_total=_fmt(bills_total),
            pending_recurring_total=_fmt(pending_total),
            remaining_projected_balance=_fmt(remaining_projected),
            outcome=outcome,
            explanation=explanation,
            limitations=(
                "Read-only advisory estimate based on recorded Piggy balances, unpaid bills, and pending recurring items. "
                "Does not execute payments or guarantee future cash flow."
            ),
            assessed_at=datetime.now(timezone.utc).isoformat(),
        )

    def compare(
        self,
        user_id: str,
        a: AffordabilityAssessRequest,
        b: AffordabilityAssessRequest,
        reference_date: Optional[date] = None,
    ) -> AffordabilityCompareResponse:
        res_a = self.assess(user_id, a, reference_date=reference_date)
        res_b = self.assess(user_id, b, reference_date=reference_date)
        diff = to_decimal(res_b.remaining_projected_balance) - to_decimal(
            res_a.remaining_projected_balance
        )
        return AffordabilityCompareResponse(
            scenario_a=res_a,
            scenario_b=res_b,
            projected_balance_diff_b_minus_a=_fmt(diff),
        )

