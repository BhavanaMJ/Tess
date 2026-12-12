"""Feature 11: Savings Streaks Service — deterministic habit consistency engine."""

from __future__ import annotations

from calendar import monthrange
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

from ..domain.calculations import ZERO, to_decimal
from ..repositories.sqlite_repo import PiggySQLiteRepository
from ..schemas.models import (
    StreakCreate,
    StreakMilestoneResponse,
    StreakPeriodSummary,
    StreakResponse,
    StreakUpdate,
)

_MILESTONES = (3, 7, 14, 30, 50, 100, 365)


def _fmt(val: Decimal) -> str:
    return f"{val.quantize(Decimal('0.01')):.2f}"


def _iter_periods(
    start_date: date, ref_date: date, cadence: str
) -> List[Tuple[date, date]]:
    """Generate deterministic (period_start, period_end) tuples from start_date through ref_date."""
    if ref_date < start_date:
        return []
    periods: List[Tuple[date, date]] = []
    cur = start_date
    cad = cadence.upper()

    if cad == "DAILY":
        while cur <= ref_date and len(periods) < 400:
            periods.append((cur, cur))
            cur = cur + timedelta(days=1)
    elif cad == "WEEKLY":
        while cur <= ref_date and len(periods) < 200:
            p_end = cur + timedelta(days=6)
            periods.append((cur, p_end))
            cur = cur + timedelta(days=7)
    elif cad == "MONTHLY":
        y, m = cur.year, cur.month
        while date(y, m, 1) <= ref_date and len(periods) < 120:
            last_day = monthrange(y, m)[1]
            p_start = start_date if (y == start_date.year and m == start_date.month) else date(y, m, 1)
            p_end = date(y, m, last_day)
            periods.append((p_start, p_end))
            if m == 12:
                y, m = y + 1, 1
            else:
                m += 1
    return periods


class PiggyStreaksService:
    """Deterministic savings streaks using eligible jar contributions."""

    def __init__(self, repository: PiggySQLiteRepository) -> None:
        self._repo = repository

    def _compute_streak(
        self, user_id: str, row: Dict[str, Any], ref_date: date
    ) -> StreakResponse:
        s_date = date.fromisoformat(row["start_date"])
        min_amt = to_decimal(row["min_amount"])
        cadence = row["cadence"]

        contribs = self._repo.list_eligible_jar_contributions(
            user_id, linked_jar_id=row.get("linked_jar_id")
        )
        # Map contribution date (YYYY-MM-DD) -> list of Decimal amounts
        by_date: Dict[date, Decimal] = {}
        last_qual_date: Optional[str] = None
        for c in contribs:
            c_date_str = str(c["created_at"])[:10]
            try:
                c_d = date.fromisoformat(c_date_str)
            except ValueError:
                continue
            amt = to_decimal(c["amount"])
            by_date[c_d] = by_date.get(c_d, ZERO) + amt
            if c_d >= s_date and (last_qual_date is None or c_date_str > last_qual_date):
                last_qual_date = c_date_str

        periods = _iter_periods(s_date, ref_date, cadence)
        current_streak = 0
        longest_streak = 0
        total_ok = 0
        total_missed = 0
        cur_period_amt = ZERO
        next_deadline = ref_date.isoformat()
        summaries: List[StreakPeriodSummary] = []

        for p_start, p_end in periods:
            is_current = p_start <= ref_date <= p_end
            p_amt = sum(
                (amt for d, amt in by_date.items() if p_start <= d <= p_end),
                ZERO,
            )
            met = p_amt >= min_amt
            if is_current:
                cur_period_amt = p_amt
                next_deadline = p_end.isoformat()
                if met:
                    current_streak += 1
                    total_ok += 1
                    longest_streak = max(longest_streak, current_streak)
            else:
                if met:
                    current_streak += 1
                    total_ok += 1
                    longest_streak = max(longest_streak, current_streak)
                else:
                    current_streak = 0
                    total_missed += 1

            summaries.append(
                StreakPeriodSummary(
                    period_start=p_start.isoformat(),
                    period_end=p_end.isoformat(),
                    contributed_amount=_fmt(p_amt),
                    met=met,
                    is_current=is_current,
                )
            )

        for m in _MILESTONES:
            if longest_streak >= m:
                self._repo.upsert_streak_milestone(user_id, row["id"], m)

        milestones = [
            StreakMilestoneResponse(**m)
            for m in self._repo.list_streak_milestones(user_id, row["id"])
        ]
        cur_rem = max(ZERO, min_amt - cur_period_amt)

        return StreakResponse(
            id=row["id"],
            user_id=row["user_id"],
            name=row["name"],
            cadence=cadence,
            min_amount=_fmt(min_amt),
            start_date=row["start_date"],
            linked_jar_id=row.get("linked_jar_id"),
            status=row["status"],
            current_streak=current_streak,
            longest_streak=longest_streak,
            total_successful_periods=total_ok,
            total_missed_periods=total_missed,
            current_period_amount=_fmt(cur_period_amt),
            current_period_remaining=_fmt(cur_rem),
            next_deadline=next_deadline,
            last_qualifying_date=last_qual_date,
            recent_periods=summaries[-12:],
            milestones=milestones,
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def list_streaks(
        self,
        user_id: str,
        status: Optional[str] = None,
        reference_date: Optional[date] = None,
    ) -> List[StreakResponse]:
        ref = reference_date or date.today()
        rows = self._repo.list_savings_streaks(user_id, status=status)
        return [self._compute_streak(user_id, r, ref) for r in rows]

    def get_streak(
        self,
        user_id: str,
        streak_id: str,
        reference_date: Optional[date] = None,
    ) -> Optional[StreakResponse]:
        row = self._repo.get_savings_streak(user_id, streak_id)
        if not row:
            return None
        return self._compute_streak(user_id, row, reference_date or date.today())

    def create_streak(self, user_id: str, payload: StreakCreate) -> StreakResponse:
        min_amt = to_decimal(payload.min_amount)
        if min_amt <= ZERO:
            raise ValueError("Minimum qualifying contribution must be greater than zero.")
        if payload.linked_jar_id:
            jar = self._repo.get_savings_jar(user_id, payload.linked_jar_id)
            if not jar:
                raise LookupError("Linked savings jar not found")
        row = self._repo.create_savings_streak(
            user_id,
            {
                "name": payload.name.strip(),
                "cadence": payload.cadence.value,
                "min_amount": _fmt(min_amt),
                "start_date": payload.start_date,
                "linked_jar_id": payload.linked_jar_id,
            },
        )
        return self._compute_streak(user_id, row, date.today())

    def update_streak(
        self, user_id: str, streak_id: str, payload: StreakUpdate
    ) -> Optional[StreakResponse]:
        updates: Dict[str, Any] = {}
        if payload.name is not None:
            updates["name"] = payload.name.strip()
        if payload.min_amount is not None:
            m = to_decimal(payload.min_amount)
            if m <= ZERO:
                raise ValueError("Minimum qualifying contribution must be greater than zero.")
            updates["min_amount"] = _fmt(m)
        row = self._repo.update_savings_streak(user_id, streak_id, updates)
        return self._compute_streak(user_id, row, date.today()) if row else None

    def transition_status(
        self, user_id: str, streak_id: str, target_status: str
    ) -> Optional[StreakResponse]:
        row = self._repo.get_savings_streak(user_id, streak_id)
        if not row:
            return None
        cur = row["status"]
        if cur == "ENDED":
            raise ValueError("Cannot transition an ENDED streak.")
        if target_status == "PAUSED" and cur != "ACTIVE":
            raise ValueError("Only ACTIVE streaks can be paused.")
        if target_status == "ACTIVE" and cur != "PAUSED":
            raise ValueError("Only PAUSED streaks can be resumed.")

        now_iso = datetime.now(timezone.utc).isoformat()
        updates: Dict[str, Any] = {"status": target_status}
        if target_status == "PAUSED":
            updates["paused_at"] = now_iso
        elif target_status == "ENDED":
            updates["ended_at"] = now_iso
        updated = self._repo.update_savings_streak(user_id, streak_id, updates)
        return self._compute_streak(user_id, updated, date.today()) if updated else None

