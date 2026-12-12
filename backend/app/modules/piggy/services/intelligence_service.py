"""Feature 08: Deterministic Financial Intelligence Engine + Optional AI Explanation."""

from __future__ import annotations

import json
from datetime import date, timedelta
from decimal import Decimal
from typing import Any, Dict, List, Optional

from ..domain.calculations import ZERO, to_decimal as parse_decimal


def format_decimal(val: Decimal) -> str:
    return f"{val.quantize(Decimal('0.01')):.2f}"
from ..repositories.sqlite_repo import PiggySQLiteRepository
from ..schemas.models import (
    AIExplanationResponse,
    IntelligenceInsightResponse,
    IntelligenceOverviewResponse,
)


def _row_to_insight(row: Dict[str, Any]) -> IntelligenceInsightResponse:
    metrics = {}
    raw_metrics = row.get("supporting_metrics_json")
    if isinstance(raw_metrics, str) and raw_metrics:
        try:
            metrics = json.loads(raw_metrics)
        except Exception:
            metrics = {}
    return IntelligenceInsightResponse(
        id=row["id"],
        user_id=row["user_id"],
        dedup_key=row["dedup_key"],
        insight_type=row["insight_type"],
        category=row["category"],
        severity=row["severity"],
        title=row["title"],
        description=row["description"],
        supporting_metrics=metrics,
        recommendation=row["recommendation"],
        period_label=row["period_label"],
        confidence=row.get("confidence", "HIGH"),
        status=row["status"],
        is_read=bool(row.get("is_read", 0)),
        dismissed_at=row.get("dismissed_at"),
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


class PiggyIntelligenceService:
    """Deterministic financial intelligence with optional local AI explanation."""

    def __init__(self, repository: PiggySQLiteRepository, dashboard_service: Any) -> None:
        self._repo = repository
        self._dash = dashboard_service

    def refresh_insights(
        self, user_id: str, reference_date: Optional[date] = None
    ) -> IntelligenceOverviewResponse:
        ref = reference_date or date.today()
        period_label = ref.strftime("%Y-%m")
        generated: List[Dict[str, Any]] = []

        # Layer A: Collect normalized metrics from existing Piggy services
        analytics = self._dash.get_analytics_overview(
            user_id, period="this_month", reference_date=ref
        )
        summary = analytics.summary
        total_income = parse_decimal(summary.total_income)
        total_expenses = parse_decimal(summary.total_expenses)
        net_savings = parse_decimal(summary.net_savings)
        savings_rate = parse_decimal(summary.savings_rate)

        has_sufficient = (summary.income_count + summary.expense_count) >= 1

        # 1. Spending Pattern Intelligence
        if analytics.categories:
            top_cat = analytics.categories[0]
            share_str = getattr(top_cat, "share_pct", "0.00")
            share = parse_decimal(share_str)
            if share >= Decimal("45.00") and total_expenses > ZERO:
                generated.append(
                    {
                        "dedup_key": f"SPENDING_CONCENTRATION:{period_label}:{top_cat.category}",
                        "insight_type": "SPENDING_CONCENTRATION",
                        "category": "SPENDING",
                        "severity": "INFO",
                        "title": f"{top_cat.category} leads your spending",
                        "description": (
                            f"{top_cat.category} accounts for {share_str}% "
                            f"(₹{top_cat.amount}) of your total expenses in {period_label}."
                        ),
                        "supporting_metrics": {
                            "category": top_cat.category,
                            "amount": top_cat.amount,
                            "share_percentage": share_str,
                            "period": period_label,
                        },
                        "recommendation": (
                            f"Review your {top_cat.category} transactions or set a category budget "
                            "if you want to diversify spending."
                        ),
                        "period_label": period_label,
                        "confidence": "HIGH",
                    }
                )

        # 2. Unusual Expense Detection (historical category average)
        all_txs = [t.model_dump() for t in self._dash.list_transactions(user_id, limit=500, offset=0)]
        effective_expenses = [
            t
            for t in all_txs
            if t.get("transaction_type") == "EXPENSE"
            and not t.get("is_deleted")
            and not t.get("is_reversed")
            and not t.get("is_simulated")
        ]
        by_cat: Dict[str, List[Decimal]] = {}
        for t in effective_expenses:
            cat = t.get("category") or "Other"
            by_cat.setdefault(cat, []).append(parse_decimal(t["amount"]))

        for t in effective_expenses[:20]:
            cat = t.get("category") or "Other"
            amounts = by_cat.get(cat, [])
            if len(amounts) >= 3:
                amt = parse_decimal(t["amount"])
                avg = sum(amounts, ZERO) / Decimal(len(amounts))
                if avg > ZERO and amt >= avg * Decimal("2.5"):
                    generated.append(
                        {
                            "dedup_key": f"UNUSUAL_EXPENSE:{t['id']}",
                            "insight_type": "UNUSUAL_EXPENSE",
                            "category": "UNUSUAL",
                            "severity": "WARNING",
                            "title": f"Unusually large {cat} expense",
                            "description": (
                                f"'{t['title']}' (₹{format_decimal(amt)}) is more than 2.5× your "
                                f"historical {cat} average of ₹{format_decimal(avg)}."
                            ),
                            "supporting_metrics": {
                                "transaction_id": t["id"],
                                "amount": format_decimal(amt),
                                "category_average": format_decimal(avg),
                                "category": cat,
                            },
                            "recommendation": (
                                "Verify this expense was expected. This is a pattern observation, "
                                "not a fraud alert."
                            ),
                            "period_label": period_label,
                            "confidence": "MEDIUM",
                        }
                    )

        # 3. Income & Savings Intelligence
        if total_income > ZERO:
            if net_savings < ZERO:
                generated.append(
                    {
                        "dedup_key": f"NEGATIVE_NET_SAVINGS:{period_label}",
                        "insight_type": "NEGATIVE_NET_SAVINGS",
                        "category": "INCOME_SAVINGS",
                        "severity": "CRITICAL",
                        "title": "Expenses exceed income this month",
                        "description": (
                            f"Your expenses (₹{format_decimal(total_expenses)}) exceed your income "
                            f"(₹{format_decimal(total_income)}) by ₹{format_decimal(abs(net_savings))}."
                        ),
                        "supporting_metrics": {
                            "total_income": format_decimal(total_income),
                            "total_expenses": format_decimal(total_expenses),
                            "net_savings": format_decimal(net_savings),
                        },
                        "recommendation": (
                            "Review non-essential categories and upcoming recurring obligations "
                            "to bring spending back within income."
                        ),
                        "period_label": period_label,
                        "confidence": "HIGH",
                    }
                )
            elif savings_rate >= Decimal("20.00"):
                generated.append(
                    {
                        "dedup_key": f"HEALTHY_SAVINGS_RATE:{period_label}",
                        "insight_type": "HEALTHY_SAVINGS_RATE",
                        "category": "INCOME_SAVINGS",
                        "severity": "POSITIVE",
                        "title": "Strong savings rate this month",
                        "description": (
                            f"You are saving {format_decimal(savings_rate)}% of your income "
                            f"(₹{format_decimal(net_savings)} net savings) in {period_label}."
                        ),
                        "supporting_metrics": {
                            "savings_rate": format_decimal(savings_rate),
                            "net_savings": format_decimal(net_savings),
                        },
                        "recommendation": (
                            "Consider allocating part of your surplus toward your active Savings Jars."
                        ),
                        "period_label": period_label,
                        "confidence": "HIGH",
                    }
                )

        # 4. Budget Risk Intelligence (reuses Feature 04)
        plans = [
            p
            for p in self._repo.list_budget_plans(user_id)
            if p.get("period_month") == period_label and p.get("status") == "ACTIVE"
        ]
        if plans:
            limit_amt = parse_decimal(plans[0]["overall_limit"])
            if limit_amt > ZERO:
                pct = (total_expenses / limit_amt) * Decimal("100")
                if pct >= Decimal("100"):
                    generated.append(
                        {
                            "dedup_key": f"BUDGET_EXCEEDED:{period_label}",
                            "insight_type": "BUDGET_EXCEEDED",
                            "category": "BUDGET",
                            "severity": "CRITICAL",
                            "title": "Monthly budget limit exceeded",
                            "description": (
                                f"Actual spending (₹{format_decimal(total_expenses)}) has reached "
                                f"{format_decimal(pct)}% of your ₹{format_decimal(limit_amt)} budget."
                            ),
                            "supporting_metrics": {
                                "actual_spending": format_decimal(total_expenses),
                                "budget_limit": format_decimal(limit_amt),
                                "utilization_pct": format_decimal(pct),
                            },
                            "recommendation": "Pause discretionary spending or adjust your budget plan.",
                            "period_label": period_label,
                            "confidence": "HIGH",
                        }
                    )
                elif pct >= Decimal("80"):
                    generated.append(
                        {
                            "dedup_key": f"BUDGET_WARNING:{period_label}",
                            "insight_type": "BUDGET_WARNING",
                            "category": "BUDGET",
                            "severity": "WARNING",
                            "title": "Approaching monthly budget limit",
                            "description": (
                                f"You have used {format_decimal(pct)}% of your "
                                f"₹{format_decimal(limit_amt)} monthly budget (estimate)."
                            ),
                            "supporting_metrics": {
                                "actual_spending": format_decimal(total_expenses),
                                "budget_limit": format_decimal(limit_amt),
                                "utilization_pct": format_decimal(pct),
                            },
                            "recommendation": "Pace remaining expenses carefully for the rest of the month.",
                            "period_label": period_label,
                            "confidence": "HIGH",
                        }
                    )

        # 5. Recurring & Cash-Flow Intelligence (expected vs posted kept separate)
        schedules = self._repo.list_recurring_schedules(user_id)
        active_exp_schedules = [
            s
            for s in schedules
            if s.get("status") == "ACTIVE" and s.get("transaction_type") == "EXPENSE"
        ]
        pending_occs = self._repo.list_recurring_occurrences(
            user_id, status="PENDING_APPROVAL"
        )
        if active_exp_schedules or pending_occs:
            committed = sum((parse_decimal(s["amount"]) for s in active_exp_schedules), ZERO)
            pending_total = sum((parse_decimal(o["amount"]) for o in pending_occs), ZERO)
            generated.append(
                {
                    "dedup_key": f"RECURRING_COMMITMENTS:{period_label}",
                    "insight_type": "RECURRING_COMMITMENTS",
                    "category": "RECURRING",
                    "severity": "INFO",
                    "title": "Recurring expense commitments",
                    "description": (
                        f"You have {len(active_exp_schedules)} active recurring expense schedule(s) "
                        f"totaling ₹{format_decimal(committed)} and {len(pending_occs)} pending "
                        f"approval(s) (₹{format_decimal(pending_total)}). Pending items are not "
                        "included in actual spending."
                    ),
                    "supporting_metrics": {
                        "active_expense_schedules": len(active_exp_schedules),
                        "committed_amount": format_decimal(committed),
                        "pending_approvals": len(pending_occs),
                        "pending_amount": format_decimal(pending_total),
                    },
                    "recommendation": "Review pending recurring occurrences in Activity -> Recurring.",
                    "period_label": period_label,
                    "confidence": "HIGH",
                }
            )

        # 6. Cash-Flow Outlook (available balance vs upcoming bills in next 30 days)
        dash = self._dash.get_dashboard(user_id, reference_date=ref)
        available_bal = parse_decimal(dash.balance.available_balance)
        unpaid_bills = [
            b
            for b in self._repo.list_bills(user_id)
            if b.get("status") in ("SCHEDULED", "OVERDUE")
        ]
        upcoming_bill_total = sum((parse_decimal(b["amount"]) for b in unpaid_bills), ZERO)
        if upcoming_bill_total > available_bal and upcoming_bill_total > ZERO:
            generated.append(
                {
                    "dedup_key": f"CASH_FLOW_PRESSURE:{period_label}",
                    "insight_type": "CASH_FLOW_PRESSURE",
                    "category": "CASH_FLOW",
                    "severity": "WARNING",
                    "title": "Estimated cash-flow pressure ahead",
                    "description": (
                        f"Upcoming unpaid bills (₹{format_decimal(upcoming_bill_total)}) exceed "
                        f"your current available balance (₹{format_decimal(available_bal)}). "
                        "This is an estimate based on scheduled bills."
                    ),
                    "supporting_metrics": {
                        "available_balance": format_decimal(available_bal),
                        "upcoming_bills_total": format_decimal(upcoming_bill_total),
                        "unpaid_bill_count": len(unpaid_bills),
                    },
                    "recommendation": "Ensure sufficient funds are available before due dates.",
                    "period_label": period_label,
                    "confidence": "MEDIUM",
                }
            )

        persisted = self._repo.upsert_intelligence_insights(user_id, generated)
        return self._build_overview(
            period_label=period_label,
            has_sufficient=has_sufficient,
            rows=persisted,
            ref=ref,
        )

    def get_overview(
        self, user_id: str, reference_date: Optional[date] = None
    ) -> IntelligenceOverviewResponse:
        ref = reference_date or date.today()
        period_label = ref.strftime("%Y-%m")
        rows = self._repo.list_intelligence_insights(user_id, include_dismissed=False)
        if not rows:
            return self.refresh_insights(user_id, reference_date=ref)
        analytics = self._dash.get_analytics_overview(
            user_id, period="this_month", reference_date=ref
        )
        has_sufficient = (analytics.summary.income_count + analytics.summary.expense_count) >= 1
        return self._build_overview(
            period_label=period_label,
            has_sufficient=has_sufficient,
            rows=rows,
            ref=ref,
        )

    def _build_overview(
        self,
        period_label: str,
        has_sufficient: bool,
        rows: List[Dict[str, Any]],
        ref: date,
    ) -> IntelligenceOverviewResponse:
        insights = [_row_to_insight(r) for r in rows]
        return IntelligenceOverviewResponse(
            period_label=period_label,
            has_sufficient_data=has_sufficient,
            insufficient_data_message=(
                None
                if has_sufficient
                else "Record at least one income or expense transaction to unlock personalized financial intelligence."
            ),
            total_active_insights=len(insights),
            critical_count=sum(1 for i in insights if i.severity == "CRITICAL"),
            warning_count=sum(1 for i in insights if i.severity == "WARNING"),
            positive_count=sum(1 for i in insights if i.severity == "POSITIVE"),
            info_count=sum(1 for i in insights if i.severity == "INFO"),
            insights=insights,
            last_refreshed_at=ref.isoformat(),
        )

    def list_insights(
        self,
        user_id: str,
        include_dismissed: bool = False,
        category: Optional[str] = None,
        severity: Optional[str] = None,
    ) -> List[IntelligenceInsightResponse]:
        rows = self._repo.list_intelligence_insights(
            user_id,
            include_dismissed=include_dismissed,
            category=category,
            severity=severity,
        )
        return [_row_to_insight(r) for r in rows]

    def get_insight(
        self, user_id: str, insight_id: str
    ) -> Optional[IntelligenceInsightResponse]:
        row = self._repo.get_intelligence_insight(user_id, insight_id)
        return _row_to_insight(row) if row else None

    def dismiss_insight(
        self, user_id: str, insight_id: str
    ) -> Optional[IntelligenceInsightResponse]:
        row = self._repo.dismiss_intelligence_insight(user_id, insight_id)
        return _row_to_insight(row) if row else None

    def mark_read(
        self, user_id: str, insight_id: str
    ) -> Optional[IntelligenceInsightResponse]:
        row = self._repo.mark_intelligence_insight_read(user_id, insight_id)
        return _row_to_insight(row) if row else None

    async def explain_insight(
        self, user_id: str, insight_id: str
    ) -> Optional[AIExplanationResponse]:
        row = self._repo.get_intelligence_insight(user_id, insight_id)
        if not row:
            return None
        ins = _row_to_insight(row)
        deterministic_fallback = (
            f"{ins.title}: {ins.description} Suggested action: {ins.recommendation}"
        )
        try:
            from ....platform.ai_gateway import AIRequest, get_ai_gateway

            gw = get_ai_gateway()
            prompt = (
                "Explain this personal finance observation in 2 concise, friendly sentences "
                "without inventing any numbers:\n"
                f"Title: {ins.title}\n"
                f"Details: {ins.description}\n"
                f"Recommendation: {ins.recommendation}"
            )
            resp = await gw.generate(
                AIRequest(prompt=prompt, preferred_provider="ollama", max_tokens=160)
            )
            if resp and resp.text and resp.text.strip():
                return AIExplanationResponse(
                    insight_id=insight_id,
                    ai_available=True,
                    provider=resp.provider,
                    explanation=resp.text.strip(),
                    is_ai_generated=True,
                )
        except Exception:
            pass
        return AIExplanationResponse(
            insight_id=insight_id,
            ai_available=False,
            provider=None,
            explanation=deterministic_fallback,
            is_ai_generated=False,
        )
