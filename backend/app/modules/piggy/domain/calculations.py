"""Decimal-safe Financial Calculation Engine for Piggy.

All monetary calculations strictly use Python's `decimal.Decimal` with
`ROUND_HALF_UP` and never binary floating-point arithmetic.
"""

from datetime import date
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from typing import Dict, Iterable, List, Optional, Tuple


CENT = Decimal("0.01")
ZERO = Decimal("0.00")
HUNDRED = Decimal("100")


def to_decimal(value: object, default: Decimal = ZERO) -> Decimal:
    """Safely parse a string, int, or Decimal into a quantized Decimal(0.01)."""
    if value is None:
        return default
    if isinstance(value, Decimal):
        return value.quantize(CENT, rounding=ROUND_HALF_UP)
    if isinstance(value, float):
        # Convert via str to avoid binary float representation artifacts
        value = str(value)
    try:
        parsed = Decimal(str(value).strip())
        if not parsed.is_finite():
            return default
        return parsed.quantize(CENT, rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError):
        return default


def parse_decimal_strict(value: object) -> Decimal:
    """Strictly parse a monetary input into a finite quantized Decimal(0.01)."""
    if value is None:
        raise ValueError("Monetary amount is required.")
    if isinstance(value, float):
        value = str(value)
    try:
        parsed = Decimal(str(value).strip())
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"Invalid monetary amount: {value!r}") from exc
    if not parsed.is_finite():
        raise ValueError(f"Non-finite monetary amount: {value!r}")
    return parsed.quantize(CENT, rounding=ROUND_HALF_UP)


def format_decimal_str(value: Decimal) -> str:
    return str(value.quantize(CENT, rounding=ROUND_HALF_UP))


def calculate_net_savings(total_income: Decimal, total_expenses: Decimal) -> Decimal:
    """Net savings = Total income - Total expenses."""
    return (total_income - total_expenses).quantize(CENT, rounding=ROUND_HALF_UP)


def calculate_savings_rate(total_income: Decimal, net_savings: Decimal) -> Decimal:
    """Savings rate = (Net savings / Total income) * 100. Safe when income <= 0."""
    if total_income <= ZERO:
        return ZERO
    rate = (net_savings / total_income) * HUNDRED
    return rate.quantize(CENT, rounding=ROUND_HALF_UP)


def calculate_budget_utilization(actual_spending: Decimal, budget_amount: Decimal) -> Decimal:
    """Budget utilization = (Actual spending / Budget amount) * 100. Safe when budget <= 0."""
    if budget_amount <= ZERO:
        return ZERO
    util = (actual_spending / budget_amount) * HUNDRED
    return util.quantize(CENT, rounding=ROUND_HALF_UP)


def calculate_goal_progress(saved_amount: Decimal, target_amount: Decimal) -> Decimal:
    """Progress = MIN(Saved amount / Target amount, 1) * 100. Safe when target <= 0."""
    if target_amount <= ZERO:
        return ZERO
    ratio = saved_amount / target_amount
    if ratio > Decimal("1"):
        ratio = Decimal("1")
    elif ratio < Decimal("0"):
        ratio = Decimal("0")
    return (ratio * HUNDRED).quantize(CENT, rounding=ROUND_HALF_UP)


def is_effective_transaction(tx: dict) -> bool:
    """Simulated, reversed, or deleted transactions must never affect calculations."""
    if int(tx.get("is_deleted", 0)) != 0:
        return False
    if int(tx.get("is_reversed", 0)) != 0:
        return False
    if int(tx.get("is_simulated", 0)) != 0:
        return False
    return True


def calculate_balances(
    accounts: Iterable[dict],
    transactions: Iterable[dict],
    jar_ids: Optional[Iterable[str]] = None,
) -> Dict[str, Decimal]:
    """Calculate total available balance and separated emergency fund balance.

    Accounting rules:
    - Opening balances of active non-emergency accounts contribute to available_balance.
    - Opening balances of active emergency accounts contribute to emergency_fund_balance.
    - INCOME (effective) adds to available_balance (or emergency_fund_balance if account is emergency).
    - EXPENSE (effective) subtracts from available_balance (or emergency_fund_balance if account is emergency).
    - SAVINGS_ALLOCATION (effective): not income, not expense. If target_account is emergency, moves
      funds from available_balance to emergency_fund_balance; if allocated to a jar (no target or
      non-operating jar), subtracts from available_balance so spendable balance stays accurate.
    - INTERNAL_TRANSFER (effective): not income, not expense. Net effect on available_balance is 0
      unless moving between an operating account and an emergency fund account.
    - Emergency funds are never double-counted in available_balance.
    """
    emergency_ids = set()
    jar_id_set = set(jar_ids or ())
    available = ZERO
    emergency = ZERO

    for acc in accounts:
        if int(acc.get("is_active", 1)) == 0:
            continue
        opening = to_decimal(acc.get("opening_balance"))
        if int(acc.get("is_emergency_fund", 0)) != 0 or acc.get("account_type") == "EMERGENCY_FUND":
            emergency_ids.add(acc["id"])
            emergency += opening
        else:
            available += opening

    total_income_all_time = ZERO
    total_expense_all_time = ZERO

    for tx in transactions:
        if not is_effective_transaction(tx):
            continue
        amt = to_decimal(tx.get("amount"))
        if amt < ZERO:
            amt = -amt
        tx_type = (tx.get("transaction_type") or "").upper()
        src_acc = tx.get("account_id")
        dst_acc = tx.get("target_account_id")

        if tx_type == "INCOME":
            total_income_all_time += amt
            if src_acc and src_acc in emergency_ids:
                emergency += amt
            else:
                available += amt
        elif tx_type == "EXPENSE":
            total_expense_all_time += amt
            if src_acc and src_acc in emergency_ids:
                emergency -= amt
            elif src_acc and src_acc in jar_id_set:
                # Jar-funded expense: already deducted from available_balance at contribution time
                pass
            else:
                available -= amt
        elif tx_type == "SAVINGS_ALLOCATION":
            # Not income, not expense. Moves spendable funds into/out of savings jar or emergency fund.
            if dst_acc == "__AVAILABLE__":
                if src_acc not in emergency_ids:
                    available += amt
            elif dst_acc and dst_acc in emergency_ids:
                if src_acc not in emergency_ids:
                    available -= amt
                    emergency += amt
            elif src_acc not in emergency_ids:
                available -= amt
        elif tx_type == "INTERNAL_TRANSFER":
            # Not income, not expense. Only shifts totals if crossing emergency boundary.
            src_is_emg = src_acc in emergency_ids if src_acc else False
            dst_is_emg = dst_acc in emergency_ids if dst_acc else False
            if not src_is_emg and dst_is_emg:
                available -= amt
                emergency += amt
            elif src_is_emg and not dst_is_emg:
                emergency -= amt
                available += amt

    return {
        "available_balance": available.quantize(CENT, rounding=ROUND_HALF_UP),
        "emergency_fund_balance": emergency.quantize(CENT, rounding=ROUND_HALF_UP),
        "total_income_all_time": total_income_all_time.quantize(CENT, rounding=ROUND_HALF_UP),
        "total_expense_all_time": total_expense_all_time.quantize(CENT, rounding=ROUND_HALF_UP),
    }


def summarize_period_transactions(
    transactions: Iterable[dict],
    start_date: str,
    end_date: str,
) -> Dict[str, object]:
    """Summarize INCOME and EXPENSE within [start_date, end_date] inclusive.

    Excludes SAVINGS_ALLOCATION, INTERNAL_TRANSFER, simulated, reversed, and deleted rows.
    """
    income = ZERO
    expenses = ZERO
    category_expenses: Dict[str, Decimal] = {}

    for tx in transactions:
        if not is_effective_transaction(tx):
            continue
        tx_date = tx.get("transaction_date", "")
        if not (start_date <= tx_date <= end_date):
            continue
        tx_type = (tx.get("transaction_type") or "").upper()
        amt = to_decimal(tx.get("amount"))
        if amt < ZERO:
            amt = -amt

        if tx_type == "INCOME":
            income += amt
        elif tx_type == "EXPENSE":
            expenses += amt
            cat = tx.get("category") or "Other"
            category_expenses[cat] = category_expenses.get(cat, ZERO) + amt

    net = calculate_net_savings(income, expenses)
    rate = calculate_savings_rate(income, net)

    return {
        "income": income.quantize(CENT, rounding=ROUND_HALF_UP),
        "expenses": expenses.quantize(CENT, rounding=ROUND_HALF_UP),
        "net_savings": net,
        "savings_rate": rate,
        "category_expenses": {
            k: v.quantize(CENT, rounding=ROUND_HALF_UP)
            for k, v in sorted(category_expenses.items(), key=lambda item: item[1], reverse=True)
        },
    }


def estimate_jar_completion_date(
    saved_amount: Decimal,
    target_amount: Decimal,
    monthly_savings_pace: Decimal,
    reference_date: date,
) -> Optional[str]:
    """Estimate completion date only when remaining > 0 and monthly_savings_pace > 0."""
    if target_amount <= ZERO or saved_amount >= target_amount:
        return None
    if monthly_savings_pace <= ZERO:
        return None
    remaining = target_amount - saved_amount
    months_needed = int((remaining / monthly_savings_pace).to_integral_value(rounding=ROUND_HALF_UP))
    if months_needed < 1:
        months_needed = 1
    if months_needed > 240:  # Cap unreasonable >20yr projections
        return None
    # Add months safely
    total_months = (reference_date.year * 12 + (reference_date.month - 1)) + months_needed
    year = total_months // 12
    month = (total_months % 12) + 1
    day = min(reference_date.day, 28)
    return date(year, month, day).isoformat()


def classify_bill_status(raw_status: str, due_date_str: str, reference_date: date) -> Tuple[str, int]:
    """Classify bill effective status without ever auto-completing a bill.

    Returns (effective_status, days_until_due).
    """
    status_upper = (raw_status or "SCHEDULED").upper()
    try:
        due = date.fromisoformat(due_date_str)
    except ValueError:
        return status_upper, 0

    days_until = (due - reference_date).days
    if status_upper in ("PAID", "CANCELLED"):
        return status_upper, days_until
    if days_until < 0:
        return "OVERDUE", days_until
    return status_upper, days_until



def compute_next_occurrence(
    current_date: date,
    anchor_day: int,
    frequency: str,
) -> date:
    """Compute the next occurrence date deterministically without month-end drift.

    For MONTHLY/QUARTERLY/YEARLY schedules, `anchor_day` (1..31) is preserved
    and clamped to the last valid day of the target month.
    """
    from calendar import monthrange
    from datetime import timedelta

    freq = frequency.upper()
    if freq == "DAILY":
        return current_date + timedelta(days=1)
    if freq == "WEEKLY":
        return current_date + timedelta(days=7)
    if freq == "BIWEEKLY":
        return current_date + timedelta(days=14)
    if freq == "MONTHLY":
        total_m = (current_date.year * 12 + (current_date.month - 1)) + 1
        ny, nm = total_m // 12, (total_m % 12) + 1
        day = min(anchor_day, monthrange(ny, nm)[1])
        return date(ny, nm, day)
    if freq == "QUARTERLY":
        total_m = (current_date.year * 12 + (current_date.month - 1)) + 3
        ny, nm = total_m // 12, (total_m % 12) + 1
        day = min(anchor_day, monthrange(ny, nm)[1])
        return date(ny, nm, day)
    if freq == "YEARLY":
        ny = current_date.year + 1
        nm = current_date.month
        day = min(anchor_day, monthrange(ny, nm)[1])
        return date(ny, nm, day)
    raise ValueError(f"Unsupported recurrence frequency: {frequency}")
