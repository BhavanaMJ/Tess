"""Feature 15: Emergency Fund Tracker Service."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from typing import Any, List, Optional

from ..domain.calculations import ZERO, to_decimal
from ..repositories.sqlite_repo import PiggySQLiteRepository
from ..schemas.models import (
    EmergencyFundActivityResponse,
    EmergencyFundContributionRequest,
    EmergencyFundResponse,
    EmergencyFundSetupRequest,
    EmergencyFundWithdrawalRequest,
)


def _fmt(val: Decimal) -> str:
    return f"{val.quantize(Decimal('0.01')):.2f}"


class PiggyEmergencyFundService:
    """Authoritative, Decimal-safe Emergency Fund Tracker."""

    def __init__(self, repository: PiggySQLiteRepository, dashboard_service: Any) -> None:
        self._repo = repository
        self._dash = dashboard_service

    def _build_response(self, user_id: str, row: Optional[dict]) -> EmergencyFundResponse:
        if not row:
            return EmergencyFundResponse(
                user_id=user_id,
                is_configured=False,
                recommendation="Set up your emergency fund target based on monthly essential expenses.",
            )

        ess = to_decimal(row["monthly_essential_expenses"])
        months = int(row["target_coverage_months"])
        target = to_decimal(row["target_amount"])

        linked_jar_id = row.get("linked_jar_id")
        if linked_jar_id:
            jar = self._repo.get_savings_jar(user_id, linked_jar_id)
            bal = to_decimal(jar["saved_amount"]) if jar else ZERO
            jar_acts = self._repo.list_jar_activities(user_id, linked_jar_id)
            activities = [
                EmergencyFundActivityResponse(
                    id=a["id"],
                    fund_id=row["id"],
                    activity_type=a["activity_type"],
                    amount=a["amount"],
                    reason=None,
                    notes=a.get("note"),
                    activity_date=str(a["created_at"])[:10],
                    is_reversed=bool(a.get("is_reversed", 0)),
                    reversed_at=a.get("reversed_at"),
                    created_at=a["created_at"],
                )
                for a in jar_acts[:20]
            ]
        else:
            bal = to_decimal(row["protected_balance"])
            raw_acts = self._repo.list_emergency_fund_activities(user_id, row["id"])
            activities = [
                EmergencyFundActivityResponse(
                    id=a["id"],
                    fund_id=a["fund_id"],
                    activity_type=a["activity_type"],
                    amount=a["amount"],
                    reason=a.get("reason"),
                    notes=a.get("notes"),
                    activity_date=a["activity_date"],
                    is_reversed=bool(a.get("is_reversed", 0)),
                    reversed_at=a.get("reversed_at"),
                    created_at=a["created_at"],
                )
                for a in raw_acts[:20]
            ]

        remaining = max(ZERO, target - bal)
        pct = min(Decimal("100.00"), (bal / target) * Decimal("100")) if target > ZERO else ZERO
        cov: Optional[str] = _fmt(bal / ess) if ess > ZERO else None

        if bal <= ZERO:
            rec = "Start with small, steady contributions to build your initial 1-month buffer."
        elif cov is not None and Decimal(cov) < Decimal("1.00"):
            rec = "Your reserve is below 1 month of essential expenses. Keep building steadily."
        elif bal >= target and target > ZERO:
            rec = f"Target achieved! You have {cov or months} months of essential expenses protected."
        else:
            rec = f"Progressing well — ₹{_fmt(remaining)} remaining to reach your {months}-month target."

        return EmergencyFundResponse(
            id=row["id"],
            user_id=user_id,
            is_configured=True,
            name=row["name"],
            target_coverage_months=months,
            monthly_essential_expenses=_fmt(ess),
            target_amount=_fmt(target),
            current_balance=_fmt(bal),
            remaining_amount=_fmt(remaining),
            progress_pct=_fmt(pct),
            coverage_months=cov,
            linked_jar_id=linked_jar_id,
            monthly_contribution_target=row.get("monthly_contribution_target"),
            status=row["status"],
            recommendation=rec,
            recent_activities=activities,
        )

    def get_fund(self, user_id: str) -> EmergencyFundResponse:
        row = self._repo.get_emergency_fund(user_id)
        return self._build_response(user_id, row)

    def setup_fund(
        self, user_id: str, payload: EmergencyFundSetupRequest
    ) -> EmergencyFundResponse:
        ess = to_decimal(payload.monthly_essential_expenses)
        if ess < ZERO:
            raise ValueError("Monthly essential expenses cannot be negative.")
        if payload.linked_jar_id:
            jar = self._repo.get_savings_jar(user_id, payload.linked_jar_id)
            if not jar:
                raise LookupError("Linked savings jar not found")
        target = ess * Decimal(payload.target_coverage_months)
        m_target: Optional[str] = None
        if payload.monthly_contribution_target:
            mt = to_decimal(payload.monthly_contribution_target)
            if mt < ZERO:
                raise ValueError("Monthly contribution target cannot be negative.")
            m_target = _fmt(mt)

        row = self._repo.upsert_emergency_fund(
            user_id,
            {
                "name": payload.name.strip(),
                "target_coverage_months": payload.target_coverage_months,
                "monthly_essential_expenses": _fmt(ess),
                "target_amount": _fmt(target),
                "linked_jar_id": payload.linked_jar_id,
                "monthly_contribution_target": m_target,
                "status": payload.status,
            },
        )
        return self._build_response(user_id, row)

    def contribute(
        self, user_id: str, payload: EmergencyFundContributionRequest
    ) -> EmergencyFundResponse:
        row = self._repo.get_emergency_fund(user_id)
        if not row:
            raise LookupError("Emergency fund not configured")
        amt = to_decimal(payload.amount)
        if amt <= ZERO:
            raise ValueError("Contribution amount must be greater than zero.")

        if row.get("linked_jar_id"):
            self._dash.contribute_to_jar(
                user_id,
                row["linked_jar_id"],
                SimpleNamespace(amount=_fmt(amt), note=payload.notes),
            )
        else:
            a_date = payload.activity_date or date.today().isoformat()
            self._repo.record_emergency_fund_activity(
                user_id=user_id,
                fund_id=row["id"],
                activity_type="CONTRIBUTION",
                amount=_fmt(amt),
                activity_date=a_date,
                notes=payload.notes,
            )
        return self.get_fund(user_id)

    def withdraw(
        self, user_id: str, payload: EmergencyFundWithdrawalRequest
    ) -> EmergencyFundResponse:
        row = self._repo.get_emergency_fund(user_id)
        if not row:
            raise LookupError("Emergency fund not configured")
        amt = to_decimal(payload.amount)
        if amt <= ZERO:
            raise ValueError("Withdrawal amount must be greater than zero.")

        if row.get("linked_jar_id"):
            self._dash.withdraw_from_jar(
                user_id,
                row["linked_jar_id"],
                SimpleNamespace(
                    amount=_fmt(amt),
                    note=f"{payload.reason}: {payload.notes}" if payload.notes else payload.reason,
                ),
            )
        else:
            a_date = payload.activity_date or date.today().isoformat()
            self._repo.record_emergency_fund_activity(
                user_id=user_id,
                fund_id=row["id"],
                activity_type="WITHDRAWAL",
                amount=_fmt(amt),
                activity_date=a_date,
                reason=payload.reason.strip(),
                notes=payload.notes,
            )
        return self.get_fund(user_id)

    def reverse_activity(self, user_id: str, activity_id: str) -> EmergencyFundResponse:
        row = self._repo.get_emergency_fund(user_id)
        if not row:
            raise LookupError("Emergency fund not configured")
        if row.get("linked_jar_id"):
            self._dash.reverse_jar_activity(user_id, row["linked_jar_id"], activity_id)
        else:
            self._repo.reverse_emergency_fund_activity(user_id, row["id"], activity_id)
        return self.get_fund(user_id)
