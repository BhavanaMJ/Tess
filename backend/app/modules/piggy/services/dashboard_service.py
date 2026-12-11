"""Piggy Financial Dashboard Application Service."""

from calendar import monthrange
import csv
from datetime import date
from decimal import Decimal
import io
import logging
from typing import Any, Dict, List, Optional, Tuple

from app.platform.events import DomainEvent, InProcessEventBus
from app.platform.notifications import (
    NotificationCategory,
    PlatformNotificationService,
)
from app.platform.storage import BaseStorageBackend, LocalDiskStorage

from ..config import piggy_settings
from ..domain.calculations import (
    ZERO,
    calculate_balances,
    calculate_budget_utilization,
    calculate_goal_progress,
    calculate_net_savings,
    calculate_savings_rate,
    classify_bill_status,
    estimate_jar_completion_date,
    format_decimal_str,
    is_effective_transaction,
    parse_decimal_strict,
    summarize_period_transactions,
    to_decimal,
)
from ..repositories.sqlite_repo import PiggySQLiteRepository
from ..schemas.models import (
    AccountCreate,
    AccountResponse,
    AttachmentResponse,
    BalanceSummary,
    BillCreate,
    BillResponse,
    BillUpdate,
    BudgetCategoryHighlight,
    BudgetOverview,
    BudgetRecordResponse,
    BudgetUpsert,
    CategoryCreate,
    CategoryResponse,
    CategoryUpdate,
    DashboardResponse,
    FinancialInsight,
    JarActivityResponse,
    JarAmountRequest,
    JarMilestone,
    JarProgressResponse,
    JarPurchaseConfirmationRequest,
    JarPurchaseConfirmationResponse,
    MonthlyChartPoint,
    PeriodFinancialSummary,
    PeriodInfo,
    ReportingPeriod,
    SavingsGoalsOverview,
    SavingsJarCreate,
    SavingsJarResponse,
    SavingsJarUpdate,
    SubcategoryCreate,
    SubcategoryResponse,
    TransactionCreate,
    TransactionResponse,
    TransactionUpdate,
)

logger = logging.getLogger(__name__)

_MONTH_NAMES = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]


def _shift_month(year: int, month: int, delta: int) -> Tuple[int, int]:
    total = (year * 12 + (month - 1)) + delta
    return total // 12, (total % 12) + 1


def _month_bounds(year: int, month: int) -> Tuple[date, date]:
    last_day = monthrange(year, month)[1]
    return date(year, month, 1), date(year, month, last_day)


def _resolve_period(
    period: ReportingPeriod, ref_date: date
) -> Tuple[str, date, date, date, date, int]:
    """Return (label, start, end, prev_start, prev_end, chart_months)."""
    y, m = ref_date.year, ref_date.month
    if period == ReportingPeriod.THIS_MONTH:
        start, end = _month_bounds(y, m)
        py, pm = _shift_month(y, m, -1)
        p_start, p_end = _month_bounds(py, pm)
        return "This Month", start, end, p_start, p_end, 6
    if period == ReportingPeriod.LAST_MONTH:
        ly, lm = _shift_month(y, m, -1)
        start, end = _month_bounds(ly, lm)
        py, pm = _shift_month(ly, lm, -1)
        p_start, p_end = _month_bounds(py, pm)
        return "Last Month", start, end, p_start, p_end, 6
    if period == ReportingPeriod.LAST_3_MONTHS:
        sy, sm = _shift_month(y, m, -2)
        start, _ = _month_bounds(sy, sm)
        _, end = _month_bounds(y, m)
        psy, psm = _shift_month(sy, sm, -3)
        pey, pem = _shift_month(sy, sm, -1)
        p_start, _ = _month_bounds(psy, psm)
        _, p_end = _month_bounds(pey, pem)
        return "Last 3 Months", start, end, p_start, p_end, 3
    if period == ReportingPeriod.LAST_6_MONTHS:
        sy, sm = _shift_month(y, m, -5)
        start, _ = _month_bounds(sy, sm)
        _, end = _month_bounds(y, m)
        psy, psm = _shift_month(sy, sm, -6)
        pey, pem = _shift_month(sy, sm, -1)
        p_start, _ = _month_bounds(psy, psm)
        _, p_end = _month_bounds(pey, pem)
        return "Last 6 Months", start, end, p_start, p_end, 6
    # THIS_YEAR
    start = date(y, 1, 1)
    end = date(y, 12, 31)
    p_start = date(y - 1, 1, 1)
    p_end = date(y - 1, 12, 31)
    return f"Year {y}", start, end, p_start, p_end, m


class PiggyDashboardService:
    def __init__(
        self,
        repository: PiggySQLiteRepository,
        event_bus: Optional[InProcessEventBus] = None,
        notification_service: Optional[PlatformNotificationService] = None,
        storage: Optional[BaseStorageBackend] = None,
    ) -> None:
        self._repo = repository
        self._event_bus = event_bus
        self._notifications = notification_service
        self._storage = storage or LocalDiskStorage()

    def _emit_event(self, event_name: str, user_id: str, payload: Dict[str, Any]) -> None:
        if not self._event_bus:
            return
        try:
            self._event_bus.publish(
                DomainEvent(
                    event_name=event_name,
                    source_module="piggy",
                    user_id=user_id,
                    payload=payload,
                )
            )
        except Exception as exc:
            logger.warning("[Piggy] Failed to publish event %s: %s", event_name, exc)

    # ── Accounts ─────────────────────────────────────────────────────────────

    def list_accounts(self, user_id: str) -> List[AccountResponse]:
        rows = self._repo.list_accounts(user_id)
        return [self._to_account_response(r) for r in rows]

    def create_account(self, user_id: str, payload: AccountCreate) -> AccountResponse:
        amt = parse_decimal_strict(payload.opening_balance)
        if amt < ZERO:
            raise ValueError("Opening balance cannot be negative.")
        row = self._repo.create_account(user_id, payload.model_dump())
        return self._to_account_response(row)

    # ── Transactions ─────────────────────────────────────────────────────────

    def list_transactions(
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
    ) -> List[TransactionResponse]:
        rows = self._repo.query_transactions(
            user_id=user_id,
            q=q,
            tx_type=tx_type,
            category=category,
            category_id=category_id,
            subcategory=subcategory,
            payment_method=payment_method,
            start_date=start_date,
            end_date=end_date,
            sort_by=sort_by,
            limit=limit,
            offset=offset,
        )
        return [self._to_tx_response(r) for r in rows]

    def export_transactions_csv(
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
    ) -> str:
        rows = self._repo.query_transactions(
            user_id=user_id,
            q=q,
            tx_type=tx_type,
            category=category,
            category_id=category_id,
            subcategory=subcategory,
            payment_method=payment_method,
            start_date=start_date,
            end_date=end_date,
            sort_by=sort_by,
            limit=10000,
            offset=0,
        )
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow([
            "Transaction Date",
            "Transaction Type",
            "Amount",
            "Currency",
            "Category",
            "Subcategory",
            "Description",
            "Payment Method",
            "Notes",
        ])
        for r in rows:
            writer.writerow([
                r["transaction_date"],
                r["transaction_type"],
                r["amount"],
                r["currency"],
                r["category"],
                r.get("subcategory") or "",
                r["title"],
                r.get("payment_method") or "",
                r.get("notes") or "",
            ])
        return buf.getvalue()

    def get_transaction(self, user_id: str, tx_id: str) -> Optional[TransactionResponse]:
        row = self._repo.get_transaction(user_id, tx_id)
        return self._to_tx_response(row) if row else None

    def create_transaction(self, user_id: str, payload: TransactionCreate) -> TransactionResponse:
        amt = parse_decimal_strict(payload.amount)
        if amt <= ZERO:
            raise ValueError("Transaction amount must be greater than zero.")
        row = self._repo.create_transaction(user_id, payload.model_dump())
        self._emit_event(
            "piggy.transaction.created",
            user_id,
            {"transaction_id": row["id"], "type": row["transaction_type"], "amount": row["amount"]},
        )
        return self._to_tx_response(row)

    def update_transaction(
        self, user_id: str, tx_id: str, payload: TransactionUpdate
    ) -> Optional[TransactionResponse]:
        data = payload.model_dump(exclude_unset=True)
        if "amount" in data and data["amount"] is not None:
            if parse_decimal_strict(data["amount"]) <= ZERO:
                raise ValueError("Transaction amount must be greater than zero.")
        row = self._repo.update_transaction(user_id, tx_id, data)
        if row:
            self._emit_event(
                "piggy.transaction.updated",
                user_id,
                {"transaction_id": row["id"]},
            )
            return self._to_tx_response(row)
        return None

    def delete_transaction(self, user_id: str, tx_id: str) -> bool:
        deleted = self._repo.soft_delete_transaction(user_id, tx_id)
        if deleted:
            self._emit_event(
                "piggy.transaction.deleted",
                user_id,
                {"transaction_id": tx_id},
            )
        return deleted

    # ── Savings Jars ─────────────────────────────────────────────────────────

    def list_savings_jars(
        self, user_id: str, reference_date: Optional[date] = None
    ) -> List[SavingsJarResponse]:
        ref = reference_date or date.today()
        rows = self._repo.list_savings_jars(user_id)
        txs = self._repo.list_all_transactions(user_id)
        monthly_pace = self._estimate_monthly_savings_pace(txs, ref)
        return [self._to_jar_response(r, monthly_pace, ref) for r in rows]

    def create_savings_jar(self, user_id: str, payload: SavingsJarCreate) -> SavingsJarResponse:
        target = parse_decimal_strict(payload.target_amount)
        saved = parse_decimal_strict(payload.saved_amount)
        if target <= ZERO:
            raise ValueError("Savings jar target amount must be greater than zero.")
        if saved < ZERO:
            raise ValueError("Saved amount cannot be negative.")
        row = self._repo.create_savings_jar(user_id, payload.model_dump())
        ref = date.today()
        txs = self._repo.list_all_transactions(user_id)
        monthly_pace = self._estimate_monthly_savings_pace(txs, ref)
        return self._to_jar_response(row, monthly_pace, ref)

    def update_savings_jar(
        self, user_id: str, jar_id: str, payload: SavingsJarUpdate
    ) -> Optional[SavingsJarResponse]:
        existing = self._repo.get_savings_jar(user_id, jar_id)
        if not existing:
            return None

        updates = payload.model_dump(exclude_unset=True)
        add_amt_raw = updates.pop("add_amount", None)

        new_target = (
            parse_decimal_strict(updates["target_amount"])
            if "target_amount" in updates and updates["target_amount"] is not None
            else to_decimal(existing["target_amount"])
        )
        if new_target <= ZERO:
            raise ValueError("Savings jar target amount must be greater than zero.")

        if add_amt_raw is not None:
            add_amt = parse_decimal_strict(add_amt_raw)
            if add_amt <= ZERO:
                raise ValueError("Added savings amount must be greater than zero.")
            new_saved = to_decimal(existing["saved_amount"]) + add_amt
            updates["saved_amount"] = format_decimal_str(new_saved)
        elif "saved_amount" in updates and updates["saved_amount"] is not None:
            new_saved = parse_decimal_strict(updates["saved_amount"])
            if new_saved < ZERO:
                raise ValueError("Saved amount cannot be negative.")
            updates["saved_amount"] = format_decimal_str(new_saved)
        else:
            new_saved = to_decimal(existing["saved_amount"])

        if "target_amount" in updates and updates["target_amount"] is not None:
            updates["target_amount"] = format_decimal_str(new_target)

        if "status" not in updates or updates["status"] is None:
            if new_saved >= new_target:
                updates["status"] = "COMPLETED"
            elif existing["status"] == "COMPLETED":
                updates["status"] = "ACTIVE"

        row = self._repo.update_savings_jar(user_id, jar_id, updates)
        if not row:
            return None
        ref = date.today()
        txs = self._repo.list_all_transactions(user_id)
        monthly_pace = self._estimate_monthly_savings_pace(txs, ref)
        return self._to_jar_response(row, monthly_pace, ref)

    def delete_savings_jar(self, user_id: str, jar_id: str) -> bool:
        return self._repo.delete_savings_jar(user_id, jar_id)

    # ── Budgets ──────────────────────────────────────────────────────────────

    def list_budgets(
        self, user_id: str, period_month: Optional[str] = None
    ) -> List[BudgetRecordResponse]:
        rows = self._repo.list_budgets(user_id, period_month=period_month)
        return [self._to_budget_record(r) for r in rows]

    def upsert_budget(self, user_id: str, payload: BudgetUpsert) -> BudgetRecordResponse:
        amt = parse_decimal_strict(payload.budget_amount)
        if amt <= ZERO:
            raise ValueError("Budget amount must be greater than zero.")
        row = self._repo.upsert_budget(user_id, payload.model_dump())
        return self._to_budget_record(row)

    # ── Bills ────────────────────────────────────────────────────────────────

    def list_bills(
        self, user_id: str, reference_date: Optional[date] = None
    ) -> List[BillResponse]:
        ref = reference_date or date.today()
        rows = self._repo.list_bills(user_id)
        return [self._to_bill_response(r, ref) for r in rows]

    def create_bill(self, user_id: str, payload: BillCreate) -> BillResponse:
        amt = parse_decimal_strict(payload.amount)
        if amt <= ZERO:
            raise ValueError("Bill amount must be greater than zero.")
        row = self._repo.create_bill(user_id, payload.model_dump())
        return self._to_bill_response(row, date.today())

    def update_bill(
        self, user_id: str, bill_id: str, payload: BillUpdate
    ) -> Optional[BillResponse]:
        data = payload.model_dump(exclude_unset=True)
        if "amount" in data and data["amount"] is not None:
            if parse_decimal_strict(data["amount"]) <= ZERO:
                raise ValueError("Bill amount must be greater than zero.")
        row = self._repo.update_bill(user_id, bill_id, data)
        return self._to_bill_response(row, date.today()) if row else None

    # ── Dashboard Aggregation ────────────────────────────────────────────────

    def get_dashboard(
        self,
        user_id: str,
        period: ReportingPeriod = ReportingPeriod.THIS_MONTH,
        reference_date: Optional[date] = None,
    ) -> DashboardResponse:
        ref = reference_date or date.today()
        label, start, end, p_start, p_end, chart_months = _resolve_period(period, ref)

        accounts = self._repo.list_accounts(user_id)
        transactions = self._repo.list_all_transactions(user_id)
        jars = self._repo.list_savings_jars(user_id)
        period_month = f"{end.year:04d}-{end.month:02d}"
        budgets = self._repo.list_budgets(user_id, period_month=period_month)
        bills = self._repo.list_bills(user_id)

        # 1. Balances
        bal = calculate_balances(accounts, transactions, jar_ids=[j["id"] for j in jars])
        opening_total = sum(
            (
                to_decimal(a["opening_balance"])
                for a in accounts
                if int(a.get("is_active", 1)) != 0
                and int(a.get("is_emergency_fund", 0)) == 0
                and a.get("account_type") != "EMERGENCY_FUND"
            ),
            ZERO,
        )

        # 2. Period summaries
        cur_sum = summarize_period_transactions(
            transactions, start.isoformat(), end.isoformat()
        )
        prev_sum = summarize_period_transactions(
            transactions, p_start.isoformat(), p_end.isoformat()
        )

        # 3. Chart series (chronological months ending at `end` month)
        chart_series: List[MonthlyChartPoint] = []
        for offset in range(-(chart_months - 1), 1):
            my, mm = _shift_month(end.year, end.month, offset)
            ms, me = _month_bounds(my, mm)
            ms_sum = summarize_period_transactions(
                transactions, ms.isoformat(), me.isoformat()
            )
            chart_series.append(
                MonthlyChartPoint(
                    month_key=f"{my:04d}-{mm:02d}",
                    label=f"{_MONTH_NAMES[mm - 1]} {str(my)[2:]}",
                    income=format_decimal_str(ms_sum["income"]),
                    expenses=format_decimal_str(ms_sum["expenses"]),
                    net_savings=format_decimal_str(ms_sum["net_savings"]),
                )
            )

        # 4. Savings goals overview
        monthly_pace = self._estimate_monthly_savings_pace(transactions, ref)
        jar_responses = [self._to_jar_response(j, monthly_pace, ref) for j in jars]
        active_jars = [j for j in jar_responses if j.status == "ACTIVE"]
        total_saved = sum((to_decimal(j.saved_amount) for j in jar_responses), ZERO)
        total_target = sum((to_decimal(j.target_amount) for j in jar_responses), ZERO)
        overall_goal_pct = calculate_goal_progress(total_saved, total_target)

        # 5. Budget overview (for the active month `period_month`)
        m_start, m_end = _month_bounds(end.year, end.month)
        month_sum = summarize_period_transactions(
            transactions, m_start.isoformat(), m_end.isoformat()
        )
        budget_overview = self._build_budget_overview(
            period_month=period_month,
            budgets=budgets,
            month_expenses=month_sum["expenses"],
            category_expenses=month_sum["category_expenses"],
        )

        # 6. Upcoming bills (active non-cancelled/non-paid or recent paid for transparency)
        bill_responses = [self._to_bill_response(b, ref) for b in bills]
        upcoming_bills = [
            b for b in bill_responses if b.effective_status != "CANCELLED"
        ][:10]

        # 7. Recent transactions (actual, non-simulated, non-reversed)
        recent_tx = [
            self._to_tx_response(tx)
            for tx in transactions
            if is_effective_transaction(tx)
        ][:10]

        # 8. Deterministic financial insights
        insights = self._build_insights(
            cur_sum=cur_sum,
            prev_sum=prev_sum,
            budget=budget_overview,
            jars=active_jars,
            bills=upcoming_bills,
        )

        # 9. Notifications count from platform notification service
        unread_count = 0
        if self._notifications:
            try:
                notifs = self._notifications.list_for_user(user_id, unread_only=True)
                unread_count = sum(
                    1 for n in notifs if n.category == NotificationCategory.FINANCE
                )
            except Exception:
                unread_count = 0

        cat_breakdown = {
            k: format_decimal_str(v) for k, v in cur_sum["category_expenses"].items()
        }

        return DashboardResponse(
            currency=piggy_settings.default_currency,
            locale=piggy_settings.default_locale,
            decimal_places=piggy_settings.decimal_places,
            reference_date=ref.isoformat(),
            period=PeriodInfo(
                key=period,
                label=label,
                start_date=start.isoformat(),
                end_date=end.isoformat(),
            ),
            balance=BalanceSummary(
                available_balance=format_decimal_str(bal["available_balance"]),
                emergency_fund_balance=format_decimal_str(bal["emergency_fund_balance"]),
                total_income_all_time=format_decimal_str(bal["total_income_all_time"]),
                total_expense_all_time=format_decimal_str(bal["total_expense_all_time"]),
                opening_balance_total=format_decimal_str(opening_total),
                currency=piggy_settings.default_currency,
                decimal_places=piggy_settings.decimal_places,
            ),
            summaries=PeriodFinancialSummary(
                income=format_decimal_str(cur_sum["income"]),
                expenses=format_decimal_str(cur_sum["expenses"]),
                net_savings=format_decimal_str(cur_sum["net_savings"]),
                savings_rate=format_decimal_str(cur_sum["savings_rate"]),
                previous_period_income=format_decimal_str(prev_sum["income"]),
                previous_period_expenses=format_decimal_str(prev_sum["expenses"]),
                currency=piggy_settings.default_currency,
                decimal_places=piggy_settings.decimal_places,
            ),
            chart_series=chart_series,
            savings_goals=SavingsGoalsOverview(
                active_count=len(active_jars),
                total_saved=format_decimal_str(total_saved),
                total_target=format_decimal_str(total_target),
                overall_progress_pct=format_decimal_str(overall_goal_pct),
                jars=jar_responses[:5],
            ),
            budget=budget_overview,
            upcoming_bills=upcoming_bills,
            recent_transactions=recent_tx,
            insights=insights,
            notifications_unread_count=unread_count,
            category_breakdown=cat_breakdown,
        )

    # ── Helpers ──────────────────────────────────────────────────────────────

    def _estimate_monthly_savings_pace(
        self, transactions: List[Dict[str, Any]], ref: date
    ) -> Decimal:
        """Compute average positive monthly net savings over the last 3 months."""
        paces: List[Decimal] = []
        for offset in (-2, -1, 0):
            y, m = _shift_month(ref.year, ref.month, offset)
            ms, me = _month_bounds(y, m)
            s = summarize_period_transactions(transactions, ms.isoformat(), me.isoformat())
            if s["income"] > ZERO or s["expenses"] > ZERO:
                paces.append(s["net_savings"])
        if not paces:
            return ZERO
        avg = sum(paces, ZERO) / Decimal(len(paces))
        return avg if avg > ZERO else ZERO

    def _build_budget_overview(
        self,
        period_month: str,
        budgets: List[Dict[str, Any]],
        month_expenses: Decimal,
        category_expenses: Dict[str, Decimal],
    ) -> BudgetOverview:
        overall_row = next((b for b in budgets if b["category"].upper() == "OVERALL"), None)
        cat_rows = {b["category"]: b for b in budgets if b["category"].upper() != "OVERALL"}

        if overall_row:
            overall_budget = to_decimal(overall_row["budget_amount"])
            threshold = int(overall_row.get("warning_threshold_pct", 80))
        elif cat_rows:
            overall_budget = sum((to_decimal(b["budget_amount"]) for b in cat_rows.values()), ZERO)
            threshold = 80
        else:
            overall_budget = ZERO
            threshold = 80

        has_budget = overall_budget > ZERO
        remaining = (overall_budget - month_expenses) if has_budget else ZERO
        util = calculate_budget_utilization(month_expenses, overall_budget) if has_budget else ZERO

        if not has_budget:
            warning_state = "UNSET"
        elif util > Decimal("100"):
            warning_state = "EXCEEDED"
        elif util >= Decimal(str(threshold)):
            warning_state = "WARNING"
        else:
            warning_state = "NORMAL"

        highlights: List[BudgetCategoryHighlight] = []
        seen_cats = set()
        for cat, b_row in cat_rows.items():
            seen_cats.add(cat)
            b_amt = to_decimal(b_row["budget_amount"])
            spent = category_expenses.get(cat, ZERO)
            c_util = calculate_budget_utilization(spent, b_amt)
            c_thresh = int(b_row.get("warning_threshold_pct", 80))
            c_status = (
                "EXCEEDED"
                if c_util > Decimal("100")
                else ("WARNING" if c_util >= Decimal(str(c_thresh)) else "NORMAL")
            )
            highlights.append(
                BudgetCategoryHighlight(
                    category=cat,
                    budget_amount=format_decimal_str(b_amt),
                    actual_spending=format_decimal_str(spent),
                    utilization_pct=format_decimal_str(c_util),
                    status=c_status,
                )
            )

        for cat, spent in category_expenses.items():
            if cat not in seen_cats:
                highlights.append(
                    BudgetCategoryHighlight(
                        category=cat,
                        budget_amount=None,
                        actual_spending=format_decimal_str(spent),
                        utilization_pct=None,
                        status="UNBUDGETED",
                    )
                )

        return BudgetOverview(
            has_budget=has_budget,
            period_month=period_month,
            overall_budget=format_decimal_str(overall_budget),
            actual_spending=format_decimal_str(month_expenses),
            remaining_amount=format_decimal_str(remaining),
            utilization_pct=format_decimal_str(util),
            warning_state=warning_state,
            category_highlights=highlights[:6],
        )

    def _build_insights(
        self,
        cur_sum: Dict[str, Any],
        prev_sum: Dict[str, Any],
        budget: BudgetOverview,
        jars: List[SavingsJarResponse],
        bills: List[BillResponse],
    ) -> List[FinancialInsight]:
        insights: List[FinancialInsight] = []
        income: Decimal = cur_sum["income"]
        expenses: Decimal = cur_sum["expenses"]
        net: Decimal = cur_sum["net_savings"]
        rate: Decimal = cur_sum["savings_rate"]

        if income > ZERO:
            if net >= ZERO:
                insights.append(
                    FinancialInsight(
                        id="insight_savings_rate",
                        title=f"Savings rate at {rate}%",
                        description=(
                            f"You retained ₹{format_decimal_str(net)} out of ₹{format_decimal_str(income)} "
                            "in this period."
                        ),
                        severity="POSITIVE" if rate >= Decimal("20") else "INFO",
                        category="SAVINGS",
                    )
                )
            else:
                insights.append(
                    FinancialInsight(
                        id="insight_negative_savings",
                        title="Expenses exceed income",
                        description=(
                            f"Outflows exceeded income by ₹{format_decimal_str(-net)} in this period."
                        ),
                        severity="WARNING",
                        category="CASHFLOW",
                    )
                )

        if budget.has_budget:
            if budget.warning_state == "EXCEEDED":
                insights.append(
                    FinancialInsight(
                        id="insight_budget_exceeded",
                        title="Monthly budget exceeded",
                        description=(
                            f"Spending reached {budget.utilization_pct}% of your ₹{budget.overall_budget} budget."
                        ),
                        severity="WARNING",
                        category="BUDGET",
                    )
                )
            elif budget.warning_state == "WARNING":
                insights.append(
                    FinancialInsight(
                        id="insight_budget_warning",
                        title="Approaching budget limit",
                        description=(
                            f"You have used {budget.utilization_pct}% of your monthly budget "
                            f"(₹{budget.remaining_amount} remaining)."
                        ),
                        severity="WARNING",
                        category="BUDGET",
                    )
                )

        cat_exp: Dict[str, Decimal] = cur_sum["category_expenses"]
        if cat_exp and expenses > ZERO:
            top_cat, top_amt = next(iter(cat_exp.items()))
            share = calculate_budget_utilization(top_amt, expenses)
            insights.append(
                FinancialInsight(
                    id="insight_top_category",
                    title=f"Top spend: {top_cat}",
                    description=(
                        f"{top_cat} accounts for {share}% (₹{format_decimal_str(top_amt)}) "
                        "of your expenses in this period."
                    ),
                    severity="INFO",
                    category="SPENDING",
                )
            )

        overdue_bills = [b for b in bills if b.effective_status == "OVERDUE"]
        if overdue_bills:
            insights.append(
                FinancialInsight(
                    id="insight_overdue_bills",
                    title=f"{len(overdue_bills)} overdue bill(s)",
                    description=(
                        f"{overdue_bills[0].name} (₹{overdue_bills[0].amount}) requires your review."
                    ),
                    severity="WARNING",
                    category="CASHFLOW",
                )
            )

        if jars:
            lead = max(jars, key=lambda j: to_decimal(j.progress_pct))
            insights.append(
                FinancialInsight(
                    id="insight_goal_lead",
                    title=f"{lead.name} is {lead.progress_pct}% funded",
                    description=(
                        f"Saved ₹{lead.saved_amount} toward your ₹{lead.target_amount} target."
                    ),
                    severity="POSITIVE" if to_decimal(lead.progress_pct) >= Decimal("50") else "INFO",
                    category="SAVINGS",
                )
            )

        return insights

    def _to_account_response(self, row: Dict[str, Any]) -> AccountResponse:
        return AccountResponse(
            id=row["id"],
            user_id=row["user_id"],
            name=row["name"],
            account_type=row["account_type"],
            opening_balance=row["opening_balance"],
            currency=row["currency"],
            decimal_places=int(row["decimal_places"]),
            is_emergency_fund=bool(row["is_emergency_fund"]),
            is_active=bool(row["is_active"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def _to_tx_response(self, row: Dict[str, Any]) -> TransactionResponse:
        return TransactionResponse(
            id=row["id"],
            user_id=row["user_id"],
            account_id=row.get("account_id"),
            target_account_id=row.get("target_account_id"),
            title=row["title"],
            amount=row["amount"],
            currency=row["currency"],
            decimal_places=int(row["decimal_places"]),
            transaction_type=row["transaction_type"],
            category=row["category"],
            category_id=row.get("category_id"),
            subcategory_id=row.get("subcategory_id"),
            subcategory=row.get("subcategory"),
            payment_method=row.get("payment_method"),
            transaction_date=row["transaction_date"],
            transaction_time=row.get("transaction_time"),
            notes=row.get("notes"),
            attachment_count=int(row.get("attachment_count", 0) or 0),
            is_simulated=bool(row["is_simulated"]),
            is_reversed=bool(row["is_reversed"]),
            is_deleted=bool(row["is_deleted"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def _to_jar_response(
        self, row: Dict[str, Any], monthly_pace: Decimal, ref: date
    ) -> SavingsJarResponse:
        saved = to_decimal(row["saved_amount"])
        target = to_decimal(row["target_amount"])
        remaining = max(ZERO, target - saved)
        pct = calculate_goal_progress(saved, target)
        est = estimate_jar_completion_date(saved, target, monthly_pace, ref)
        return SavingsJarResponse(
            id=row["id"],
            user_id=row["user_id"],
            name=row["name"],
            description=row.get("description"),
            target_amount=row["target_amount"],
            saved_amount=row["saved_amount"],
            remaining_amount=format_decimal_str(remaining),
            currency=row["currency"],
            decimal_places=int(row["decimal_places"]),
            progress_pct=format_decimal_str(pct),
            estimated_completion_date=est,
            target_date=row.get("target_date"),
            color_hex=row.get("color_hex"),
            icon_name=row.get("icon_name"),
            jar_style=row.get("jar_style") or "classic",
            status=row["status"],
            paused_at=row.get("paused_at"),
            goal_reached_at=row.get("goal_reached_at"),
            completed_at=row.get("completed_at"),
            archived_at=row.get("archived_at"),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def _to_budget_record(self, row: Dict[str, Any]) -> BudgetRecordResponse:
        return BudgetRecordResponse(
            id=row["id"],
            user_id=row["user_id"],
            period_month=row["period_month"],
            category=row["category"],
            budget_amount=row["budget_amount"],
            currency=row["currency"],
            decimal_places=int(row["decimal_places"]),
            warning_threshold_pct=int(row["warning_threshold_pct"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def _to_bill_response(self, row: Dict[str, Any], ref: date) -> BillResponse:
        eff_status, days_until = classify_bill_status(
            row["status"], row["due_date"], ref
        )
        return BillResponse(
            id=row["id"],
            user_id=row["user_id"],
            name=row["name"],
            amount=row["amount"],
            currency=row["currency"],
            decimal_places=int(row["decimal_places"]),
            due_date=row["due_date"],
            status=row["status"],
            effective_status=eff_status,
            days_until_due=days_until,
            category=row.get("category"),
            notes=row.get("notes"),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    # ── Categories & Subcategories ───────────────────────────────────────────

    def list_categories(
        self, user_id: str, tx_type: Optional[str] = None
    ) -> List[CategoryResponse]:
        rows = self._repo.list_categories(user_id, tx_type=tx_type)
        return [self._to_category_response(r) for r in rows]

    def create_category(self, user_id: str, payload: CategoryCreate) -> CategoryResponse:
        row = self._repo.create_category(user_id, payload.model_dump())
        return self._to_category_response(row)

    def update_category(
        self, user_id: str, category_id: str, payload: CategoryUpdate
    ) -> Optional[CategoryResponse]:
        row = self._repo.update_category(
            user_id, category_id, payload.model_dump(exclude_unset=True)
        )
        return self._to_category_response(row) if row else None

    def delete_category(self, user_id: str, category_id: str) -> str:
        return self._repo.delete_category(user_id, category_id)

    def create_subcategory(
        self, user_id: str, category_id: str, payload: SubcategoryCreate
    ) -> Optional[SubcategoryResponse]:
        row = self._repo.create_subcategory(user_id, category_id, payload.name)
        if not row:
            return None
        return SubcategoryResponse(
            id=row["id"],
            category_id=row["category_id"],
            user_id=row["user_id"],
            name=row["name"],
            created_at=row["created_at"],
        )

    def update_subcategory(
        self, user_id: str, sub_id: str, payload: SubcategoryCreate
    ) -> Optional[SubcategoryResponse]:
        row = self._repo.update_subcategory(user_id, sub_id, payload.name)
        if not row:
            return None
        return SubcategoryResponse(
            id=row["id"],
            category_id=row["category_id"],
            user_id=row["user_id"],
            name=row["name"],
            created_at=row["created_at"],
        )

    def delete_subcategory(self, user_id: str, sub_id: str) -> bool:
        return self._repo.delete_subcategory(user_id, sub_id)

    def _to_category_response(self, row: Dict[str, Any]) -> CategoryResponse:
        subs = [
            SubcategoryResponse(
                id=s["id"],
                category_id=s["category_id"],
                user_id=s["user_id"],
                name=s["name"],
                created_at=s["created_at"],
            )
            for s in row.get("subcategories", [])
        ]
        return CategoryResponse(
            id=row["id"],
            user_id=row["user_id"],
            name=row["name"],
            transaction_type=row["transaction_type"],
            icon_name=row["icon_name"],
            color_hex=row["color_hex"],
            is_builtin=bool(row["is_builtin"]),
            subcategories=subs,
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    # ── Attachments ──────────────────────────────────────────────────────────

    _ALLOWED_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".pdf"}
    _MAX_ATTACHMENT_BYTES = 5 * 1024 * 1024  # 5 MB

    def upload_attachment(
        self,
        user_id: str,
        tx_id: str,
        filename: str,
        content_type: str,
        data: bytes,
    ) -> Optional[AttachmentResponse]:
        tx = self._repo.get_transaction(user_id, tx_id)
        if not tx:
            return None
        if len(data) == 0:
            raise ValueError("Uploaded file is empty.")
        if len(data) > self._MAX_ATTACHMENT_BYTES:
            raise ValueError("Attachment exceeds maximum size of 5 MB.")
        ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        if ext not in self._ALLOWED_EXTS:
            raise ValueError(f"Unsupported file type '{ext}'. Allowed: jpg, jpeg, png, webp, pdf.")

        meta = self._storage.save(
            namespace=piggy_settings.storage_namespace,
            user_id=user_id,
            filename=filename,
            data=data,
            content_type=content_type or "application/octet-stream",
        )
        row = self._repo.create_attachment(
            user_id=user_id,
            tx_id=tx_id,
            storage_key=meta.key,
            filename=meta.filename,
            content_type=meta.content_type,
            size_bytes=meta.size_bytes,
        )
        return AttachmentResponse(
            id=row["id"],
            transaction_id=row["transaction_id"],
            user_id=row["user_id"],
            filename=row["filename"],
            content_type=row["content_type"],
            size_bytes=int(row["size_bytes"]),
            created_at=row["created_at"],
        )

    def list_attachments(self, user_id: str, tx_id: str) -> Optional[List[AttachmentResponse]]:
        tx = self._repo.get_transaction(user_id, tx_id)
        if not tx:
            return None
        rows = self._repo.list_attachments(user_id, tx_id)
        return [
            AttachmentResponse(
                id=r["id"],
                transaction_id=r["transaction_id"],
                user_id=r["user_id"],
                filename=r["filename"],
                content_type=r["content_type"],
                size_bytes=int(r["size_bytes"]),
                created_at=r["created_at"],
            )
            for r in rows
        ]

    def get_attachment_content(
        self, user_id: str, att_id: str
    ) -> Optional[Tuple[Dict[str, Any], bytes]]:
        row = self._repo.get_attachment(user_id, att_id)
        if not row:
            return None
        data = self._storage.retrieve(
            namespace=piggy_settings.storage_namespace,
            user_id=user_id,
            key=row["storage_key"],
        )
        return row, data

    def delete_attachment(self, user_id: str, att_id: str) -> bool:
        row = self._repo.delete_attachment(user_id, att_id)
        if not row:
            return False
        try:
            self._storage.delete(
                namespace=piggy_settings.storage_namespace,
                user_id=user_id,
                key=row["storage_key"],
            )
        except Exception:
            pass
        return True

    # ── Feature 03: Interactive Savings Jars ─────────────────────────────────

    def get_savings_jar(
        self, user_id: str, jar_id: str, reference_date: Optional[date] = None
    ) -> Optional[SavingsJarResponse]:
        row = self._repo.get_savings_jar(user_id, jar_id)
        if not row:
            return None
        ref = reference_date or date.today()
        txs = self._repo.list_all_transactions(user_id)
        monthly_pace = self._estimate_monthly_savings_pace(txs, ref)
        return self._to_jar_response(row, monthly_pace, ref)

    def list_completed_jars(
        self, user_id: str, reference_date: Optional[date] = None
    ) -> List[SavingsJarResponse]:
        ref = reference_date or date.today()
        rows = self._repo.list_savings_jars(user_id)
        txs = self._repo.list_all_transactions(user_id)
        monthly_pace = self._estimate_monthly_savings_pace(txs, ref)
        return [
            self._to_jar_response(r, monthly_pace, ref)
            for r in rows
            if r["status"] in ("COMPLETED", "PURCHASE_CONFIRMED", "GOAL_REACHED")
        ]

    def pause_jar(self, user_id: str, jar_id: str) -> Optional[SavingsJarResponse]:
        existing = self._repo.get_savings_jar(user_id, jar_id)
        if not existing:
            return None
        if existing["status"] not in ("ACTIVE", "GOAL_REACHED"):
            raise ValueError(f"Cannot pause a jar in '{existing['status']}' state.")
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc).isoformat()
        row = self._repo.update_savings_jar(
            user_id, jar_id, {"status": "PAUSED", "paused_at": now}
        )
        return self._to_jar_response(row, ZERO, date.today()) if row else None

    def resume_jar(self, user_id: str, jar_id: str) -> Optional[SavingsJarResponse]:
        existing = self._repo.get_savings_jar(user_id, jar_id)
        if not existing:
            return None
        if existing["status"] not in ("PAUSED", "ARCHIVED"):
            raise ValueError(f"Cannot resume a jar in '{existing['status']}' state.")
        saved = to_decimal(existing["saved_amount"])
        target = to_decimal(existing["target_amount"])
        new_status = "GOAL_REACHED" if saved >= target and target > 0 else "ACTIVE"
        row = self._repo.update_savings_jar(user_id, jar_id, {"status": new_status})
        return self._to_jar_response(row, ZERO, date.today()) if row else None

    def archive_jar(self, user_id: str, jar_id: str) -> Optional[SavingsJarResponse]:
        existing = self._repo.get_savings_jar(user_id, jar_id)
        if not existing:
            return None
        if existing["status"] == "ARCHIVED":
            raise ValueError("Jar is already archived.")
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc).isoformat()
        row = self._repo.update_savings_jar(
            user_id, jar_id, {"status": "ARCHIVED", "archived_at": now}
        )
        return self._to_jar_response(row, ZERO, date.today()) if row else None

    def contribute_to_jar(
        self, user_id: str, jar_id: str, payload: JarAmountRequest
    ) -> SavingsJarResponse:
        amt = parse_decimal_strict(payload.amount)
        if amt <= ZERO:
            raise ValueError("Contribution amount must be greater than zero.")
        res = self._repo.contribute_to_jar(
            user_id=user_id,
            jar_id=jar_id,
            amount_str=format_decimal_str(amt),
            note=payload.note,
            source_account_id=payload.source_account_id,
            idempotency_key=payload.idempotency_key,
        )
        jar_row = res["jar"]
        if not res.get("deduplicated"):
            self._emit_event(
                "piggy.jar.contributed",
                user_id,
                {"jar_id": jar_id, "amount": format_decimal_str(amt)},
            )
            if jar_row["status"] == "GOAL_REACHED":
                self._emit_event(
                    "piggy.jar.goal_reached",
                    user_id,
                    {"jar_id": jar_id, "name": jar_row["name"]},
                )
        ref = date.today()
        txs = self._repo.list_all_transactions(user_id)
        monthly_pace = self._estimate_monthly_savings_pace(txs, ref)
        return self._to_jar_response(jar_row, monthly_pace, ref)

    def withdraw_from_jar(
        self, user_id: str, jar_id: str, payload: JarAmountRequest
    ) -> SavingsJarResponse:
        amt = parse_decimal_strict(payload.amount)
        if amt <= ZERO:
            raise ValueError("Withdrawal amount must be greater than zero.")
        res = self._repo.withdraw_from_jar(
            user_id=user_id,
            jar_id=jar_id,
            amount_str=format_decimal_str(amt),
            note=payload.note,
            idempotency_key=payload.idempotency_key,
        )
        ref = date.today()
        txs = self._repo.list_all_transactions(user_id)
        monthly_pace = self._estimate_monthly_savings_pace(txs, ref)
        return self._to_jar_response(res["jar"], monthly_pace, ref)

    def confirm_jar_purchase(
        self, user_id: str, jar_id: str, payload: JarPurchaseConfirmationRequest
    ) -> JarPurchaseConfirmationResponse:
        amt = parse_decimal_strict(payload.purchase_amount)
        if amt <= ZERO:
            raise ValueError("Purchase amount must be greater than zero.")
        res = self._repo.confirm_jar_purchase(
            user_id=user_id,
            jar_id=jar_id,
            purchase_amount_str=format_decimal_str(amt),
            purchase_date=payload.purchase_date,
            description=payload.description,
            category=payload.category,
            payment_method=payload.payment_method,
            complete_jar=payload.complete_jar,
            idempotency_key=payload.idempotency_key,
        )
        self._emit_event(
            "piggy.jar.purchase_confirmed",
            user_id,
            {"jar_id": jar_id, "transaction_id": res["transaction"]["id"]},
        )
        ref = date.today()
        txs = self._repo.list_all_transactions(user_id)
        monthly_pace = self._estimate_monthly_savings_pace(txs, ref)
        return JarPurchaseConfirmationResponse(
            jar=self._to_jar_response(res["jar"], monthly_pace, ref),
            transaction=self._to_tx_response(res["transaction"]),
            remaining_amount=res["remaining_amount"],
        )

    def reverse_jar_activity(
        self, user_id: str, jar_id: str, activity_id: str
    ) -> SavingsJarResponse:
        res = self._repo.reverse_jar_activity(user_id, jar_id, activity_id)
        ref = date.today()
        txs = self._repo.list_all_transactions(user_id)
        monthly_pace = self._estimate_monthly_savings_pace(txs, ref)
        return self._to_jar_response(res["jar"], monthly_pace, ref)

    def list_jar_activities(
        self, user_id: str, jar_id: str, limit: int = 50, offset: int = 0
    ) -> Optional[List[JarActivityResponse]]:
        jar = self._repo.get_savings_jar(user_id, jar_id)
        if not jar:
            return None
        rows = self._repo.list_jar_activities(user_id, jar_id, limit=limit, offset=offset)
        return [
            JarActivityResponse(
                id=r["id"],
                user_id=r["user_id"],
                jar_id=r["jar_id"],
                activity_type=r["activity_type"],
                amount=r["amount"],
                currency=r["currency"],
                decimal_places=int(r["decimal_places"]),
                note=r.get("note"),
                source_account_id=r.get("source_account_id"),
                linked_transaction_id=r.get("linked_transaction_id"),
                linked_transfer_id=r.get("linked_transfer_id"),
                reversal_of_id=r.get("reversal_of_id"),
                is_reversed=bool(r.get("is_reversed", 0)),
                created_at=r["created_at"],
            )
            for r in rows
        ]

    def get_jar_progress(
        self, user_id: str, jar_id: str, reference_date: Optional[date] = None
    ) -> Optional[JarProgressResponse]:
        jar = self._repo.get_savings_jar(user_id, jar_id)
        if not jar:
            return None
        ref = reference_date or date.today()
        saved = to_decimal(jar["saved_amount"])
        target = to_decimal(jar["target_amount"])
        remaining = max(ZERO, target - saved)
        pct = calculate_goal_progress(saved, target)

        activities = self._repo.list_jar_activities(user_id, jar_id, limit=500, offset=0)
        contrib_amts = [
            to_decimal(a["amount"])
            for a in activities
            if a["activity_type"] == "CONTRIBUTION" and int(a.get("is_reversed", 0)) == 0
        ]
        withdraw_amts = [
            to_decimal(a["amount"])
            for a in activities
            if a["activity_type"] == "WITHDRAWAL" and int(a.get("is_reversed", 0)) == 0
        ]
        contrib_total = sum(contrib_amts, ZERO)
        withdraw_total = sum(withdraw_amts, ZERO)
        avg_contrib = (
            (contrib_total / Decimal(len(contrib_amts))).quantize(Decimal("0.01"))
            if contrib_amts
            else ZERO
        )

        days_rem: Optional[int] = None
        req_day: Optional[str] = None
        req_week: Optional[str] = None
        req_month: Optional[str] = None
        if jar.get("target_date"):
            try:
                t_date = date.fromisoformat(jar["target_date"])
                days_rem = (t_date - ref).days
                if days_rem > 0 and remaining > ZERO:
                    req_day = format_decimal_str(remaining / Decimal(days_rem))
                    weeks = max(Decimal("1"), Decimal(days_rem) / Decimal("7"))
                    months = max(Decimal("1"), Decimal(days_rem) / Decimal("30"))
                    req_week = format_decimal_str(remaining / weeks)
                    req_month = format_decimal_str(remaining / months)
            except ValueError:
                pass

        txs = self._repo.list_all_transactions(user_id)
        monthly_pace = self._estimate_monthly_savings_pace(txs, ref)
        est = estimate_jar_completion_date(saved, target, monthly_pace, ref)

        milestones = [
            JarMilestone(percent=m, reached=pct >= Decimal(str(m)), label=f"{m}% Saved")
            for m in (25, 50, 75, 100)
        ]

        return JarProgressResponse(
            jar_id=jar_id,
            saved_amount=format_decimal_str(saved),
            target_amount=format_decimal_str(target),
            remaining_amount=format_decimal_str(remaining),
            progress_pct=format_decimal_str(pct),
            contribution_total=format_decimal_str(contrib_total),
            withdrawal_total=format_decimal_str(withdraw_total),
            average_contribution=format_decimal_str(avg_contrib),
            days_remaining=days_rem,
            required_per_day=req_day,
            required_per_week=req_week,
            required_per_month=req_month,
            estimated_completion_date=est,
            milestones=milestones,
        )
