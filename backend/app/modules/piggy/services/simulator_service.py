"""Feature 13: What-if Simulator Service — deterministic, isolated projections."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from typing import Any, Dict, List, Optional

from ..domain.calculations import ZERO, to_decimal
from ..repositories.sqlite_repo import PiggySQLiteRepository
from ..schemas.models import (
    SimulationAssumptions,
    SimulationCompareResponse,
    SimulationCreate,
    SimulationMonthPoint,
    SimulationResponse,
    SimulationUpdate,
)

_CALC_VERSION = "sim-v1.0"


def _fmt(val: Decimal) -> str:
    return f"{val.quantize(Decimal('0.01')):.2f}"


class PiggySimulatorService:
    """Deterministic, hypothetical financial projections isolated from real ledgers."""

    def __init__(self, repository: PiggySQLiteRepository, dashboard_service: Any) -> None:
        self._repo = repository
        self._dash = dashboard_service

    def _run_projection(
        self,
        user_id: str,
        name: str,
        scenario_type: str,
        duration_months: int,
        assumptions: SimulationAssumptions,
        ref_date: date,
    ) -> Dict[str, Any]:
        dash = self._dash.get_dashboard(user_id, reference_date=ref_date)
        analytics = self._dash.get_analytics_overview(
            user_id, period="this_month", reference_date=ref_date
        )
        base_bal = to_decimal(dash.balance.available_balance)
        base_inc = to_decimal(analytics.summary.total_income)
        base_exp = to_decimal(analytics.summary.total_expenses)

        inc_delta = to_decimal(assumptions.monthly_income_delta)
        exp_delta = to_decimal(assumptions.monthly_expense_delta)
        sav_contrib = max(ZERO, to_decimal(assumptions.monthly_savings_contribution))
        purchase_amt = max(ZERO, to_decimal(assumptions.one_time_purchase_amount))
        purchase_month = assumptions.purchase_month
        start_sav = max(ZERO, to_decimal(assumptions.starting_savings))
        target_amt = (
            to_decimal(assumptions.target_amount)
            if assumptions.target_amount
            else None
        )

        cur_bal = base_bal
        cum_sav = start_sav
        months_to_target: Optional[int] = None
        if target_amt is not None and cum_sav >= target_amt:
            months_to_target = 0

        series: List[Dict[str, Any]] = []
        for m in range(1, duration_months + 1):
            opening = cur_bal
            m_inc = max(ZERO, base_inc + inc_delta)
            m_exp = max(ZERO, base_exp + exp_delta)
            m_purch = purchase_amt if (purchase_amt > ZERO and m == purchase_month) else ZERO
            # Savings contribution is earmarked from cash flow, not double-counted as expense
            closing = opening + m_inc - m_exp - m_purch - sav_contrib
            cum_sav = cum_sav + sav_contrib
            if target_amt is not None and months_to_target is None and cum_sav >= target_amt:
                months_to_target = m

            series.append(
                {
                    "month_index": m,
                    "opening_balance": _fmt(opening),
                    "income": _fmt(m_inc),
                    "expenses": _fmt(m_exp),
                    "purchase_impact": _fmt(m_purch),
                    "savings_contribution": _fmt(sav_contrib),
                    "closing_balance": _fmt(closing),
                    "cumulative_savings": _fmt(cum_sav),
                }
            )
            cur_bal = closing

        return {
            "baseline_date": ref_date.isoformat(),
            "baseline_monthly_income": _fmt(base_inc),
            "baseline_monthly_expenses": _fmt(base_exp),
            "baseline_available_balance": _fmt(base_bal),
            "projected_final_balance": _fmt(cur_bal),
            "projected_total_savings": _fmt(cum_sav),
            "months_to_target": months_to_target,
            "monthly_series": series,
            "calculation_version": _CALC_VERSION,
        }

    def _row_to_response(self, row: Dict[str, Any]) -> SimulationResponse:
        assump = json.loads(row["assumptions_json"])
        res = json.loads(row["results_json"])
        return SimulationResponse(
            id=row["id"],
            user_id=row["user_id"],
            name=row["name"],
            scenario_type=row["scenario_type"],
            duration_months=int(row["duration_months"]),
            assumptions=SimulationAssumptions(**assump),
            baseline_date=row["baseline_date"],
            baseline_monthly_income=res["baseline_monthly_income"],
            baseline_monthly_expenses=res["baseline_monthly_expenses"],
            baseline_available_balance=res["baseline_available_balance"],
            projected_final_balance=res["projected_final_balance"],
            projected_total_savings=res["projected_total_savings"],
            months_to_target=res.get("months_to_target"),
            monthly_series=[SimulationMonthPoint(**p) for p in res.get("monthly_series", [])],
            calculation_version=row.get("calculation_version", _CALC_VERSION),
            is_hypothetical=True,
            is_archived=bool(row.get("is_archived", 0)),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def preview(
        self,
        user_id: str,
        payload: SimulationCreate,
        reference_date: Optional[date] = None,
    ) -> SimulationResponse:
        ref = reference_date or date.today()
        res = self._run_projection(
            user_id=user_id,
            name=payload.name.strip(),
            scenario_type=payload.scenario_type.value,
            duration_months=payload.duration_months,
            assumptions=payload.assumptions,
            ref_date=ref,
        )
        return SimulationResponse(
            name=payload.name.strip(),
            scenario_type=payload.scenario_type,
            duration_months=payload.duration_months,
            assumptions=payload.assumptions,
            baseline_date=res["baseline_date"],
            baseline_monthly_income=res["baseline_monthly_income"],
            baseline_monthly_expenses=res["baseline_monthly_expenses"],
            baseline_available_balance=res["baseline_available_balance"],
            projected_final_balance=res["projected_final_balance"],
            projected_total_savings=res["projected_total_savings"],
            months_to_target=res.get("months_to_target"),
            monthly_series=[SimulationMonthPoint(**p) for p in res["monthly_series"]],
            calculation_version=_CALC_VERSION,
            is_hypothetical=True,
        )

    def list_simulations(
        self, user_id: str, include_archived: bool = False
    ) -> List[SimulationResponse]:
        rows = self._repo.list_simulations(user_id, include_archived=include_archived)
        return [self._row_to_response(r) for r in rows]

    def get_simulation(
        self, user_id: str, sim_id: str
    ) -> Optional[SimulationResponse]:
        row = self._repo.get_simulation(user_id, sim_id)
        return self._row_to_response(row) if row else None

    def create_simulation(
        self,
        user_id: str,
        payload: SimulationCreate,
        reference_date: Optional[date] = None,
    ) -> SimulationResponse:
        ref = reference_date or date.today()
        res = self._run_projection(
            user_id=user_id,
            name=payload.name.strip(),
            scenario_type=payload.scenario_type.value,
            duration_months=payload.duration_months,
            assumptions=payload.assumptions,
            ref_date=ref,
        )
        row = self._repo.create_simulation(
            user_id,
            {
                "name": payload.name.strip(),
                "scenario_type": payload.scenario_type.value,
                "duration_months": payload.duration_months,
                "assumptions": payload.assumptions.model_dump(),
                "results": res,
                "baseline_date": ref.isoformat(),
                "calculation_version": _CALC_VERSION,
            },
        )
        return self._row_to_response(row)

    def update_simulation(
        self, user_id: str, sim_id: str, payload: SimulationUpdate
    ) -> Optional[SimulationResponse]:
        existing = self._repo.get_simulation(user_id, sim_id)
        if not existing:
            return None
        dur = payload.duration_months or int(existing["duration_months"])
        assump = payload.assumptions or SimulationAssumptions(
            **json.loads(existing["assumptions_json"])
        )
        ref = date.fromisoformat(existing["baseline_date"])
        res = self._run_projection(
            user_id=user_id,
            name=payload.name or existing["name"],
            scenario_type=existing["scenario_type"],
            duration_months=dur,
            assumptions=assump,
            ref_date=ref,
        )
        updated = self._repo.update_simulation(
            user_id,
            sim_id,
            {
                "name": payload.name.strip() if payload.name else None,
                "duration_months": payload.duration_months,
                "assumptions": assump.model_dump(),
                "results": res,
                "is_archived": payload.is_archived,
            },
        )
        return self._row_to_response(updated) if updated else None

    def delete_simulation(self, user_id: str, sim_id: str) -> bool:
        return self._repo.delete_simulation(user_id, sim_id)

    def compare(
        self, user_id: str, sim_a_id: str, sim_b_id: str
    ) -> SimulationCompareResponse:
        a = self.get_simulation(user_id, sim_a_id)
        b = self.get_simulation(user_id, sim_b_id)
        if not a or not b:
            raise LookupError("One or both simulation scenarios not found.")
        bal_diff = to_decimal(b.projected_final_balance) - to_decimal(
            a.projected_final_balance
        )
        sav_diff = to_decimal(b.projected_total_savings) - to_decimal(
            a.projected_total_savings
        )
        return SimulationCompareResponse(
            baseline_available_balance=a.baseline_available_balance,
            baseline_monthly_income=a.baseline_monthly_income,
            baseline_monthly_expenses=a.baseline_monthly_expenses,
            scenario_a=a,
            scenario_b=b,
            final_balance_diff_b_minus_a=_fmt(bal_diff),
            total_savings_diff_b_minus_a=_fmt(sav_diff),
        )

