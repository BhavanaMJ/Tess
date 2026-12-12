"""Feature 12: Financial Health Score Service — deterministic wellness indicator."""

from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional

from ..domain.calculations import ZERO, to_decimal
from ..repositories.sqlite_repo import PiggySQLiteRepository
from ..schemas.models import (
    HealthDimensionScore,
    HealthScoreResponse,
    HealthSnapshotSummary,
)

_FORMULA_VERSION = "v1.0"


def _band_for_score(score: int, available_count: int) -> str:
    if available_count == 0:
        return "Insufficient Data"
    if score >= 90:
        return "Excellent"
    if score >= 75:
        return "Good"
    if score >= 60:
        return "Fair"
    if score >= 40:
        return "Developing"
    return "Needs Attention"


class PiggyHealthScoreService:
    """Deterministic Financial Health Score reusing Piggy source-of-truth services."""

    def __init__(self, repository: PiggySQLiteRepository, dashboard_service: Any) -> None:
        self._repo = repository
        self._dash = dashboard_service

    def evaluate_score(
        self,
        user_id: str,
        reference_date: Optional[date] = None,
        persist_snapshot: bool = True,
    ) -> HealthScoreResponse:
        ref = reference_date or date.today()
        period_label = ref.strftime("%Y-%m")

        analytics = self._dash.get_analytics_overview(
            user_id, period="this_month", reference_date=ref
        )
        summary = analytics.summary
        income = to_decimal(summary.total_income)
        expenses = to_decimal(summary.total_expenses)
        net_savings = to_decimal(summary.net_savings)
        savings_rate = to_decimal(summary.savings_rate)

        dash = self._dash.get_dashboard(user_id, reference_date=ref)
        available_bal = to_decimal(dash.balance.available_balance)

        dimensions_raw: List[Dict[str, Any]] = []
        recommendations: List[str] = []

        # 1. Cash Flow Health (35%)
        if income > ZERO or expenses > ZERO:
            if income <= ZERO:
                cf_score = 20
                cf_reason = "Expenses recorded with zero income in this period."
                cf_sugg = "Record income or reduce expenses to restore positive cash flow."
            elif net_savings < ZERO:
                cf_score = 30
                cf_reason = "Expenses exceed income in the current period."
                cf_sugg = "Trim discretionary spending to bring expenses below income."
            else:
                # 60..100 scaled by savings_rate (0% -> 60, >=30% -> 100)
                ratio = min(Decimal("1.0"), savings_rate / Decimal("30.0"))
                cf_score = int((Decimal("60") + ratio * Decimal("40")).quantize(Decimal("1")))
                cf_reason = f"Positive net cash flow with {summary.savings_rate}% savings rate."
                cf_sugg = None if cf_score >= 85 else "Aim to keep expenses below 75% of income."
            dimensions_raw.append(
                {
                    "key": "cash_flow",
                    "name": "Cash Flow Health",
                    "base_weight_pct": 35,
                    "score": cf_score,
                    "available": True,
                    "reason": cf_reason,
                    "suggestion": cf_sugg,
                }
            )
            if cf_sugg:
                recommendations.append(cf_sugg)
        else:
            dimensions_raw.append(
                {
                    "key": "cash_flow",
                    "name": "Cash Flow Health",
                    "base_weight_pct": 35,
                    "score": None,
                    "available": False,
                    "reason": "No income or expense transactions recorded for this period.",
                    "suggestion": "Record income and expenses to evaluate cash flow health.",
                }
            )

        # 2. Savings Health (25%)
        jars = self._repo.list_savings_jars(user_id)
        active_jars = [j for j in jars if j.get("status") in ("ACTIVE", "COMPLETED")]
        if income > ZERO or active_jars:
            sav_score = 50
            if income > ZERO:
                sr_clamped = max(ZERO, min(Decimal("30"), savings_rate))
                sav_score = int((Decimal("40") + (sr_clamped / Decimal("30")) * Decimal("60")).quantize(Decimal("1")))
            sav_reason = (
                f"Savings rate is {summary.savings_rate}% with {len(active_jars)} active/completed jar(s)."
            )
            sav_sugg = None if sav_score >= 80 else "Allocate a consistent portion of income to Savings Jars."
            dimensions_raw.append(
                {
                    "key": "savings",
                    "name": "Savings Health",
                    "base_weight_pct": 25,
                    "score": sav_score,
                    "available": True,
                    "reason": sav_reason,
                    "suggestion": sav_sugg,
                }
            )
            if sav_sugg:
                recommendations.append(sav_sugg)
        else:
            dimensions_raw.append(
                {
                    "key": "savings",
                    "name": "Savings Health",
                    "base_weight_pct": 25,
                    "score": None,
                    "available": False,
                    "reason": "No income or active Savings Jars available.",
                    "suggestion": "Create a Savings Jar or record income to track savings health.",
                }
            )

        # 3. Budget Management (20%)
        plans = [
            p
            for p in self._repo.list_budget_plans(user_id)
            if p.get("period_month") == period_label and p.get("status") == "ACTIVE"
        ]
        if plans:
            limit_amt = to_decimal(plans[0]["overall_limit"])
            if limit_amt > ZERO:
                util = (expenses / limit_amt) * Decimal("100")
                if util <= Decimal("80"):
                    b_score = 95
                elif util <= Decimal("100"):
                    b_score = 75
                else:
                    over = min(Decimal("50"), util - Decimal("100"))
                    b_score = max(20, int((Decimal("60") - over).quantize(Decimal("1"))))
                b_reason = f"Budget utilization is {util.quantize(Decimal('0.01'))}% of ₹{plans[0]['overall_limit']}."
                b_sugg = None if b_score >= 80 else "Review categories nearing or exceeding their budget limits."
                dimensions_raw.append(
                    {
                        "key": "budget",
                        "name": "Budget Management",
                        "base_weight_pct": 20,
                        "score": b_score,
                        "available": True,
                        "reason": b_reason,
                        "suggestion": b_sugg,
                    }
                )
                if b_sugg:
                    recommendations.append(b_sugg)
        else:
            dimensions_raw.append(
                {
                    "key": "budget",
                    "name": "Budget Management",
                    "base_weight_pct": 20,
                    "score": None,
                    "available": False,
                    "reason": "No active monthly budget plan for this period.",
                    "suggestion": "Set a monthly budget in Budget Planner to track spending discipline.",
                }
            )

        # 4. Financial Commitments (20%)
        accounts = self._repo.list_accounts(user_id)
        unpaid_bills = [
            b
            for b in self._repo.list_bills(user_id)
            if b.get("status") in ("SCHEDULED", "OVERDUE")
        ]
        pending_occs = self._repo.list_recurring_occurrences(
            user_id, status="PENDING_APPROVAL"
        )
        obligations = sum((to_decimal(b["amount"]) for b in unpaid_bills), ZERO) + sum(
            (to_decimal(o["amount"]) for o in pending_occs), ZERO
        )
        if accounts or unpaid_bills or pending_occs:
            if obligations <= ZERO:
                c_score = 95
                c_reason = "No overdue or unpaid scheduled obligations."
                c_sugg = None
            elif available_bal >= obligations * Decimal("1.5"):
                c_score = 85
                c_reason = "Available balance comfortably covers upcoming obligations."
                c_sugg = None
            elif available_bal >= obligations:
                c_score = 65
                c_reason = "Available balance covers upcoming obligations with a slim buffer."
                c_sugg = "Keep a larger buffer for upcoming bills and recurring commitments."
            else:
                c_score = 30
                c_reason = "Upcoming obligations exceed current available balance."
                c_sugg = "Prioritize covering upcoming bills before discretionary purchases."
            dimensions_raw.append(
                {
                    "key": "commitments",
                    "name": "Financial Commitments",
                    "base_weight_pct": 20,
                    "score": c_score,
                    "available": True,
                    "reason": c_reason,
                    "suggestion": c_sugg,
                }
            )
            if c_sugg:
                recommendations.append(c_sugg)
        else:
            dimensions_raw.append(
                {
                    "key": "commitments",
                    "name": "Financial Commitments",
                    "base_weight_pct": 20,
                    "score": None,
                    "available": False,
                    "reason": "No accounts or scheduled obligations recorded.",
                    "suggestion": "Add an account or upcoming bills to evaluate commitment readiness.",
                }
            )

        # Normalize weights across available dimensions
        avail_dims = [d for d in dimensions_raw if d["available"]]
        total_avail_weight = sum(d["base_weight_pct"] for d in avail_dims)
        data_coverage_pct = total_avail_weight
        is_provisional = data_coverage_pct < 100

        if not avail_dims:
            overall_score = 0
            confidence_level = "INSUFFICIENT"
            for d in dimensions_raw:
                d["effective_weight_pct"] = 0
        else:
            weighted_sum = Decimal("0")
            for d in dimensions_raw:
                if d["available"]:
                    eff_w = (Decimal(d["base_weight_pct"]) * Decimal("100")) / Decimal(
                        total_avail_weight
                    )
                    d["effective_weight_pct"] = int(eff_w.quantize(Decimal("1")))
                    weighted_sum += Decimal(d["score"]) * eff_w / Decimal("100")
                else:
                    d["effective_weight_pct"] = 0
            overall_score = int(weighted_sum.quantize(Decimal("1")))
            confidence_level = (
                "HIGH"
                if data_coverage_pct == 100
                else ("MEDIUM" if data_coverage_pct >= 50 else "LOW")
            )

        band = _band_for_score(overall_score, len(avail_dims))

        # Previous snapshot comparison
        prev_snaps = self._repo.list_health_snapshots(user_id, limit=5)
        prev_score: Optional[int] = None
        for ps in prev_snaps:
            if ps["period_label"] != period_label:
                prev_score = int(ps["overall_score"])
                break
        delta = (overall_score - prev_score) if prev_score is not None else None

        if persist_snapshot:
            self._repo.upsert_health_snapshot(
                user_id,
                {
                    "period_label": period_label,
                    "formula_version": _FORMULA_VERSION,
                    "overall_score": overall_score,
                    "band": band,
                    "is_provisional": is_provisional,
                    "confidence_level": confidence_level,
                    "data_coverage_pct": data_coverage_pct,
                    "dimensions": dimensions_raw,
                    "recommendations": recommendations,
                },
            )

        return HealthScoreResponse(
            period_label=period_label,
            formula_version=_FORMULA_VERSION,
            overall_score=overall_score,
            band=band,
            is_provisional=is_provisional,
            confidence_level=confidence_level,
            data_coverage_pct=data_coverage_pct,
            previous_score=prev_score,
            score_delta=delta,
            dimensions=[HealthDimensionScore(**d) for d in dimensions_raw],
            recommendations=recommendations,
            evaluated_at=datetime.now(timezone.utc).isoformat(),
        )

    def get_history(self, user_id: str, limit: int = 12) -> List[HealthSnapshotSummary]:
        rows = self._repo.list_health_snapshots(user_id, limit=limit)
        return [
            HealthSnapshotSummary(
                id=r["id"],
                period_label=r["period_label"],
                formula_version=r["formula_version"],
                overall_score=int(r["overall_score"]),
                band=r["band"],
                is_provisional=bool(r["is_provisional"]),
                confidence_level=r["confidence_level"],
                data_coverage_pct=int(r["data_coverage_pct"]),
                created_at=r["created_at"],
            )
            for r in rows
        ]
